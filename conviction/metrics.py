"""Performance metrics for any slice of a run.

Conventions: daily returns, 252 sessions a year, risk-free rate 0 (idle cash also earns 0 in the
simulation). A metric that is mathematically undefined is NaN and is displayed as "n/a".
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .engine import Result

YEAR = 252
NAN = float("nan")


def slice_equity(equity: pd.Series, start: pd.Timestamp, end: pd.Timestamp, capital: float) -> pd.Series:
    """Equity inside [start, end], preceded by the value it entered the period with."""
    before = equity[equity.index < start]
    base = before.iloc[-1] if len(before) else capital
    inside = equity.loc[start:end]
    return pd.concat([pd.Series([base], index=[inside.index[0] - pd.offsets.Day(1)]), inside])


def drawdown(equity: pd.Series) -> pd.Series:
    return equity / equity.cummax() - 1


def period_returns(equity: pd.Series, freq: str) -> pd.Series:
    """Return per calendar month ("M") or year ("Y"); partial periods are kept."""
    last = equity.iloc[1:].groupby(equity.index[1:].to_period(freq)).last()
    return last / last.shift(1, fill_value=equity.iloc[0]) - 1


def period_profit(equity: pd.Series, freq: str) -> pd.Series:
    last = equity.iloc[1:].groupby(equity.index[1:].to_period(freq)).last()
    return last - last.shift(1, fill_value=equity.iloc[0])


def equity_metrics(equity: pd.Series) -> dict[str, float]:
    """`equity` must start with the value held before the first session."""
    returns = equity.pct_change().iloc[1:]
    years = len(returns) / YEAR
    total = equity.iloc[-1] / equity.iloc[0] - 1
    spread = returns.std()
    downside = np.sqrt((returns.clip(upper=0) ** 2).mean())
    return {
        "total_return": total,
        "cagr": (1 + total) ** (1 / years) - 1,
        "max_drawdown": drawdown(equity).min(),
        "volatility": spread * np.sqrt(YEAR),
        "sharpe": returns.mean() / spread * np.sqrt(YEAR) if spread > 0 else NAN,
        "sortino": returns.mean() / downside * np.sqrt(YEAR) if downside > 0 else NAN,
    }


def longest_losing_streak(pnl: pd.Series) -> int:
    longest = current = 0
    for value in pnl:
        current = current + 1 if value < 0 else 0
        longest = max(longest, current)
    return longest


def trade_metrics(trades: pd.DataFrame) -> dict[str, float]:
    pnl = trades["net_pnl"]
    wins, losses = pnl[pnl > 0], pnl[pnl < 0]
    return {
        "trades": len(pnl),
        "win_rate": len(wins) / len(pnl) if len(pnl) else NAN,
        "profit_factor": wins.sum() / -losses.sum() if len(losses) else NAN,
        "average_win": wins.mean() if len(wins) else NAN,
        "average_loss": losses.mean() if len(losses) else NAN,
        "expectancy": pnl.mean() if len(pnl) else NAN,
        "expectancy_r": trades["r_multiple"].mean() if len(pnl) else NAN,
        "longest_losing_streak": longest_losing_streak(pnl),
        "costs": trades["commission"].sum() + trades["slippage"].sum(),
        "stops": int(trades["exit_reason"].str.startswith("STOP").sum()),
        "losses_beyond_plan": int((trades["net_pnl"] < -trades["planned_risk"]).sum()),
        "worst_r": trades["r_multiple"].min() if len(pnl) else NAN,
    }


def summarize(result: Result, start: pd.Timestamp, end: pd.Timestamp) -> dict[str, float]:
    """All report metrics for one period. Trades belong to the period in which they closed."""
    cfg, daily = result.config, result.daily.loc[start:end]
    equity = slice_equity(result.daily["equity"], start, end, cfg.starting_capital)
    trades = result.trades[result.trades["exit_date"].between(start, end)]
    months = period_returns(equity, "M")
    return equity_metrics(equity) | trade_metrics(trades) | {
        "net_profit": equity.iloc[-1] - equity.iloc[0],
        "exposure_time": (daily["shares"] > 0).mean(),
        "average_exposure": daily["exposure"].mean(),
        "months": len(months),
        "months_on_target": int((months >= cfg.monthly_target).sum()),
        "target_rate": (months >= cfg.monthly_target).mean(),
        "average_month": months.mean(),
        "breaker_trips": int((daily["event"] == "BREAKER").sum()),
        "days_over_position_cap": int((daily["exposure"] > cfg.risk.max_position).sum()),
    }
