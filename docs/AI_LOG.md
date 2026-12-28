# AI and research log

Claude Code recorded the build as it progressed. Codex later reviewed the project conversation and local results and added the opening and closing notes. The build spanned 27–28 December 2026. Times are UTC.

## 1. Planning before implementation (retrospective)

Hamza supplied the competition brief and asked Codex for a direction and a Claude Code prompt. Codex proposed Conviction, AAPL, the five factor themes and initial weights, the starting risk rules, Decision Replay and factor comparisons. Hamza passed that AI-assisted brief to Claude Code. He also asked how to document AI assistance without publishing a transcript.

## What AI was used for

- Reviewing the original written plan and pointing out its weaknesses
- Writing the Python code, tests, dashboard and documents
- Running backtests and drafting the interpretation
- An overnight review after Hamza asked Claude to audit and improve the build. Claude added the luck experiments and redesigned the dashboard.

Claude made the technical revisions below during implementation. Hamza's later requests included live paper testing, public access and a character-led demo. He also supplied the voiceover.

## What AI got wrong, and how it was caught

| Mistake | How it was caught | Fix |
|---|---|---|
| The drawdown breaker did not trip at exactly 10%, because `90 / 100 - 1` is slightly above -0.10 in floating point | A unit test on the exact boundary | Compare equity with a price level instead of a ratio |
| It assumed 450 sessions of warm-up. The true figure is 503, set by the volatility factor | A test on where scores begin | Corrected the test. The data already started early enough |
| Two test scenarios were wrong: one price bar touched its own stop, and one compared different share counts | The tests failed | Corrected the scenarios |
| An early script dropped the first day from the benchmark curves, which made matched exposure look like +4.9% in validation instead of +4.6% | The report code gave a different number | The shared benchmark code now always includes the starting value |
| The first report headline did not mention that Treasury bills beat the strategy | Reading the report critically | Added to the headline |
| Factor explanations had lookback periods written into the text, so they would have been wrong after a settings change | Code review before the first run | The text now reads the settings |
| Two dashboard pages showed different drawdowns with no explanation | Looking at the running pages | Added labels: one is measured from the account peak, the other from the period peak |
| The architecture document said prices are validated before use. Only the tests called the validator | Searching for every caller during the audit | Loading prices now validates them |
| The look-ahead check used one false future. A bug that peeks at tomorrow's direction escaped when the false price happened to move the same way as the real one | Planting that bug and seeing "0 changed" | Two false futures, one up and one down. Planted bugs are now part of the tests |
| We compared a strategy whose cash earns nothing with Treasury bills, which is harsh on the strategy | Questioning our own headline | Both versions are shown. With interest the test return is +8.29% against +8.02% |
| The experiment protocol tested the whole score on AAPL only, where the test is too weak to see much | Reading the planted-edge result | An amendment, committed before it was run |
| The redesign removed the only heading from the Overview page | The page checker waited for a heading that never came | Heading restored |
| A replay caption claimed nothing later had been sent to the page, but the jump menu lists later dates | Reviewing the wording | It now says that no later price has been sent |

## What was changed or rejected

| Original proposal | Decision | Evidence |
|---|---|---|
| Build Rejection Pressure from close location, recovery from the low and lower wick | Changed to lower wick minus upper wick | The first two are the same formula, and on down days all three are equal |
| Momentum alongside trend | 20-day lookback chosen over 63 and 126 | Rank correlation with trend: 0.06, 0.53 and 0.81. Returns were not looked at |
| Signed volume | Average volume on up days against down days | Signed volume mostly counts up days, which is momentum again |
| Buy at 70, sell at 40 | Changed to 60 and 50 | See step 3 below |
| Resume trading when the drawdown recovers | Changed to a fixed pause and a new peak | An account in cash cannot recover |
| Dividend-adjusted prices | Split-adjusted prices with cash dividends | Adjusted prices never traded |
| Retune after the weak validation result | Rejected | With 11 trades, tuning would fit noise |
| Drop the two factors that hurt in development | Rejected | It would be picking a winner from 21 trades |

## Order of the research

1. Chose the eight comparison stocks and downloaded the data.
2. Chose the momentum lookback on development data by overlap with trend only.
3. Ran development once at 70/40: 9 trades, +17.2%, Sharpe 0.74. That is too few trades for an ablation. We then compared
   twelve threshold pairs **by trade count, with returns hidden**. Exit 50 was chosen because 50 is the neutral
   score. With that exit, 60 was the only entry level tested (60, 65, 70) that gave at least 20 trades.
