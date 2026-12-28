"""Command line: python -m conviction {fetch,backtest,freeze,final,controls,report,retrospective}"""

from __future__ import annotations

import argparse
import json

import pandas as pd

from . import data, seal
from .config import Config, load_config
from .engine import Result
from .metrics import summarize

SHOWN = {
    "total_return": "{:.2%}", "cagr": "{:.2%}", "max_drawdown": "{:.2%}", "sharpe": "{:.2f}", "win_rate": "{:.1%}",
    "trades": "{:.0f}", "stops": "{:.0f}", "costs": "${:,.0f}", "average_exposure": "{:.1%}", "target_rate": "{:.1%}",
}


def _summary(result: Result) -> pd.DataFrame:
    """Key metrics for each period this result covers."""
    last = result.daily.index[-1]
    rows = {name: summarize(result, *span) for name, span in result.config.periods.items() if span[0] <= last}
    return pd.DataFrame({name: {k: f.format(m[k]) for k, f in SHOWN.items()} for name, m in rows.items()})


def backtest(cfg: Config) -> None:
    """Show the current settings and, if they were changed, the frozen settings next to them."""
    table = _summary(seal.run_visible(cfg))
    frozen = seal.frozen_config()
    if frozen is None or frozen.fingerprint == cfg.fingerprint:
        print(table.to_string())
        return
    before = _summary(seal.run_visible(frozen))[list(table.columns)]
    print("Settings differ from the frozen strategy, so the test period is hidden.\n")
    print(pd.concat({"frozen": before, "yours": table}, axis=1).swaplevel(axis=1)[list(table.columns)].to_string())


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m conviction", description=__doc__)
    parser.add_argument("command", choices=["fetch", "backtest", "freeze", "final", "controls", "report", "retrospective"])
    command = parser.parse_args().command
    cfg = load_config()
    if command == "fetch":
        data.fetch([cfg.symbol, *data.PEERS, data.TBILL])
    elif command == "backtest":
        backtest(cfg)
    elif command == "freeze":
        print("Frozen:", json.dumps({k: v for k, v in seal.freeze(cfg).items() if k != "settings"}, indent=2))
    elif command == "final":
        print(json.dumps(seal.run_final(cfg), indent=2))
    elif command == "controls":
        from .controls import save_controls
        luck = save_controls(cfg)["luck"]
        print("Wrote results/controls.json.", ", ".join(f"{k}: p = {v['p']:.3f}" for k, v in luck.items()))
    elif command == "report":
        from .report import write_report
        print("Wrote", write_report(cfg))
    elif command == "retrospective":
        from .retrospective import write_retrospective
        print("Wrote", write_retrospective(cfg))


if __name__ == "__main__":
    main()
