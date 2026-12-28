"""Export a self-contained, read-only snapshot of the published research."""
import csv
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parent

def read(name):
    with (src/'results'/name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))

names = ['trend', 'momentum', 'volume', 'volatility', 'rejection']
days = []
for row in read('decision_ledger.csv'):
    days.append({
        'date':row['date'], 'signal':row['signal'], 'order':row['order'],
        'reason':row['reason'].partition(': ')[2], 'event':row['event'],
        'scores':[float(row['score_'+n]) for n in names],
        **{k:float(row[k]) if row[k] else None for k in
        ('open','high','low','close','conviction','shares','planned_risk','planned_stop','stop_price','equity')},
    })

trades = read('trades.csv')
for row in trades:
    for k,v in row.items():
        if not k.endswith('_date') and k!='exit_reason':
            row[k] = float(v)

report = (src/'docs/BACKTEST_REPORT.md').read_text(encoding='utf-8')
tables=[list(map(str.strip,line.strip('|').split('|'))) for line in report.splitlines() if line.startswith('|')]
ablation=[row for row in tables if row[0]=='full' or row[0].startswith('without ')]
assert len(ablation)==12
benchmarks=[row for row in tables if row[0] in ['Conviction','Same average exposure','Moving-average rule','Treasury bills','Buy and hold']][-5:]
assert benchmarks[0][1]=='+0.83%' and benchmarks[1][1]=='+3.18%'
metrics=json.loads((src/'results/final.json').read_text(encoding='utf-8'))['metrics']
assert len([t for t in trades if t['exit_date']>='2025'])==metrics['trades']
print(len(days),len(trades),benchmarks)
dest=root/'public'/'archive.json'
dest.write_text(json.dumps(dict(days=days,trades=trades,ablation=[ablation[:6],ablation[6:]],benchmarks=benchmarks,metrics=metrics),separators=(',',':')),encoding='utf-8')
