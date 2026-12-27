# Demo script (about 2 minutes 45 seconds)

Before recording, run `streamlit run dashboard.py` and open every page once, including each bug on the Proof page. Results are
cached after that, so they appear at once.

[demo/conviction_demo_draft.mp4](../demo/conviction_demo_draft.mp4) is a finished draft of this script, made from real dashboard
screens with captions and a computer voice. Record your own if you can: a person explaining the work is more convincing.

| Time | Show | Say |
|---|---|---|
| 0:00 | Overview | "This is Conviction. It scores Apple stock from 0 to 100 every day using five factors, and writes down why. We locked away two years of prices until the strategy was frozen. On those two years it made 0.83%." |
| 0:15 | The sentence beside the number | "That is not a win. Holding the same amount of stock made 3.18%. So this demo is about how we know, and why you can trust it." |
| 0:28 | Decision Replay | "Here is 30 November 2026, exactly as the system saw it. The score is 62, so it buys. Five opinions: trend adds 9 points, weak volume takes away 4." |
| 0:45 | What would have changed its mind | "It also says what would have changed its mind. If trend had scored under 79, there would be no trade." |
| 0:55 | Position and risk, then guess and reveal | "It buys 40 shares, because one trade may lose at most half a percent of the account. Would you have bought? Let's look. It was stopped out for 626 dollars, about what was planned." |
| 1:15 | Proof, the look-ahead check | "Most backtests that look great are cheating by accident. So try to catch ours. We replace every price after this date and run it again. 1,131 decisions, and not one changed." |
| 1:32 | Choose "Uses tomorrow's score" | "Now we plant a real bug: it peeks one day ahead. The return looks better and quite believable. The check catches it." |
| 1:47 | Luck chart | "Is our result luck? We traded a thousand randomly timed copies. 68% did at least as well. So yes, it could easily be luck." |
| 2:00 | Planted edge chart | "Could we have noticed a real edge? We planted some. On nine stocks a clear edge is found every time. Ours showed nothing. None of our five factors passed, including the one we invented." |
| 2:18 | Risk Center | "The risk rules did work. The worst drawdown in ten years was 4.6% against a 10% limit, and we know at what risk that limit breaks." |
| 2:32 | Overview | "Conviction did not find an edge. It found that out honestly, before anyone lost money." |
