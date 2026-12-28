"""Every page must render without an exception, and the replay must not leak the future."""

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["overview", "replay", "factor_lab", "risk_center", "proof", "journal", "report"]


def open_page(name: str) -> AppTest:
    return AppTest.from_string(f"from app import {name}\n{name}.render()", default_timeout=60).run()


@pytest.mark.parametrize("name", PAGES)
def test_page_renders(name):
    page = open_page(name)
    assert not page.exception, page.exception


def test_replay_hides_the_future_until_revealed_and_again_on_a_new_date():
    page = open_page("replay")
    day = page.session_state["replay_day"]
    toggle = page.toggle(key=f"reveal_{day:%Y%m%d}")
    assert toggle.value is False
    last_drawn = max(pd.Timestamp(x) for x in _candle_dates(page))
    assert last_drawn == day
    toggle.set_value(True).run()
    assert max(pd.Timestamp(x) for x in _candle_dates(page)) > day
    next(b for b in page.button if b.label == "Next").click().run()
    new_day = page.session_state["replay_day"]
    assert new_day > day and max(pd.Timestamp(x) for x in _candle_dates(page)) == new_day


def _candle_dates(page: AppTest) -> list[str]:
    """x values of every candlestick chart on the page, read from the JSON sent to the browser."""
    import json
    dates = []
    for chart in page.get("plotly_chart"):
        for trace in json.loads(chart.proto.spec)["data"]:
            if trace["type"] == "candlestick":
                dates += trace["x"]
    assert dates
    return dates


def test_factor_lab_reruns_when_a_factor_is_switched_off():
    page = open_page("factor_lab")
    assert any("Both lines are the same" in m.value for m in page.markdown)
    page.toggle(key="lab_on_trend").set_value(False).run()
    assert not page.exception
    assert any("entries are the same" in m.value for m in page.markdown)


def test_proof_page_catches_a_planted_bug():
    page = open_page("proof")
    assert page.success and not page.error
    page.session_state["proof_leak"] = "Uses tomorrow's score"
    page.run()
    assert not page.exception
    assert page.error and "Caught" in page.error[0].value and not page.success


def test_replay_scores_the_viewers_guess_only_after_the_reveal():
    page = open_page("replay")
    day = page.session_state["replay_day"]
    page.session_state[f"guess_{day:%Y%m%d}"] = "Higher"
    page.run()
    assert not any("You said" in m.value for m in page.markdown)
    page.toggle(key=f"reveal_{day:%Y%m%d}").set_value(True).run()
    assert any("You said higher" in m.value for m in page.markdown)


@pytest.mark.parametrize("switch, shown", [(None, False), ("0", False), ("1", True)])
def test_competition_mode_leaves_the_live_experiment_out(monkeypatch, switch, shown):
    import streamlit as st
    titles, original = [], st.navigation
    monkeypatch.delenv("CONVICTION_LIVE", raising=False)
    if switch:
        monkeypatch.setenv("CONVICTION_LIVE", switch)
    monkeypatch.setattr(st, "navigation", lambda pages, **kw: titles.extend(p.title for p in pages) or original(pages, **kw))
    page = AppTest.from_file("../dashboard.py", default_timeout=60).run()
    assert not page.exception
    assert titles[0] == "Overview" and ("Live experiment" in titles) is shown


def press(page: AppTest, label: str) -> AppTest:
    return next(b for b in page.button if b.label == label).click().run()


def test_homepage_introduces_vic_and_its_shortcuts_lead_somewhere():
    page = AppTest.from_file("../dashboard.py", default_timeout=60).run()
    assert not page.exception
    assert any("Where did Vic go wrong?" in s.value for s in page.subheader)
    replay = press(page, "Replay a decision")
    assert not replay.exception and replay.title[0].value == "Decision Replay"
    assert replay.session_state["replay_day"] == pd.Timestamp("2026-11-30")
    assert not any("Over the next" in m.value for m in replay.markdown)  # the outcome is still hidden
    proof = press(AppTest.from_file("../dashboard.py", default_timeout=60).run(), "Try to catch Vic cheating")
    assert not proof.exception and proof.title[0].value == "Proof"


def test_demo_video_is_sent_only_when_asked_for():
    page = AppTest.from_file("../dashboard.py", default_timeout=60).run()
    assert not page.get("video")
    page = press(page, "Watch the demo")
    assert not page.exception and page.get("video")


def test_every_expression_used_on_a_page_has_its_images():
    import re
    from conviction.data import ROOT
    used = set()
    for file in (ROOT / "app").glob("*.py"):
        used |= set(re.findall(r'"(curious|happy|thinking|cautious|embarrassed|suspicious|caught|sad)"', file.read_text(encoding="utf-8")))
    assert len(used) == 8
    for mood in used:
        assert (ROOT / "static" / "vic" / f"{mood}.webp").exists() and (ROOT / "static" / "vic" / f"{mood}-still.webp").exists()


def test_video_page_plays_the_demo_and_leads_to_the_homepage():
    page = AppTest.from_string("from app import overview\noverview.video()", default_timeout=60).run()
    assert not page.exception and page.get("video") and page.button[0].label == "Try it yourself"
