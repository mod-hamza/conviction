"""Normalisation and weighting: raw factors -> 0-100 scores -> one conviction score."""

from __future__ import annotations

from math import erf, sqrt

import numpy as np
import pandas as pd

from .config import Config
from .factors import compute_raw

_normal_cdf = np.vectorize(lambda z: 0.5 * (1 + erf(z / sqrt(2))), otypes=[float])


def normalize(raw: pd.Series, lookback: int) -> pd.Series:
    """score = 100 * Phi(raw / trailing root-mean-square of raw).

    50 is neutral, 84 is one typical-sized reading in favour, 98 is two. Dividing by the RMS
    instead of a z-score keeps zero neutral: a stock that is always rising keeps a high trend
    score instead of drifting back to 50. Only past and present values are used.
    """
    rms = np.sqrt((raw**2).rolling(lookback).mean())
    z = (raw / rms.where(rms > 0)).where(rms.isna() | (rms > 0), 0.0)
    return pd.Series(100 * _normal_cdf(z), index=raw.index, name=raw.name)


def score_table(bars: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Columns raw_<factor>, score_<factor> and conviction. NaN until every factor is warm."""
    raw = compute_raw(bars, cfg)
    scores = raw.apply(normalize, lookback=int(cfg.normalization["lookback"]))
    conviction = scores.mul(pd.Series(cfg.weights)).sum(axis=1, skipna=False).rename("conviction")
    return pd.concat([raw.add_prefix("raw_"), scores.add_prefix("score_"), conviction], axis=1)


def contributions(row: pd.Series, cfg: Config) -> dict[str, float]:
    """Points each factor adds to or takes from a neutral 50. They sum to conviction - 50."""
    return {name: weight * (row[f"score_{name}"] - 50) for name, weight in cfg.weights.items()}
