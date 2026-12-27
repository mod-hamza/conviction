"""Typed, validated configuration loaded from config/strategy.yaml."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "strategy.yaml"
FACTOR_NAMES = ("trend", "momentum", "volume", "volatility", "rejection")
PERIOD_NAMES = ("development", "validation", "test")


@dataclass(frozen=True)
class Decision:
    entry_threshold: float
    exit_threshold: float


@dataclass(frozen=True)
class Risk:
    risk_per_trade: float
    atr_lookback: int
    stop_atr_multiple: float
    max_position: float
    max_drawdown: float
    breaker_pause_sessions: int
    stop_cooldown_sessions: int


@dataclass(frozen=True)
class Costs:
    commission_bps: float
    slippage_bps: float
    stop_slippage_bps: float


@dataclass(frozen=True)
class Config:
    raw: dict[str, Any]
    symbol: str
    starting_capital: float
    periods: dict[str, tuple[pd.Timestamp, pd.Timestamp]]
    factors: dict[str, dict[str, float]]
    normalization: dict[str, float]
    decision: Decision
    risk: Risk
    costs: Costs
    monthly_target: float

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Config":
        config = cls(
            raw=raw,
            symbol=raw["instrument"]["symbol"],
            starting_capital=float(raw["instrument"]["starting_capital"]),
            periods={k: (pd.Timestamp(a), pd.Timestamp(b)) for k, (a, b) in raw["periods"].items()},
            factors=raw["factors"],
            normalization=raw["normalization"],
            decision=Decision(**raw["decision"]),
            risk=Risk(**raw["risk"]),
            costs=Costs(**raw["costs"]),
            monthly_target=float(raw["targets"]["monthly_profit"]),
        )
        config._check()
        return config

    def _check(self) -> None:
        def require(ok: bool, message: str) -> None:
            if not ok:
                raise ValueError(f"config: {message}")

        d, r, c = self.decision, self.risk, self.costs
        require(set(self.factors) == set(FACTOR_NAMES), f"factors must be exactly {FACTOR_NAMES}")
        require(all(w >= 0 for w in self.weights_raw.values()), "weights must not be negative")
        require(sum(self.weights_raw.values()) > 0, "at least one factor needs a positive weight")
        require(0 <= d.exit_threshold < d.entry_threshold <= 100, "need 0 <= exit < entry <= 100")
        require(self.starting_capital > 0, "starting_capital must be positive")
        require(0 < r.risk_per_trade < 1 and 0 < r.max_drawdown < 1, "risk fractions must be between 0 and 1")
        require(0 < r.max_position <= 1, "max_position must be in (0, 1]: leverage is not supported")
        require(r.stop_atr_multiple > 0 and r.atr_lookback >= 1, "stop distance must be positive")
        require(min(c.commission_bps, c.slippage_bps, c.stop_slippage_bps) >= 0, "costs must not be negative")
        dates = [day for name in PERIOD_NAMES for day in self.periods[name]]
        require(dates == sorted(set(dates)), "periods must be in order and must not overlap")

    @property
    def weights_raw(self) -> dict[str, float]:
        return {name: float(self.factors[name]["weight"]) for name in FACTOR_NAMES}

    @property
    def weights(self) -> dict[str, float]:
        """Weights as fractions that sum to 1."""
        total = sum(self.weights_raw.values())
        return {name: w / total for name, w in self.weights_raw.items()}

    @property
    def fingerprint(self) -> str:
        """Hash of every setting; the sealed test is tied to this value."""
        return hashlib.sha256(json.dumps(self.raw, sort_keys=True, default=str).encode()).hexdigest()[:16]

    def override(self, **changes: Any) -> "Config":
        """Copy with changes, e.g. cfg.override(**{"decision.entry_threshold": 65})."""
        raw = copy.deepcopy(self.raw)
        for path, value in changes.items():
            *parents, key = path.split(".")
            node = raw
            for parent in parents:
                node = node[parent]
            if key not in node:
                raise KeyError(f"unknown setting: {path}")
            node[key] = value
        return Config.from_dict(raw)

    def without(self, factor: str) -> "Config":
        return self.override(**{f"factors.{factor}.weight": 0})


def load_config(path: Path = CONFIG_PATH) -> Config:
    return Config.from_dict(yaml.safe_load(path.read_text(encoding="utf-8")))
