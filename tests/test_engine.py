import numpy as np
import pandas as pd
import pytest
from conftest import make_bars, make_table

from conviction.config import load_config
from conviction.decision import BUY, HOLD, SELL, STAY_OUT, explain, signal
from conviction.engine import run, simulate

FLAT = (100, 100.5, 99.5, 100)  # an uneventful day around 100


@pytest.mark.parametrize("score, invested, expected", [
    (60, False, BUY), (59.99, False, STAY_OUT), (50, True, SELL), (50.01, True, HOLD),
    (55, False, STAY_OUT), (55, True, HOLD), (float("nan"), False, STAY_OUT), (float("nan"), True, HOLD),
])
def test_decision_thresholds(cfg, score, invested, expected):
    assert signal(score, invested, cfg.decision) == expected


def test_signal_at_close_fills_at_next_open(cfg):
    bars = make_bars([FLAT, (101, 102, 100.5, 101.5), (103, 104, 102, 103), FLAT])
    result = simulate(bars, make_table(bars, [70, 40, 0, 0], atr=2.0), cfg)
    trade = result.trades.iloc[0]
    assert trade["signal_date"] == bars.index[0] and trade["entry_date"] == bars.index[1]
    assert (trade["entry_price"], trade["exit_price"], trade["exit_reason"]) == (101, 103, "SIGNAL")
    assert trade["shares"] == 125  # $500 / (2 x 2.0)
    assert trade["net_pnl"] == 125 * 2
    assert result.daily["shares"].tolist() == [0, 125, 0, 0]


def test_stop_fills_at_the_stop_price(cfg):
    bars = make_bars([FLAT, FLAT, (99, 99.5, 97, 99)])
    trade = simulate(bars, make_table(bars, [70, 70, 70]), cfg).trades.iloc[0]
    assert (trade["exit_reason"], trade["exit_price"]) == ("STOP", 98)
    assert trade["r_multiple"] == pytest.approx(-1)


def test_gap_through_the_stop_fills_at_the_open_and_loses_more_than_planned(cfg):
    bars = make_bars([FLAT, FLAT, (90, 95, 89, 94)])
    trade = simulate(bars, make_table(bars, [70, 70, 70]), cfg).trades.iloc[0]
    assert (trade["exit_reason"], trade["exit_price"]) == ("STOP (gap)", 90)
    assert trade["r_multiple"] == pytest.approx(-5)


def test_stop_can_trigger_on_the_day_of_entry(cfg):
    bars = make_bars([FLAT, (100, 110, 97, 109)])  # touches the stop and rallies: assume the stop
    trade = simulate(bars, make_table(bars, [70, 70]), cfg).trades.iloc[0]
    assert trade["exit_price"] == 98 and trade["entry_date"] == trade["exit_date"]


def test_cooldown_blocks_reentry_after_a_stop(cfg):
    bars = make_bars([FLAT, FLAT, (99, 99.5, 97, 99)] + [FLAT] * 7)
    result = simulate(bars, make_table(bars, [70] * 10), cfg)
    assert result.daily["blocked_by"].tolist()[2:8] == ["stop cooldown"] * 5 + [""]
    assert result.open_trade["entry_date"] == bars.index[8]


def test_costs_reduce_profit_by_exactly_the_recorded_amount(cfg):
    bars = make_bars([FLAT, (100, 102, 99.5, 101), (105, 106, 104, 105)])
    table = make_table(bars, [70, 40, 0], atr=4.0)
    free = simulate(bars, table, cfg).trades.iloc[0]
    paid_cfg = cfg.override(**{"costs.commission_bps": 10, "costs.slippage_bps": 20})
    paid = simulate(bars, table, paid_cfg).trades.iloc[0]
    assert paid["entry_price"] == pytest.approx(100.2) and paid["exit_price"] == pytest.approx(105 * 0.998)
    assert paid["commission"] == pytest.approx(paid["shares"] * (100.2 + 105 * 0.998) * 0.001)
    assert free["net_pnl"] - paid["net_pnl"] == pytest.approx(paid["commission"] + paid["slippage"])


def test_gap_up_shrinks_the_order_to_respect_the_position_cap(cfg):
    bars = make_bars([FLAT, (125, 126, 124.5, 125)])
    result = simulate(bars, make_table(bars, [70, 70], atr=0.5), cfg)
    assert result.daily["planned_shares"].iloc[0] == 250
    assert result.open_trade["shares"] == 200  # 25% of $100,000 at $125


