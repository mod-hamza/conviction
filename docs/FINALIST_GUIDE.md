# Finalist guide (15-minute call)

Start with [TEACH_ME.md](TEACH_ME.md). Practise the exercises once before the call.

## Two rules for the call

- **Say what you know, and say when you do not.** "AI wrote that function. I can show you what it does and how it is tested" is a good
  answer. Pretending is the only bad one.
- **Never say "we proved it is luck" or "it works".** Say "we have no reliable evidence of an edge, and the test is too small to rule one out."

## The one-minute explanation

"Every evening the system scores Apple from 0 to 100 using five factors. At 60 it buys the next morning, at 50 it sells. It risks half a
percent of the account on each trade. I froze the rules and then ran them on two years they had never been run on. It made
0.83%, and holding the same average amount of Apple made 3.18%. That is seven finished trades, so it does not settle whether the timing is any
good. What I can show you is that the test is honest, and you can try to break it on the Proof page."

Following one day through the code: `factors.py` measures, `scoring.py` puts everything on one scale, `decision.py` forms an opinion,
`risk.py` decides how much, `engine.py` trades at the next open, and `seal.py` decides how far we may look.

# Five live changes

All five were run in a separate copy, and these are the real outputs. "Dev" is 2017-22, "val" is 2023-24.

**Before:** activate the environment (see the README) and open the project folder.
**After each one:** undo and check with these two commands. The second must print the saved result without an error.

```
git checkout -- config conviction
python -m conviction final
```

After any change, the test-period column disappears. That is the seal working, so say so: "the test is hidden because this is no longer the frozen strategy."

## 1. Entry level 60 to 65

- **File:** `config/strategy.yaml`, under `decision:`. Change `entry_threshold: 60` to `entry_threshold: 65`
- **Run:** `python -m conviction backtest`

| | Dev before | Dev after | Val before | Val after |
|---|---:|---:|---:|---:|
| Trades | 21 | 14 | 11 | 5 |
| Return | 21.63% | 23.25% | 0.87% | 1.23% |
| Win rate | 47.6% | 64.3% | 36.4% | 40.0% |
| Worst drawdown | -4.57% | -3.45% | -3.41% | -2.64% |

**Say:** "It is pickier, so there are fewer trades. The result looks better, but I would not switch. It rests on fewer trades, and choosing it now, after
seeing the numbers, is how people overfit."

## 2. Stop distance 2 to 3 ATR

- **File:** `config/strategy.yaml`, under `risk:`. Change `stop_atr_multiple: 2.0` to `3.0`
- **Run:** `python -m conviction backtest`

| | Dev before | Dev after | Val before | Val after |
|---|---:|---:|---:|---:|
| Stop exits | 8 | 5 | 5 | 3 |
| Return | 21.63% | 14.07% | 0.87% | 0.49% |
| Worst drawdown | -4.57% | -2.10% | -3.41% | -2.59% |
| Average exposure | 8.8% | 6.0% | 6.4% | 4.5% |

**Say:** "The stop is further away, so fewer trades hit it. But the planned loss stays at half a percent, so a wider stop must mean fewer shares. Smaller
positions earn less and fall less."

## 3. Switch off Rejection Pressure

- **File:** `config/strategy.yaml`, under `factors:`. Change `rejection:  {weight: 20` to `{weight: 0`
- **Run:** `python -m conviction backtest`

| | Dev before | Dev after | Val before | Val after |
|---|---:|---:|---:|---:|
| Trades | 21 | 15 | 11 | 8 |
| Return | 21.63% | 23.15% | 0.87% | 1.39% |
| Sharpe | 1.15 | 1.17 | 0.21 | 0.29 |

**Say:** "The other four weights rescale to 100% by themselves. The result is slightly better without my own factor. I have no evidence that it helps, and I report
that. The difference is small enough to be chance."

## 4. Ten times the slippage

