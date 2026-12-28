# Conviction

An explainable five-factor trading decision system for US stocks, tested on ten years of daily AAPL data.
You can replay any past decision, see exactly why it was made, and then reveal what happened next.

Built for the Dumroo Hackathon 2026, Problem 1. The entry uses historical daily prices and simulated trades only: one market (US stocks),
one stock (AAPL), no broker and no real money.

**The honest result:** in the sealed 2025-26 test the strategy made **+0.83%** with a **2.25%** worst drawdown. It did
not beat holding the same average amount of stock (+3.18%), and 68% of 1,000 randomly timed versions did at least as well. So we have
**no reliable evidence that its timing has an edge**. We have not proved that it has none either: seven closed trades cannot show that. One-page summary ([PDF](docs/ONE_PAGER.pdf), [text](docs/ONE_PAGER.md)),
[full report](docs/BACKTEST_REPORT.md), and [why it fell short](docs/RETROSPECTIVE.md), worked out after the test.

**New to trading?** [docs/TEACH_ME.md](docs/TEACH_ME.md) explains everything from zero, with one real winning trade and one real losing trade.

**Try to catch it cheating.** The Proof page replaces every price after a date you choose and checks that no earlier decision
changes. Then you can plant a look-ahead bug and watch the check find it. The same page compares the result with random timing and shows which
strengths of edge our backtest could have noticed.

**Open it now:** <https://conviction.itshamza.me>, an interactive 3D story with a research lab and a look-ahead test.

## Two parts

| Part | What it does | Where |
|---|---|---|
| Python research engine | Computes everything: factors, decisions, risk, the backtest and every published number. It has its own Streamlit dashboard, which reruns real backtests when you change a setting | `conviction/`, `dashboard.py` ([online](https://conviction.169-58-66-146.sslip.io)) |
| 3D website | Presents the results in the browser with Next.js, React and Three.js. It shows data exported from the engine and calculates no trades itself | [`frontend-3d/`](frontend-3d/README.md) ([online](https://conviction.itshamza.me)) |

If you change the strategy, look at the Python dashboard. The website keeps showing the frozen results until its data is exported again.

**Watch the demo (75 seconds):** [demo/conviction_demo_competition.mp4](demo/conviction_demo_competition.mp4), or online at <https://conviction.itshamza.me/video>

## Set up

You need Python 3.12. The market data is included, so everything in the entry works offline after installation.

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

To run the 3D website you need Node 22.12 or newer. It opens at http://127.0.0.1:3210:

```bash
cd frontend-3d
npm ci
npm run build
npm start
```

## Run

| Command | What it does |
|---|---|
| `streamlit run dashboard.py` | Opens the dashboard at http://localhost:8501 |
| `python -m pytest` | Runs all tests, in about a minute |
| `python -m conviction backtest` | Prints results for the current settings, next to the frozen ones if you changed anything |
| `python -m conviction final` | Recomputes the sealed test and checks that it reproduces the saved result |
| `python -m conviction retrospective` | Rebuilds the retrospective. It reads the finished backtest and changes nothing |
| `python -m conviction controls` | Repeats the random-timing and planted-edge experiments: about 24,000 backtests, five minutes on eight cores |
| `python -m conviction report` | Rebuilds the report and the CSV ledgers in `results/` |
| `python -m conviction fetch` | Downloads the data again. Optional, needs the network |

Fetching again replaces the cached data. Yahoo can revise history, and any change to the AAPL file breaks the match
with the frozen strategy, so the test period hides itself. Keep the included files to reproduce the results.

## Change something

Every setting is in [config/strategy.yaml](config/strategy.yaml): weights, thresholds, lookbacks, risk, costs and
target. Edit it, then run `python -m conviction backtest`.

## Not part of the entry: the live experiment

After the backtest was finished we also ran the frozen strategy on new prices with a simulated account. It is kept apart from the competition
entry and is off by default. No official result uses it. To see it, set a variable before starting the dashboard:

```powershell
$env:CONVICTION_LIVE = "1"; streamlit run dashboard.py
```

It adds a "Live experiment" page that reads Yahoo's free feed. It also offers Ethereum, which trades while New York is closed. A few days of
paper trading say nothing about performance.

## Where things are

```
config/strategy.yaml   every setting
conviction/            the system: data, factors, scoring, decision, risk, engine, metrics, research, controls, retrospective, report, live
app/, dashboard.py     the Python dashboard
frontend-3d/           the 3D website, with its own README, data and browser tests
tests/                 automated tests
data/                  cached prices and PROVENANCE.json
results/               the freeze record, the sealed result, the experiments and their correction, the decision and trade ledgers
demo/                  demo video (`_competition` is the submitted cut) and its voiceover script
static/vic/            Vic, rendered from the demo film's own model
deploy/                Dockerfile and the script that tests and deploys each push
docs/                  one-pager, report, retrospective, beginner's guide, architecture, experiment protocol, AI log, demo script,
                       finalist guide, checklist
```

## Deployment

The two parts are published separately. For the Python dashboard, the server checks this repository every two minutes. A new commit on `main` is built into an image, and the build runs all the tests
and reproduces the sealed result. If anything fails, the old version stays online. See [deploy/cd.sh](deploy/cd.sh).

The 3D website is a set of static files in its own container, updated by hand ([steps](frontend-3d/README.md#publish)). The automatic deployment never
touches it, and a [test](tests/test_deploy.py) checks that.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the pieces fit together.
