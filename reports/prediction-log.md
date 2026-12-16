# Prediction log, 2026-12-16

_Live log of historical base rates. Very few predictions so far, and rows for the same event (other assets, other horizons) are not independent. Not a forecast or advice. You make the decisions._

For each new crisis (the event that opens its episode; follow-ups in the same crisis are shown in the brief but not logged, so a crisis counts once), the brief's base rates are recorded once, with only the prices known that day, and scored when the horizon has passed. EIA publishes late, so a few closes after the entry may already be known when a row is recorded. This is the live test of the walk-forward backtest (`reports/calibration.md`).

6 predictions: 6 open, 0 scored, 0 void.

## Open predictions

| Made on | Event | Asset | Horizon | Entry | P(rise), from comparables | Comparable moves | Baseline P(rise) |
|---|---|---|---|---|---|---|---|
| 2026-12-13 | `me-2026-gaza-1211` | USD/NOK | 5 days | 2026-12-11 at 9.9131 | 77% (n=22, 17 rose, 95% CI 57%-90%) | median +0.6%, range -2.7% to +2.7% | 50% (n=2318 windows, 95% CI 48%-52%) |
| 2026-12-13 | `me-2026-gaza-1211` | USD/NOK | 20 days | 2026-12-11 at 9.9131 | 50% (n=22, 11 rose, 95% CI 31%-69%) | median +0.3%, range -4.3% to +4.7% | 51% (n=579 windows, 95% CI 47%-56%) |
| 2026-12-13 | `me-2026-gaza-1211` | USD/NOK | 60 days | 2026-12-11 at 9.9131 | 52% (n=21, 11 rose, 95% CI 32%-72%) | median +1.1%, range -6.4% to +20.4% | 49% (n=193 windows, 95% CI 42%-56%) |
| 2026-12-16 | `me-2026-gaza-1211` | Brent | 5 days | 2026-12-11 at 84.37 | 50% (n=22, 11 rose, 95% CI 31%-69%) | median +0.5%, range -6.5% to +22.2% | 53% (n=2008 windows, 95% CI 51%-55%) |
| 2026-12-16 | `me-2026-gaza-1211` | Brent | 20 days | 2026-12-11 at 84.37 | 36% (n=22, 8 rose, 95% CI 20%-57%) | median -4.6%, range -16.4% to +57.8% | 53% (n=502 windows, 95% CI 49%-58%) |
| 2026-12-16 | `me-2026-gaza-1211` | Brent | 60 days | 2026-12-11 at 84.37 | 38% (n=21, 8 rose, 95% CI 21%-59%) | median -2.9%, range -67.6% to +47.9% | 56% (n=167 windows, 95% CI 48%-63%) |

## Scored so far

Nothing scored yet.

**Limits.** With this few scored predictions, no difference between the event base rate and the baseline means anything yet. Several events in one crisis, and one event across assets and horizons, move together.
