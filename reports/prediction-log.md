# Prediction log, 2026-12-18

_Live log of historical base rates. Very few predictions so far, and rows for the same event (other assets, other horizons) are not independent. Not a forecast or advice. You make the decisions._

For each new crisis (the event that opens its episode; follow-ups in the same crisis are shown in the brief but not logged, so a crisis counts once), the brief's base rates are recorded once, with only the prices known that day, and scored when the horizon has passed. EIA publishes late, so a few closes after the entry may already be known when a row is recorded. This is the live test of the walk-forward backtest (`reports/calibration.md`).

12 predictions: 11 open, 1 scored, 0 void.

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

## Scored so far

| Asset | Horizon | Scored | With a probability | Side right | Brier: event | Brier: baseline |
|---|---|---|---|---|---|---|
| USD/NOK | 5 days | 1 | 1 | 1 of 1 | 0.052 | 0.254 |

Brier score: lower is better; always saying 50% scores 0.250. The baseline column is scored on the same rows. Rows with "too few" comparables are scored but left out of Brier and side counts.

**Limits.** With this few scored predictions, no difference between the event base rate and the baseline means anything yet. Several events in one crisis, and one event across assets and horizons, move together.
