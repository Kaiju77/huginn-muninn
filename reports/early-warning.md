# Early-warning test

Run on 25 December 2026. The rules were written and committed before any result was seen (`docs/PLAN.md` item 16); the code is `research/early_warning.py`. This is history, not advice.

## What it found

- **Conflicts:** when deaths started to rise in a calm country, a new conflict followed within 30 days in 24 of 118 cases (20%), against 6% usually. It passes the test, but 16 of the 24 came in the first 7 days, so it mostly marks a conflict that is already starting. From day 8 to 30 it was 8 of 102 (8%) against 5%, too few to say. Of 78 new conflicts, 54 had no such warning in the 30 days before.
- **It could not have been used live as tested:** UCDP counts are published later and dated in hindsight.
- **Shocks:** market fear (VIX above 30) came before a 20% rise in oil in 16 of 35 cases (46%), against 23% usually. It passes. But oil also fell 20% more often than usual, and ended higher in 54% of cases against 55% usually: bigger moves, not a direction. No warning passed for falls in the US market.
- **What to buy:** none of 1,100 pairs of a warning and an industry passed. The ten best of 1990-2007 gave 6.5% extra on average before and 0.4% after. The bar is high, so this means "nothing strong enough to trust", not "no effect exists".
- **Buying early and selling if it does not rise:** oil shares lost in 63% of purchases, 5.4% on average when they did, and at worst 54%. The same rule started on any day lost in 56%, so warnings did not help. On average it earned less than holding the market over the same days. Defence shares did slightly better than the market, within what luck gives.

## Limits

Industries, not single companies, which move more. US market. Conflicts in seven countries in the Middle East and North Africa. Only simple warnings with fixed limits. The four purchase tests pool overlapping warnings. The newspaper, policy and claims series are today's revised versions.

## Sources

UCDP GED; Caldara and Iacoviello, Geopolitical Risk Index; Baker, Bloom and Davis, Economic Policy Uncertainty; FRED; EIA; Kenneth R. French data library. Only totals are shown here.

---

## Test A: did the warning signs come before new conflicts?

| Warning | Within | Warnings | Came true | False alarms | Usual chance | 1990-2007 | 2008-2025 | Onsets with a warning | Chance p |
|---|---|---|---|---|---|---|---|---|---|
| deaths_rising | 30 days | 118 | 24 (20%) | 94 | 6% | 12 of 64 (usual 6%) | 12 of 54 (usual 7%) | 24 of 78 | 0.0000 |
| deaths_rising | 90 days | 117 | 31 (26%) | 86 | 16% | 14 of 64 (usual 15%) | 17 of 53 (usual 18%) | 31 of 78 | 0.0001 |
| some_deaths | 30 days | 117 | 18 (15%) | 99 | 6% | 8 of 66 (usual 5%) | 10 of 51 (usual 7%) | 18 of 78 | 0.0000 |
| some_deaths | 90 days | 117 | 26 (22%) | 91 | 16% | 10 of 66 (usual 14%) | 16 of 51 (usual 18%) | 26 of 78 | 0.0158 |
| war_threats | 30 days | 295 | 15 (5%) | 280 | 3% | 7 of 169 (usual 3%) | 8 of 126 (usual 4%) | 15 of 78 | 0.0483 |
| war_threats | 90 days | 295 | 31 (11%) | 264 | 8% | 15 of 169 (usual 7%) | 16 of 126 (usual 11%) | 31 of 78 | 0.0522 |

Cells: 6; the limit after allowing for all of them is p < 0.0083.

## Test B: did the warning signs come before market shocks?

