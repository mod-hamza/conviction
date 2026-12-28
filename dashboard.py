"""Conviction dashboard. Run with: streamlit run dashboard.py"""

import streamlit as st

from app import factor_lab, journal, live, overview, proof, replay, report, risk_center, ui

st.set_page_config(page_title="Conviction", page_icon=":material/query_stats:", layout="wide")
ui.apply_style()

page = st.navigation([
    st.Page(overview.render, title="Overview", icon=":material/monitoring:", default=True),
    st.Page(live.render, title="Live", icon=":material/sensors:", url_path="live"),
    st.Page(replay.render, title="Decision Replay", icon=":material/history:", url_path="replay"),
    st.Page(factor_lab.render, title="Factor Lab", icon=":material/tune:", url_path="factor-lab"),
    st.Page(risk_center.render, title="Risk Center", icon=":material/shield:", url_path="risk"),
    st.Page(proof.render, title="Proof", icon=":material/fact_check:", url_path="proof"),
    st.Page(journal.render, title="Trade Journal", icon=":material/receipt_long:", url_path="journal"),
    st.Page(report.render, title="Research Report", icon=":material/description:", url_path="report"),
], position="top")
st.logo("app/logo.svg", size="large")
ui.status(only_if_changed=True)
page.run()
ui.status()
