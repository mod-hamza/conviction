# Conviction

An explainable five-factor trading decision system for US stocks, tested on ten years of daily AAPL data.
You can replay any past decision, see exactly why it was made, and then reveal what happened next.

Built for the Dumroo Hackathon 2026, Problem 1. Real prices and simulated trades only, with no broker.

**The honest result:** in the sealed 2025-26 test the strategy made **+0.83%** with a **2.25%** worst drawdown. It did
not beat holding the same average amount of stock (+3.18%). 68% of 1,000 randomly timed versions did at least as well, so
the timing was no better than luck. The risk rules worked. One-page summary ([PDF](docs/ONE_PAGER.pdf), [text](docs/ONE_PAGER.md)),
[full report](docs/BACKTEST_REPORT.md).

**Try to catch it cheating.** The Proof page replaces every price after a date you choose and checks that no earlier decision
changes. Then you can plant a look-ahead bug and watch the check find it. The same page shows the luck test and which
strengths of edge our backtest could have noticed.

**Watch it live.** The Live page runs the frozen strategy on prices that arrive after the test ended, with a paper account that
started in cash at the 24 December 2026 close. It refreshes every 30 seconds. While New York is closed, choose ETH-USD to see it
move. The live account is too new to say anything about performance.

**Open it now:** <https://conviction.itshamza.me>

**Watch the demo (78 seconds):** [demo/conviction_demo.mp4](demo/conviction_demo.mp4)

## Set up

You need Python 3.12. The market data is included, so everything except the Live page works offline after installation.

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
| `python -m pytest` | Runs all tests, in about a minute |
| `python -m conviction backtest` | Prints results for the current settings, next to the frozen ones if you changed anything |
| `python -m conviction final` | Recomputes the sealed test and checks that it reproduces the saved result |
| `python -m conviction controls` | Repeats the luck and planted-edge experiments: about 24,000 backtests, five minutes on eight cores |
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
conviction/            the system: data, factors, scoring, decision, risk, engine, metrics, research, controls, live, report
app/, dashboard.py     the dashboard
tests/                 automated tests
data/                  cached prices and PROVENANCE.json
results/               the freeze record, the sealed result, the luck experiments, the decision and trade ledgers
demo/                  demo video and its voiceover script
deploy/                Dockerfile and the script that tests and deploys each push
docs/                  report, one-pager, architecture, experiment protocol, AI log, demo script, interview guide, checklist
```

## Deployment

The server checks this repository every two minutes. A new commit on `main` is built into an image, and the build runs all the tests
and reproduces the sealed result. If anything fails, the old version stays online. See [deploy/cd.sh](deploy/cd.sh).

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the pieces fit together.
