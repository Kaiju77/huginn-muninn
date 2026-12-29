# Is the tool right? Walk-forward backtest

Entry rule: `after_news`. Each event is "predicted" from earlier events whose outcome was already known on its date, then scored against what happened. Brier score: lower is better; always saying 50% scores 0.250.

| Asset | Horizon | Predictions | Side right: event / baseline | Brier: event | Brier: baseline | Difference (95% interval) |
|---|---|---|---|---|---|---|
| Brent | 5 days | 15 | 5 / 9 | 0.277 | 0.245 | +0.032 (+0.005 to +0.064) |
| Brent | 20 days | 14 | 8 / 3 | 0.248 | 0.280 | -0.032 (-0.083 to +0.023) |
| Brent | 60 days | 13 | 7 / 3 | 0.256 | 0.295 | -0.039 (-0.095 to +0.025) |
| WTI | 5 days | 15 | 9 / 9 | 0.261 | 0.244 | +0.017 (-0.009 to +0.045) |
| WTI | 20 days | 14 | 5 / 4 | 0.304 | 0.271 | +0.033 (-0.035 to +0.106) |
| WTI | 60 days | 13 | 7 / 3 | 0.256 | 0.289 | -0.033 (-0.091 to +0.030) |
| Henry Hub gas | 5 days | 12 | 7 / 7 | 0.260 | 0.246 | +0.014 (-0.093 to +0.132) |
| Henry Hub gas | 20 days | 11 | 9 / 8 | 0.177 | 0.246 | -0.070 (-0.166 to +0.061) |
| Henry Hub gas | 60 days | 10 | 4 / 5 | 0.279 | 0.254 | +0.025 (-0.018 to +0.070) |
| USD/NOK | 5 days | 15 | 14 / 1 | 0.138 | 0.256 | -0.117 (-0.159 to -0.065) |
| USD/NOK | 20 days | 14 | 5 / 9 | 0.306 | 0.246 | +0.061 (-0.038 to +0.157) |
| USD/NOK | 60 days | 13 | 5 / 7 | 0.279 | 0.250 | +0.029 (+0.005 to +0.055) |

**How to read it.** Difference = event Brier minus baseline Brier; negative means the event base rate did better. Predictions whose outcome periods overlap share price moves, so the interval counts them together ("separate"). Only an interval entirely below 0 is evidence of skill, and even then: there are 12 comparisons here, so one or two will look good by luck alone.

**Limits.** 10 to 15 predictions per row is very few. The event list was picked by hand with hindsight (see `data/events/README.md`), which can make event base rates look better than they would be live. The live prediction log is the real test.

_Historical backtest, not a forecast or advice._
