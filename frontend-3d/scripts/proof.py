"""Offline exports for /proof. Run with the repository's Python environment. Writes only data/proof.json."""
import sys
import json
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))

from conviction import data
from conviction.config import load_config
from conviction.research import scramble_future, run_with_leak, LEAKS
from conviction.metrics import summarize

cfg = load_config()
bars = data.load(cfg.symbol, until=cfg.periods["validation"][1])
cutoffs = ["2021-06-30", "2019-04-15", "2020-03-16", "2022-09-13", "2024-06-11"]
fields = ["conviction", "signal", "order"]
runs = {mode: run_with_leak(bars, cfg, mode) for mode in LEAKS.values()}

def capture(table, day):
    row = table.loc[day]
    return [round(float(row.conviction), 3), row.signal, row.order]

def export(date):
    i = bars.index.get_loc(date)
    simulated = [scramble_future(bars, bars.index[i], step) for step in (0.5, -0.5)]
    prices = [source.close.iloc[i-75:i+76].round(2).tolist() for source in [bars, *simulated]]
    examples = []
    for mode, run in runs.items():
        # Mirror research.decisions_that_saw_the_future, retaining all three
        # trajectories so the interface can display exactly what changed.
        orig = run.daily.loc[:date, fields]
        variants = [run_with_leak(other, cfg, mode).daily.loc[:date, fields] for other in simulated]
        changed = set()
        for new in variants:
            altered = ~((orig == new) | (orig.isna() & new.isna())).all(axis=1)
            changed.update(orig.index[altered])
        assert changed == ({bars.index[i]} if mode else set())
        metrics = summarize(run, *cfg.periods["development"])
        examples.append(dict(mode=mode or "clean", count=len(orig), changed=len(changed),
            rows=[capture(df, date) for df in [orig, *variants]],
            pct=round(float(metrics["total_return"])*100, 2)))
    return dict(date=date, labels=bars.index[i-75:i+76].strftime("%Y-%m-%d").tolist(), prices=prices, examples=examples)

output = [export(date) for date in cutoffs]
assert output[0]["examples"][0]["count"] == 1131
(ROOT / "data" / "proof.json").write_text(json.dumps(output, separators=(",",":"), allow_nan=False), encoding="utf-8")
print(output[0]["examples"])
