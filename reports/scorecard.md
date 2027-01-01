# Scorecard

Generated 2027-01-01.

One opener per episode. Lower Brier scores are better. The difference is tool minus baseline.
Each family uses 20,000 bootstrap draws per cell and Bonferroni intervals (1 − 0.05 / eligible cells). At least eight paired outcomes are required.
Cases whose outcome periods overlap share price moves. They are drawn together and count as one towards the eight; "separate" shows how many that leaves.
Live counts show all scored outcomes and those with both probabilities.

Backtest: 57 cells with at least eight separate cases. If the tool had no edge anywhere, the chance that any of them shows "beat the baseline" by luck alone would be at most 0.025 with exact intervals; with this few cases they are approximate and the real chance is higher. With the plain 95% test about 1.4 cells would pass by luck alone.

Live: 0 cells with at least eight separate cases. If the tool had no edge anywhere, the chance that any of them shows "beat the baseline" by luck alone would be at most 0.025 with exact intervals; with this few cases they are approximate and the real chance is higher. With the plain 95% test about 0.0 cells would pass by luck alone.

## mideast-conflict

**mideast-conflict** — Hand-picked Middle East cases were selected with hindsight.

**mideast-conflict-ucdp** — UCDP onsets follow a fixed rule. Historical records may arrive late or be revised.