- **File:** `config/strategy.yaml`, under `costs:`. Change `slippage_bps: 5` to `slippage_bps: 50` (not the line with `stop_`)
- **Run:** `python -m conviction backtest`

| | Dev before | Dev after | Val before | Val after |
|---|---:|---:|---:|---:|
| Costs | $520 | $3,100 | $273 | $1,533 |
| Return | 21.63% | 18.40% | 0.87% | 0.87% |
| Trades | 21 | 23 | 11 | 12 |

**Say:** "It trades rarely, so costs are not what decides the result. The trade count moves because prices paid also move the stops. Validation
is unchanged only by coincidence: one stop triggered earlier, which made room for an extra trade, and that one won."

## 5. A code change: a new reason to block a purchase

"Do not buy while the account is 2% or more below its peak."

- **File:** `conviction/risk.py`, at the end of `entry_block()`. Add the two marked lines:

```python
        if session < self._cooldown_until:
            return "stop cooldown"
        if self.drawdown <= -0.02:                  # new
            return "account 2% below its peak"      # new
        return ""
```

- **Run:** `python -m conviction backtest`. The code changed, not the settings, so only your version is printed.

| | Dev | Val |
|---|---:|---:|
| Trades | 1 | 0 |
| Return | 5.49% | 0.00% |

**Say:** "It made one trade and then stopped for good. After a 2% fall it may not buy, and an account in cash cannot climb back, so it stays blocked.
That is exactly why our real breaker uses a fixed 21-day pause and then restarts the peak. The first draft of the rules had this flaw."

- **Then run** `python -m pytest tests/test_engine.py`. One test, `test_accounting_identity`, fails because it expects more trades than this rule allows. The
  tests noticed that trading had almost stopped. Undo the change.

# 25 questions

## The decision system

**1. Why these five factors?**
Each answers a different question: direction, recent push, participation, calm, and buying of dips. We checked that they overlap little. The highest rank
correlation between any two is 0.28.

**2. Where do the weights come from?**
Judgement, before testing. AI proposed them in the first design. Nothing was optimised. Equal weights gave almost the same result, +23.67% against +22.69%
over development and validation, so the exact weights are not what matters.

**3. What is Rejection Pressure, and is it new?**
Average lower wick minus upper wick, weighted by volume and recency. Candlestick traders have long looked at single wicks. Our version turns them into a
20-day measure. The theme came from AI brainstorming, and the formula was rebuilt after a review showed that the first version measured one thing three times. I do not claim that nobody has ever tried it. It is not a copy of Chaikin Money Flow: their rank correlation is 0.28.

**4. Why buy at 60 and sell at 50?**
The original 70/40 gave 9 trades in six years. We compared pairs by number of trades with returns hidden. But we had already seen the 70/40 return, so it is not a perfectly
clean choice.

**5. Isn't momentum the same as trend?**
With a 63 or 126-day lookback, mostly yes: the correlation was 0.53 and 0.81. We chose 20 days, where it was 0.06.

## Backtest and statistics

**6. You lost to Treasury bills. Why submit this?**
The task was to design a system and test it honestly. Our cash earns nothing in the simulation, and 92% of the account was cash. With interest the return would be 8.29%, against
8.02% for bills. That is almost all interest, so I do not present it as a win.

**7. So your strategy is just luck?**
I cannot say that either. 68% of randomly timed versions did at least as well, so I have no reliable evidence of skill. But seven trades cannot show that there
is none.

**8. What does p = 0.68 mean?**
If timing did not matter, results this good or better would be common, about 68% of the time. It is not a 68% chance that the strategy is luck. That is the most common mistake.

**9. Is sliding the score a valid placebo?**
It keeps the score's shape and breaks its link to prices, which is what I want. It assumes that Apple behaves in a similar way over time, which is not quite true. And
1,000 slides of one history are not 1,000 independent histories. I would treat p as a rough guide.

**10. How strong an edge could you have detected?**
On two years of one stock, almost none: even a huge planted edge was missed about two times in three. On nine stocks, a correlation of 0.2 was noticed 94% of the time, 0.1 only
34%, and 0.05 only 13%. Realistic edges are at the small end.

