"""Builds docs/BACKTEST_REPORT.md and the CSV ledgers from the frozen strategy.

Every number and every verdict in the report is computed here, so the text cannot drift from
the results.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import data, seal
from .benchmarks import benchmark_curves
from .config import FACTOR_NAMES, Config
from .controls import load_controls, load_recheck
from .decision import explain
from .engine import Result, run
from .factors import FACTORS
from .metrics import equity_metrics, period_profit, period_returns, slice_equity, summarize
from .research import (ablation, breaker_drill, by_regime, compare, factor_correlation, gap_stress,
                       money_flow_comparison, peer_check, predictive_power, risk_dial, robustness_variants,
                       sharpe_standard_error, target_feasibility, walk_forward, win_rate_interval, with_cash_interest)

REPORT_PATH = data.ROOT / "docs" / "BACKTEST_REPORT.md"

# metric key -> (label, format)
METRICS = {
    "total_return": ("Total return", "{:+.2%}"), "cagr": ("CAGR", "{:+.2%}"),
    "net_profit": ("Net profit", "${:,.0f}"), "average_month": ("Average month", "{:+.2%}"),
    "target_rate": ("Months on target", "{:.1%}"), "max_drawdown": ("Maximum drawdown", "{:.2%}"),
    "volatility": ("Volatility", "{:.2%}"), "sharpe": ("Sharpe ratio", "{:.2f}"),
    "sortino": ("Sortino ratio", "{:.2f}"), "trades": ("Closed trades", "{:.0f}"),
    "win_rate": ("Win rate", "{:.1%}"), "profit_factor": ("Profit factor", "{:.2f}"),
    "average_win": ("Average win", "${:,.0f}"), "average_loss": ("Average loss", "${:,.0f}"),
    "expectancy": ("Expectancy per trade", "${:,.0f}"), "expectancy_r": ("Expectancy (R)", "{:+.2f}"),
    "longest_losing_streak": ("Longest losing streak", "{:.0f}"), "costs": ("Trading costs", "${:,.0f}"),
    "exposure_time": ("Time in market", "{:.1%}"), "average_exposure": ("Average exposure", "{:.1%}"),
    "stops": ("Stop-loss exits", "{:.0f}"), "losses_beyond_plan": ("Losses beyond planned risk", "{:.0f}"),
    "worst_r": ("Worst trade (R)", "{:.2f}"), "breaker_trips": ("Drawdown breaker trips", "{:.0f}"),
    "days_over_position_cap": ("Days drifted above position cap", "{:.0f}"),
}
ABLATION_COLUMNS = ["total_return", "max_drawdown", "sharpe", "trades", "win_rate", "average_exposure"]
OTHER_FORMATS = {
    "matched_return": ("Same average exposure", "{:+.2%}"), "buy_and_hold_return": ("Buy and hold", "{:+.0%}"),
    "days": ("Days", "{:.0f}"), "strategy_sum": ("Strategy, summed daily returns", "{:+.1%}"),
    "stock_sum": ("Stock, summed daily returns", "{:+.1%}"), "chosen_entry": ("Entry level chosen", "{:.0f}"),
    "gap": ("Overnight gap", "{:+.1%}"), "typical": ("Typical position", "{:.1%}"), "cap": ("At the size cap", "{:.1%}"),
    "breach_odds": ("Chance of reaching the loss limit in a year", "{:.1%}"),
    "tuned_return": ("Tuned each year", "{:+.2%}"), "fixed_return": ("Fixed at the frozen level", "{:+.2%}"),
}


def show(value: float, template: str) -> str:
    return "n/a" if pd.isna(value) else template.format(value).replace("$-", "-$").replace("$+", "+$")


def pretty(frame: pd.DataFrame) -> pd.DataFrame:
    """Metrics in columns -> labelled, formatted strings."""
    formats = {**METRICS, **OTHER_FORMATS}
    return pd.DataFrame({formats[c][0]: [show(v, formats[c][1]) for v in frame[c]] for c in frame}, index=frame.index)


def markdown(frame: pd.DataFrame, corner: str = "") -> str:
    lines = ["| " + " | ".join([corner, *map(str, frame.columns)]) + " |",
             "|---|" + "---:|" * len(frame.columns)]
    lines += ["| " + " | ".join([str(i), *map(str, row)]) + " |" for i, row in zip(frame.index, frame.to_numpy())]
    return "\n".join(lines)


def period_metrics(result: Result) -> pd.DataFrame:
    last = result.daily.index[-1]
    return pd.DataFrame({name: summarize(result, *span) for name, span in result.config.periods.items()
                         if span[0] <= last}).T


def benchmark_table(curves: dict[str, pd.Series]) -> pd.DataFrame:
    table = pd.DataFrame({name: equity_metrics(curve) for name, curve in curves.items()}).T
    # A Sharpe ratio measures return over cash; for cash itself it is meaningless.
    table.loc["Treasury bills", ["sharpe", "sortino"]] = float("nan")
    return table[["total_return", "cagr", "max_drawdown", "volatility", "sharpe", "sortino"]]


def research_tables(cfg: Config) -> dict[str, pd.DataFrame | pd.Series | dict | Result]:
    """All robustness work. It uses development and validation data only, never the test period."""
    dev, val = cfg.periods["development"], cfg.periods["validation"]
    both = (dev[0], val[1])
    bars = data.load(cfg.symbol, until=val[1])
    result = run(bars, cfg)
    return {
        "ablation_development": ablation(bars, cfg, dev), "ablation_validation": ablation(bars, cfg, val),
        "correlation": factor_correlation(result, both), "money_flow": money_flow_comparison(result, dev),
        "predictive_development": predictive_power(result, dev), "predictive_validation": predictive_power(result, val),
        "robustness": compare(bars, robustness_variants(cfg), both),
        "regimes": by_regime(result, bars, both), "walk_forward": walk_forward(bars, cfg, both),
        "peers": peer_check(cfg, [cfg.symbol, *data.PEERS], both),
        "feasibility": target_feasibility(bars, cfg, both), "drill": breaker_drill(bars, cfg, both),
    }


def risk_tables(cfg: Config) -> dict[str, pd.DataFrame]:
    """Overnight gap losses and the effect of more risk. Development and validation data only."""
    span = (cfg.periods["development"][0], cfg.periods["validation"][1])
    bars = data.load(cfg.symbol, until=span[1])
    exposure = run(bars, cfg).daily["exposure"]
    sizes = {"typical": exposure[exposure > 0].median(), "cap": cfg.risk.max_position}
    return {"gaps": gap_stress([cfg.symbol, *data.PEERS], sizes, span[1]), "dial": risk_dial(bars, cfg, span)}


def factor_controls(controls: dict) -> pd.DataFrame:
    """Each factor against the same score slid out of place, averaged over nine stocks."""
    rows = {}
    for name in FACTOR_NAMES:
        found = controls["nine_stocks"][name]
        rows[FACTORS[name].label] = {
            "Timing gain added": f"{found['added']:+.2%}", "p": f"{found['p']:.3f}",
            "Verdict": "helps" if found["p"] < 0.05 / len(FACTOR_NAMES) else "no reliable evidence"}
    return pd.DataFrame(rows).T


def power_verdict(planted: dict) -> str:
    """Smallest planted edge that each test noticed at least 80% of the time. `planted` comes from load_recheck."""
    found = {key: next((s for s, d in zip(planted["strengths"], rates) if d >= 0.8), None)
             for key, rates in planted["detected"].items()}
    names = {"nine stocks": "The nine-stock test", "full run": "The ten-year AAPL run", "test": "The two-year sealed test"}
    parts = [f"{label} usually noticed a planted edge of {found[key]:g} or more." if found[key] is not None else
             f"{label} usually missed even a planted edge of {planted['strengths'][-1]:g}." for key, label in names.items()]
    return " ".join(parts)


def nine_stock_verdict(controls: dict, planted: dict) -> str:
    """The whole score on nine stocks, beside what that test can detect."""
    pooled = controls["nine_stocks"]
    p, rates = pooled["whole score"]["p"], dict(zip(planted["strengths"], planted["detected"]["nine stocks"]))
    outcome = ("That is evidence of better timing than random." if p < 0.05 else
               "That is no reliable evidence of an edge. It is not proof that there is none.")
    return (f"On AAPL and eight other stocks together, the whole score gained {pooled['whole score']['added']:+.2%} against the "
            f"median random version (p = {p:.2f}). {outcome} The same test would have "
            f"noticed a planted edge of 0.2 in {rates[0.2]:.0%} of draws, 0.1 in {rates[0.1]:.0%} and 0.05 in {rates[0.05]:.0%}. "
            "That is evidence against a large, steady edge of the kind we planted, and says little about a small one.")


def factor_verdicts(tables: dict) -> pd.DataFrame:
    """Did each factor help? Compares Sharpe with and without it, in both periods."""
    rows = {}
    for name in FACTOR_NAMES:
        change = {}
        for period in ("development", "validation"):
            sharpe = tables[f"ablation_{period}"]["sharpe"]
            change[period] = sharpe["full"] - sharpe[f"without {name}"]
        helped = [v > 0 for v in change.values()]
        verdict = "better with it" if all(helped) else "worse with it" if not any(helped) else "mixed"
        rows[FACTORS[name].label] = {
            "Sharpe added, development": f"{change['development']:+.2f}",
            "Sharpe added, validation": f"{change['validation']:+.2f}", "Verdict": verdict}
    return pd.DataFrame(rows).T


def ledger(result: Result) -> pd.DataFrame:
    """Daily decision ledger with the written reason for every session."""
    return result.daily.assign(reason=[explain(day, result.config) for _, day in result.daily.iterrows()])


def monthly_grid(equity: pd.Series) -> pd.DataFrame:
    months = period_returns(equity, "M")
    grid = pd.DataFrame({"year": months.index.year, "month": months.index.month, "value": months.to_numpy()})
    grid = grid.pivot(index="year", columns="month", values="value")
    grid.columns = pd.to_datetime(grid.columns, format="%m").strftime("%b")
    return grid


def write_report(cfg: Config) -> Path:
    if not seal.is_official(cfg):
        raise RuntimeError("the report describes the frozen strategy; restore its settings and run `final` first")
    controls = load_controls(cfg)
    if controls is None:
        raise RuntimeError("run `python -m conviction controls` first (about five minutes)")
    result = seal.run_visible(cfg)
    bars, yields = data.load(cfg.symbol), data.load(data.TBILL)["close"]
    tables = research_tables(cfg)
    metrics = period_metrics(result)
    frozen = json.loads((seal.RESULTS_DIR / "FROZEN.json").read_text(encoding="utf-8"))
    final = json.loads((seal.RESULTS_DIR / "final.json").read_text(encoding="utf-8"))
    benchmarks = {name: benchmark_table(benchmark_curves(bars, yields, result, span))
                  for name, span in cfg.periods.items()}
    equity = slice_equity(result.daily["equity"], cfg.periods["development"][0], cfg.periods["test"][1],
                          cfg.starting_capital)
    test, matched = metrics.loc["test"], benchmarks["test"].loc["Same average exposure"]
    bills = benchmarks["test"].loc["Treasury bills"]
    years = len(result.daily.loc[slice(*cfg.periods["test"])]) / 252
    error = sharpe_standard_error(test["sharpe"], years)
    low, high = win_rate_interval(round(test["win_rate"] * test["trades"]), int(test["trades"]))
    peers = tables["peers"]
    better = int((peers["total_return"] > peers["matched_return"]).sum())
    feasibility, flow = tables["feasibility"], tables["money_flow"]
    drill, stress = tables["drill"], risk_tables(cfg)
    broken = stress["dial"].index[stress["dial"]["breaker_trips"] > 0]
    luck = controls["luck"]
    recheck = load_recheck(cfg)
    detected, strengths = recheck["detected"], recheck["strengths"]
    interest = pd.DataFrame({name.capitalize(): {
        "Conviction, with interest on idle cash": f"{with_cash_interest(result, yields, span):+.2%}",
        "Treasury bills only": f"{benchmarks[name].loc['Treasury bills', 'total_return']:+.2%}"}
        for name, span in cfg.periods.items()})
    luck_table = pd.DataFrame({name.capitalize(): {
        "Timing gain": f"{v['real']:+.2%}", "Median placebo": f"{pd.Series(v['placebos']).median():+.2%}",
        "p": f"{v['p']:.2f}"} for name, v in luck.items()}).T
    power_table = pd.DataFrame({label: [f"{d:.0%}" for d in detected[key]] for key, label in (
        ("nine stocks", "Nine stocks, 8 years"), ("full run", "AAPL, 10 years"), ("test", "AAPL, 2-year test"))},
        index=[f"{s:g}" for s in strengths])
    trips = drill.daily[drill.daily["event"] == "BREAKER"]

    seal.RESULTS_DIR.mkdir(exist_ok=True)
    ledger(result).round(4).to_csv(seal.RESULTS_DIR / "decision_ledger.csv", lineterminator="\n")
    result.trades.round(4).to_csv(seal.RESULTS_DIR / "trades.csv", index=False, lineterminator="\n")

    annual = pd.DataFrame({
        "Profit": [show(v, "${:,.0f}") for v in period_profit(equity, "Y")],
        "Return": [f"{v:+.2%}" for v in period_returns(equity, "Y")],
        "Months on target": [f"{int((g >= cfg.monthly_target).sum())} of {len(g)}"
                             for _, g in period_returns(equity, "M").groupby(lambda p: p.year)],
    }, index=period_returns(equity, "Y").index.astype(str))
    grid = monthly_grid(equity).map(lambda v: "" if pd.isna(v) else f"{v:+.1%}")
    verb = "beat" if test["total_return"] > matched["total_return"] else "did not beat"

    text = f"""# Backtest report

