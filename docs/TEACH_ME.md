# Teach me: the whole project from zero

For someone who has never traded. Read it once in order, then use the [word list](#13-word-list) and the
[finalist guide](FINALIST_GUIDE.md) to practise. Every number comes from the files in `results/`.

**If you remember only four sentences:**

1. Conviction scores Apple from 0 to 100 every evening using five factors, buys at 60, sells at 50, and writes down why.
2. It limits each trade to a planned loss of half a percent, and it was tested on two years it had never been run on.
3. In that test it made +0.83%, less than holding the same average amount of Apple (+3.18%).
4. Seven finished trades are too few to say whether the timing has any skill, so we say "no reliable evidence of an edge",
   not "it works" and not "it is proved useless".

## 1. The basics

A **stock** is a small piece of a company. One piece is a **share**. If you buy one Apple share at $228 and sell it at $279, you made $51.
You can only lose what you put in, as long as you do not borrow.

Each trading day is stored as one **bar** with five numbers. This is Apple on 26 August 2025:

| Open | High | Low | Close | Volume |
|---:|---:|---:|---:|---:|
| 226.87 | 229.49 | 224.69 | 229.31 | 54,575,100 |

*Open* is the first price of the day, *close* the last, *high* and *low* the extremes, and *volume* is how many shares changed hands.
That is all the system ever sees. It reads no news and knows nothing about iPhones.

A **backtest** pretends to live through old days one at a time, decides with only what was known then, and adds up the pretend money.
Think of a driving simulator: nobody can crash, but it only teaches you something if it does not show you the road ahead.

A **factor** is one measurable reason to buy or not to buy.

## 2. The system in one picture

```mermaid
flowchart TD
  A["Raw data<br/>Apple's daily open, high, low, close, volume"] --> B["Check the data<br/>validation.py"]
  B --> C["Measure five factors<br/>factors.py"]
  C --> D["Put each on a 0 to 100 scale<br/>scoring.py"]
  D --> E["Weighted average = conviction<br/>scoring.py"]
  E --> F{"Decide at the close<br/>decision.py"}
  F -->|"own nothing, 60 or more"| G["BUY"]
  F -->|"own shares, 50 or less"| H["SELL"]
  F -->|"otherwise"| I["HOLD or STAY OUT"]
  G --> J["How many shares? Is buying allowed?<br/>risk.py"]
  J --> K["Trade at the next open, with costs<br/>engine.py, portfolio.py"]
  H --> K
  K --> L["Watch the stop every day<br/>engine.py"]
  L --> M["Write the ledger<br/>results/*.csv"]
  M --> N["Report, dashboard, experiments"]
  S["Seal: hides 2025-26 unless settings,<br/>code and data are exactly the frozen ones<br/>seal.py"] -.-> N
  Y["Every setting<br/>config/strategy.yaml"] -.-> C
  Y -.-> F
  Y -.-> J
```

## 3. The five factors

Think of five friends who each look at one thing, and vote.

| Factor | Weight | The question | Everyday picture |
|---|---:|---|---|
| Trend strength | 25% | Is the 50-day average price above the 200-day average? | The tide |
| Momentum | 20% | Is the price higher than 20 trading days ago? | The current wave |
| Volume confirmation | 15% | Are the rising days busier than the falling days? | Is the restaurant full, or did one person clap? |
| Volatility regime | 20% | Is the market calmer than usual? | Driving in clear weather or in fog |
| Rejection Pressure | 20% | When the price dips during the day, does it get bought back? | Pushing a ball under water |

Rejection Pressure is our own. On a daily bar, the part below both open and close is the **lower wick**: the price went
there and came back. The part above is the **upper wick**. We take lower minus upper, divide by the day's range, and average 20 days.
Recent and busy days count more. On 26 August 2025: lower wick 226.87 - 224.69 = 2.18, upper wick 229.49 - 229.31 = 0.18, range 4.80,
so that day counts (2.18 - 0.18) / 4.80 = +0.42. Dips were bought.

## 4. From measurements to one score

The five measurements have different units, so we cannot average them directly. We ask of each: *how big is this compared with its own
typical size over the past year?*

- 50 means neutral
- 84 means one typical-sized reading in favour
- 16 means one typical-sized reading against

Then we take the weighted average. That is the **conviction** score. Each factor's **points** are its weight times its distance from 50.
A factor at 80 with weight 20% adds 0.20 x 30 = 6 points.

The weights were chosen by judgement before testing. They are not the product of an optimiser.

## 5. The decision

| You own | Score | Decision |
|---|---|---|
| Nothing | 60 or more | BUY at the next open |
| Nothing | below 60 | STAY OUT |
| Shares | 50 or less | SELL at the next open |
| Shares | above 50 | HOLD |

Why is there a gap between 60 and 50? With one line, a score wobbling between 59 and 61 would buy and sell every day and pay costs each time.
A thermostat uses the same trick.

Why the *next* open? The score needs the closing price, and once you know the close, the market has shut. Trading at that same close would be
using information you could not have acted on.

## 6. Risk rules

The score says *whether*. The risk rules say *how much*, and when to give up.

- **Stop loss.** A price at which we sell no matter what the score says. It sits 2 ATR below the purchase. **ATR** (average true range) is how far
  Apple normally moves in a day. If it moves $5 a day, a stop $1 away would be hit by ordinary noise.
- **Position size.** Decide how much you are willing to lose first, then work out the shares: shares = (0.5% of the account) / (distance to
  the stop). A jumpier stock gets fewer shares.
- **Size cap.** Never more than 25% of the account in the position when buying.
- **Drawdown breaker.** **Drawdown** is how far the account is below its highest point. At 10% down, sell and take 21 trading days off.
- **Cooldown.** After a stop, no new purchase for five trading days.

**R** measures results in units of planned risk. Planned to lose $600 and lost $600: -1R. Made $1,800: +3R.

A stop is not a guarantee. If Apple closes at $230 and opens at $220 after bad news, a stop at $225 sells at about $220. This is a
**gap**. Our worst trade lost 2.39R this way. That was 1.18% of the account instead of the planned 0.5%.

## 7. A real winning trade, start to finish

**1. Raw data.** The bar in section 1, plus about two years of earlier bars.

**2. Scores at the close of 26 August 2025.**

| Factor | What it measured | Score | Weight x (score - 50) | Points |
|---|---|---:|---|---:|
| Trend | 50-day average 3.4% **below** the 200-day average | 35.1 | 0.25 x -14.9 | -3.7 |
| Momentum | Price 8.5% above 20 days ago | 88.8 | 0.20 x 38.8 | +7.8 |
| Volume | Rising days clearly busier than falling days | 88.4 | 0.15 x 38.4 | +5.8 |
| Volatility | Slightly calmer than usual | 55.1 | 0.20 x 5.1 | +1.0 |
| Rejection | Dips bought slightly more than rallies sold | 53.1 | 0.20 x 3.1 | +0.6 |
| **Conviction** | | **61.5** | | **50 + 11.5** |

**3. Decision.** We owned nothing and 61.5 is at least 60: BUY.

**4. Size.** The account was worth $120,053.57.

- Money at risk: 0.5% x 120,053.57 = $600.27
- Stop distance: 2 x ATR = 2 x 4.8971 = $9.79 a share
- Shares: 600.27 / 9.7942 = 61.29, rounded down to **61**
- Planned loss: 61 x 9.7942 = $597.45

**5. Execution, 27 August 2025.** Apple opened at $228.61. We assume we pay slightly more, 0.05%, which is **slippage**: $228.72. The stop is
228.72 - 9.79 = $218.93. The position cost about $13,950, or 12% of the account. The rest stayed in cash.

**6. Holding.** For 171 trading days the score stayed above 50 and the price stayed above the stop. Two dividends added $31.72.

**7. Exit.** At the close of 1 May 2026 the score was 48.5. Momentum was still strong (+8.7 points), but Rejection Pressure had fallen to 4 out
of 100 (-9.1 points): rallies were being sold. SELL. The next open was $279.66, and after slippage we got $279.52.

**8. Result.**

| | |
|---|---:|
| Price gain: 61 x (279.52 - 228.72) | +$3,098.55 |
| Dividends | +$31.72 |
| Commission, both ways | -$6.20 |
| **Profit** | **+$3,124.07** |
| In R: 3,124.07 / 597.45 | **+5.23R** |

Sixteen days later we bought Apple back at $298.33, 6.7% above where we had sold. A winning trade can still have a costly exit.

## 8. A real losing trade, start to finish

**1. Scores at the close of 30 November 2026.** Apple closed at $354.00.

| Factor | What it measured | Score | Points |
|---|---|---:|---:|
| Trend | 50-day average 12.6% above the 200-day average | 87.7 | +9.4 |
| Momentum | Price 2.7% above 20 days ago | 65.7 | +3.1 |
| Volume | Rising days slightly quieter than falling days | 22.6 | -4.1 |
| Volatility | A little rougher than usual | 38.9 | -2.2 |
| Rejection | Dips were being bought | 80.1 | +6.0 |
| **Conviction** | | **62.2** | **+12.2** |

**2. Decision.** BUY.

**3. Size.** 0.5% x $124,313.92 = $621.57. Stop distance 2 x 7.5857 = $15.17. 621.57 / 15.1714 = 40.97, so **40 shares** and a planned loss of $606.86.

**4. Execution, 1 December 2026.** Open $350.99, plus slippage: bought at $351.17. Stop at $335.99.

**5. What happened.** Apple drifted down. On 11 December the score was still 64.0, so the decision was HOLD. This is why the stop exists: it does not wait
for the score to change its mind. On 14 December the price fell to $331.28 during the day and passed through the stop.

**6. Exit.** Stops sell into falling prices, so we assume a worse price, 0.10% below the stop: $335.66.

**7. Result.**

| | |
|---|---:|
| Price loss: 40 x (335.66 - 351.17) | -$620.30 |
| Commission | -$5.49 |
| **Loss** | **-$625.79** |
| In R: -625.79 / 606.86 | **-1.03R** |

It lost what it planned to lose, plus costs. That evening the score was 62.0, which would mean BUY, but the five-day cooldown blocked it. The ledger
records both the opinion and the block.

**The pair together** shows how such a system hopes to work: many losses of about 1R, paid for by a few large wins. In the test there were not enough large wins.

## 9. Testing without fooling yourself

Imagine a student who sees the exam paper while studying. A perfect mark then says nothing. So we split time in three:

| Part | Years | Used for |
|---|---|---|
| Development | 2017-2022 | Building and choosing settings |
| Validation | 2023-2024 | A first check. It was weak, and we changed nothing |
| Test | 2025-2026 | One sealed exam, opened after everything was frozen |

- **Overfitting** is memorising the past instead of learning from it. Try 1,000 rules and one will look brilliant by accident.
- **Look-ahead** is a bug that lets a decision use tomorrow's data. Our check replaces all prices after a date with nonsense. If an earlier decision
  changes, it was peeking. The Proof page lets anyone run this and plant such a bug.
- **The seal** takes a fingerprint (a **hash**) of settings, code and data. Change one character and the test period disappears.

Honest limits of the seal: we knew that Apple had done well, and the AI tools that proposed the rules may have learned about 2025-26 from their
training data. The code did not see the test. We cannot say the same about everyone's memory.

## 10. Compared with what?

+0.83% means nothing alone.

| Alternative over the test | Return | What it tells you |
|---|---:|---|
| Buy and hold | +39.56% | Everything in Apple. Much more reward and much more risk: it fell 30.65% on the way |
| Same average exposure | +3.18% | We had 7.7% of the account in Apple on average. This holds 7.7% every day. The difference is timing |
| Treasury bills | +8.02% | Lending to the US government, almost no risk |
| Conviction | +0.83% | |

Our idle cash earns nothing in the simulation. If it had earned the Treasury bill rate, our return would be +8.29%, almost all of it interest.

**Matched exposure is a strict comparison.** It pays no costs and knows our average in advance. Randomly timed versions of our own strategy
also fell short of it, typically by 1.5%.

**Why did we fall short?** While we held Apple it rose 6.5%. While we were out it rose 30.6%. Six of the seven times we sold, we bought back at a higher
price. The full story is in the [retrospective](RETROSPECTIVE.md).

## 11. The statistics, in plain English

**Sample size.** Flip a coin seven times and get two heads. Is the coin unfair? You cannot tell. We have seven finished trades and two wins. The
**95% interval** for the true win rate is 8% to 64%. That range is the honest answer.

**Sharpe ratio.** Return divided by bumpiness. Above 1 is usually considered good. Ours is 0.19 in the test, with a **standard error** of
0.72. A standard error is the usual size of the mistake caused by a small sample. 0.19 give or take 0.72 includes zero and it includes 0.9.

**Placebo test.** In medicine, a drug must beat a sugar pill. We made 1,000 sugar pills: the same scores, moved to the wrong dates. 68% did at least as
well as the real one in the test.

**p-value.** The share of placebos that did as well or better, so 0.68 here. A small p (below 0.05) would mean "random timing rarely does this well".

> **The trap.** A large p does **not** prove that we have no skill. It says that our result is common among random versions. If you search a dark
> room with a weak torch and see no cat, you have not proved there is no cat.

**Power** is how good the torch is. We planted fake edges of known size and counted how often the backtest noticed them. The two-year test
usually missed even a huge one. On nine stocks a planted correlation of 0.2 was noticed 94% of the time, 0.1 only 34%, and 0.05 only 13%. So we have
evidence against a large, steady edge of that kind, and almost none about a small one.

**Correlation** runs from -1 to +1 and says how closely two things move together. Even 0.05 can be valuable to a professional who makes thousands of
independent bets. **Rank correlation** compares orderings, so one extreme day cannot dominate.

**Multiple comparisons.** Test five factors at the 5% level and there is about a 23% chance that at least one passes by accident. So each must pass a stricter
line: 5% / 5 = 1%. None did. That means no reliable evidence that a factor helps. It does not mean each factor is proved useless.

**Survivorship bias.** Our nine stocks are all large companies that still exist. Studying only survivors makes everything look healthier.

**Ablation.** Remove one part and see what changes, like leaving one ingredient out of a recipe.

## 12. Why we decided what we decided

| Decision | Why | What it cost us |
|---|---|---|
| One stock, Apple | The brief asks for one product and one market. Clean data, easy to explain | It is a winner chosen with hindsight |
| Daily bars | Free, reliable, one decision a day | Cannot see what happens within a day |
| Five fixed weights | Easy to explain and hard to overfit | Probably not the best weights |
| Buy at 60, sell at 50 | 70/40 gave 9 trades in six years. We picked 60/50 by number of trades, without looking at returns | We had already seen the 70/40 return |
| Trade at the next open | You cannot act on a close you have only just learned | None. It is a matter of honesty |
| Risk 0.5% a trade | Small enough that ten full losses in a row cost about 5% | Small positions, so small gains |
| Stop at 2 ATR | Outside ordinary daily noise | Some stops are still hit just before a recovery |
| No borrowing, no shorting | Losses stay limited | Cannot profit from falls |
| 1% monthly target, never chased | The brief asks for a target. Taking extra risk to reach it would be gambling | Met in only 1 of 24 test months |
| Freeze before the test | Otherwise the test would be practice | We cannot fix what we learned |
| Kept Rejection Pressure although it did not help | Dropping it after seeing results would be choosing the answer | A factor with no shown benefit |
| Kept the weak result | It is the true one | It does not look impressive |

## 13. Word list

| Word | Meaning |
|---|---|
| ATR | Average true range: how far the price usually moves in a day, including overnight |
| Backtest | Running rules on old data as if living through it |
| Basis point (bp) | One hundredth of a percent. 5 bps of $10,000 is $5 |
| Benchmark | What you compare yourself with |
| Bonferroni | Dividing the 5% limit by the number of tests, to allow for multiple comparisons |
| CAGR | Yearly growth rate that gives the same total |
| Commission | Fee for trading. We assume 2 bps |
| Conviction | Our 0-100 score |
| Correlation | How closely two things move together, from -1 to +1 |
| Dividend | Cash a company pays per share |
| Drawdown | Fall from the highest point so far. $110 down to $99 is 10% |
| Edge | A real, repeatable advantage |
| Equity | Total value of the account: cash plus shares |
| Expectancy | Average profit per trade |
| Exposure | Share of the account that is in the stock |
| Gap | A jump between one close and the next open |
| Hash | A fingerprint of a file. Any change gives a different one |
| Leverage | Trading with borrowed money. We use none |
| Long / short | Profiting from a rise / from a fall. We only go long |
| Look-ahead | Using information from the future by mistake |
| Moving average | Average price of the last N days |
| Overfitting | Rules that fit the past's accidents |
| p-value | How often random versions do at least as well |
| Placebo | A version that should have no effect, for comparison |
| Power | How likely a test is to notice an effect that is really there |
| Profit factor | Total won divided by total lost |
| R | Result divided by planned risk |
| Regime | A period with its own character, such as calm or rising |
| RMS | Root mean square: a typical size that ignores plus or minus |
| Robustness | Whether results survive small changes in settings |
| Sharpe ratio | Return divided by volatility |
| Slippage | Getting a slightly worse price than expected |
| Sortino ratio | Like Sharpe, but counts only downward bumps |
| Split | One share becomes several. We use prices adjusted for it |
| Standard error | Typical size of the mistake caused by a small sample |
| Stop loss | A price at which we sell automatically |
| Survivorship bias | Studying only those that lasted |
| Treasury bill | A short loan to the US government |
| Volatility | How much returns bounce around |
| Walk-forward | Re-choosing a setting each year from earlier years only |
| Warm-up | Early data needed before an average exists. Ours is 503 trading days |
| Win rate | Share of trades that made money |

## 14. Check yourself

Answer aloud, then look.

1. Why do we not trade at the same close that produced the score? *(Section 5)*
2. ATR is $6 and the account is $100,000. How many shares? *(500 / 12 = 41.67, so 41)*
3. A stop is at $200. The stock closes at $205 and opens at $190. What do we get? *(About $190, minus 0.10%)*
4. p = 0.68. Have we proved that there is no skill? *(No. Section 11)*
5. Why is +0.83% compared with +3.18% and not only with +39.56%? *(Section 10)*
