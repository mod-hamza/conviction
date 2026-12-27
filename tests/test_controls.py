"""The control experiments and the look-ahead check must themselves be trustworthy."""

import numpy as np
import pandas as pd
import pytest

from conviction.controls import HORIZON, p_value, planted_score, slide, timing_gain
from conviction.counterfactual import flips
from conviction.decision import signal
from conviction.engine import run, score_bars
from conviction.research import (LEAKS, decisions_that_saw_the_future, rank_correlation, scramble_future,
                                 simulated_years, with_cash_interest)


@pytest.mark.parametrize("cut", [900, 1201, 1502])
@pytest.mark.parametrize("leak", LEAKS.values())
def test_the_look_ahead_check_catches_planted_leaks_and_clears_the_real_system(market, cfg, leak, cut):
    day = market.index[cut]
    caught = decisions_that_saw_the_future(market, cfg, leak, day)
    assert list(caught) == ([] if leak is None else [day])


def test_scrambling_leaves_the_past_untouched(market):
    day = market.index[1000]
    altered = scramble_future(market, day, -0.5)
    pd.testing.assert_frame_equal(altered.loc[:day], market.loc[:day])
    assert (altered.loc[altered.index > day, "close"] != market.loc[market.index > day, "close"]).all()


def test_sliding_keeps_every_value_and_wraps_around():
    assert slide(pd.Series([1, 2, 3, 4]), 1).tolist() == [4, 1, 2, 3]


def test_planted_score_has_the_real_distribution_and_the_requested_strength(market, cfg):
    real = score_bars(market, cfg)["conviction"].dropna()
    opens = market["open"]
    future = (opens.shift(-1 - HORIZON) / opens.shift(-1) - 1).reindex(real.index)
    strengths = {}
    for strength in (0.0, 0.5):
        draws = [planted_score(market, real, strength, np.random.default_rng(i)) for i in range(40)]
        assert np.array_equal(np.sort(draws[0]), np.sort(real))
        strengths[strength] = np.mean([rank_correlation(d, future) for d in draws])
    assert strengths[0.0] == pytest.approx(0, abs=0.08) and strengths[0.5] == pytest.approx(0.5, abs=0.08)


def test_timing_gain_is_zero_without_trades_and_positive_with_foresight(market, cfg):
    table = score_bars(market, cfg).dropna()
    spans = {"all": (table.index[0], table.index[-1])}
    never = pd.Series(0.0, index=table.index)
    assert timing_gain(market, never, table["atr"], cfg, spans)["all"] == 0
    foresight = planted_score(market, table["conviction"], 1.0, np.random.default_rng(0))
    assert timing_gain(market, foresight, table["atr"], cfg, spans)["all"] > 0.05


def test_p_value_counts_ties_against_us():
    assert p_value(2.0, np.array([1.0, 2.0, 3.0])) == 0.75
    assert p_value(9.0, np.zeros(99)) == 0.01


def test_a_flip_score_really_flips_the_decision(market, cfg):
    daily = run(market, cfg).daily.dropna(subset=["conviction"])
    checked = 0
    for _, day in daily.iloc[::25].iterrows():
        invested = day["signal"] in ("HOLD", "SELL")
        for name, needed in flips(day, cfg).items():
            nudge = 0.01 if needed > day[f"score_{name}"] else -0.01
            moved = day["conviction"] + cfg.weights[name] * (needed + nudge - day[f"score_{name}"])
            assert signal(moved, invested, cfg.decision) != day["signal"]
            checked += 1
    assert checked > 20


def test_cash_interest_on_an_untraded_account_equals_the_bill_return(market, cfg):
    never = cfg.override(**{"decision.entry_threshold": 100, "decision.exit_threshold": 0})
    result = run(market, never)
    assert result.trades.empty
    span = (result.daily.index[0], result.daily.index[-1])
    yields = pd.Series(5.04, index=market.index)
    assert with_cash_interest(result, yields, span) == pytest.approx(1.0002 ** len(result.daily) - 1)


def test_simulated_years_only_reuse_real_returns():
    years = simulated_years(pd.Series([0.01] * 50), paths=10)
    assert np.allclose(years["return"], 1.01**252 - 1) and (years["max_drawdown"] == 0).all()
    assert (simulated_years(pd.Series([-0.01] * 50), paths=10)["max_drawdown"] < -0.9).all()