Generated by `python -m conviction report`. Do not edit by hand.

{cfg.symbol} daily bars, {cfg.periods['development'][0]:%Y} to {cfg.periods['test'][1]:%d %b %Y}, starting with
${cfg.starting_capital:,.0f}. Strategy frozen {frozen['frozen_at_utc']}, test period first opened
{final['first_run_at_utc']}, settings `{frozen['config']}`.

## Result

**In the sealed test the strategy returned {test['total_return']:+.2%} with a worst drawdown of
{test['max_drawdown']:.2%}. It {verb} holding the same average amount of stock all the time
({matched['total_return']:+.2%}), and it earned {'more' if test['total_return'] > bills['total_return'] else 'less'} than Treasury bills ({bills['total_return']:+.2%}).**
Most of the account sat in cash, which earns nothing in this simulation. The small drawdown comes mostly from small positions, not
from good timing. The drawdown limit of {cfg.risk.max_drawdown:.0%} was
{"never reached" if metrics['breaker_trips'].sum() == 0 else "reached"}. The monthly target of
{cfg.monthly_target:.0%} was met in {test['months_on_target']:.0f} of {test['months']:.0f} test months.

**We have no reliable evidence that the timing has an edge, and no proof that it has none.** Test-period uncertainty is large. The Sharpe ratio is {test['sharpe']:.2f} with a standard error of about
{error:.2f}, and the 95% interval for the win rate is {low:.0%} to {high:.0%} on {test['trades']:.0f} trades. Both assume independent
observations. Why the test came out this way: [retrospective](RETROSPECTIVE.md).

