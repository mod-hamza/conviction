"""Benchmarks. Each returns a daily equity curve over the same sessions as the strategy."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Config
from .engine import BPS, Result, score_bars, simulate
from .metrics import slice_equity
from .portfolio import Portfolio


def buy_and_hold(bars: pd.DataFrame, cfg: Config) -> pd.Series:
    """Put everything in at the first open, with normal costs. Dividends are kept as cash."""
    book = Portfolio(cash=cfg.starting_capital, fee=cfg.costs.commission_bps * BPS)
    fill = bars["open"].iloc[0] * (1 + cfg.costs.slippage_bps * BPS)
    book.buy(int(book.cash / (fill * (1 + book.fee))), fill)
    dividends = (bars["dividend"].iloc[1:].cumsum() * book.shares).reindex(bars.index, fill_value=0.0)
    return (book.cash + dividends + book.shares * bars["close"]).rename("buy_and_hold")


def treasury_bills(sessions: pd.DatetimeIndex, yields: pd.Series, cfg: Config) -> pd.Series:
    """Cash earning the previous session's 13-week T-bill yield."""
    daily = yields.shift(1).reindex(sessions).ffill().fillna(0.0) / 100 / 252
    return (cfg.starting_capital * (1 + daily).cumprod()).rename("treasury_bills")


def sma_strategy(bars: pd.DataFrame, cfg: Config) -> Result:
    """Own the stock while the fast average is above the slow one.

    Runs through the same engine, sizing, stops and costs, so any difference from Conviction
    comes from the decision rule alone.
    """
    p, start = cfg.factors["trend"], cfg.periods["development"][0]
    close = bars["close"]
    above = close.rolling(p["fast"]).mean() > close.rolling(p["slow"]).mean()
    table = pd.DataFrame({"conviction": np.where(above, 100.0, 0.0), "atr": score_bars(bars, cfg)["atr"]},
                         index=bars.index)
    return simulate(bars.loc[start:], table.loc[start:], cfg)


def exposure_matched(bars: pd.DataFrame, daily: pd.DataFrame, capital: float) -> pd.Series:
    """Hold the strategy's *average* exposure every day, rebalanced daily at no cost.

    The question it answers: did choosing when to be invested beat simply owning that much stock
    all the time? It uses the average exposure in hindsight, so it is an analysis tool, not a
    strategy anyone could have followed. `daily` is the strategy's own slice of sessions.
    """
    returns = (bars["close"] + bars["dividend"]) / bars["close"].shift(1) - 1
    matched = returns.reindex(daily.index).fillna(0.0) * daily["exposure"].mean()
    return (capital * (1 + matched).cumprod()).rename("exposure_matched")


def benchmark_curves(bars: pd.DataFrame, yields: pd.Series, result: Result,
                     span: tuple[pd.Timestamp, pd.Timestamp]) -> dict[str, pd.Series]:
    """Strategy and benchmarks over one period, all rebased to the same starting capital.

    Every curve is preceded by its starting value, dated the day before the period.
    """
    cfg, capital = result.config, result.config.starting_capital
    period = bars.loc[span[0]:span[1]]
    before = period.index[0] - pd.offsets.Day(1)

    def with_base(curve: pd.Series) -> pd.Series:
        return pd.concat([pd.Series([capital], index=[before]), curve])

    def rebased(daily: pd.DataFrame) -> pd.Series:
        curve = slice_equity(daily["equity"], *span, capital)
        return curve / curve.iloc[0] * capital

    return {
        "Conviction": rebased(result.daily),
        "Same average exposure": with_base(exposure_matched(bars, result.daily.loc[span[0]:span[1]], capital)),
        "Moving-average rule": rebased(sma_strategy(bars.loc[:span[1]], cfg).daily),
        "Treasury bills": with_base(treasury_bills(period.index, yields, cfg)),
        "Buy and hold": with_base(buy_and_hold(period, cfg)),
    }
