# Finalist call guide (15 minutes)

## Making a live change

Edit [config/strategy.yaml](../config/strategy.yaml), save, then run:

```
python -m conviction backtest
```

It prints the frozen results next to yours. The dashboard picks up the change when you refresh. The test period hides
itself, because the settings no longer match the frozen strategy. That is intended, so point it out.

Undo the edit afterwards. `python -m conviction final` should print the saved result without an error.

| Change | Line in `strategy.yaml` | What you should see (development, validation) |
|---|---|---|
| Factor weight | `trend: {weight: 25` to `40` | Return +21.6% to +22.8%, +0.9% to +0.1%. Weights rescale themselves |
| Entry level | `entry_threshold: 60` to `65` | Trades 21 to 14, 11 to 5 |
| Stop distance | `stop_atr_multiple: 2.0` to `3.0` | Drawdown -4.6% to -2.1%, return +21.6% to +14.1%. A wider stop means fewer shares for the same risk |
| Trading costs | `slippage_bps: 5` to `50` | Costs $520 to $3,100, return +21.6% to +18.4% |
| Switch off a factor | `rejection: {weight: 20` to `0` | Sharpe 1.15 to 1.17, 0.21 to 0.29 |
| Monthly target | `monthly_profit: 0.01` to `0.005` | Months on target 20.8% to 33.3%, 8.3% to 20.8%. No trade changes |
| Risk per trade | `risk_per_trade: 0.005` to `0.01` | Return +21.6% to +38.2%, drawdown -4.6% to -6.5% |

If they ask for a code change:

| Request | Where |
|---|---|
| Change a factor's formula | Its function in `conviction/factors.py`. Return a series where above 0 favours buying |
| Add a sell rule | `signal()` in `conviction/decision.py` |
| Block entries for a new reason | `RiskGate.entry_block()` in `conviction/risk.py`. Return the reason as text |
| Change how stops fill | Step 2 of the loop in `conviction/engine.py` |

Restart the dashboard after changing code. Run `python -m pytest` to show that nothing else broke.

## Explaining the code in two minutes

Follow one day through the system: `factors.py` measures, `scoring.py` puts everything on one scale, `decision.py` forms
an opinion, `risk.py` decides how much, and `engine.py` trades at the next open. `seal.py` decides how far we may look.

## Hard questions

**Your strategy lost to Treasury bills. Why submit it?**
The task was to design a system and test it honestly. The test says the timing has no proven value, and we can show
exactly how we know. Our idle cash earned nothing in the simulation, which explains part of the gap to bills. The fairer
comparison is matched exposure, and we lost that too.

**Development looked great. What happened?**
Three large AAPL trends (2017, 2019-20 and 2020-21) made about three quarters of the profit. Later periods had fewer of them. That
is what overfitting or luck looks like, and it is why we kept data back.

**Did your own factor work?**
No. It measures something the others do not, but on nine stocks its timing gain was -0.18% (p = 0.60). We kept it because
dropping it after seeing results would be cherry-picking.

**Is the result just luck?**
We cannot tell it apart from luck. We slid the score to random dates 1,000 times, and 68% of those did at least as well in the test.

**Then what did the sealed test prove?**
On its own, little. We planted artificial edges, and two years of one stock missed even a very strong one 64% of the time. On nine
stocks over eight years, a 0.2 correlation was found every time, and our score showed nothing (p = 0.40). So a strong edge is
very unlikely, and a weak one (0.05) is still possible: that test finds it only 30% of the time.

**Did you design those experiments after seeing the test?**
Yes, and we say so. The protocol was committed to git before they ran, and they cannot change the strategy.

**How do you know there is no look-ahead?**
Orders fill the next day, and a test scrambles the future and requires the past to stay identical. You can run it yourself on the
Proof page, and plant a bug to see it caught. Peeking one day ahead lifts development return only from 21.6% to 25.6%, so
the number alone would never have looked suspicious.

**Was the test really unseen?**
The code never computed it before the freeze. But we knew roughly how AAPL had done, so it is not a perfect blind test.

**Why change the thresholds from 70/40?**
They gave 9 trades in six years. We chose 60/50 by trade count, with returns hidden. We had already seen the 70/40 result,
and we say so in the AI log.

**Is the Live page real trading?**
No. Prices are real, the account is simulated, and there is no broker. It is the cleanest test we have, because the strategy was
frozen first. It needs years, not days, before its return means anything.

**Why AAPL?**
Clean, liquid data. It is also a winner chosen with hindsight, so we ran the same rules on eight other stocks. Counting
AAPL, they beat matched exposure on three of nine.

**Is the 10% limit real?**
It is a trigger. A gap can go through it, and in the fire drill drawdown reached 17.3%. At normal risk the worst was 4.6%.

**Why not stop trading once the monthly target is reached?**
A few large wins pay for many small losses. Cutting them short would lower the average result.

**What would you do next?**
Test the same rules on a broad list of stocks that includes delisted ones. That gives hundreds of trades, which is what we
need to judge a factor.