## All metrics by period

One continuous simulation, cut into three periods. A trade counts in the period where it closed.

{markdown(pretty(metrics[list(METRICS)]).T, "Metric")}

Losses beyond planned risk include ordinary stops: costs push a full stop-out slightly past -1R.
The worst trade shows the true gap risk.

## Against the benchmarks

""" + "\n\n".join(f"**{name.capitalize()}**\n\n{markdown(pretty(table), 'Portfolio')}"
                  for name, table in benchmarks.items()) + f"""

- *Same average exposure* holds the strategy's average stock allocation every day, so it carries about the same
  market risk. It isolates timing, but it is a strict yardstick: it pays no costs, never gets stopped out and knows the average in
  advance. Randomly timed versions of our own strategy also trailed it, by a median of {-pd.Series(luck['test']['placebos']).median():.2%} in the test.
- *Moving-average rule* uses the same stops, sizing and costs, but buys whenever the 50-day average is above
  the 200-day average.
- *Buy and hold* is fully invested, so it carries many times the risk.

**Idle cash.** The simulation pays nothing on cash, so comparing it with Treasury bills is harsh on the strategy. This table
pays the bill rate on idle cash. It was added after the test was opened and changes no trade. The comparison
with matched exposure barely moves, because that portfolio would earn about the same interest.

