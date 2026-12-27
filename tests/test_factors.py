import numpy as np
import pandas as pd
import pytest
from conftest import make_bars

from conviction.config import FACTOR_NAMES
from conviction.factors import compute_raw, momentum, relative_volume, trend, volume_confirmation, wick_asymmetry
from conviction.scoring import contributions, normalize, score_table


@pytest.mark.parametrize("bar, expected", [
    ((10, 10, 8, 10), 1.0),        # sold off, fully recovered: pure lower wick
    ((10, 12, 10, 10), -1.0),      # rallied, fully rejected: pure upper wick
    ((8, 10, 8, 10), 0.0),         # straight rally: no rejection, although it closed at the high
    ((9, 10, 8, 9), 0.0),          # wicks balance
    ((9.5, 10, 8, 9), 0.25),       # lower wick 1.0, upper wick 0.5, range 2.0
    ((10, 10, 10, 10), 0.0),       # zero range
])
def test_wick_asymmetry(bar, expected):
    assert wick_asymmetry(make_bars([bar])).iloc[0] == pytest.approx(expected)


def test_relative_volume_uses_only_prior_days_and_is_capped():
    volume = pd.Series([100.0] * 5 + [1e9, 200.0, 0.0])
    result = relative_volume(volume, window=5, cap=3.0)
    assert result.iloc[:5].isna().all()
    assert result.iloc[5:].tolist() == [3.0, 2.0, 0.0]


def test_relative_volume_with_zero_median_is_missing_not_infinite():
    assert relative_volume(pd.Series([0.0] * 5 + [10.0]), 5, 3.0).isna().all()


def test_trend_and_momentum_match_hand_calculation(cfg):
    small = cfg.override(**{"factors.trend.fast": 2, "factors.trend.slow": 4, "factors.momentum.lookback": 3})
    bars = make_bars([(p, p, p, p) for p in (10, 20, 30, 50)])
    assert trend(bars, small).iloc[-1] == pytest.approx(np.log(40 / 27.5))
    assert momentum(bars, small).iloc[-1] == pytest.approx(np.log(5))


def test_volume_confirmation_ignores_how_many_up_days_there_were(cfg):
    small = cfg.override(**{"factors.volume.lookback": 6, "normalization.relative_volume_window": 2})
    closes = [10, 10, 10, 11, 12, 13, 14, 15, 14]  # five up days, one down day, equal volume
    raw = volume_confirmation(make_bars([(c, c, c, c) for c in closes]), small)
    assert raw.iloc[-1] == pytest.approx(0.0)


def test_scores_are_bounded_and_symmetric_around_50(market, cfg):
    scores = score_table(market, cfg).filter(like="score_").dropna()
    assert len(scores) > 1000
    assert scores.min().min() >= 0 and scores.max().max() <= 100
    raw = pd.Series(np.random.default_rng(1).normal(size=400))
    assert np.allclose(normalize(raw, 100).dropna() + normalize(-raw, 100).dropna(), 100)


def test_normalize_neutral_and_typical_values():
    assert normalize(pd.Series([0.0] * 10), 5).iloc[-1] == 50
    assert normalize(pd.Series([0.3] * 10), 5).iloc[-1] == pytest.approx(84.13, abs=0.01)


def test_warm_up_is_missing_and_never_guessed(market, cfg):
    conviction = score_table(market, cfg)["conviction"]
    # Volatility is slowest: 1 session for the first return, 251 more, then 251 for normalisation.
    warm_up = 1 + 251 + 251
    assert conviction.iloc[:warm_up].isna().all()
    assert conviction.iloc[warm_up:].notna().all()


def test_factors_survive_zero_range_and_zero_volume_days(market, cfg):
    bars = market.copy()
    bars.loc[bars.index[900:903], ["open", "high", "low"]] = bars["close"].iloc[900]
    bars.loc[bars.index[900:903], "close"] = bars["close"].iloc[900]
    bars.loc[bars.index[905], "volume"] = 0
    raw = compute_raw(bars, cfg).iloc[460:]
    assert np.isfinite(raw.to_numpy()).all()


def test_factors_do_not_depend_on_price_scale(market, cfg):
    """A later split rescales all earlier prices; decisions must not change."""
    split = market.assign(**{c: market[c] / 4 for c in ("open", "high", "low", "close")}, volume=market["volume"] * 4)
    pd.testing.assert_frame_equal(compute_raw(market, cfg), compute_raw(split, cfg))


def test_contributions_add_up_to_the_conviction_score(market, cfg):
    row = score_table(market, cfg).iloc[-1]
    assert 50 + sum(contributions(row, cfg).values()) == pytest.approx(row["conviction"])


@pytest.mark.parametrize("name", FACTOR_NAMES)
def test_disabled_factor_has_no_influence_and_the_rest_are_rescaled(market, cfg, name):
    without = cfg.without(name)
    assert without.weights[name] == 0 and sum(without.weights.values()) == pytest.approx(1)
    row = score_table(market, without).iloc[-1]
    assert contributions(row, without)[name] == 0