| Warning | Shock within 60 days | Warnings | Came true | Usual | 1990-2007 | 2008-2026 | Passes |
|---|---|---|---|---|---|---|---|
| fear | market falls 10% | 35 | 7 (20%) | 14% | 4 of 14 (usual 12%) | 3 of 21 (usual 15%) | no (z 1.1) |
| fear | oil rises 20% | 35 | 16 (46%) | 23% | 6 of 14 (usual 25%) | 10 of 21 (usual 22%) | yes (z 3.3) |
| curve | market falls 10% | 14 | 4 (29%) | 14% | 2 of 7 (usual 12%) | 2 of 7 (usual 15%) | no (z 1.6) |
| curve | oil rises 20% | 14 | 2 (14%) | 23% | 2 of 7 (usual 25%) | 0 of 7 (usual 22%) | no (z -0.8) |
| credit | market falls 10% | 16 | 6 (38%) | 14% | 3 of 8 (usual 12%) | 3 of 8 (usual 15%) | no (z 2.8) |
| credit | oil rises 20% | 16 | 6 (38%) | 23% | 4 of 8 (usual 25%) | 2 of 8 (usual 22%) | no (z 1.4) |
| downtrend | market falls 10% | 42 | 8 (19%) | 14% | 2 of 22 (usual 12%) | 6 of 20 (usual 15%) | no (z 1.1) |
| downtrend | oil rises 20% | 42 | 11 (26%) | 23% | 8 of 22 (usual 25%) | 3 of 20 (usual 22%) | no (z 0.5) |
| oil_jump | market falls 10% | 41 | 8 (20%) | 14% | 6 of 22 (usual 12%) | 2 of 19 (usual 15%) | no (z 1.3) |
| oil_jump | oil rises 20% | 41 | 13 (32%) | 23% | 5 of 22 (usual 25%) | 8 of 19 (usual 22%) | no (z 1.2) |
| war_threats | market falls 10% | 62 | 10 (16%) | 14% | 4 of 27 (usual 12%) | 6 of 35 (usual 15%) | no (z 0.7) |
| war_threats | oil rises 20% | 62 | 17 (27%) | 23% | 8 of 27 (usual 25%) | 9 of 35 (usual 22%) | no (z 0.9) |
| war_acts | market falls 10% | 55 | 8 (15%) | 14% | 4 of 24 (usual 12%) | 4 of 31 (usual 15%) | no (z 0.2) |
| war_acts | oil rises 20% | 55 | 12 (22%) | 23% | 6 of 24 (usual 25%) | 6 of 31 (usual 22%) | no (z -0.3) |
| policy | market falls 10% | 37 | 8 (22%) | 14% | 4 of 18 (usual 12%) | 4 of 19 (usual 15%) | no (z 1.6) |
| policy | oil rises 20% | 37 | 8 (22%) | 23% | 5 of 18 (usual 25%) | 3 of 19 (usual 22%) | no (z -0.2) |
| jobs | market falls 10% | 33 | 7 (21%) | 14% | 4 of 19 (usual 12%) | 3 of 14 (usual 15%) | no (z 1.4) |
| jobs | oil rises 20% | 33 | 11 (33%) | 23% | 6 of 19 (usual 25%) | 5 of 14 (usual 22%) | no (z 1.5) |
| hot_market | market falls 10% | 29 | 4 (14%) | 14% | 1 of 15 (usual 12%) | 3 of 14 (usual 15%) | no (z 0.0) |
| hot_market | oil rises 20% | 29 | 5 (17%) | 23% | 4 of 15 (usual 25%) | 1 of 14 (usual 22%) | no (z -0.8) |
| deaths_rising | market falls 10% | 81 | 14 (17%) | 14% | 7 of 43 (usual 12%) | 7 of 38 (usual 15%) | no (z 1.3) |
| deaths_rising | oil rises 20% | 81 | 16 (20%) | 23% | 9 of 43 (usual 25%) | 7 of 38 (usual 22%) | no (z -0.9) |

Cells: 22; a cell needs |z| above 3.09.

## Test C: what rose after each warning?

1100 pairs of a warning and an asset; a pair needs |z| above 4.18. Above 1.96, where 5% would land by luck: 62 (6%). Passing: 0.

The strongest ten over the whole period (extra return against the usual for that asset):

| Warning | Asset | Days | Warnings | Extra | 1990-2007 | 2008-2026 | z | Passes |
|---|---|---|---|---|---|---|---|---|
| fear | Agric | 60 | 35 | +5.7% | +3.6% | +7.3% | 3.7 | no |
| curve | Guns | 20 | 14 | +5.8% | +8.7% | +2.8% | 3.5 | no |
| hot_market | Hlth | 60 | 29 | -6.4% | -5.6% | -7.3% | -3.3 | no |
| curve | Rtail | 20 | 14 | -3.9% | -5.7% | -2.1% | -2.9 | no |
| policy | Softw | 60 | 37 | +4.9% | +6.9% | +2.9% | 2.8 | no |
| fear | Trans | 60 | 35 | +3.8% | +1.5% | +5.3% | 2.7 | no |
| curve | Softw | 20 | 14 | -4.8% | -8.9% | -0.8% | -2.6 | no |
| hot_market | Smoke | 60 | 29 | -5.0% | -7.5% | -2.2% | -2.6 | no |
| war_threats | Mines | 60 | 62 | -3.7% | -1.2% | -5.6% | -2.5 | no |
| fear | Drugs | 20 | 35 | +2.0% | +2.4% | +1.7% | 2.5 | no |