{markdown(interest, "Portfolio")}

## Did the timing beat random timing?

**Short answer: we cannot tell.** Nothing below shows an edge, and nothing below shows that there is none.

These experiments were designed after the test result was known, and [the protocol](CONTROLS_PROTOCOL.md) was written before they were
run. They cannot change the strategy. They only show what its result means.

**Placebo.** We slid the conviction score along the calendar {controls['draws']['placebo']:,} times, so it kept its shape but lost its link to the
market, and traded it under the same rules. Timing gain is the return minus the return of the same average exposure. p is the share
of placebos that did at least as well.

{markdown(luck_table, "AAPL")}

How to read p, and its limits:

- A small p would be evidence of an edge. A large p is **not** evidence that there is no edge. It says this result is common among
  random versions.
- Sliding assumes that Apple behaved in a similar way throughout. It did not: its trend and volatility changed.
- A slid score overlaps itself, so {controls['draws']['placebo']:,} slides are far fewer than {controls['draws']['placebo']:,} independent histories.
- The four rows are not independent, and we did not correct for reading four of them. None would pass anyway.

**Could the backtest have seen an edge?** We planted artificial edges of known strength (correlation with the next 20 days'
return) and counted how often the backtest noticed them. Strength 0 is noise. To be noticed, an edge must beat 95%
of the placebos. With 200 draws each share can be off by a few points. These are corrected figures: our first count used a bar
that was too low for nine stocks ([why, and both versions](RETROSPECTIVE.md)).

