"""Retrospective: why did the sealed test come out the way it did?

Everything here was written AFTER the test result was known. It reads the finished backtest and changes
nothing: no setting, no trade, no published number. It explains one result; it cannot improve the strategy
or prove what will happen next.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import data, seal
from .config import FACTOR_NAMES, Config
from .controls import load_controls, load_recheck
from .engine import Result, run
from .factors import FACTORS
from .metrics import slice_equity
from .report import markdown, show
from .research import predictive_power, with_cash_interest

Span = tuple[pd.Timestamp, pd.Timestamp]


def held_and_missed(result: Result, bars: pd.DataFrame, span: Span) -> pd.DataFrame:
    """Each session's log move in the stock, split into the part we owned and the part we did not.

    Overnight moves belong to whoever held at the previous close. Daytime moves belong to whoever holds at
    this close, except that a stopped trade owns the move down to its exit price.
    """
    daily = result.daily
    before, holding = daily["shares"].shift(1, fill_value=0) > 0, daily["shares"] > 0
    night = np.log((bars["open"] + bars["dividend"]) / bars["close"].shift(1)).reindex(daily.index)
    day = np.log(bars["close"] / bars["open"]).reindex(daily.index)
    owned_day = day.where(holding, 0.0)
    for trade in result.trades[result.trades["exit_reason"].str.startswith("STOP")].itertuples():
        owned_day[trade.exit_date] = np.log(trade.exit_price / bars["open"][trade.exit_date])
    held = night.where(before, 0.0) + owned_day
    return pd.DataFrame({"held": held, "missed": night + day - held}).loc[span[0]:span[1]]


def rallies(close: pd.Series, reversal: float = 0.10, smallest: float = 0.15) -> list[Span]:
    """Rises of at least `smallest`, from a low to the high before the next fall of `reversal`. Uses hindsight."""
    found, low, high, rising = [], close.index[0], close.index[0], False
    for day, price in close.items():
        if not rising:
            if price < close[low]:
                low = day
            elif price >= close[low] * (1 + reversal):
                rising, high = True, day
        elif price > close[high]:
            high = day
        elif price <= close[high] * (1 - reversal):
            found.append((low, high))
            rising, low = False, day
    if rising:
        found.append((low, high))
    return [(a, b) for a, b in found if close[b] / close[a] - 1 >= smallest]


def rally_table(result: Result, bars: pd.DataFrame, span: Span) -> pd.DataFrame:
    rows = {}
    close = bars["close"]
    for low, high in rallies(close.loc[span[0]:span[1]]):
        inside = held_and_missed(result, bars, (low, high)).iloc[1:]   # the low is a close, so start the next day
        owned = inside["held"] != 0
        gone = np.nan
        if owned.any():
            first = close.index.get_loc(owned.idxmax())
            gone = (close.iloc[first - 1] - close[low]) / (close[high] - close[low])
        rows[f"{low:%d %b %Y} to {high:%d %b %Y}"] = {
            "rise": close[high] / close[low] - 1, "days_held": owned.mean(), "gone_at_entry": gone,
            "captured": inside["held"].sum() / inside.sum().sum()}
    return pd.DataFrame(rows).T


def trades_inside(result: Result, span: Span) -> pd.DataFrame:
    """What each trade added inside the period. Trades that cross a boundary count only their part inside.

    shortcut: dividends received before a boundary are not split off. No such trade had any; check again if the
    periods or the stock change (the parts would stop adding up to the profit, and a test covers that).
    """
    daily, trades = result.daily, result.trades
    start = daily.index[daily.index < span[0]][-1]
    rows = []
    for t in trades[trades["exit_date"].between(*span)].itertuples():
        inside = t.net_pnl
        if t.entry_date <= start:
            inside -= _open_profit(t, daily["close"][start], result.config)
        rows.append({"bought": t.entry_date, "sold": t.exit_date, "exit": t.exit_reason, "planned": t.planned_risk,
                     "result": t.net_pnl, "r": t.r_multiple, "inside": inside})
    if result.open_trade is not None:
        t = pd.Series(result.open_trade)
        rows.append({"bought": t["entry_date"], "sold": pd.NaT, "exit": "still open", "planned": t["planned_risk"],
                     "result": np.nan, "r": np.nan, "inside": _open_profit(t, daily["close"].iloc[-1], result.config)})
    return pd.DataFrame(rows)


def _open_profit(trade, price: float, cfg: Config) -> float:
    entry_fee = trade.shares * trade.entry_price * cfg.costs.commission_bps / 10_000
    return trade.shares * (price - trade.entry_price) - entry_fee


def buy_backs(result: Result, span: Span) -> pd.DataFrame:
    """The stock's move between selling and buying again."""
    entries = result.trades[["entry_date", "entry_price"]]
    if result.open_trade is not None:
        entries = pd.concat([entries, pd.DataFrame([result.open_trade])[["entry_date", "entry_price"]]])
    entries = entries.reset_index(drop=True)
    exits = result.trades[["exit_date", "exit_price"]].reset_index(drop=True)
    table = exits.join(entries.shift(-1)).dropna()
    table = table[table["exit_date"].between(*span)]
    return table.assign(move=table["entry_price"] / table["exit_price"] - 1)


