import math

import pandas as pd
import pytest

from conviction.metrics import (drawdown, equity_metrics, longest_losing_streak, period_profit, period_returns,
                                slice_equity, trade_metrics)


def equity(values, start="2020-01-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values)), dtype=float)


def test_equity_metrics_by_hand():
    m = equity_metrics(equity([100, 110, 99, 120]))
    assert m["total_return"] == pytest.approx(0.20)
    assert m["max_drawdown"] == pytest.approx(-0.10)
    assert m["cagr"] == pytest.approx(1.2 ** (252 / 3) - 1)


def test_flat_equity_has_undefined_ratios():
    m = equity_metrics(equity([100, 100, 100]))
    assert m["total_return"] == 0 and math.isnan(m["sharpe"]) and math.isnan(m["sortino"])


def test_monthly_returns_start_from_the_value_before_the_period():
    curve = equity([100, 105, 110], "2020-01-30")  # Jan 30 is the base; Jan 31; Feb 1
    assert period_returns(curve, "M").tolist() == pytest.approx([0.05, 110 / 105 - 1])
    assert period_profit(curve, "M").tolist() == [5, 5]


def test_slice_uses_the_equity_carried_into_the_period():
    curve = equity([100, 110, 121])
    part = slice_equity(curve, pd.Timestamp("2020-01-02"), pd.Timestamp("2020-01-03"), 100)
    assert part.tolist() == [100, 110, 121]


def trades(pnl):
    return pd.DataFrame({"net_pnl": pnl, "r_multiple": pnl, "commission": 1.0, "slippage": 0.0,
                         "exit_reason": "STOP", "planned_risk": 5.0}).astype({"net_pnl": float})


def test_trade_metrics_by_hand():
    m = trade_metrics(trades([10, -5, -10, 20, -5]))
    assert (m["trades"], m["win_rate"], m["profit_factor"]) == (5, 0.4, 1.5)
    assert (m["average_win"], m["expectancy"], m["longest_losing_streak"]) == (15, 2, 2)
    assert (m["losses_beyond_plan"], m["costs"]) == (1, 5)


def test_undefined_trade_metrics_are_nan_not_infinite():
    assert math.isnan(trade_metrics(trades([10, 20]))["profit_factor"])
    assert math.isnan(trade_metrics(trades([]))["win_rate"])


def test_losing_streak_and_drawdown():
    assert longest_losing_streak(pd.Series([-1, -1, 1, -1, 0, -1])) == 2
    assert drawdown(equity([100, 80, 100, 90])).tolist() == pytest.approx([0, -0.2, 0, -0.1])
