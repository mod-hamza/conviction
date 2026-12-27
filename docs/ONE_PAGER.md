# Conviction on one page

**Design.** At each close, five factors are scored from 0 to 100, where 50 is neutral, and averaged into one
conviction score for AAPL. Buy at 60 or more, sell at 50 or less, otherwise hold or stay out. Orders fill at the next open.

| Factor | Weight | Why we chose it | Timing gain it added on nine stocks (p) |
|---|---:|---|---|
| Trend: 50-day against 200-day average | 25% | News is absorbed slowly | +0.57% (0.27) |
| Momentum: 20-day return | 20% | Recent winners attract buyers | +0.89% (0.24) |
| Volume on up days against down days | 15% | Heavy trading shows real interest | +0.35% (0.37) |
| Volatility: 20-day against one year | 20% | Calm markets are easier to trade | +1.67% (0.06) |
| **Rejection Pressure (our own)** | 20% | Repeated recovery from intraday selling may reveal patient buyers | **-0.18% (0.60)** |

Here p is the share of random versions that did as well. With five factors tested, one counts as helping only if p is
below 0.01. **None does.** Rejection Pressure averages lower wick
minus upper wick, divided by the day's range, over 20 days. The idea came from candlestick "rejection wicks". It
does measure something new: its rank correlation with 20-day return is -0.03, against 0.69 for Chaikin Money Flow. It just did not help.

**Risk.** Each trade plans to lose at most 0.5% of equity, with a stop 2 ATR below entry. A position is at most 25% of
equity, with no leverage or shorting. After a 10% drawdown the system sells and pauses for 21 sessions. The target is
1% a month, measured but never chased.

| After costs | Development 2017-22 | Validation 2023-24 | **Sealed test 2025-26** |
|---|---:|---:|---:|
| Return / same average exposure | +21.6% / +17.6% | +0.9% / +4.6% | **+0.8% / +3.2%** |
| Worst drawdown | -4.6% | -3.4% | **-2.3%** |
| Win rate (closed trades) | 48% (21) | 36% (11) | **29% (7)** |
| Months on target | 15 of 72 | 2 of 24 | **1 of 24** |
| Random timing that did as well | 12% | 88% | **68%** |

**Is it luck?** We borrowed two ideas from medical trials. *Placebo:* we traded 1,000 randomly shifted copies of our score, and 68%
did at least as well in the test. *Known dose:* we planted artificial edges to see what our backtest can notice. The two-year test
missed even a huge one (0.5 correlation) 64% of the time, so on its own it proves little. On nine stocks a 0.2 edge was found every
time, and our score showed none (p = 0.40). A strong edge is very unlikely. We would not trade this.

**Limits.** AAPL is a winner picked with hindsight. The code sealed the test, but we knew roughly how AAPL had done. We designed the
luck experiments after the test, though before running them. A weak edge could still exist. A gap can beat a stop: the
worst trade lost 1.18% of equity against 0.5% planned.

**Left out, and why.** Shorting, leverage and several stocks at once (more risk rules than we could test well). News
and machine learning (hard to explain, easy to overfit). Trailing stops (one more setting to tune). Interest on idle cash (with it
the test return is +8.3% against +8.0% for Treasury bills). Parameter search (it would have found luck).

**AI log.** We used Claude Code to challenge the plan, write the code, tests and documents, design the dashboard and run the backtests.
*What it got wrong:* rounding stopped the breaker tripping at exactly 10%; the documents said prices were validated on loading
when only the tests did it; its look-ahead check could miss one kind of bug half the time; the first headline left out Treasury bills.
*What was changed or rejected:* our factor first counted one measurement three times; 63-day momentum overlapped
with trend; 70/40 thresholds gave only 9 trades in six years; retuning after the weak validation was rejected. More in
[AI_LOG.md](AI_LOG.md).
