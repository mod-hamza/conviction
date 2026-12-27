"""An outside audit of the published trades. It uses only the CSV files and none of the trading code.

If the engine had a bug, tests written against the engine might share it. These rules are written out again
from the documentation and checked against the raw prices.
"""

from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
COMMISSION, SLIPPAGE, STOP_SLIPPAGE = 0.0002, 0.0005, 0.0010


@pytest.fixture(scope="module")
def books():
    prices = pd.read_csv(ROOT / "data" / "aapl_daily.csv", index_col="date", parse_dates=True)
    trades = pd.read_csv(ROOT / "results" / "trades.csv", parse_dates=["signal_date", "entry_date", "exit_date"])
    ledger = pd.read_csv(ROOT / "results" / "decision_ledger.csv", index_col=0, parse_dates=True)
    return prices, trades, ledger


def test_every_entry_follows_a_buy_signal_and_fills_at_the_next_open(books):
    prices, trades, ledger = books
    assert len(trades) == 39
    for _, t in trades.iterrows():
        position = prices.index.get_loc(t["signal_date"])
        assert prices.index[position + 1] == t["entry_date"]
        assert ledger.loc[t["signal_date"], "conviction"] >= 60
        assert t["entry_price"] == pytest.approx(prices.loc[t["entry_date"], "open"] * (1 + SLIPPAGE), abs=1e-3)


def test_every_exit_has_its_cause_in_the_prices_and_no_stop_was_missed(books):
    prices, trades, ledger = books
    for _, t in trades.iterrows():
        held = prices.loc[t["entry_date"]:t["exit_date"]]
        last, before = held.iloc[-1], held.iloc[:-1]
        assert (before["low"] > t["stop_price"] - 1e-3).all(), "an earlier session had already touched the stop"
        if t["exit_reason"] == "SIGNAL":
            assert ledger.loc[:t["exit_date"], "conviction"].iloc[-2] <= 50
            expected = last["open"] * (1 - SLIPPAGE)
        else:
            assert last["low"] <= t["stop_price"] + 1e-3
            expected = min(last["open"], t["stop_price"]) * (1 - STOP_SLIPPAGE)
        assert t["exit_price"] == pytest.approx(expected, abs=1e-3)


def test_profit_of_every_trade_and_final_equity_can_be_recomputed_by_hand(books):
    prices, trades, ledger = books
    for _, t in trades.iterrows():
        dividends = prices.loc[t["entry_date"]:t["exit_date"], "dividend"].iloc[1:].sum() * t["shares"]
        fees = COMMISSION * t["shares"] * (t["entry_price"] + t["exit_price"])
        profit = t["shares"] * (t["exit_price"] - t["entry_price"]) + dividends - fees
        assert t["net_pnl"] == pytest.approx(profit, abs=0.05)
    flat = ledger[ledger["shares"] == 0].iloc[-1]
    closed = trades[trades["exit_date"] <= flat.name]
    assert flat["equity"] == pytest.approx(100_000 + closed["net_pnl"].sum(), abs=0.05)


def test_no_trade_broke_the_size_or_risk_limit_when_opened(books):
    _, trades, _ = books
    assert (trades["shares"] * trades["entry_price"] <= 0.25 * trades["entry_equity"]).all()
    assert (trades["planned_risk"] <= 0.005 * trades["entry_equity"] + 0.01).all()
    assert (trades["entry_date"].iloc[1:].to_numpy() > trades["exit_date"].iloc[:-1].to_numpy()).all()
