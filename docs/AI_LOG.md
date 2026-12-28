# AI development log

I used AI assistance for initial brainstorming and independent technical review, with Claude Code as my primary development assistant. I directed
the product experience, requested the interactive simulation, guided the creative direction of the demo and requested additional technical audits and
improvements throughout development.

**Who did what.** AI proposed the initial design (the stock, factor themes, first weights and starting risk rules). Claude Code challenged it, wrote the
code, tests, documents, dashboard and demo film, and ran the backtests. The technical errors below were found by AI reviews and automated tests, not by me
personally. The demo voice is AI-generated.

No language model takes part in a trading decision. The strategy is fixed arithmetic.

## Decisions that mattered

### 1. Initial design and factor selection
- **AI proposed:** Apple, five factors (trend, momentum, volume, volatility, Rejection Pressure) with weights 25/20/15/20/20, and fixed risk rules.
- **Questionable:** the weights are judgement, and Apple is a winner chosen with hindsight.
- **Decision:** weights stayed fixed and were never optimised. Eight comparison stocks were chosen before any backtest.
- **Checked by:** measuring overlap. The highest rank correlation between two factors is 0.28. Equal weights gave a similar result (+23.67% against +22.69%).

### 2. Simplifying Rejection Pressure
- **AI proposed:** combining where the price closed, its recovery from the low, and the lower wick.
- **Wrong:** the first two are the same formula, and on falling days all three are equal. One measurement was counted three times.
- **Changed to:** lower wick minus upper wick, divided by the day's range.
- **Checked by:** rank correlation with 20-day return (-0.03) and Chaikin Money Flow (0.28). It is different, but we could not show that it helps. We kept it, because
  dropping it after seeing results would be choosing a winner.

### 3. Momentum lookback
- **Questionable:** momentum over 63 or 126 days mostly repeats trend (rank correlation 0.53 and 0.81).
- **Changed to:** 20 days (0.06). Returns were not looked at for this choice.

### 4. Entry and exit thresholds
- **AI proposed:** buy at 70, sell at 40.
- **Incomplete:** only 9 trades in six years, too few to study.
- **Changed to:** 60 and 50, chosen by number of trades with returns hidden. The 70/40 return had already been seen, so the choice was not perfectly blind.
- **Rejected:** retuning after the weak validation result. With 11 trades it would fit noise.

### 5. Backtesting and look-ahead detection
- **AI implemented:** a check that replaces all future prices and requires past decisions to stay the same.
- **Wrong:** it used one false future, so a bug that peeks at tomorrow's direction escaped when both moved the same way.
- **Changed to:** two false futures, one that jumps and one that crashes.
- **Checked by:** planting two bugs on purpose. The tests require both to be caught. Settings, code and data were frozen before the test period was opened.

### 6. Risk management and floating-point error
- **Wrong:** the drawdown breaker did not trip at exactly 10%, because 90 / 100 - 1 is slightly above -0.10 on a computer. Also, the first rule resumed
  trading only after the account recovered, which an account in cash cannot do.
- **Changed to:** comparing price levels, and a fixed 21-day pause with a new peak.
- **Checked by:** a unit test on the exact boundary, and a stress run at ten times the risk.

### 7. Benchmark corrections
- **Wrong:** an early script dropped the first day, which showed the benchmark at +4.9% instead of +4.6%. The first headline did not mention that Treasury bills beat us. Later
  text called matched exposure "the fair test of timing", although it pays no costs and uses hindsight.
- **Changed:** one shared benchmark function, bills in the headline, and matched exposure described as a strict yardstick.

### 8. Statistical power: overstated, then corrected
- **AI claimed:** the nine-stock test would notice a small planted edge (0.05) in 30% of draws, so "a strong edge is very unlikely". Other text said the timing was "no
  better than luck".
- **Wrong:** planted edges faced a lower bar than the placebo test uses, because their noise was drawn separately for each stock. And a high p-value does not prove that there is no edge.
- **Corrected:** 0.05 is noticed in 13% of draws (not 30%), 0.1 in 34% (not 66%), 0.2 in 94% (not 100%). The claim is now "no reliable evidence of an edge, and no proof that there is none".
- **Checked by:** repeating the same random draws, which matched the first counts exactly before correcting them. [Both versions are published](RETROSPECTIVE.md).

### 9. Competition mode
- **Questionable:** a live-price page was added as an experiment, but the brief asks for historical or simulated data.
- **Changed:** it is off by default and is not part of the entry. The dashboard uses only included data.
- **Checked by:** a test that the page is absent unless it is switched on.

### 10. Retrospective analysis
- **AI implemented:** an analysis of why the test fell short: idle cash, missed rises and late re-entries. It is labelled as made after the result.
- **Rejected:** changing the strategy because of it. That would be tuning on the test.
- **Checked by:** a test that the parts add up to the published profit.

### 11. Creative direction and Vic
- **My direction:** a more entertaining demo with a small character.
- **AI implemented:** the script, the character and the film, drawn in code. Every number in it comes from the results.
- **Changed:** the submitted version leaves out the scene about live prices.

### 12. Website
- **Questionable:** the homepage opened with a large +0.83% and no context, and the character from the film was missing.
- **Changed:** an introduction with Vic, shortcuts to Replay and Proof, and the result explained in a sentence.
- **Rejected at this point:** a separate landing page, and Vic on every page. In Replay his expression depends only on that day's decision, so it cannot give away the outcome.

### 13. The 3D website
- **My direction:** rebuild the website as a full 3D experience in which Vic moves around and reacts.
- **AI advised against it:** Claude Code thought a rewrite was too risky so close to the deadline and suggested a small 3D addition instead. I went ahead.
- **AI implemented:** a separate Next.js, React and Three.js app, written with a second AI coding assistant. It adapts Vic from the demo film. Claude Code
  deployed it and added it to this repository.
- **Kept safe:** the site only shows data exported from the Python engine. The strategy, the data and the sealed result did not change, and the Python dashboard still runs.
- **Checked by:** exporting the data again, which gave identical files, and browser tests of every page on desktop and phone sizes.

## Smaller mistakes that were caught

| Mistake | Caught by |
|---|---|
| Warm-up assumed to be 450 sessions. It is 503 | A test |
| The documents said prices were validated on loading, but only the tests did it | Searching for every caller |
| Cash earning nothing was compared with Treasury bills without saying so | Questioning the headline |
| Two tests failed after a settings change, which would have happened during a live demonstration | Practising that change |
| Factor explanations had lookback periods typed into the text | Code review |