4. Ran development at 60/50, with ablation and nearby settings. No setting was changed afterwards.
5. Wrote the tests, and checked that they catch cheating by planting two look-ahead bugs in copies of the code. Both
   were caught.
6. Ran validation and the comparison stocks once. The result was weak. Nothing was changed.
7. Froze the settings, code and data at 16:02:19, and opened the test period at 16:02:29. The strategy has not
   changed since.

8. During the overnight review, wrote [the protocol](CONTROLS_PROTOCOL.md) for the luck experiments, committed it, and only then ran them. The
   test result was already known. The strategy, settings and prices were not touched, and their hashes still match the freeze.

9. After the documents were finished, the human asked for live data. The AI added the Live page. It reads new prices, never writes
   them, and gives the same score as the sealed backtest for 24 December (71.27).
10. The human asked for a public copy that updates on every push. The AI wrote the container and deployment script, and
   replaced the human's email address in the commit history with GitHub's private one. File contents and dates did not change.
11. The human wanted a more fun demo with a small character, and supplied an animation project as a guide to the method. The AI wrote the
   script, drew the film in code (Three.js) and made its music and sound effects. The human made the voiceover with an ElevenLabs AI voice. The
   dashboard screens in the film are captures of the real dashboard.

One caveat about step 3: the 70/40 result had been seen before the thresholds were changed.

## Post-build review by Codex

Hamza requested a second review and help understanding the result. Codex corrected the earlier attribution of the design to a human-only brief. All 113 tests passed locally. A fresh backtest reproduced the 0.83% test return and 2.25% maximum drawdown. The daily ledger showed a $1,017.07 increase in equity and the trade ledger showed two wins in seven closed trades. Positions crossed both test boundaries, so summing closed trades alone gives a different number.

Codex recommended keeping the competition demo focused on historical AAPL data and describing the timing results as inconclusive. These are review recommendations, not completed changes. No strategy parameters were changed during this review.

## Final review before submission (28 December 2026)

Hamza, a beginner in trading, asked for this pass after reading Codex's review, and used it to frame the request: historical AAPL focus, careful
statistical wording, a retrospective, a beginner's guide, interview practice and honest attribution. Hamza set one limit in particular: do not claim
that seven trades prove the strategy equals luck. Claude Code did the work below. The technical findings are Codex's or Claude Code's, as marked, and
not Hamza's.

| Change | Prompted by | What was done |
|---|---|---|
| Competition mode | Codex's review, Hamza's request | The dashboard shows historical AAPL only. The live experiment is off unless a setting turns it on |
| "No better than luck" removed | Codex's review, Hamza's request | README, report, dashboard, one-pager and guide now say "no reliable evidence of an edge", and that this is not proof of none |
| "A strong edge is very unlikely" removed | Claude Code, while auditing its own claims | The planted-edge counts were too generous. Noise was drawn separately for each stock, so the bar was lower than in the placebo test. Corrected for nine stocks: 0.05 from 30% to 13%, 0.1 from 66% to 34%, 0.2 from 100% to 94%. The first results are kept |
| "The fair test of timing" removed | Claude Code | Matched exposure is strict: random versions of our strategy also fell short of it |
| [Retrospective](RETROSPECTIVE.md) | Hamza's request | Computed from the finished ledger. Labelled as made after the test |
| Two tests failed after a settings change | Claude Code, while practising the live exercises | The tests for the live page depended on the frozen settings. A finalist would have seen them fail during the call. Fixed |
| One-pager and its PDF | Codex's correction, Hamza's request | They credited only Claude Code. They now name Codex's part in the design |

**Rejected in this pass**

- Changing the entry, exit, stop or size after the retrospective showed late re-entries. It would be tuning on the test.
- Trying a new version of Rejection Pressure, for the same reason.
- Overwriting the first planted-edge results with the corrected ones. Both are kept.
- Deleting the live experiment. It is separated instead.

None of Codex's recommendations was rejected. The demo video was not changed. It still says "Was he at least better than luck?" and "Now Vic is live", and
the [demo script](DEMO_SCRIPT.md) explains both. The strategy, its settings and the published results are unchanged, and their hashes still match the freeze.
