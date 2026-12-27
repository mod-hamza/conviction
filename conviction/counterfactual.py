"""What would have changed a decision? Worked out from the recorded scores, with no new assumptions."""

from __future__ import annotations

import pandas as pd

from .config import FACTOR_NAMES, Config
from .decision import BUY, HOLD, STAY_OUT
from .factors import FACTORS


def decisive_level(day: pd.Series, cfg: Config) -> float:
    """The threshold this signal was compared with: entry when out of the market, exit when in it."""
    rules = cfg.decision
    return rules.entry_threshold if day["signal"] in (BUY, STAY_OUT) else rules.exit_threshold


def flips(day: pd.Series, cfg: Config) -> dict[str, float]:
    """Factors that could have changed the signal alone, with the score each would have needed."""
    level = decisive_level(day, cfg)
    needed = {}
    for name in FACTOR_NAMES:
        if cfg.weights[name] > 0:
            score = day[f"score_{name}"] + (level - day["conviction"]) / cfg.weights[name]
            if 0 <= score <= 100:
                needed[name] = score
    return dict(sorted(needed.items(), key=lambda item: abs(item[1] - day[f"score_{item[0]}"])))


def describe_flips(day: pd.Series, cfg: Config) -> str:
    if pd.isna(day["conviction"]):
        return ""
    level = decisive_level(day, cfg)
    text = f"The score was {abs(day['conviction'] - level):.1f} points from the {level:g} line that decides this."
    options = flips(day, cfg)
    if not options:
        return text + " No single factor could have changed the decision alone."
    word = "under" if day["signal"] in (BUY, HOLD) else "over"
    parts = [f"{FACTORS[n].label} {word} {score:.0f} (it was {day[f'score_{n}']:.0f})" for n, score in options.items()]
    return f"{text} Any one of these alone would have changed it: {', '.join(parts)}."
