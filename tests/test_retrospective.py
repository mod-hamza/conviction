"""The retrospective only explains the published result, so it must add up to it exactly."""

import json

import numpy as np
import pandas as pd
import pytest

from conviction import data, seal
from conviction.engine import run
from conviction.metrics import slice_equity
from conviction.retrospective import held_and_missed, rallies, trades_inside

CFG = seal.frozen_config()
pytestmark = pytest.mark.skipif(not seal.is_official(CFG), reason="describes the frozen strategy, and its code has changed")


@pytest.fixture(scope="module")
def aapl():
    return data.load(CFG.symbol)


@pytest.fixture(scope="module")
def result(aapl):
    return run(aapl, CFG)


@pytest.mark.parametrize("period", ["validation", "test"])
def test_trades_inside_a_period_add_up_to_its_profit(period):
    span = CFG.periods[period]
    result = run(data.load(CFG.symbol, until=span[1]), CFG)
    equity = slice_equity(result.daily["equity"], *span, CFG.starting_capital)
    assert trades_inside(result, span)["inside"].sum() == pytest.approx(equity.iloc[-1] - equity.iloc[0])


def test_owned_and_missed_moves_multiply_to_the_whole_move(aapl, result):
    span = CFG.periods["test"]
    split = held_and_missed(result, aapl, span)
    before = aapl["close"][aapl.index < span[0]].iloc[-1]
    prices = aapl.loc[span[0]:span[1]]
    paid = np.log((prices["open"] + prices["dividend"]) / prices["open"]).sum()
    assert split.to_numpy().sum() == pytest.approx(np.log(prices["close"].iloc[-1] / before) + paid)


def test_rallies_need_the_full_rise_and_end_before_the_next_fall():
    price = pd.Series([100, 90, 100, 120, 119, 105, 112, 100.0], index=pd.bdate_range("2020-01-01", periods=8))
    assert rallies(price) == [(price.index[1], price.index[3])]


def test_the_power_recheck_reproduces_the_first_experiment_before_correcting_it():
    first = json.loads((seal.RESULTS_DIR / "controls.json").read_text(encoding="utf-8"))
    again = json.loads((seal.RESULTS_DIR / "power_recheck.json").read_text(encoding="utf-8"))
    assert again["config"] == first["config"]
    assert again["first_detected"] == first["planted"]["detected"]
