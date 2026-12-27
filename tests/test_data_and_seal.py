import json

import pandas as pd
import pytest
from conftest import make_bars

from conviction import data, seal
from conviction.config import load_config
from conviction.validation import validate


def test_validation_rejects_untradeable_bars():
    good = make_bars([(10, 11, 9, 10)] * 3)
    assert validate(good)["rows"] == 3
    for column, value in (("close", float("nan")), ("open", 0.0), ("volume", -1.0), ("high", 9.5)):
        bad = good.copy()
        bad.loc[bad.index[1], column] = value
        with pytest.raises(ValueError):
            validate(bad)
    with pytest.raises(ValueError):
        validate(good.iloc[[1, 0, 2]])


def test_validation_counts_missing_and_zero_range_sessions():
    bars = make_bars([(10, 11, 9, 10), (10, 10, 10, 10), (10, 11, 9, 10)])
    report = validate(bars.iloc[[0, 1]], bars.index)
    assert report["zero_range_days"] == 1 and report["sessions_missing_vs_peers"] == 0
    assert validate(bars.iloc[[0, 2]], bars.index)["sessions_missing_vs_peers"] == 1


def test_cached_data_is_valid_and_matches_its_provenance_record():
    record = json.loads((data.DATA_DIR / "PROVENANCE.json").read_text())["files"]["aapl_daily.csv"]
    bars = data.load("AAPL")
    validate(bars)
    assert (len(bars), str(bars.index[-1].date())) == (record["rows"], record["last"])


def test_load_until_hides_later_rows():
    assert data.load("AAPL", until="2020-06-30").index[-1] == pd.Timestamp("2020-06-30")


@pytest.fixture
def empty_results(tmp_path, monkeypatch):
    monkeypatch.setattr(seal, "RESULTS_DIR", tmp_path)
    return tmp_path


def test_test_period_is_invisible_until_the_final_run(empty_results):
    cfg = load_config()
    end_of_validation = cfg.periods["validation"][1]
    with pytest.raises(RuntimeError, match="not frozen"):
        seal.run_final(cfg)
    seal.freeze(cfg)
    assert seal.last_visible_date(cfg) == end_of_validation
    assert seal.run_visible(cfg).daily.index[-1] <= end_of_validation


def test_changed_settings_cannot_reach_the_test_period(empty_results):
    cfg = load_config()
    seal.freeze(cfg)
    changed = cfg.override(**{"decision.entry_threshold": 61})
    with pytest.raises(RuntimeError, match="config"):
        seal.run_final(changed)
    (empty_results / "final.json").write_text("{}")
    assert seal.last_visible_date(cfg) == cfg.periods["test"][1]
    assert seal.last_visible_date(changed) == cfg.periods["validation"][1]
    with pytest.raises(RuntimeError, match="already been run"):
        seal.freeze(changed)


def test_periods_do_not_overlap():
    p = load_config().periods
    assert p["development"][1] < p["validation"][0] and p["validation"][1] < p["test"][0]
