"""Risk Center: did the limits hold, and what would the breaker do if it had to act?"""

import pandas as pd
import streamlit as st

from app import ui
from conviction import report
from conviction.metrics import summarize


def render() -> None:
    cfg = ui.settings()
    result = ui.visible_result(cfg)
    ui.header("Risk Center", "Every limit, how close the strategy came to it, and what happened when a stop was hit.")
    _, span = ui.period_picker(cfg, "risk_period")
    daily = result.daily.loc[span[0]:span[1]]
    trades = result.trades[result.trades["exit_date"].between(*span)]
    m = summarize(result, *span)
    loss = (trades["net_pnl"] / trades["entry_equity"]).min() if len(trades) else 0.0
    ui.tiles([
        ("Furthest below account peak", f"{daily['drawdown'].min():.2%}", f"breaker at -{cfg.risk.max_drawdown:.0%}"),
        ("Worst single trade", f"{loss:.2%}", f"of equity, {cfg.risk.risk_per_trade:.1%} planned"),
        ("Stop-loss exits", f"{m['stops']}", f"of {m['trades']} closed trades"),
        ("Breaker trips", f"{m['breaker_trips']}", "at normal risk"),
        ("Highest exposure", f"{daily['exposure'].max():.1%}", f"{m['days_over_position_cap']} days above the entry cap"),
    ])

    st.subheader("Drawdown from the account's peak", anchor=False)
    fig = ui.figure(250, showlegend=False)
    fig.add_scatter(x=daily.index, y=daily["drawdown"], mode="lines", fill="tozeroy", hovertemplate="%{y:.2%}",
                    line=dict(color=ui.AGAINST, width=2), fillcolor=ui.AGAINST_TINT)
    ui.limit_line(fig, -cfg.risk.max_drawdown, f"Breaker -{cfg.risk.max_drawdown:.0%}")
    fig.update_yaxes(tickformat=".0%", range=[-cfg.risk.max_drawdown * 1.2, 0.005])
    ui.show(fig, "risk_drawdown")
    st.caption("Measured from the highest value the account ever had, which is what the breaker watches. The Overview "
               "page measures from the highest value within the chosen period, so its figure can be smaller.")

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Share of equity in the stock", anchor=False)
        fig = ui.figure(260, showlegend=False)
        fig.add_scatter(x=daily.index, y=daily["exposure"], mode="lines", fill="tozeroy", hovertemplate="%{y:.1%}",
                        line=dict(color=ui.FOR, width=1.5), fillcolor=ui.FOR_TINT)
        ui.limit_line(fig, cfg.risk.max_position, f"Cap at entry {cfg.risk.max_position:.0%}")
        fig.update_yaxes(tickformat=".0%", rangemode="tozero")
        ui.show(fig, "exposure")
    with right:
        st.subheader("Result of each trade, in planned risk (R)", anchor=False)
        fig = ui.figure(260, showlegend=False, hovermode="closest")
        fig.add_bar(x=list(range(1, len(trades) + 1)), y=trades["r_multiple"],
                    marker=dict(color=[ui.FOR if r > 0 else ui.AGAINST for r in trades["r_multiple"]], cornerradius=3),
                    customdata=trades[["entry_date", "exit_date", "exit_reason"]],
                    hovertemplate="%{customdata[0]|%d %b %Y} to %{customdata[1]|%d %b %Y}<br>%{customdata[2]}: "
                                  "%{y:+.2f}R<extra></extra>")
        ui.limit_line(fig, -1, "Planned loss -1R", "bottom left")
        fig.update_yaxes(range=[min(trades["r_multiple"].min(), -1) - 1.6, max(trades["r_multiple"].max(), 0) + 0.8]
                         if len(trades) else None)
        fig.update_xaxes(title="Trade, in order")
        ui.show(fig, "r_multiples")

    st.subheader("Stop-loss events", anchor=False)
    stops = trades[trades["exit_reason"].str.startswith("STOP")]
    if stops.empty:
        st.caption("No stop was hit in this period.")
    else:
        ui.table(pd.DataFrame({
            "Bought": stops["entry_date"].dt.date, "Stopped": stops["exit_date"].dt.date,
            "How": stops["exit_reason"].map({"STOP": "Touched the stop", "STOP (gap)": "Gapped through the stop"}),
            "Stop price": stops["stop_price"].map("${:,.2f}".format), "Sold at": stops["exit_price"].map("${:,.2f}".format),
            "Loss": stops["net_pnl"].map(lambda v: f"-${-v:,.0f}"), "In planned risk": stops["r_multiple"].map("{:+.2f}R".format),
        }).set_index("Bought"))

    stress = ui.risk_tables(cfg, cfg.fingerprint)
    st.subheader("What if price gaps overnight?", anchor=False)
    ui.table(report.pretty(stress["gaps"]))
    st.caption("Loss of equity from the worst real gaps in our nine stocks through 2024. No stop can prevent these. "
               "The position size limit is what keeps them small.")
    st.subheader("How much risk could it have taken?", anchor=False)
    ui.table(report.pretty(stress["dial"]))
    st.caption("Same signals on development and validation data, with the position cap raised in step. The last column is the "
               "share of 10,000 simulated years, built from random months of the strategy's own returns, that reach the "
               "overall loss limit.")

    st.subheader("Breaker fire drill", anchor=False)
    st.markdown("The breaker never had to act at normal risk, so this reruns development and validation data with ten "
                "times the risk and a position cap of 100%. After a trip, the position is sold at the next open and new "
                f"entries are paused for {cfg.risk.breaker_pause_sessions} sessions. The peak then restarts from "
                "current equity, because an account in cash could never climb back to the old one.")
    if st.toggle("Run the fire drill"):
        drill = ui.research(cfg, cfg.fingerprint)["drill"]
        fig = ui.figure(280, showlegend=False)
        fig.add_scatter(x=drill.daily.index, y=drill.daily["drawdown"], mode="lines", hovertemplate="%{y:.1%}",
                        line=dict(color=ui.AGAINST, width=1.75))
        trips = drill.daily[drill.daily["event"] == "BREAKER"]
        fig.add_scatter(x=trips.index, y=trips["drawdown"], mode="markers", hovertemplate="Breaker tripped at %{y:.1%}",
                        marker=dict(color=ui.TEXT, size=9, line=dict(color=ui.SURFACE, width=2)))
        ui.limit_line(fig, -cfg.risk.max_drawdown, f"Breaker -{cfg.risk.max_drawdown:.0%}")
        fig.update_yaxes(tickformat=".0%")
        ui.show(fig, "drill")
        st.caption(f"Tripped {len(trips)} times. Drawdown still reached {drill.daily['drawdown'].min():.1%}, because "
                   "selling waits for the next open.")
