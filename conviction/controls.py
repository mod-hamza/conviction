"""Control experiments: does the timing beat random timing, and could the backtest have seen an edge?

The design is in docs/CONTROLS_PROTOCOL.md, written before the first run. Nothing here can change the
strategy. It only shows what the frozen result means.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from functools import cache

import numpy as np
import pandas as pd

from . import data, seal
from .benchmarks import exposure_matched
from .config import FACTOR_NAMES, Config, load_config
from .engine import score_bars, simulate
from .metrics import slice_equity

STRENGTHS = (0.0, 0.05, 0.1, 0.2, 0.3, 0.5)
HORIZON = 20          # sessions of future return that the planted edge knows about
MIN_SHIFT = 60
WORKERS = 8
SEED = 20261227

Spans = dict[str, tuple[pd.Timestamp, pd.Timestamp]]


def slide(series: pd.Series, sessions: int) -> pd.Series:
    """Move values along the calendar, wrapping around. Their order and distribution do not change."""
    return pd.Series(np.roll(series.to_numpy(), sessions), index=series.index)


def timing_gain(bars: pd.DataFrame, conviction: pd.Series, atr: pd.Series, cfg: Config, spans: Spans) -> dict[str, float]:
    """Strategy return minus the return of holding its own average exposure, for each period."""
    traded = bars.loc[conviction.index]
    daily = simulate(traded, pd.DataFrame({"conviction": conviction, "atr": atr.loc[conviction.index]}), cfg).daily
    gains = {}
    for name, span in spans.items():
        equity = slice_equity(daily["equity"], *span, cfg.starting_capital)
        matched = exposure_matched(bars, daily.loc[span[0]:span[1]], cfg.starting_capital)
        gains[name] = equity.iloc[-1] / equity.iloc[0] - matched.iloc[-1] / cfg.starting_capital
    return gains


def planted_score(bars: pd.DataFrame, real: pd.Series, strength: float, rng: np.random.Generator) -> pd.Series:
    """A score with a known correlation to the next HORIZON sessions, and the real score's distribution.

    This deliberately looks ahead. The noise is smoothed over the same horizon, so that a planted edge
    and pure noise are equally persistent.
    """
    opens = np.log(bars["open"])
    future = (opens.shift(-1 - HORIZON) - opens.shift(-1)).reindex(real.index)
    future = ((future - future.mean()) / future.std()).fillna(0.0)
    noise = np.convolve(rng.standard_normal(len(real) + HORIZON - 1), np.ones(HORIZON) / np.sqrt(HORIZON), "valid")
    mixed = strength * future + np.sqrt(1 - strength**2) * noise
    ranks = mixed.rank(method="first").astype(int).to_numpy() - 1
    return pd.Series(np.sort(real.to_numpy())[ranks], index=real.index)


@cache
def _market(symbol: str, until: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame, Config]:
    cfg = load_config()
    bars = data.load(symbol, until=until)
    return bars, score_bars(bars, cfg).loc[cfg.periods["development"][0]:], cfg


def _run(job: tuple) -> dict[str, float]:
    """One backtest. `kind` is "real", "placebo", "planted" or the name of the factor to slide."""
    symbol, until, spans, kind, value = job
    bars, table, cfg = _market(symbol, until)
    conviction = table["conviction"]
    if kind == "placebo":
        conviction = slide(conviction, value)
    elif kind == "planted":
        strength, seed = value
        conviction = planted_score(bars, conviction, strength, np.random.default_rng(seed))
    elif kind in FACTOR_NAMES:
        score = table[f"score_{kind}"]
        conviction = conviction + cfg.weights[kind] * (slide(score, value) - score)
    return timing_gain(bars, conviction, table["atr"], cfg, spans)


def p_value(real: float, placebos: np.ndarray) -> float:
    return (1 + int((placebos >= real).sum())) / (1 + len(placebos))


def run_controls(cfg: Config, placebo_draws: int = 1000, factor_draws: int = 200, planted_draws: int = 200) -> dict:
    if not seal.is_official(cfg):
        raise RuntimeError("the control experiments describe the frozen strategy; restore its settings first")
    rng = np.random.default_rng(SEED)
    symbol, symbols = cfg.symbol, [cfg.symbol, *data.PEERS]
    end, research_end, start = cfg.periods["test"][1], cfg.periods["validation"][1], cfg.periods["development"][0]
    everything = dict(cfg.periods) | {"full run": (start, end)}
    research = {"pooled": (start, research_end)}
    sessions = len(_market(symbol, end)[1])
    research_sessions = len(_market(symbol, research_end)[1])
    shifts = rng.integers(MIN_SHIFT, sessions - MIN_SHIFT, placebo_draws).tolist()
    factor_shifts = rng.integers(MIN_SHIFT, research_sessions - MIN_SHIFT, factor_draws).tolist()

    jobs = {("real",): [(symbol, end, everything, "real", None)],
            ("placebo",): [(symbol, end, everything, "placebo", k) for k in shifts],
            ("real pooled",): [(s, research_end, research, "real", None) for s in symbols]}
    for name in ("placebo", *FACTOR_NAMES):
        jobs["pooled", name] = [(s, research_end, research, name, k) for k in factor_shifts for s in symbols]
    for i, strength in enumerate(STRENGTHS):
        jobs["planted", strength] = [(symbol, end, everything, "planted", (strength, (SEED, i, d)))
                                     for d in range(planted_draws)]
        jobs["planted pooled", strength] = [(s, research_end, research, "planted", (strength, (SEED, i, d, n)))
                                            for d in range(planted_draws) for n, s in enumerate(symbols)]

    with ProcessPoolExecutor(WORKERS) as pool:
        flat = pool.map(_run, [job for batch in jobs.values() for job in batch], chunksize=20)
        done = {key: pd.DataFrame([next(flat) for _ in batch]) for key, batch in jobs.items()}

    def pooled(key: tuple) -> np.ndarray:
        """Average over stocks within each draw."""
        return done[key]["pooled"].to_numpy().reshape(-1, len(symbols)).mean(axis=1)

    def against_slid(name: str) -> dict[str, float]:
        slid = pooled(("pooled", name))
        return {"p": p_value(real_pooled, slid), "added": real_pooled - float(np.median(slid))}

    real, placebo = done["real",].iloc[0], done["placebo",]
    real_pooled = float(pooled(("real pooled",))[0])
    detection, medians = {}, {}
    for label in ("test", "full run", "nine stocks"):
        draws = {s: pooled(("planted pooled", s)) if label == "nine stocks" else done["planted", s][label].to_numpy()
                 for s in STRENGTHS}
        bar = np.quantile(draws[0.0], 0.95)
        detection[label] = [float((draws[s] > bar).mean()) for s in STRENGTHS]
        medians[label] = [float(np.median(draws[s])) for s in STRENGTHS]
    return {
        "config": cfg.fingerprint, "draws": {"placebo": placebo_draws, "factor": factor_draws, "planted": planted_draws},
        "luck": {name: {"real": float(real[name]), "p": p_value(real[name], placebo[name].to_numpy()),
                        "placebos": placebo[name].round(5).tolist()} for name in everything},
        "nine_stocks": {"real": real_pooled, "whole score": against_slid("placebo"),
                        **{name: against_slid(name) for name in FACTOR_NAMES}},
        "planted": {"strengths": list(STRENGTHS), "detected": detection, "median_gain": medians},
    }


def _path():
    return seal.RESULTS_DIR / "controls.json"


def save_controls(cfg: Config) -> dict:
    results = run_controls(cfg)
    _path().write_text(json.dumps(results) + "\n", encoding="utf-8", newline="\n")
    return results


def load_controls(cfg: Config) -> dict | None:
    """Saved results, or None when they are missing or describe other settings."""
    if not _path().exists():
        return None
    results = json.loads(_path().read_text(encoding="utf-8"))
    return results if results["config"] == cfg.fingerprint and seal.is_official(cfg) else None


def recheck_power(cfg: Config) -> dict:
    """Count the planted edges again, against the bar that the placebo test really uses.

    Added after a review of `run_controls`, whose results stay as they were. There, a planted edge had to beat
    planted noise, drawn separately for each stock. The placebo test slides all nine stocks together, so its
    random results spread more widely and its bar is higher.
    """
    saved = json.loads(_path().read_text(encoding="utf-8"))
    symbols, start = [cfg.symbol, *data.PEERS], cfg.periods["development"][0]
    end, research_end = cfg.periods["test"][1], cfg.periods["validation"][1]
    pooled, single = {"pooled": (start, research_end)}, {"test": cfg.periods["test"], "full run": (start, end)}
    draws = saved["draws"]
    rng = np.random.default_rng(SEED)        # repeats the shifts and seeds of run_controls exactly
    rng.integers(MIN_SHIFT, len(_market(cfg.symbol, end)[1]) - MIN_SHIFT, draws["placebo"])
    shifts = rng.integers(MIN_SHIFT, len(_market(cfg.symbol, research_end)[1]) - MIN_SHIFT, draws["factor"]).tolist()
    jobs = [(s, research_end, pooled, "placebo", k) for k in shifts for s in symbols]
    jobs += [(s, research_end, pooled, "planted", (x, (SEED, i, d, n))) for i, x in enumerate(STRENGTHS)
             for d in range(draws["planted"]) for n, s in enumerate(symbols)]
    alone = [(cfg.symbol, end, single, "planted", (x, (SEED, i, d))) for i, x in enumerate(STRENGTHS)
             for d in range(draws["planted"])]
    with ProcessPoolExecutor(WORKERS) as pool:
        nine = np.array([g["pooled"] for g in pool.map(_run, jobs, chunksize=20)]).reshape(-1, len(symbols)).mean(axis=1)
        aapl = pd.DataFrame(list(pool.map(_run, alone, chunksize=20)))
    placebo, planted = nine[:len(shifts)], nine[len(shifts):].reshape(len(STRENGTHS), -1)
    bars = {"nine stocks": float(np.quantile(placebo, 0.95))} | {
        k: float(np.quantile(saved["luck"][k]["placebos"], 0.95)) for k in single}
    gains = {"nine stocks": planted} | {k: aapl[k].to_numpy().reshape(len(STRENGTHS), -1) for k in single}
    return {"config": cfg.fingerprint, "strengths": list(STRENGTHS), "bars": bars,
            "spread": float(placebo.std()), "first_spread": float(planted[0].std()),
            "first_detected": {k: [float((g > np.quantile(v[0], 0.95)).mean()) for g in v] for k, v in gains.items()},
            "detected": {k: [float((g > bars[k]).mean()) for g in v] for k, v in gains.items()}}


def _recheck_path():
    return seal.RESULTS_DIR / "power_recheck.json"


def save_recheck(cfg: Config) -> dict:
    found = recheck_power(cfg)
    _recheck_path().write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8", newline="\n")
    return found


def load_recheck(cfg: Config) -> dict:
    return json.loads(_recheck_path().read_text(encoding="utf-8")) if _recheck_path().exists() else save_recheck(cfg)