def test_dividends_are_paid_only_to_shares_held_overnight(cfg):
    bars = make_bars([FLAT, (*FLAT, 5.0), (*FLAT, 1.0)])  # bought at the open of the first ex-date
    result = simulate(bars, make_table(bars, [70, 70, 70]), cfg)
    assert result.open_trade["dividends"] == 250 * 1.0


def test_drawdown_breaker_liquidates_and_pauses(cfg):
    risky = cfg.override(**{"risk.risk_per_trade": 0.5, "risk.max_position": 1.0, "risk.stop_atr_multiple": 50,
                            "risk.breaker_pause_sessions": 3})
    bars = make_bars([FLAT, FLAT, (88, 89, 87, 88), (88, 89, 87, 88)] + [(88, 89, 87, 88)] * 4)
    result = simulate(bars, make_table(bars, [70] * 8), risky)
    daily = result.daily
    assert daily["event"].iloc[2] == "BREAKER" and daily["order"].iloc[2] == "EXIT"
    assert result.trades.iloc[0]["exit_reason"] == "BREAKER"
    assert daily["blocked_by"].iloc[3:5].tolist() == ["drawdown breaker"] * 2
    assert daily["order"].iloc[5] == "ENTER"  # three sessions after the trip


def test_accounting_identity(market, cfg):
    """Start + realised profit + open profit = final equity, to the cent, with costs switched on."""
    costly = cfg.override(**{"costs.commission_bps": 2, "costs.slippage_bps": 5, "costs.stop_slippage_bps": 10})
    result = run(market, costly)
    assert len(result.trades) > 10
    unrealised = 0.0
    if result.open_trade:
        t = result.open_trade
        unrealised = t["shares"] * (market["close"].iloc[-1] - t["entry_price"]) - t["commission"] + t["dividends"]
    expected = costly.starting_capital + result.trades["net_pnl"].sum() + unrealised
    assert result.daily["equity"].iloc[-1] == pytest.approx(expected, abs=0.01)


def test_never_short_never_leveraged(market, cfg):
    daily = run(market, cfg).daily
    assert (daily["shares"] >= 0).all() and (daily["cash"] >= 0).all()


@pytest.mark.parametrize("cut", [900, 1200, 1500])
def test_changing_the_future_cannot_change_the_past(market, cfg, cut):
    """Replace every bar after `cut` with nonsense: all earlier decisions stay identical."""
    rng = np.random.default_rng(cut)
    altered = market.copy()
    prices = ["open", "high", "low", "close"]
    altered.iloc[cut:, [altered.columns.get_loc(c) for c in prices]] *= rng.uniform(0.1, 10, (len(market) - cut, 1))
    altered.iloc[cut:, altered.columns.get_loc("volume")] *= 50
    past = slice(None, market.index[cut - 1])
    original, changed = run(market, cfg), run(altered, cfg)
    pd.testing.assert_frame_equal(original.daily.loc[past], changed.daily.loc[past])
    assert not original.daily.equals(changed.daily)  # the edit did matter afterwards


def test_a_shorter_history_gives_the_same_past_decisions(market, cfg):
    full, short = run(market, cfg), run(market.iloc[:1300], cfg)
    pd.testing.assert_frame_equal(full.daily.loc[:market.index[1299]], short.daily)


def test_identical_inputs_give_identical_results(market, cfg):
    a, b = run(market, cfg), run(market, cfg)
    pd.testing.assert_frame_equal(a.daily, b.daily)
    pd.testing.assert_frame_equal(a.trades, b.trades)


def test_every_day_has_an_explanation_that_matches_its_decision(market, cfg):
    result = run(market, cfg)
    for _, day in result.daily.iterrows():
        text = explain(day, cfg)
        assert text.startswith(day["signal"])
        assert ("Order: buy" in text) == (day["order"] == "ENTER")


def test_changing_the_monthly_target_never_changes_a_trade(market, cfg):
    other = cfg.override(**{"targets.monthly_profit": 0.05})
    pd.testing.assert_frame_equal(run(market, cfg).trades, run(market, other).trades)


def test_invalid_settings_are_rejected():
    base = load_config()
    for change in ({"decision.exit_threshold": 80}, {"risk.max_position": 1.5}, {"costs.slippage_bps": -1},
                   {"periods.validation": ["2020-01-01", "2024-12-31"]}):
        with pytest.raises(ValueError):
            base.override(**change)
    with pytest.raises(KeyError):
        base.override(**{"risk.max_positon": 0.2})  # a typo must not pass silently