| List | Asset | Days | n | Tool right | Baseline right | Tool Brier | Baseline Brier | Difference | Interval | Status | Live scored | Live paired | Live difference | Live status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mideast-conflict | brent | 5 | 15 | 5 | 9 | 0.27682 | 0.24474 | 0.032073 | -0.011507 to 0.08533 | no better than the baseline | 1 | 1 | 0.026169 | too few |
| mideast-conflict | brent | 20 | 14 | 8 | 3 | 0.24786 | 0.28009 | -0.032226 | -0.11183 to 0.0643 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | brent | 60 | 13 | 7 | 3 | 0.25576 | 0.29508 | -0.039318 | -0.12809 to 0.072923 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | wti | 5 | 15 | 9 | 9 | 0.26098 | 0.2437 | 0.017283 | -0.026452 to 0.065653 | no better than the baseline | 1 | 1 | -0.014197 | too few |
| mideast-conflict | wti | 20 | 14 | 5 | 4 | 0.3036 | 0.27105 | 0.032543 | -0.078967 to 0.15662 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | wti | 60 | 13 | 7 | 3 | 0.25576 | 0.28902 | -0.033253 | -0.12727 to 0.077909 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | henry_hub | 5 | 12 | 7 | 7 | 0.26037 | 0.2464 | 0.013973 | -0.15352 to 0.21027 | no better than the baseline | 1 | 1 | 0.13849 | too few |
| mideast-conflict | henry_hub | 20 | 11 | 9 | 8 | 0.17695 | 0.24648 | -0.06953 | -0.17917 to 0.15291 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | henry_hub | 60 | 10 | 4 | 5 | 0.27911 | 0.25379 | 0.025325 | -0.044546 to 0.10517 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | usd_nok | 5 | 15 | 14 | 1 | 0.13827 | 0.25551 | -0.11724 | -0.17529 to -0.019487 | beat the baseline | 1 | 1 | -0.20224 | too few |
| mideast-conflict | usd_nok | 20 | 14 | 5 | 9 | 0.30638 | 0.24559 | 0.060791 | -0.099625 to 0.22737 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | usd_nok | 60 | 13 | 5 | 7 | 0.27903 | 0.2502 | 0.028836 | -0.012285 to 0.072103 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | gold | 5 | 9 | 5 | 3 | 0.25577 | 0.26435 | -0.008587 | -0.069971 to 0.067177 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | gold | 20 | 8 | 5 | 3 | 0.25608 | 0.26326 | -0.0071778 | -0.12111 to 0.14801 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | gold | 60 | 7 | 1 | 4 | 0.29036 | 0.25056 | 0.039804 | -0.13321 to 0.2 | too few | 0 | 0 | — | too few |
| mideast-conflict | spy | 5 | 11 | 5 | 6 | 0.30786 | 0.24984 | 0.058016 | -0.18465 to 0.29294 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | spy | 20 | 10 | 7 | 7 | 0.24045 | 0.21646 | 0.023986 | -0.11144 to 0.25256 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | spy | 60 | 9 | 8 | 8 | 0.10774 | 0.1664 | -0.058658 | -0.13713 to 0.20443 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | energy | 5 | 11 | 6 | 6 | 0.26895 | 0.24825 | 0.020702 | -0.0075683 to 0.049069 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | energy | 20 | 10 | 5 | 2 | 0.26095 | 0.28459 | -0.02364 | -0.1231 to 0.10401 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | energy | 60 | 9 | 5 | 3 | 0.25549 | 0.28975 | -0.03426 | -0.19418 to 0.17893 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | defence | 5 | 9 | 4 | 5 | 0.26989 | 0.25009 | 0.019805 | -0.093308 to 0.1272 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | defence | 20 | 8 | 1 | 4 | 0.27243 | 0.27498 | -0.0025474 | -0.18776 to 0.18884 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | defence | 60 | 7 | 3 | 3 | 0.32926 | 0.3129 | 0.016358 | -0.040052 to 0.073531 | too few | 0 | 0 | — | too few |
| mideast-conflict-ucdp | brent | 5 | 57 | 27 | 31 | 0.26164 | 0.24972 | 0.011918 | -0.01787 to 0.044164 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | brent | 20 | 57 | 26 | 28 | 0.26158 | 0.25134 | 0.01024 | -0.0047817 to 0.026505 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | brent | 60 | 54 (44 separate) | 28 | 31 | 0.25657 | 0.24501 | 0.011552 | -0.003503 to 0.031208 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | wti | 5 | 57 | 25 | 27 | 0.26168 | 0.25184 | 0.0098392 | -0.015541 to 0.03628 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | wti | 20 | 57 | 24 | 28 | 0.25928 | 0.25313 | 0.0061511 | -0.014812 to 0.026666 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | wti | 60 | 54 (44 separate) | 29 | 32 | 0.25897 | 0.24272 | 0.016255 | -0.013514 to 0.048207 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | henry_hub | 5 | 44 | 20 | 26 | 0.2568 | 0.24891 | 0.0078987 | -0.016777 to 0.033708 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | henry_hub | 20 | 44 | 19 | 24 | 0.26363 | 0.25266 | 0.01097 | -0.010102 to 0.032917 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | henry_hub | 60 | 44 (34 separate) | 27 | 23 | 0.23844 | 0.25012 | -0.011676 | -0.053733 to 0.041899 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | usd_nok | 5 | 57 | 32 | 24 | 0.25342 | 0.25133 | 0.0020887 | -0.041138 to 0.050643 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | usd_nok | 20 | 57 | 27 | 30 | 0.28017 | 0.24983 | 0.030341 | -0.032386 to 0.1029 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | usd_nok | 60 | 54 (44 separate) | 29 | 28 | 0.25916 | 0.25045 | 0.0087135 | -0.053944 to 0.07517 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | gold | 5 | 32 | 15 | 15 | 0.26389 | 0.25041 | 0.013473 | -0.03526 to 0.067915 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | gold | 20 | 32 | 12 | 15 | 0.26649 | 0.24746 | 0.019025 | -0.016848 to 0.059128 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | gold | 60 | 30 (22 separate) | 19 | 19 | 0.2502 | 0.22942 | 0.020771 | -0.055408 to 0.12652 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | spy | 5 | 41 | 28 | 28 | 0.22708 | 0.23214 | -0.0050592 | -0.04633 to 0.048139 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | spy | 20 | 41 | 32 | 32 | 0.1833 | 0.20193 | -0.018626 | -0.068682 to 0.040776 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | spy | 60 | 41 (31 separate) | 29 | 29 | 0.21332 | 0.2155 | -0.0021786 | -0.017996 to 0.013416 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | energy | 5 | 41 | 27 | 27 | 0.23451 | 0.23951 | -0.0050001 | -0.074421 to 0.073481 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | energy | 20 | 41 | 29 | 29 | 0.22311 | 0.23484 | -0.011738 | -0.072983 to 0.06263 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | energy | 60 | 41 (31 separate) | 22 | 26 | 0.25329 | 0.23309 | 0.020198 | -0.022689 to 0.072334 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | defence | 5 | 29 | 16 | 16 | 0.26174 | 0.25007 | 0.011673 | -0.016385 to 0.04339 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | defence | 20 | 29 | 19 | 19 | 0.24877 | 0.22737 | 0.021402 | -0.047403 to 0.11448 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | defence | 60 | 27 (20 separate) | 21 | 21 | 0.18683 | 0.18104 | 0.00579 | -0.049921 to 0.095021 | no better than the baseline | 0 | 0 | — | too few |

