# Conviction

An explainable five-factor trading decision system for US stocks, tested on ten years of daily AAPL data.
You can replay any past decision, see exactly why it was made, and then reveal what happened next.

Built for the Dumroo Hackathon 2026, Problem 1. Historical data and simulated trades only.

**The honest result:** in the sealed 2025-26 test the strategy made **+0.83%** with a **2.25%** worst drawdown. It did
not beat holding the same average amount of stock (+3.18%) or Treasury bills (+8.02%). The risk rules worked. The
five factors did not show useful timing skill. One-page summary ([PDF](docs/ONE_PAGER.pdf), [text](docs/ONE_PAGER.md)),
[full report](docs/BACKTEST_REPORT.md).

## Set up

You need Python 3.12. The market data is included, so everything below works offline after installation.

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS or Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

| Command | What it does |
|---|---|
| `streamlit run dashboard.py` | Opens the dashboard at http://localhost:8501 |
| `python -m pytest` | Runs all tests, in about half a minute |
| `python -m conviction backtest` | Prints results for the current settings, next to the frozen ones if you changed anything |
| `python -m conviction final` | Recomputes the sealed test and checks that it reproduces the saved result |
| `python -m conviction report` | Rebuilds the report and the CSV ledgers in `results/` |
| `python -m conviction fetch` | Downloads the data again. Optional, needs the network |

Fetching again replaces the cached data. Yahoo can revise history, and any change to the AAPL file breaks the match
with the frozen strategy, so the test period hides itself. Keep the included files to reproduce the results.

## Change something

Every setting is in [config/strategy.yaml](config/strategy.yaml): weights, thresholds, lookbacks, risk, costs and
target. Edit it, then run `python -m conviction backtest`.

## Where things are

```
config/strategy.yaml   every setting
conviction/            the system: data, factors, scoring, decision, risk, engine, metrics, research, report
app/, dashboard.py     the dashboard
tests/                 automated tests
data/                  cached prices and PROVENANCE.json
results/               the freeze record, the sealed result, the decision and trade ledgers
docs/                  report, one-pager, architecture, AI log, demo script, interview guide, checklist
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the pieces fit together.