**11. Those numbers used to be higher. Why?**
Our first count gave 100%, 66% and 30%. The planted edges had to pass a lower bar than the placebo test uses, because the noise was drawn separately for each stock while the real
stocks move together. A later AI review found it. We kept the original file and published the correction.

**12. Nine stocks: is that nine independent tests?**
No. All are large US survivors that move together, and Apple is one of them. It is more information than one stock, and much less than nine.

**13. You tested many things. Did you correct for that?**
For the five factors, yes: each needs p below 0.01. Not for the four period tests on Apple. None of them passes even without a correction. Missing the bar is not proof that a factor is
useless.

**14. Is matched exposure a fair benchmark?**
It is fair about market risk and strict about everything else. It pays no costs and knows the average in advance. Randomly timed versions of our strategy also fell short of it, by
1.5% in the middle case.

**15. Development made 21.6%. Why did it fade?**
Three large trends made about three quarters of that profit. In development we owned most of Apple's rise. Later we were mostly out while it rose. That is what overfitting looks like, and it is
also what lucky trends look like. I cannot tell which.

**16. Why did you miss the 2025-26 rally?**
Mostly small positions: 7.7% of the account on average. And timing: Apple rose 6.5% while we held it and 30.6% while we did not. Six times out of seven we bought back higher than
we had sold. This was worked out after the test.

**17. What if you remove your best trade?**
The test goes from +$1,017 to -$2,107. But without the first trade it would be +$3,072. One trade in either direction changes the sign, which is why I call it inconclusive.

**18. How do you know there is no look-ahead?**
Orders fill the next day. A test replaces the future with nonsense and requires every past decision to stay the same. You can plant a bug on the Proof page and see it caught.

**19. Was the test really unseen?**
The code did not compute it before the freeze, and the git history and hashes support that. But we knew that Apple had done well, and AI models may know recent prices from training. So it was sealed
in code and not a perfect blind test.

## Risk

**20. Is the maximum loss really 0.5%?**
That is the plan, not a guarantee. A price can jump over the stop. The worst trade lost 1.18% of the account. The size cap limits the damage.

**21. Your drawdown was only 2.25%. Good risk management?**
Partly. Mostly it is small because the positions were small. The rules did what they should: losses stayed near the plan, except for gaps. In the stress test at ten times the risk,
the drawdown reached 17.3% although the breaker is set at 10%.

## AI and the process

**22. How much of this did AI do?**
Most of the technical work. I used AI for brainstorming and independent technical review, with Claude Code as my main development assistant. AI proposed the first design, and Claude
Code wrote the code, tests and documents and ran the backtests. I directed the product experience and the creative side of the demo, asked for the interactive simulation, and asked for the
audits that found several of the errors. I did not find those errors myself. I have studied the system so that I can explain it and change it.

**23. What did AI get wrong?**
Three examples. Rounding stopped the breaker from tripping at exactly 10%. The look-ahead check could miss one kind of bug half of the time. And the power figures were too high.
Tests or a second review caught them. The [AI log](AI_LOG.md) has the full list.

**24. What did you reject?**
Retuning after the weak validation. Dropping my own factor after it did not help. Making the strategy better after the test. And in the final review, fixing the entry timing that the
retrospective points to. All of these would have used the answers to change the questions.

**25. What would you do next?**
Run the same frozen rules on a broad list of stocks that includes companies that failed. That gives hundreds of trades, which is what it takes to judge a small edge. I would write down the test
before running it.

## If something goes wrong

| Problem | Do this |
|---|---|
| "refusing to open the test period" | Something still differs from the frozen version. Run `git checkout -- config conviction data` |
| The dashboard shows old numbers after a code change | Stop it with Ctrl+C and start it again. Settings changes only need a refresh |
| A command is not found | Activate the environment first |
| You do not know the answer | "I do not know. I would check it like this", and open the file |
