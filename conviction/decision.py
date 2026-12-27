"""Decision logic: conviction score + position state -> signal, plus the written reason.

A *signal* is the opinion at the close. An *order* is what the risk rules allow us to do about
it at the next open. The two are recorded separately.
"""

from __future__ import annotations

import math

import pandas as pd

from .config import Config, Decision
from .factors import FACTORS
from .scoring import contributions

BUY, SELL, HOLD, STAY_OUT = "BUY", "SELL", "HOLD", "STAY OUT"
ENTER, EXIT, NO_ORDER = "ENTER", "EXIT", "NONE"


def signal(conviction: float, invested: bool, rules: Decision) -> str:
    """The gap between the two thresholds stops the system flipping in and out on small moves."""
    if math.isnan(conviction):
        return HOLD if invested else STAY_OUT
    if invested:
        return SELL if conviction <= rules.exit_threshold else HOLD
    return BUY if conviction >= rules.entry_threshold else STAY_OUT


def explain(day: pd.Series, cfg: Config) -> str:
    """Deterministic explanation built only from values recorded at that day's close."""
    if math.isnan(day["conviction"]):
        return f"{day['signal']}: the indicators do not have enough history yet."
    rules = cfg.decision
    score = f"conviction is {day['conviction']:.1f}"
    opening = {
        BUY: f"BUY: {score}, at or above the entry level of {rules.entry_threshold:g}.",
        SELL: f"SELL: {score}, at or below the exit level of {rules.exit_threshold:g}.",
        HOLD: f"HOLD: {score}, still above the exit level of {rules.exit_threshold:g}.",
        STAY_OUT: f"STAY OUT: {score}, below the entry level of {rules.entry_threshold:g}.",
    }[day["signal"]]

    parts = contributions(day, cfg)
    ranked = sorted((name for name in parts if cfg.weights[name] > 0), key=parts.get)
    sentences = [opening]
    for name, word in ((ranked[-1], "Strongest support"), (ranked[0], "Biggest drag")):
        if (parts[name] > 0) == (word == "Strongest support") and parts[name] != 0:
            reading = FACTORS[name].reading(day[f"raw_{name}"], cfg.factors[name])
            sentences.append(f"{word}: {FACTORS[name].label} ({parts[name]:+.1f} points), because {reading}.")

    if day["event"] == "BREAKER":
        sentences.append(f"The drawdown breaker tripped at {day['drawdown']:.1%} from the equity peak: "
                         "any position is sold at the next open and new entries are paused.")
    elif day["event"].startswith("STOP"):
        sentences.append("The stop loss closed the position during this session.")
    if day["blocked_by"]:
        sentences.append(f"No order was placed because of: {day['blocked_by']}.")
    if day["order"] == ENTER:
        sentences.append(f"Order: buy {day['planned_shares']:,.0f} shares at the next open, limited by the "
                         f"{day['size_limit']}, planning to lose at most about ${day['planned_risk']:,.0f}.")
    return " ".join(sentences)
