# Architecture

```mermaid
flowchart LR
  CSV[data/*.csv] --> V[validation] --> F[factors: 5 raw readings]
  Y[strategy.yaml] --> F
  F --> S[scoring: 0-100 and conviction]
  S --> D[decision: signal]
  D --> E[engine: orders and fills]
  R[risk: size, stop, breaker] --> E
  P[portfolio: cash and shares] --> E
  E --> L[daily ledger and trades]
  L --> M[metrics] --> RP[report]
  L --> UI[Python dashboard]
  L --> X[JSON export] --> W3[3D website]
  L --> C[controls: random timing and planted edges] --> RP
  L --> W[retrospective: why it came out this way]
  SEAL[seal: how far may we look?] --> RP
  SEAL --> UI
```

| File in `conviction/` | One job |
|---|---|
| `config.py` | Load and check `strategy.yaml`. Bad values and misspelled overrides are errors |
| `data.py` | Download once, then read the cached files. `until=` hides later rows |
| `validation.py` | Refuse impossible bars, count unusual ones, never fill gaps |
| `factors.py` | The five raw readings, with their reasons and plain-English wording |
| `scoring.py` | Turn readings into 0-100 scores and the weighted average |
| `decision.py` | Score and position to BUY, SELL, HOLD or STAY OUT, and the written reason |
| `risk.py` | ATR, position size, stop cooldown, drawdown breaker |
| `portfolio.py` | Cash and shares. Refuses to borrow or go short |
| `engine.py` | The daily loop: open, stop, close, decide |
| `metrics.py` | Performance figures for any period |
| `benchmarks.py` | Buy and hold, Treasury bills, moving-average rule, matched exposure |
| `research.py` | Ablation, robustness, regimes, walk-forward, other stocks, gap and risk stress, the look-ahead check |
| `controls.py` | Placebo, planted-edge and nine-stock experiments ([protocol](CONTROLS_PROTOCOL.md)), and the later correction |
| `retrospective.py` | Explain the finished test: time in the market, missed rises, each trade ([result](RETROSPECTIVE.md)). Changes nothing |
| `counterfactual.py` | What would have changed a decision |
| `live.py` | The separate live experiment. Not part of the entry. Writes nothing |
| `seal.py` | Freeze the strategy and guard the test period |
| `report.py` | Write the report and ledgers from computed values |

## The formulas

For closing price `C`, volume `V` and log returns `r`:

| Factor | Raw reading |
|---|---|
| Trend | `ln(SMA50 / SMA200)` |
| Momentum | `ln(C[t] / C[t-20])` |
| Volume | `ln(mean v on up days / mean v on down days)`, 50 days |
| Volatility | `ln(stdev(r, 252) / stdev(r, 20))` |
| Rejection Pressure | `sum(w * v * a) / sum(w * v)`, 20 days |

- `v` is volume divided by the median of the previous 20 days, capped at 3
- `a = (lower wick - upper wick) / (high - low)`, and 0 on a day with no range
- `w = 0.5 ^ (age / 5)`, so a day counts half as much after five sessions

Every score is `100 * Phi(raw / RMS(raw, 252 days))`, where `Phi` is the normal distribution function and `RMS` is the
root mean square. Dividing by the RMS, and not subtracting a mean, keeps zero neutral: a stock that always rises keeps a
high trend score. The conviction score is the weighted average, so each factor adds `weight * (score - 50)` points to 50.

## One session in the engine

1. **Open.** Pay dividends on shares held overnight. Fill yesterday's order at the open, plus slippage.
2. **During the day.** If the low touches the stop, sell at the stop, or at the open if price gapped through it.
3. **Close.** Value the account, check the breaker, compute the signal, and place an order for the next open.

Priority: stop, then breaker, then sell signal, then entry blocks, then buy signal.

A **signal** is an opinion at the close. An **order** is what the risk rules allow. A BUY signal during the five-session
cooldown after a stop is recorded with no order and the reason it was blocked.

**Size** is the smallest of: risk budget (0.5% of equity / stop distance), 25% of equity, and available cash. It is
checked again at the fill, because an overnight gap can change it.

**Breaker.** At a closing equity 10% below its peak, sell at the next open and block entries for 21 sessions. The peak then
restarts from current equity. Repeated trips can therefore add up to more than 10%.

**Target.** Reaching the monthly target changes nothing. Stopping early would cut the few large wins that pay for the
many small losses.

## The 3D website

- [`frontend-3d/`](../frontend-3d/README.md) is a separate Next.js, React and Three.js app. It contains no trading logic.
- `scripts/archive.py` exports the published ledger, trades and tables. `scripts/proof.py` runs the look-ahead check for five dates with the engine's
  own functions, on development and validation data only.
- Every page is a static file, so the live site needs no Python and no Node server. It is published separately from the Python dashboard.

## The live experiment (not part of the entry)

- It is off unless `CONVICTION_LIVE=1`. Without it, the dashboard does not load this code or use the network.
- It uses the same scoring and engine code as the backtest. It refuses to run if the settings, code or data differ from the freeze.
- The account starts in cash at the last sealed close, so its first order can only fill on a later price.
- While a market is open, today's bar is unfinished. The page shows what the decision would be "if the day closed now" and
  marks it as not final. Daily bars keep one decision a day: live prices do not make this an intraday system.
- Prices come from Yahoo's free feed, which can be delayed, revised or unavailable. If it fails, the page says so and keeps the last
  prices it had. Nothing is saved: the account is recalculated from Yahoo's history each time.

## Why there is no look-ahead

- Every indicator uses trailing windows only, and orders fill on the next session.
- A test replaces all data after a date with nonsense and requires every earlier decision to be identical. It uses two false
  futures, one that jumps and one that crashes. With only one, a bug that peeks at tomorrow's direction escapes about half the time.
- The tests also plant two look-ahead bugs and require the check to catch both.
- `tests/test_ledger_audit.py` rechecks every published fill, stop and profit against the raw prices, without importing the engine.
- `seal.py` ties the test period to hashes of the settings, the strategy code and the data. If any of them changes, the
  dashboard and command line stop at the end of validation.

The seal prevents accidents. It cannot stop someone who edits the code to get around it.