## tech-shock

**tech-shock** — DeFiLlama thefts use a fixed rule. Disclosure can lag theft, and hand cases were selected with hindsight.

| List | Asset | Days | n | Tool right | Baseline right | Tool Brier | Baseline Brier | Difference | Interval | Status | Live scored | Live paired | Live difference | Live status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tech-shock | btc | 5 | 42 (40 separate) | 20 | 20 | 0.26255 | 0.25582 | 0.0067253 | -0.065975 to 0.084752 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | btc | 20 | 42 (36 separate) | 18 | 19 | 0.26253 | 0.26132 | 0.0012078 | -0.050857 to 0.063171 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | btc | 60 | 17 (7 separate) | 7 | 8 | 0.25807 | 0.26406 | -0.0059973 | -0.062472 to 0.021533 | too few | 0 | 0 | — | too few |
| tech-shock | cyber | 5 | 39 (37 separate) | 21 | 22 | 0.25905 | 0.24672 | 0.012327 | -0.0077045 to 0.031533 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | cyber | 20 | 37 (32 separate) | 24 | 24 | 0.24932 | 0.2289 | 0.020419 | -0.046233 to 0.10088 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | cyber | 60 | 6 (4 separate) | 5 | 5 | 0.15846 | 0.18285 | -0.024393 | -0.047931 to 0.076284 | too few | 0 | 0 | — | too few |
| tech-shock | tech | 5 | 42 (40 separate) | 19 | 23 | 0.26439 | 0.24771 | 0.016684 | -0.046175 to 0.079244 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | tech | 20 | 41 (35 separate) | 25 | 25 | 0.24997 | 0.23967 | 0.010293 | -0.057722 to 0.08676 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | tech | 60 | 13 (5 separate) | 8 | 8 | 0.24899 | 0.23976 | 0.0092312 | -0.031585 to 0.034819 | too few | 0 | 0 | — | too few |
| tech-shock | qqq | 5 | 42 (40 separate) | 14 | 21 | 0.26421 | 0.25571 | 0.0084972 | -0.068915 to 0.089959 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | qqq | 20 | 41 (35 separate) | 24 | 24 | 0.25826 | 0.24519 | 0.013066 | -0.033325 to 0.062267 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | qqq | 60 | 13 (5 separate) | 7 | 7 | 0.27409 | 0.26443 | 0.0096643 | -0.020765 to 0.027207 | too few | 0 | 0 | — | too few |
| tech-shock | spy | 5 | 42 (40 separate) | 22 | 23 | 0.25985 | 0.2492 | 0.010642 | -0.016427 to 0.039574 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | spy | 20 | 41 (35 separate) | 25 | 25 | 0.26139 | 0.24036 | 0.021036 | -0.025804 to 0.074562 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | spy | 60 | 13 (5 separate) | 8 | 8 | 0.26015 | 0.23914 | 0.02101 | -0.055165 to 0.073624 | too few | 0 | 0 | — | too few |

## ceo-exit

**ceo-exit** — Hand-picked CEO exits were selected with hindsight; each stock is compared with SPY. Exits close in time share market days, so cases are not fully independent.

| List | Asset | Days | n | Tool right | Baseline right | Tool Brier | Baseline Brier | Difference | Interval | Status | Live scored | Live paired | Live difference | Live status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ceo-exit | vs-spy | 20 | 12 (11 separate) | 3 | 8 | 0.26649 | 0.24491 | 0.021576 | -0.030773 to 0.06061 | no better than the baseline | 0 | 0 | — | too few |
