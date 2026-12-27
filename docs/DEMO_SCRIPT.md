# Demo script (about 2 minutes 45 seconds)

Before recording, run `streamlit run dashboard.py`, open every page once, and load the results on the Research
Report page's Evidence tab once. They are cached after that, so they appear at once during the demo.

| Time | Show | Say |
|---|---|---|
| 0:00 | Overview, sealed test | "Conviction scores AAPL from 0 to 100 every day using five factors, and writes down why. We kept two years sealed until the strategy was frozen. This is that test: plus 0.8%, with a worst drawdown of 2.3%." |
| 0:20 | Point at the four lines | "It did not beat holding the same average amount of stock, or Treasury bills. We could have retuned it until it looked good. We didn't, and the rest of this demo shows why you can trust that number." |
| 0:35 | Decision Replay | "Here is 30 November 2026, exactly as the system saw it. Conviction is 62, so it buys. Trend adds 9 points, weak volume takes away 4." |
| 0:55 | Position and risk | "It buys 40 shares, because the stop is 4.3% away and we risk at most half a percent of the account." |
| 1:05 | Turn on Reveal the future | "The later prices were not on this page until now. The trade was stopped out two weeks later for a loss of 626 dollars, about what was planned." |
| 1:25 | Factor Lab, switch off Rejection Pressure | "Rejection Pressure is our own factor. It looks for days when sellers pushed the price down and it came back. Switching it off slightly improves development results." |
| 1:45 | Research Report, Evidence, load the results | "It made things slightly worse in validation too. Only momentum helped in both periods. With 32 trades these are hints, but we report them as they are." |
| 2:05 | Risk Center | "The 10% breaker never had to act, so we ran a fire drill at ten times the risk." Turn it on. "It works, and it also shows the limit is a trigger, not a guarantee." |
| 2:25 | Terminal: `python -m pytest` result | "One test replaces the future with nonsense and checks that no past decision changes." |
| 2:35 | Overview | "Conviction did not find an edge. It found that out honestly, before anyone lost money." |