The ten best of 1990-2007 (at least 8 warnings), followed in 2008-2026:

| Warning | Asset | Days | Extra 1990-2007 | Warnings after | Extra 2008-2026 | Rose after | Usually rose |
|---|---|---|---|---|---|---|---|
| hot_market | Coal | 60 | +9.4% | 14 | -10.6% | 29% | 50% |
| fear | Coal | 60 | +7.6% | 21 | +6.0% | 62% | 50% |
| policy | Softw | 60 | +6.9% | 19 | +2.9% | 84% | 72% |
| war_acts | Chips | 60 | +6.5% | 31 | -1.6% | 74% | 73% |
| policy | Hardw | 60 | +6.3% | 19 | +2.3% | 84% | 65% |
| policy | Chips | 60 | +5.9% | 19 | +3.3% | 79% | 73% |
| downtrend | Smoke | 60 | +5.6% | 20 | +0.5% | 75% | 67% |
| credit | Drugs | 20 | +5.6% | 8 | +0.3% | 75% | 63% |
| credit | Hardw | 60 | +5.4% | 8 | +0.6% | 50% | 65% |
| policy | Other | 60 | +5.3% | 19 | -0.2% | 74% | 66% |

Average of the ten: +6.5% before, +0.4% after.

## Test D: buy at the warning, sell again if it does not rise

| Bought | Rule | Purchases | Sold at a loss | Average loss | Worst | Average result | Same rule, any day | Holding the market instead | z |
|---|---|---|---|---|---|---|---|---|---|
| Oil | sell after 20 days if not up | 421 | 63% | -5.4% | -54.2% | +0.48% | +1.39% | +2.01% | -2.0 |
| Oil | also sell at 5% down | 421 | 67% | -4.9% | -13.7% | +0.45% | +0.80% | +1.55% | -0.9 |
| Guns | sell after 20 days if not up | 421 | 48% | -5.7% | -30.3% | +2.64% | +2.08% | +2.44% | 1.3 |
| Guns | also sell at 5% down | 421 | 53% | -5.2% | -12.4% | +2.19% | +1.87% | +1.95% | 0.8 |
| Gold | sell after 20 days if not up | 421 | 67% | -8.2% | -35.0% | +0.45% | +0.65% | +2.04% | -0.3 |
| Gold | also sell at 5% down | 421 | 78% | -6.3% | -16.6% | -0.85% | -0.28% | +1.06% | -1.0 |
| Market | sell after 20 days if not up | 421 | 45% | -4.8% | -26.5% | +1.92% | +1.57% | +2.42% | 1.0 |
| Market | also sell at 5% down | 421 | 48% | -4.6% | -10.6% | +1.66% | +1.37% | +2.16% | 1.0 |

A line needs |z| above 2.66.

## Checks added after seeing the results (not part of the rules)

Rising deaths, a new conflict within 30 days, made harder step by step:

| Check | Warnings | Came true | Usual |
|---|---|---|---|
| as in test A | 118 | 24 (20%) | 6% |
| usual chance from the same country within two years of the warning | 118 | 24 (20%) | 8% |
| no conflict in the first 7 days: does one come on days 8 to 30? | 102 | 8 (8%) | 5% |
| at most 10 deaths in the week of the warning | 70 | 10 (14%) | 7% |

The two shock warnings that passed test B, over the next 60 trading days:

| Warning | What | Warnings | After the warning | Usual |
|---|---|---|---|---|
| credit | market falls 10% at some point | 16 | 6 (38%) | 14% |
| credit | market rises 10% at some point | 16 | 6 (38%) | 18% |
| credit | market higher at the end | 16 | 10 (62%) | 72% |
| fear | oil rises 20% at some point | 35 | 16 (46%) | 23% |
| fear | oil falls 20% at some point | 35 | 9 (26%) | 16% |
| fear | oil higher at the end | 35 | 19 (54%) | 55% |

Warnings per signal: fear 35, curve 14, credit 16, downtrend 42, oil_jump 42, war_threats 62, war_acts 55, policy 37, jobs 33, hot_market 29, deaths_rising 81.