def decompose(result: Result, bars: pd.DataFrame, span: Span) -> dict[str, float]:
    """Three steps from buy and hold down to the strategy's own return."""
    split = np.expm1(held_and_missed(result, bars, span))
    daily = result.daily.loc[span[0]:span[1]]
    average, sizes = daily["exposure"].mean(), daily["exposure"][daily["shares"] > 0]
    equity = slice_equity(result.daily["equity"], *span, result.config.starting_capital)
    stock = (1 + split["held"]) * (1 + split["missed"]) - 1
    return {
        "stock": (1 + stock).prod() - 1,
        "held": (1 + split["held"]).prod() - 1, "missed": (1 + split["missed"]).prod() - 1,
        "steady": (1 + average * stock).prod() - 1,
        "even": (1 + sizes.mean() * split["held"]).prod() - 1,
        "actual": equity.iloc[-1] / equity.iloc[0] - 1,
        "average": average, "size": sizes.mean(), "in_market": (daily["shares"] > 0).mean(),
        "cash": (daily["cash"] / daily["equity"]).mean(),
    }


def after(bars: pd.DataFrame, dates: pd.Series, sessions: int = 20) -> float:
    """Average move of the stock over the sessions that follow each date's open."""
    opens = bars["open"]
    return (opens.shift(-sessions) / opens - 1).reindex(dates).mean()


def tipped(result: Result, name: str) -> pd.Series:
    """Trades that would not have reached the entry level with this factor held at neutral."""
    trades = result.trades
    return trades["conviction"] - trades[f"points_{name}"] < result.config.decision.entry_threshold


def pooled_correlations(cfg: Config) -> pd.DataFrame:
    """Rank correlation of each score with the next 20 days, one row per stock. No test-period data."""
    span = (cfg.periods["development"][0], cfg.periods["validation"][1])
    return pd.DataFrame({s: predictive_power(run(data.load(s, until=span[1]), cfg), span)
                         for s in (cfg.symbol, *data.PEERS)}).T


