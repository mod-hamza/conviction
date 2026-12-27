"""Research on development and validation data: ablation, robustness, walk-forward.

Nothing here selects a configuration automatically. Every function reports all variants it ran.
"""

from __future__ import annotations

from math import sqrt

import pandas as pd

from .benchmarks import buy_and_hold, exposure_matched
from .config import FACTOR_NAMES, Config
from .data import load
from .engine import Result, run
from .metrics import NAN, equity_metrics, period_returns, slice_equity, summarize

Span = tuple[pd.Timestamp, pd.Timestamp]


def rank_correlation(a: pd.Series, b: pd.Series) -> float:
    both = pd.concat([a, b], axis=1).dropna().rank()
    return both.iloc[:, 0].corr(both.iloc[:, 1])


def compare(bars: pd.DataFrame, variants: dict[str, Config], span: Span) -> pd.DataFrame:
    """One row of metrics per configuration, all on the same bars and dates."""
    return pd.DataFrame({name: summarize(run(bars, cfg), *span) for name, cfg in variants.items()}).T


def ablation(bars: pd.DataFrame, cfg: Config, span: Span) -> pd.DataFrame:
    """Remove one factor at a time; the remaining weights are rescaled to sum to 1."""
    return compare(bars, {"full": cfg} | {f"without {name}": cfg.without(name) for name in FACTOR_NAMES}, span)


def factor_correlation(result: Result, span: Span) -> pd.DataFrame:
    scores = result.daily.loc[span[0]:span[1], [f"score_{n}" for n in FACTOR_NAMES]]
    return scores.rename(columns=lambda c: c.removeprefix("score_")).rank().corr()


def predictive_power(result: Result, span: Span, horizon: int = 20) -> pd.Series:
    """Rank correlation between each score and the return from the next open, `horizon` days on.

    Windows are cut off at the end of the span, so no later data is used.
    """
    daily = result.daily.loc[span[0]:span[1]]
    forward = daily["open"].shift(-1 - horizon) / daily["open"].shift(-1) - 1
    columns = [f"score_{n}" for n in FACTOR_NAMES] + ["conviction"]
    return pd.Series({c.removeprefix("score_"): rank_correlation(daily[c], forward) for c in columns})


def money_flow_comparison(result: Result, span: Span, window: int = 20) -> dict[str, float]:
    """Is Rejection Pressure just Chaikin Money Flow, or momentum, under another name?"""
    d = result.daily.loc[span[0]:span[1]]
    close_location = (2 * d["close"] - d["high"] - d["low"]) / (d["high"] - d["low"]).where(d["high"] > d["low"])
    flow = (close_location.fillna(0) * d["volume"]).rolling(window).sum() / d["volume"].rolling(window).sum()
    past_return = d["close"].pct_change(window)
    return {"rejection_and_flow": rank_correlation(d["raw_rejection"], flow),
            "rejection_and_return": rank_correlation(d["raw_rejection"], past_return),
            "flow_and_return": rank_correlation(flow, past_return)}


def scaled_costs(cfg: Config, multiple: float) -> Config:
    return cfg.override(**{f"costs.{k}": v * multiple for k, v in cfg.raw["costs"].items()})


def robustness_variants(cfg: Config) -> dict[str, Config]:
    """A small fixed list of nearby settings. All results are reported, good or bad."""
    entry, leave = cfg.decision.entry_threshold, cfg.decision.exit_threshold
    variants = {"frozen settings": cfg}
    variants |= {f"costs x{m}": scaled_costs(cfg, m) for m in (0, 2, 5)}
    variants |= {f"entry {entry + d:g}": cfg.override(**{"decision.entry_threshold": entry + d}) for d in (-5, 5)}
    variants |= {f"exit {leave + d:g}": cfg.override(**{"decision.exit_threshold": leave + d}) for d in (-5, 5)}
    variants |= {f"stop {m:g} ATR": cfg.override(**{"risk.stop_atr_multiple": m}) for m in (1.5, 3.0)}
    for scale in (0.8, 1.2):
        changes = {f"factors.{name}.{key}": round(value * scale)
                   for name, settings in cfg.factors.items()
                   for key, value in settings.items() if key in ("fast", "slow", "lookback")}
        variants[f"all lookbacks x{scale}"] = cfg.override(**changes)
    variants["original proposal 70/40"] = cfg.override(
        **{"decision.entry_threshold": 70, "decision.exit_threshold": 40})
    variants["equal weights"] = cfg.override(**{f"factors.{n}.weight": 1 for n in FACTOR_NAMES})
    return variants


