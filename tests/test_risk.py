import pandas as pd
import pytest
from conftest import make_bars

from conviction.portfolio import Portfolio
from conviction.risk import RiskGate, average_true_range, position_size


@pytest.mark.parametrize("cash, price, stop_distance, shares, limit", [
    (100_000, 100, 4, 125, "risk budget"),   # $500 of risk / $4 a share
    (100_000, 100, 1, 250, "position cap"),  # $25,000 / $100
    (5_000, 100, 1, 50, "cash"),
    (100_000, 100, 1000, 0, "risk budget"),  # too risky for even one share
])
def test_position_size_takes_the_tightest_limit(cfg, cash, price, stop_distance, shares, limit):
    size = position_size(100_000, cash, price, stop_distance, 0.0, cfg.risk)
    assert (size.shares, size.limited_by) == (shares, limit)


def test_position_size_leaves_room_for_commission(cfg):
    size = position_size(100_000, 10_000, 100, 1, 0.01, cfg.risk)
    assert size.shares == 99 and size.shares * 100 * 1.01 <= 10_000


def test_true_range_includes_the_overnight_gap():
    bars = make_bars([(100, 101, 99, 100), (110, 111, 109, 110)])
    atr = average_true_range(bars, 1)
    assert pd.isna(atr.iloc[0]) and atr.iloc[1] == 11


def test_breaker_trips_pauses_then_restarts_from_current_equity(cfg):
    gate = RiskGate(cfg.risk, 100.0)
    assert not gate.on_close(0, 90.01)
    assert gate.on_close(1, 90.0)
    assert gate.entry_block(1) == "drawdown breaker"
    for session in range(2, 22):
        assert not gate.on_close(session, 90.0)
        assert gate.entry_block(session) == "drawdown breaker"
    assert not gate.on_close(22, 90.0)
    assert gate.entry_block(22) == "" and gate.peak == 90.0


def test_stop_cooldown(cfg):
    gate = RiskGate(cfg.risk, 100.0)
    gate.on_stop(10)
    assert [gate.entry_block(s) for s in (10, 14, 15)] == ["stop cooldown", "stop cooldown", ""]


def test_portfolio_accounting_and_guards():
    book = Portfolio(cash=1_000, fee=0.01)
    assert book.buy(5, 100) == 5
    assert (book.cash, book.shares, book.equity(120)) == (495, 5, 1095)
    assert book.receive_dividend(2) == 10
    assert book.sell_all(120) == 6
    assert (book.cash, book.shares) == (1099, 0)
    with pytest.raises(ValueError):
        book.sell_all(100)  # no shorting
    with pytest.raises(ValueError):
        book.buy(11, 100)   # no leverage
