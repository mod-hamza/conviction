# Protocol for the control experiments

Written and committed before any of these experiments was run. The strategy was already frozen and its test result was
already known, so nothing here can change the strategy. These experiments only ask what that result means.

**Statistic.** Timing gain: the strategy's total return minus the return of holding its own average exposure every day.
The backtest report already used this comparison.

## 1. Placebo: is the result better than luck?

Slide the conviction score along the calendar by a random number of sessions (at least 60, wrapping around) and trade
it with the same prices, sizing, stops and costs. The score keeps its shape but loses its link to the market. 1,000 draws on
AAPL over the full run, read separately for development, validation and the sealed test.

p = (1 + placebos at least as good as the real score) / (1 + draws). Below 0.05 counts as better than luck.

## 2. Each factor, on nine stocks

Our ablation has two weaknesses: 32 trades, and removing a factor changes how often the system trades. So instead of removing
a factor we slide only that factor's score, and average the timing gain over AAPL and the eight comparison stocks.
200 draws for each factor, development and validation data only. Within a draw every stock gets the same shift, because
the stocks move together.

With five factors tested, a factor counts as helping only if p is below 0.05 / 5 = 0.01.

## 3. Planted edge: could we have seen an edge at all?

Replace the score with an artificial one that has a known rank correlation (0 to 0.5) with the next 20 days' return. This
deliberately uses the future. It has the same distribution of values as the real score. 200 draws at each strength.

An edge counts as detected when the timing gain is above the 95th percentile of the draws with strength 0. Reported for the
two-year test, for the ten-year run, and for nine stocks over eight years.

## What would invalidate the experiments

- If a strength of 0.5 is detected in fewer than 80% of ten-year draws, the engine or the statistic is broken.
- If strength 0 has a median timing gain far from zero, the comparison is biased.

Whatever comes out is reported, including if it makes the strategy look worse.

## Amendment: the whole score on nine stocks

Added after experiments 1 to 3 had been run and read, and before this one was run. Experiment 3 showed that nine stocks are
the only setting with real power to notice an edge, yet experiment 1 used AAPL alone. So we also slide the whole conviction
score on all nine stocks, with the same 200 shifts as experiment 2 and the same statistic. Development and validation data
only. Below 0.05 counts as better than luck.

## Correction, 28 December 2026

Added after all results were known. Everything above is unchanged, and so is `results/controls.json`.

A review found that experiment 3 does not match the placebo test on nine stocks. The planted noise was drawn separately for each stock, but
the placebo slides all nine together. So "detected" used a lower bar than the placebo test does, and the power was overstated. `recheck_power`
in `controls.py` repeats the same draws, confirms the published counts, and counts again with the bar of the placebo test. Both
versions are in the [retrospective](RETROSPECTIVE.md), section 8. No p-value changes.