def by_regime(result: Result, bars: pd.DataFrame, span: Span) -> pd.DataFrame:
    """Split days into bull/bear (200-day average) and calm/turbulent, as known the evening before."""
    close = bars["close"]
    above = (close > close.rolling(200).mean()).shift(1)
    calm = (result.daily["raw_volatility"] > 0).shift(1)
    equity = slice_equity(result.daily["equity"], *span, result.config.starting_capital)
    frame = pd.DataFrame({"strategy": equity.pct_change(), "stock": close.pct_change()}).loc[span[0]:span[1]]
    frame["exposure"] = result.daily["exposure"].shift(1)
    trend_name = above.reindex(frame.index).map({True: "above 200-day average", False: "below 200-day average"})
    vol_name = calm.reindex(frame.index).map({True: "calmer than usual", False: "more volatile than usual"})
    rows = {}
    for labels in (trend_name, vol_name):
        for name, group in frame.groupby(labels):
            rows[name] = {"days": len(group), "strategy_sum": group["strategy"].sum(),
                          "stock_sum": group["stock"].sum(), "average_exposure": group["exposure"].mean()}
    return pd.DataFrame(rows).T


def walk_forward(bars: pd.DataFrame, cfg: Config, span: Span, entries: tuple[float, ...] = (60, 65, 70, 75),
                 first_train_years: int = 2) -> pd.DataFrame:
    """Each year, use the entry threshold with the best Sharpe so far, then trade the next year.

    It tests whether tuning would have helped, compared with keeping the fixed threshold.
    """
    curves = {e: run(bars, cfg.override(**{"decision.entry_threshold": e})).daily["equity"] for e in entries}
    fixed = cfg.decision.entry_threshold
    rows = []
    for year in range(span[0].year + first_train_years, span[1].year + 1):
        past = (span[0], pd.Timestamp(year - 1, 12, 31))
        this = (pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 31))

        def sharpe(e: float) -> float:
            value = equity_metrics(slice_equity(curves[e], *past, cfg.starting_capital))["sharpe"]
            return value if value == value else float("-inf")

        def year_return(e: float) -> float:
            return equity_metrics(slice_equity(curves[e], *this, cfg.starting_capital))["total_return"]

        chosen = max(entries, key=sharpe)
        rows.append({"year": year, "chosen_entry": chosen, "tuned_return": year_return(chosen),
                     "fixed_return": year_return(fixed) if fixed in curves else NAN})
    return pd.DataFrame(rows).set_index("year")


def breaker_drill(bars: pd.DataFrame, cfg: Config, span: Span) -> Result:
    """Re-run with ten times the risk and full allocation, so the breaker is forced to act."""
    risky = cfg.override(**{"risk.risk_per_trade": min(0.5, cfg.risk.risk_per_trade * 10), "risk.max_position": 1.0})
    return run(bars.loc[:span[1]], risky)


def peer_check(cfg: Config, symbols: list[str], span: Span) -> pd.DataFrame:
    """The same rules, untouched, on other stocks: a partial answer to 'you picked a winner'."""
    rows = {}
    for symbol in symbols:
        bars = load(symbol, until=span[1])
        result = run(bars, cfg)
        m = summarize(result, *span)
        matched = exposure_matched(bars, result.daily, cfg.starting_capital)
        rows[symbol] = {k: m[k] for k in ("total_return", "max_drawdown", "sharpe", "trades", "win_rate", "worst_r")}
        rows[symbol]["matched_return"] = matched.iloc[-1] / cfg.starting_capital - 1
        rows[symbol]["buy_and_hold_return"] = (
            buy_and_hold(bars.loc[span[0]:], cfg).iloc[-1] / cfg.starting_capital - 1)
    return pd.DataFrame(rows).T


def target_feasibility(bars: pd.DataFrame, cfg: Config, span: Span) -> dict[str, float]:
    """How often could a position at the maximum size have reached the monthly target at all?"""
    months = period_returns(slice_equity(bars["close"], *span, float(bars["open"].iloc[0])), "M")
    needed = cfg.monthly_target / cfg.risk.max_position
    return {"stock_move_needed": needed, "months_possible": (months >= needed).mean()}


def sharpe_standard_error(sharpe: float, years: float) -> float:
    """Lo (2002) large-sample approximation for independent returns."""
    return sqrt((1 + sharpe**2 / 2) / years)


def win_rate_interval(wins: int, trades: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval."""
    if trades == 0:
        return NAN, NAN
    p, denominator = wins / trades, 1 + z**2 / trades
    centre = (p + z**2 / (2 * trades)) / denominator
    half = z * sqrt(p * (1 - p) / trades + z**2 / (4 * trades**2)) / denominator
    return centre - half, centre + half
