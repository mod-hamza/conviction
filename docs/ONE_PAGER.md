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
below 0.01. **None does**. Rejection Pressure averages lower wick
minus upper wick, divided by the day's range, over 20 days. The idea came from candlestick "rejection wicks". It is not
momentum in disguise (rank correlation -0.03), but we could not show that it helps.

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

**What the test can and cannot say.** We have no reliable evidence of an edge, and no proof that there is none: seven trades are too
few. *Placebo:* of 1,000 copies with the score moved to other dates, 68% did at least as well. *Known dose:* we planted artificial edges to see what our
backtest notices. The two-year test missed even a huge one (0.5 correlation) 64% of the time. Nine stocks noticed 0.2 in 94% of draws, but 0.05 in only
13%, and our score showed no clear edge there (p = 0.40).

**Why it fell short (worked out after the test).** 92% of the account was cash. Apple rose 6.5% while we held it and 30.6% while we did not. After six of
seven sales we bought back higher. Without its best trade the test shows -1.7%.

**Limits.** AAPL is a winner picked with hindsight. The code sealed the test, but we knew roughly how AAPL had done, and AI models may know recent prices.
The placebo tests were designed later. The nine stocks are related survivors. A gap can beat a stop: the worst trade lost 1.18% of equity against 0.5% planned.

**Left out, and why.** Shorting, leverage and several stocks at once (too much to test well). News
and machine learning (hard to explain, easy to overfit). Interest on idle cash (with it the test return is +8.3% against +8.0% for Treasury bills).
Parameter search (it would fit noise). Live paper trading (a separate experiment, switched off here).

**AI log.** *Used for:* I used AI for brainstorming and independent technical review, with Claude Code as my main development assistant. AI proposed the
first design, and Claude Code wrote the code, tests, documents and demo and ran the backtests. I directed the product and the demo and asked for the
audits. *What it got wrong:* rounding stopped the breaker tripping at exactly 10%; the look-ahead check could miss one kind of bug half the time; it claimed
that a strong edge was "very unlikely", from detection rates that were too high (0.05 was given as 30%). *What was changed or rejected:* our factor first
counted one measurement three times; 70/40 thresholds gave only 9 trades in six years; retuning after the weak validation was rejected.
More in [AI_LOG.md](AI_LOG.md).
