"""The seal on the test period.

`freeze` records exactly what was decided: settings, strategy code and data. The test period can
only be computed by `run_final`, and only while all three still match. Everything else in the
project asks `last_visible_date` how far it may look.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import data
from .config import Config
from .engine import Result, run
from .metrics import summarize

RESULTS_DIR = data.ROOT / "results"
STRATEGY_CODE = ("factors.py", "scoring.py", "decision.py", "risk.py", "portfolio.py", "engine.py")


def _frozen_path() -> Path:
    return RESULTS_DIR / "FROZEN.json"


def _final_path() -> Path:
    return RESULTS_DIR / "final.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def state(cfg: Config) -> dict[str, str]:
    """Fingerprints of everything that can change a trading decision."""
    code = "".join((Path(__file__).parent / name).read_text(encoding="utf-8") for name in STRATEGY_CODE)
    # Line endings are normalised so a Windows checkout gives the same hash as a Linux one.
    rows = data.csv_path(cfg.symbol).read_text(encoding="utf-8")
    return {"config": cfg.fingerprint, "code": hashlib.sha256(code.encode()).hexdigest()[:16],
            "data": hashlib.sha256(rows.encode()).hexdigest()[:16]}


def freeze(cfg: Config) -> dict:
    if _final_path().exists():
        raise RuntimeError("the final test has already been run; freezing again would defeat its purpose")
    record = {"frozen_at_utc": _now(), **state(cfg), "settings": cfg.raw}
    RESULTS_DIR.mkdir(exist_ok=True)
    _frozen_path().write_text(json.dumps(record, indent=2, default=str) + "\n", encoding="utf-8")
    return record


def frozen_config() -> Config | None:
    if not _frozen_path().exists():
        return None
    return Config.from_dict(json.loads(_frozen_path().read_text(encoding="utf-8"))["settings"])


def mismatches(cfg: Config) -> list[str]:
    """What differs from the frozen strategy; ["not frozen"] when there is none."""
    if not _frozen_path().exists():
        return ["not frozen"]
    frozen = json.loads(_frozen_path().read_text(encoding="utf-8"))
    return [key for key, value in state(cfg).items() if frozen[key] != value]


def is_official(cfg: Config) -> bool:
    """True only for the frozen strategy, after its final test has been run."""
    return _final_path().exists() and not mismatches(cfg)


def last_visible_date(cfg: Config) -> pd.Timestamp:
    return cfg.periods["test" if is_official(cfg) else "validation"][1]


def run_visible(cfg: Config) -> Result:
    """Backtest over every date this configuration is allowed to see."""
    return run(data.load(cfg.symbol, until=last_visible_date(cfg)), cfg)


def run_final(cfg: Config) -> dict:
    """Run the test period once. Later calls recompute it and must reproduce the saved numbers."""
    changed = mismatches(cfg)
    if changed:
        raise RuntimeError(f"refusing to open the test period: {', '.join(changed)}")
    result = run(data.load(cfg.symbol, until=cfg.periods["test"][1]), cfg)
    metrics = {k: float(v) for k, v in summarize(result, *cfg.periods["test"]).items()}
    if _final_path().exists():
        saved = json.loads(_final_path().read_text(encoding="utf-8"))
        same = all(abs(saved["metrics"][k] - v) < 1e-9 or v != v for k, v in metrics.items())
        if not same:
            raise RuntimeError("the final test did not reproduce the saved result")
        return saved
    record = {"first_run_at_utc": _now(), "config": cfg.fingerprint, "metrics": metrics}
    _final_path().write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return record
