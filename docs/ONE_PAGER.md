# Conviction on one page

**Design.** At each close, five factors are scored from 0 to 100, where 50 is neutral, and averaged into one
conviction score for AAPL. Buy at 60 or more, sell at 50 or less, otherwise hold or stay out. Orders fill at the next open.

| Factor | Weight | Why we chose it | Did it help? (Sharpe added: development, validation) |
|---|---:|---|---|
| Trend: 50-day against 200-day average | 25% | News is absorbed slowly | Mixed (+0.26, -0.66) |
| Momentum: 20-day return | 20% | Recent winners attract buyers | Yes, slightly (+0.25, +0.08) |
| Volume on up days against down days | 15% | Heavy trading shows real interest | Mixed (-0.15, +0.28) |
| Volatility: 20-day against one year | 20% | Calm markets are easier to trade | Mixed (+0.31, -0.19) |
| **Rejection Pressure (our own)** | 20% | Repeated recovery from intraday selling may reveal patient buyers | **No (-0.02, -0.08)** |

Rejection Pressure averages lower wick minus upper wick, divided by the day's range, over 20 days. Recent and
high-volume days count more. The idea came from candlestick "rejection wicks". Chaikin Money Flow asks where price
closed; this asks what was tried and refused. In development its rank correlation with 20-day return was -0.03, against
0.69 for Chaikin Money Flow, so it does measure something different. It just did not help.

**Risk.** Each trade plans to lose at most 0.5% of equity, with a stop 2 ATR below entry. A position is at most 25% of
equity, with no leverage or shorting. After a 10% drawdown the system sells and pauses for 21 sessions. The target is
1% a month, measured but never chased.

**Result** (after costs):

| | Development 2017-22 | Validation 2023-24 | **Sealed test 2025-26** |
|---|---:|---:|---:|
| Return / same average exposure | +21.6% / +17.6% | +0.9% / +4.6% | **+0.8% / +3.2%** |
| Worst drawdown | -4.6% | -3.4% | **-2.3%** |
| Win rate (closed trades) | 48% (21) | 36% (11) | **29% (7)** |
| Months on target | 15 of 72 | 2 of 24 | **1 of 24** |

The good development result did not carry over. The risk control worked, but the timing did not beat simply holding
the same amount of stock. We would not trade this.

**Limits.** AAPL is a winner picked with hindsight; on nine stocks the same rules beat matched exposure on three. There
are only 39 closed trades, so no factor verdict is firm. The code sealed the test, but we already knew roughly how
AAPL had done. A gap can beat a stop: the worst trade lost 1.18% of equity against 0.5% planned. The 1% target was
unrealistic, because even a full 25% position needs a 4% month from the stock.

**Left out, and why.** Short selling, leverage and several stocks at once (more risk rules than we could test well).
News and machine learning (hard to explain, easy to overfit on this few trades). Trailing stops (one more setting to
tune). Interest on idle cash (it would have flattered us). Parameter search (it would have found luck).

**AI log.** We used Claude Code to challenge the plan, write the code, tests and documents, and run the backtests.
*What it got wrong:* a rounding error stopped the breaker tripping at exactly 10%; it miscounted the indicator
warm-up; an early script skipped the benchmark's first day; the first report headline left out Treasury bills.
*What was changed or rejected:* the first version of our factor counted one measurement three times; 63-day momentum
overlapped with trend; the 70/40 thresholds gave only 9 trades in six years; retuning after the weak validation
result was rejected. Details are in [AI_LOG.md](AI_LOG.md).