def write_retrospective(cfg: Config) -> Path:
    """docs/RETROSPECTIVE.md. Numbers are computed here; the judgements around them were written by hand."""
    if not seal.is_official(cfg):
        raise RuntimeError("the retrospective describes the frozen strategy; restore its settings first")
    result, bars, test = seal.run_visible(cfg), data.load(cfg.symbol), cfg.periods["test"]
    first_count, power = load_controls(cfg)["planted"], load_recheck(cfg)
    steps = {name: decompose(result, bars, span) for name, span in cfg.periods.items()}
    t, trades, gaps = steps["test"], trades_inside(result, test), buy_backs(result, test)
    closed, total = trades.dropna(subset="r"), trades["inside"].sum()
    best, first, losses = trades.loc[trades["inside"].idxmax()], trades.iloc[0], closed[closed["result"] < 0]
    capital = result.daily["equity"][result.daily.index < test[0]].iloc[-1]
    interest = with_cash_interest(result, data.load(data.TBILL)["close"], test)

    owned = pd.DataFrame({name.capitalize(): {
        "Days in the market": f"{s['in_market']:.0%}", "Apple while we owned it": f"{s['held']:+.1%}",
        "Apple while we did not": f"{s['missed']:+.1%}", "Apple, all days": f"{s['stock']:+.1%}"} for name, s in steps.items()}).T

    rises = rally_table(result, bars, test)
    rises = pd.DataFrame({
        "Apple rose": rises["rise"].map("{:+.0%}".format), "Days we held": rises["days_held"].map("{:.0%}".format),
        "Rise already over when we first held": rises["gone_at_entry"].map("{:.0%}".format),
        "Share of the rise we owned": rises["captured"].map("{:.0%}".format)})

    timing = {}
    for name, span in cfg.periods.items():
        entries = result.trades["entry_date"][result.trades["entry_date"].between(*span)]
        sold = result.trades[(result.trades["exit_reason"] == "SIGNAL") & result.trades["exit_date"].between(*span)]["exit_date"]
        before = (bars["open"] / bars["open"].shift(20) - 1).reindex(entries).mean()
        ordinary = (bars["open"].shift(-20) / bars["open"] - 1).loc[span[0]:span[1]].mean()
        back = buy_backs(result, span)["move"]
        timing[name.capitalize()] = {
            "20 days before we bought": f"{before:+.1%}", "20 days after we bought": f"{after(bars, entries):+.1%}",
            "20 days after a signal exit": f"{after(bars, sold):+.1%}", "Any 20 days": f"{ordinary:+.1%}",
            "Bought back higher": f"{(back > 0).sum()} of {len(back)}"}

    each = pd.DataFrame({
        "Sold": trades["sold"].map(lambda d: "still open" if pd.isna(d) else f"{d:%d %b %Y}"),
        "Why": trades["exit"].map({"SIGNAL": "score fell to 50", "STOP": "stop", "STOP (gap)": "stop, gap", "still open": "-"}),
        "Planned risk": trades["planned"].map("${:,.0f}".format),
        "Whole trade": trades["result"].map(lambda v: show(v, "${:+,.0f}")),
        "In R": trades["r"].map(lambda v: show(v, "{:+.2f}")),
        "Part inside the test": trades["inside"].map(lambda v: show(v, "${:+,.0f}"))})
    each.index = [f"{d:%d %b %Y}" for d in trades["bought"]]

    helped, tip_rows = pooled_correlations(cfg), {}
    pnl = result.trades["net_pnl"]
    for name in FACTOR_NAMES:
        needed = tipped(result, name)
        tip_rows[FACTORS[name].label] = {
            "Correlation, average of nine stocks": f"{helped[name].mean():+.3f}",
            "Stocks where it was positive": f"{(helped[name] > 0).sum()} of {len(helped)}",
            "Trades that needed it to reach 60": f"{needed.sum()}", "Of those, winners": f"{(pnl[needed] > 0).sum()}"}

    detected = pd.DataFrame({
        f"{label}, {when}": [f"{d:.0%}" for d in rates[key]]
        for key, label in (("nine stocks", "Nine stocks"), ("full run", "AAPL, 10 years"), ("test", "AAPL, test"))
        for when, rates in (("first count", first_count["detected"]), ("corrected", power["detected"]))},
        index=[f"{s:g}" for s in power["strengths"]])
    table = markdown

    text = f"""# Why did it underperform? A retrospective

**Retrospective: everything on this page was worked out after the test result was known.** It explains one result. It is not
new evidence that the strategy works or fails, no setting was changed because of it, and none may be: tuning on these findings
would use up the test. Generated by `python -m conviction retrospective`.

## The short answer

Over the test, Apple returned {t['stock']:+.1%} and we made {t['actual']:+.2%}. Two things explain the gap.

1. **Small positions, by design.** On average {t['cash']:.0%} of the account was cash. Holding our average amount of Apple
   ({t['average']:.1%} of the account) every day would have made {t['steady']:+.2%}, so most of the gap to buy and hold is
   simply owning little. That is also why the worst fall was so small.
2. **We were in on the wrong days.** We held Apple on {t['in_market']:.0%} of days, but it rose only {t['held']:+.1%} while we
   owned it and {t['missed']:+.1%} while we did not. This is what cost us the comparison with matched exposure.

This describes what happened. Whether the second point was bad judgement or bad luck cannot be settled with {len(closed)} closed trades.

## 1. Time and money invested

{table(owned, "Period")}

Overnight moves belong to whoever held at the previous close, and a stopped trade owns the day only down to its stop. The two parts multiply to the total. (The report's buy and hold
shows a slightly different figure, because it buys at the first open, pays costs and keeps dividends as cash.)
In development we owned most of the rise. In validation and the test we did not. A good result in the design years that fades afterwards
is what overfitting looks like. It is also what a few lucky trends in the design years look like. We cannot tell which.

From matched exposure to our result, in steps:

| Step | Test return |
|---|---:|
| Hold {t['average']:.1%} in Apple every day | {t['steady']:+.2%} |
| Hold {t['size']:.1%}, but only while we were in the market | {t['even']:+.2%} |
| Our real trades, with their different sizes and costs | {t['actual']:+.2%} |

So being in on the wrong days cost about {t['steady'] - t['even']:.1%} of the account, and uneven sizes and costs about {t['even'] - t['actual']:.1%}.

## 2. How much of Apple's rises did we miss?

A rise here is at least 15% from a low, ending before the next 10% fall. It takes hindsight to see one.

{table(rises, "Rise")}

## 3. Did we buy late or sell early?

Average move of Apple around our trades:

{table(pd.DataFrame(timing).T, "Period")}

- **Buying late: consistent, and by design.** In every period we bought after an above-average rise. A system that waits for trend and
  momentum must do that. It paid off in development and not in the test.
- **Selling early: mixed.** After our signal exits, Apple rose less than usual in development and the test, and more in validation.
- **Buying back higher: the clearest cost.** In the test we sold and bought back {len(gaps)} times. {(gaps['move'] > 0).sum()} times the new price was
  higher, by {gaps['move'].mean():.1%} on average. Those are the {t['missed']:+.1%} in the first table.

## 4. What each test trade added

{table(each, "Bought")}

- The last column adds up to {show(total, "${:,.0f}")}, the test profit. **Adding up whole closed trades gives {show(closed['result'].sum(), "${:,.0f}")} instead**, because one trade began before
  the test and one was still open when it ended.
- **Without the best trade** ({best['bought']:%B %Y} to {best['sold']:%B %Y}) the test would show {show(total - best['inside'], "${:,.0f}")}, or {(total - best['inside']) / capital:+.1%}.
- It cuts both ways: the first trade entered the test with a paper profit and gave it back. Without that one
  the test would show {show(total - first['inside'], "${:,.0f}")}, or {(total - first['inside']) / capital:+.1%}. A result that one trade can turn around is not settled.
  (Both figures leave the other trades unchanged. In a real rerun their sizes would shift slightly.)

## 5. Planned against real losses

The {len(losses)} losing trades planned to risk {show(losses['planned'].sum(), "${:,.0f}")} between them and lost {show(-losses['result'].sum(), "${:,.0f}")}. The worst cost {-losses['r'].min():.2f} times its plan,
because Apple opened below the stop. {(losses['r'] > -1).sum()} lost less than planned, because the score fell before the stop was reached. So the losses
were contained. What was missing was gains: {(closed['result'] > 0).sum()} winning trades in two years.

## 6. Idle cash

Cash averaged {t['cash']:.0%} of the account and earns nothing in our simulation. With the Treasury bill rate on it, the test return would be
{interest:+.2%}. That interest is not skill: bills alone returned about the same.

## 7. Why did Rejection Pressure not help?

First column: rank correlation between each score and the next 20 days' return, development and validation data only. Last two: over all
{len(pnl)} closed trades, how many would not have reached the entry level with that factor at neutral.

{table(pd.DataFrame(tip_rows).T, "Factor")}

- **Supported:** a high Rejection Pressure score was not followed by better returns. The average correlation is close to zero and slightly negative.
- **Observed, but could be chance:** in our trades, entries that needed it won {(pnl[tipped(result, 'rejection')] > 0).mean():.0%} of the time, and the others {(pnl[~tipped(result, 'rejection')] > 0).mean():.0%}.
- **Speculation:** daily bars may hide the story. A long lower wick says the price recovered, not who bought or why. Seeing patient buyers may
  need intraday or order data, which we did not use.
- None of the five factors shows a clear positive correlation, so this is not a problem with our own factor alone.

## 8. Our own power claim was too generous

This review found a flaw in the planted-edge experiment. To count as noticed, an edge had to beat 95% of artificial noise, which was drawn
separately for each stock. The placebo test has a higher bar: it slides all nine stocks together, and because they move
together its random results spread more widely ({power['spread']:.2%} against {power['first_spread']:.2%}). Here is the count again, with the bar that the placebo
test really uses:

{table(detected, "Planted strength")}

The corrected columns are the ones to quote. The first experiment, in `results/controls.json`, is unchanged. The correction is in
`results/power_recheck.json`. It makes our "no reliable evidence" weaker as evidence against an edge, not stronger.

## What is supported, and what is a guess

| Statement | Status |
|---|---|
| Small positions explain most of the gap to buy and hold | Arithmetic |
| We owned Apple on its weaker days in the test | Arithmetic |
| The stops kept losses near the plan, except for one gap | Arithmetic |
| The strategy has no edge | **Not shown.** The test is too small |
| The strategy has an edge | **Not shown** either |
| Waiting for a higher score makes us buy back too late | A plausible explanation. One stock and {len(gaps)} gaps cannot confirm it |
| A lower entry level, wider stops or larger positions would fix it | Unknown. We did not test this on the test period, because that would be tuning |
"""
    path = data.ROOT / "docs" / "RETROSPECTIVE.md"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path
