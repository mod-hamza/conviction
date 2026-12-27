"""Daily execution simulation.

Order of events inside each session t:
  1. Open.  Dividends are credited to shares held overnight, then the order decided at the
            close of t-1 fills at the open, plus slippage.
  2. Intraday.  If the low touches the stop, sell at the stop, or at the open when price gapped
            through it, minus stop slippage. This includes the day of entry.
  3. Close.  Mark to market, update the drawdown breaker, then decide the order for t+1.

Priority when several rules apply: stop > breaker > SELL signal > entry blocks > BUY signal.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import FACTOR_NAMES, Config
from .decision import BUY, ENTER, EXIT, NO_ORDER, SELL, signal
from .portfolio import Portfolio
from .risk import RiskGate, average_true_range, position_size
from .scoring import contributions, score_table

BPS = 1e-4


@dataclass(frozen=True)
class Result:
    daily: pd.DataFrame   # one row per session: scores, signal, order, equity, risk state
    trades: pd.DataFrame  # one row per closed trade
    open_trade: dict | None
    config: Config


def simulate(bars: pd.DataFrame, table: pd.DataFrame, cfg: Config) -> Result:
    """Trade `bars` using `table["conviction"]`. Both must share the same dates."""
    if not bars.index.equals(table.index):
        raise ValueError("bars and scores must cover the same sessions")
    costs, risk = cfg.costs, cfg.risk
    slip, stop_slip = costs.slippage_bps * BPS, costs.stop_slippage_bps * BPS
    book = Portfolio(cash=cfg.starting_capital, fee=costs.commission_bps * BPS)
    gate = RiskGate(risk, cfg.starting_capital)
    opens, highs, lows, closes, dividends = (
        bars[c].to_numpy() for c in ("open", "high", "low", "close", "dividend"))
    convictions, atrs = table["conviction"].to_numpy(), table["atr"].to_numpy()

    trade: dict | None = None
    order, order_reason, plan = NO_ORDER, "", None
    trades, days = [], []

    def close_trade(session: int, reference: float, fill: float, reason: str) -> None:
        nonlocal trade
        shares = book.shares
        commission = book.sell_all(fill)
        gross = shares * (fill - trade["entry_price"])
        trade["commission"] += commission
        trade["slippage"] += shares * (reference - fill)
        net = gross + trade["dividends"] - trade["commission"]
        trades.append(trade | {
            "exit_date": bars.index[session], "exit_price": fill, "exit_reason": reason,
            "sessions_held": session - trade["entry_session"], "net_pnl": net,
            "return_pct": net / (shares * trade["entry_price"]), "r_multiple": net / trade["planned_risk"],
        })
        trade = None

    for t in range(len(bars)):
        event = ""

        # 1. Open
        if trade and dividends[t] > 0:
            trade["dividends"] += book.receive_dividend(dividends[t])
        if order == EXIT:
            close_trade(t, opens[t], opens[t] * (1 - slip), order_reason)
            event = f"EXIT ({order_reason})"
        elif order == ENTER:
            fill = opens[t] * (1 + slip)
            # An overnight gap up can make the planned size breach the cap or cash, so re-check.
            allowed = position_size(days[-1]["equity"], book.cash, fill, plan["stop_distance"], book.fee, risk)
            shares = min(plan["shares"], allowed.shares)
            if shares > 0:
                commission = book.buy(shares, fill)
                trade = {
                    "signal_date": bars.index[t - 1], "entry_date": bars.index[t], "entry_session": t,
                    "entry_price": fill, "shares": shares, "stop_price": fill - plan["stop_distance"],
                    "planned_risk": shares * plan["stop_distance"], "entry_equity": days[-1]["equity"],
                    "conviction": convictions[t - 1], "commission": commission,
                    "slippage": shares * (fill - opens[t]), "dividends": 0.0,
                }
                event = "ENTRY"

        # 2. Intraday stop
        stop = trade["stop_price"] if trade else np.nan
        if trade and lows[t] <= stop:
            gapped = opens[t] <= stop
            reference = opens[t] if gapped else stop
            event = "STOP (gap)" if gapped else "STOP"
            close_trade(t, reference, reference * (1 - stop_slip), event)
            gate.on_stop(t)

        # 3. Close
        equity = book.equity(closes[t])
        tripped = gate.on_close(t, equity)
        invested = trade is not None
        view = signal(convictions[t], invested, cfg.decision)
        order, order_reason, plan, blocked = NO_ORDER, "", None, ""
        if tripped:
            event = "BREAKER"
        if invested and (tripped or view == SELL):
            order, order_reason = EXIT, "BREAKER" if tripped else "SIGNAL"
        elif view == BUY:
            blocked = gate.entry_block(t)
            distance = risk.stop_atr_multiple * atrs[t]
            if not blocked and not distance > 0:
                blocked = "no valid stop distance"
            if not blocked:
                size = position_size(equity, book.cash, closes[t], distance, book.fee, risk)
                if size.shares > 0:
                    order = ENTER
                    plan = {"shares": size.shares, "stop_distance": distance, "limit": size.limited_by}
                else:
                    blocked = "position too small"
        days.append({
            "equity": equity, "cash": book.cash, "shares": book.shares,
            "exposure": book.shares * closes[t] / equity, "stop_price": trade["stop_price"] if trade else np.nan,
            "peak": gate.peak, "drawdown": gate.drawdown, "signal": view, "order": order,
            "blocked_by": blocked, "event": event,
            "planned_shares": plan["shares"] if plan else 0,
            "planned_stop": closes[t] - plan["stop_distance"] if plan else np.nan,
            "planned_risk": plan["shares"] * plan["stop_distance"] if plan else 0.0,
            "size_limit": plan["limit"] if plan else "",
        })

    daily = pd.concat([bars[["open", "high", "low", "close", "volume"]], table,
                       pd.DataFrame(days, index=bars.index)], axis=1)
    return Result(daily, _trade_frame(trades, daily, cfg), trade, cfg)


TRADE_COLUMNS = [
    "signal_date", "entry_date", "exit_date", "exit_reason", "shares", "entry_price", "exit_price", "stop_price",
    "planned_risk", "entry_equity", "conviction", "commission", "slippage", "dividends", "net_pnl", "return_pct",
    "r_multiple", "sessions_held",
]


def _trade_frame(trades: list[dict], daily: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Trade ledger, with each factor's points at the moment the entry was decided."""
    frame = pd.DataFrame(trades, columns=TRADE_COLUMNS)
    if "score_trend" in daily:
        points = [contributions(daily.loc[d], cfg) for d in frame["signal_date"]]
        for name in FACTOR_NAMES:
            frame[f"points_{name}"] = [p[name] for p in points]
    return frame


def score_bars(bars: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Everything the engine needs to know per session, using all available warm-up history."""
    return score_table(bars, cfg).assign(atr=average_true_range(bars, cfg.risk.atr_lookback))


def run(bars: pd.DataFrame, cfg: Config) -> Result:
    """Score all bars, then trade from the start of the development period to the last bar given."""
    start = cfg.periods["development"][0]
    return simulate(bars.loc[start:], score_bars(bars, cfg).loc[start:], cfg)