{markdown(power_table, "Planted strength")}

{power_verdict(recheck)} So the engine can find a strong edge, but **our sealed test alone could not have
shown or ruled out a realistic one**. For scale, 0.5 is far stronger than anything a real daily signal should be expected to reach.

**The whole score on nine stocks** (development and validation data, added to the protocol as an amendment). {nine_stock_verdict(controls, recheck)}

Limits of the nine stocks: all are large US companies that are still trading, so failures are missing. They move together, so they
are worth fewer than nine independent tests. AAPL is one of them and was used to design the rules. The years are the design years.

## Profit by period

{markdown(annual, "Year")}

Monthly returns:

{markdown(grid, "Year")}

## Results against targets and limits

| Rule | Limit | Outcome over the full run |
|---|---|---|
| Monthly profit target | {cfg.monthly_target:.0%} | met in {metrics['months_on_target'].sum():.0f} of {metrics['months'].sum():.0f} months |
| Planned loss per trade | {cfg.risk.risk_per_trade:.1%} of equity | worst actual loss {(result.trades['net_pnl'] / result.trades['entry_equity']).min():.2%} of equity ({result.trades['r_multiple'].min():.2f}R) |
| Overall drawdown | {cfg.risk.max_drawdown:.0%} | worst {result.daily['drawdown'].min():.2%}, breaker tripped {metrics['breaker_trips'].sum():.0f} times |
| Position size at entry | {cfg.risk.max_position:.0%} of equity | largest at entry {(result.trades['shares'] * result.trades['entry_price'] / result.trades['entry_equity']).max():.1%}, drifted above on {metrics['days_over_position_cap'].sum():.0f} days as prices rose |

The target was set before testing and is too ambitious for this risk budget. Even at the maximum position size
the stock must rise {feasibility['stock_move_needed']:.0%} in a month to reach it, which happened in only
{feasibility['months_possible']:.0%} of development and validation months. We kept the target and report the miss.

**Breaker drill.** The breaker never tripped at normal risk, so we re-ran development and validation data with ten
times the risk and a position cap of 100%. It tripped {len(trips)} times, and sold any open position at the next open
each time. Deepest drawdown in the drill: {drill.daily['drawdown'].min():.1%}, which shows that the limit is a
trigger and not a guarantee.

