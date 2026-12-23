# Prediction log, 2026-12-23

_Live log of historical base rates. Very few predictions so far, and rows for the same event (other assets, other horizons) are not independent. Not a forecast or advice. You make the decisions._

Hand-picked and UCDP events are included. For each new crisis (the event that opens its episode; follow-ups in the same crisis are shown in the brief but not logged, so a crisis counts once), the list's base rates are recorded once, with only the prices known that day, and scored when the horizon has passed. EIA publishes late, so a few closes after the entry may already be known when a row is recorded. This is the live test of the walk-forward backtest (`reports/calibration.md`).

24 predictions: 19 open, 1 scored, 4 void.

## Open predictions

| Made on | Event | Asset | Horizon | Entry | P(rise), from comparables | Comparable moves | Baseline P(rise) |
|---|---|---|---|---|---|---|---|
| 2026-12-13 | `me-2026-gaza-1211` | USD/NOK | 20 days | 2026-12-11 at 9.9131 | 50% (n=22, 11 rose, 95% CI 31%-69%) | median +0.3%, range -4.3% to +4.7% | 51% (n=579 windows, 95% CI 47%-56%) |
| 2026-12-13 | `me-2026-gaza-1211` | USD/NOK | 60 days | 2026-12-11 at 9.9131 | 52% (n=21, 11 rose, 95% CI 32%-72%) | median +1.1%, range -6.4% to +20.4% | 49% (n=193 windows, 95% CI 42%-56%) |
| 2026-12-16 | `me-2026-gaza-1211` | Brent | 5 days | 2026-12-11 at 84.37 | 50% (n=22, 11 rose, 95% CI 31%-69%) | median +0.5%, range -6.5% to +22.2% | 53% (n=2008 windows, 95% CI 51%-55%) |
| 2026-12-16 | `me-2026-gaza-1211` | Brent | 20 days | 2026-12-11 at 84.37 | 36% (n=22, 8 rose, 95% CI 20%-57%) | median -4.6%, range -16.4% to +57.8% | 53% (n=502 windows, 95% CI 49%-58%) |
| 2026-12-16 | `me-2026-gaza-1211` | Brent | 60 days | 2026-12-11 at 84.37 | 38% (n=21, 8 rose, 95% CI 21%-59%) | median -2.9%, range -67.6% to +47.9% | 56% (n=167 windows, 95% CI 48%-63%) |
| 2026-12-17 | `me-2026-gaza-1211` | Henry Hub gas | 5 days | 2026-12-11 at 2.87 | 37% (n=19, 7 rose, 95% CI 19%-59%) | median -2.5%, range -12.0% to +32.1% | 49% (n=1505 windows, 95% CI 46%-51%) |
| 2026-12-17 | `me-2026-gaza-1211` | Henry Hub gas | 20 days | 2026-12-11 at 2.87 | 26% (n=19, 5 rose, 95% CI 12%-49%) | median -4.0%, range -40.1% to +49.6% | 50% (n=376 windows, 95% CI 45%-55%) |
| 2026-12-17 | `me-2026-gaza-1211` | Henry Hub gas | 60 days | 2026-12-11 at 2.87 | 56% (n=18, 10 rose, 95% CI 34%-75%) | median +0.3%, range -20.7% to +78.9% | 48% (n=125 windows, 95% CI 39%-57%) |
| 2026-12-17 | `me-2026-gaza-1211` | WTI | 5 days | 2026-12-11 at 79 | 55% (n=22, 12 rose, 95% CI 35%-73%) | median +0.8%, range -8.3% to +33.1% | 53% (n=2060 windows, 95% CI 51%-55%) |
| 2026-12-17 | `me-2026-gaza-1211` | WTI | 20 days | 2026-12-11 at 79 | 45% (n=22, 10 rose, 95% CI 27%-65%) | median -3.1%, range -20.5% to +47.2% | 55% (n=515 windows, 95% CI 50%-59%) |
| 2026-12-17 | `me-2026-gaza-1211` | WTI | 60 days | 2026-12-11 at 79 | 38% (n=21, 8 rose, 95% CI 21%-59%) | median -6.1%, range -67.4% to +44.9% | 56% (n=171 windows, 95% CI 49%-63%) |
| 2026-12-19 | `me-2026-gaza-1211` | Defence (ITA) | 20 days | 2026-12-11 at 73.2363 | 50% (n=16, 8 rose, 95% CI 28%-72%) | median -0.2%, range -15.8% to +7.8% | 63% (n=259 windows, 95% CI 57%-69%) |
| 2026-12-19 | `me-2026-gaza-1211` | Defence (ITA) | 60 days | 2026-12-11 at 73.2363 | 60% (n=15, 9 rose, 95% CI 36%-80%) | median +1.5%, range -37.1% to +14.2% | 67% (n=86 windows, 95% CI 57%-76%) |
| 2026-12-19 | `me-2026-gaza-1211` | Energy (XLE) | 20 days | 2026-12-11 at 58.82 | 39% (n=18, 7 rose, 95% CI 20%-61%) | median -1.6%, range -12.7% to +9.3% | 56% (n=339 windows, 95% CI 51%-61%) |
| 2026-12-19 | `me-2026-gaza-1211` | Energy (XLE) | 60 days | 2026-12-11 at 58.82 | 41% (n=17, 7 rose, 95% CI 22%-64%) | median -3.6%, range -50.7% to +10.1% | 60% (n=113 windows, 95% CI 51%-69%) |
| 2026-12-19 | `me-2026-gaza-1211` | Gold, GLD fund | 20 days | 2026-12-11 at 340.79 | 38% (n=16, 6 rose, 95% CI 18%-61%) | median -0.5%, range -15.4% to +6.1% | 53% (n=277 windows, 95% CI 48%-59%) |
| 2026-12-19 | `me-2026-gaza-1211` | Gold, GLD fund | 60 days | 2026-12-11 at 340.79 | 47% (n=15, 7 rose, 95% CI 25%-70%) | median -1.0%, range -16.6% to +15.0% | 58% (n=92 windows, 95% CI 47%-67%) |
| 2026-12-19 | `me-2026-gaza-1211` | S&P 500 | 20 days | 2026-12-11 at 703.032 | 78% (n=18, 14 rose, 95% CI 55%-91%) | median +1.9%, range -7.7% to +5.2% | 65% (n=339 windows, 95% CI 60%-70%) |
| 2026-12-19 | `me-2026-gaza-1211` | S&P 500 | 60 days | 2026-12-11 at 703.032 | 88% (n=17, 15 rose, 95% CI 66%-97%) | median +4.9%, range -19.6% to +15.8% | 64% (n=113 windows, 95% CI 55%-72%) |

## Scored so far

| Asset | Horizon | Scored | With a probability | Side right | Brier: event | Brier: baseline |
|---|---|---|---|---|---|---|
| USD/NOK | 5 days | 1 | 1 | 1 of 1 | 0.052 | 0.254 |

Brier score: lower is better; always saying 50% scores 0.250. The baseline column is scored on the same rows. Rows with "too few" comparables are scored but left out of Brier and side counts.

**Limits.** With this few scored predictions, no difference between the event base rate and the baseline means anything yet. Several events in one crisis, and one event across assets and horizons, move together.