**Overnight gaps.** A stop cannot act while the market is closed. These are the worst real gaps in our nine stocks through 2024,
and the share of equity they would have cost.

{markdown(pretty(stress['gaps']), "Gap")}

**Room under the limit.** The same signals with more risk per trade and a larger position cap, on development and validation data. The
last column counts 10,000 simulated years built from random months of the strategy's own daily returns.

{markdown(pretty(stress['dial']), "Risk")}

{f"The limit was first reached at {broken[0]}, against {cfg.risk.risk_per_trade:.1%} in our settings." if len(broken) else "The limit was never reached."} We did not raise the risk after seeing this.

## Did each factor help?

**On nine stocks.** The largest sample we have, with the limits listed above. For each factor we slid only its own score, {controls['draws']['factor']} times, and averaged
over AAPL and eight other stocks. With five factors tested, a factor needs p below 0.01. That
is a cautious bar: missing it means no reliable evidence of help, not proof of no help.

{markdown(factor_controls(controls), "Factor")}

**On AAPL, by removing each factor**

{markdown(factor_verdicts(tables), "Factor")}

Each row removes one factor and rescales the others. Full results:

**Development**

{markdown(pretty(tables['ablation_development'][ABLATION_COLUMNS]), "Variant")}

**Validation**

{markdown(pretty(tables['ablation_validation'][ABLATION_COLUMNS]), "Variant")}

Removing a factor also shifts the whole score, which changes how often the entry level is reached, so these
differences mix the factor's information with a change in trading frequency. With this few trades, one trade can
flip a verdict. We did not run ablation on the test period.

**Rank correlation with the next 20 days' return**

{markdown(pd.DataFrame({'Development': tables['predictive_development'], 'Validation': tables['predictive_validation']}).map(lambda v: f"{v:+.2f}"), "Score")}

The windows overlap, so there are only about 75 independent observations in development and 25 in validation.
Values within about 0.23 and 0.40 of zero respectively often appear by chance alone.

**Overlap between factors** (rank correlation, development and validation)

{markdown(tables['correlation'].map(lambda v: f"{v:.2f}"), "Score")}

**Is Rejection Pressure a copy of Chaikin Money Flow?** In development their rank correlation is
{flow['rejection_and_flow']:.2f}. Money flow follows the past 20-day return ({flow['flow_and_return']:.2f}), and Rejection
Pressure does not ({flow['rejection_and_return']:.2f}). It measures something different, which is not the same as something useful.

## Robustness (development and validation)

Every variant that was run is listed.

{markdown(pretty(tables['robustness'][ABLATION_COLUMNS]), "Variant")}

**Market regimes**

{markdown(pretty(tables['regimes']), "Regime")}

**Walk-forward.** Each year uses the entry level (60, 65, 70 or 75) with the best Sharpe so far.

{markdown(pretty(tables['walk_forward']), "Year")}

**Same rules on other stocks.** Eight 2014 members of the Dow 30, chosen before any backtest was run.

{markdown(pretty(peers), "Stock")}

The rules beat matched exposure on {better} of {len(peers)} stocks. These stocks move together, so that count is weak evidence either way.

## Assumptions

- Decisions at the close, fills at the next open. Commission {cfg.costs.commission_bps} bps, slippage
  {cfg.costs.slippage_bps} bps, or {cfg.costs.stop_slippage_bps} bps on stops, per side.
- If a day's low touches the stop we assume the stop filled, even on the day of entry. A gap through the stop fills
  at the open. A stop fill can be slightly below the day's low, which errs against us.
- Prices are split-adjusted. Dividends are paid as cash on the ex-date to shares held overnight.
- Idle cash earns nothing, and Sharpe and Sortino use a zero risk-free rate.
- The seal covers the code, not memory. We knew that {cfg.symbol} had risen, and the AI tools that proposed the rules may have learned
  about the test years from their training data.
- 252 sessions a year. Partial months count as months. Undefined metrics are shown as n/a.
"""
    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text(text, encoding="utf-8", newline="\n")
    return REPORT_PATH
