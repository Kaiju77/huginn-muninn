# Scorecard

Generated 2026-12-30.

One opener per episode. Lower Brier scores are better. The difference is tool minus baseline.
Each family uses 20,000 bootstrap draws per cell and Bonferroni intervals (1 − 0.05 / eligible cells). At least eight paired outcomes are required.
Cases whose outcome periods overlap share price moves. They are drawn together and count as one towards the eight; "separate" shows how many that leaves.
Live counts show all scored outcomes and those with both probabilities.

Backtest: 47 cells with at least eight separate cases. If the tool had no edge anywhere, the chance that any of them shows "beat the baseline" by luck alone would be at most 0.025 with exact intervals; with this few cases they are approximate and the real chance is higher. With the plain 95% test about 1.2 cells would pass by luck alone.

Live: 0 cells with at least eight separate cases. If the tool had no edge anywhere, the chance that any of them shows "beat the baseline" by luck alone would be at most 0.025 with exact intervals; with this few cases they are approximate and the real chance is higher. With the plain 95% test about 0.0 cells would pass by luck alone.

## mideast-conflict

**mideast-conflict** — Hand-picked Middle East cases were selected with hindsight.

**mideast-conflict-ucdp** — UCDP onsets follow a fixed rule. Historical records may arrive late or be revised.

| List | Asset | Days | n | Tool right | Baseline right | Tool Brier | Baseline Brier | Difference | Interval | Status | Live scored | Live paired | Live difference | Live status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mideast-conflict | brent | 5 | 15 | 5 | 9 | 0.27682 | 0.24474 | 0.032073 | -0.0098711 to 0.084007 | no better than the baseline | 1 | 1 | 0.026169 | too few |
| mideast-conflict | brent | 20 | 14 | 8 | 3 | 0.24786 | 0.28009 | -0.032226 | -0.11127 to 0.063897 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | brent | 60 | 13 | 7 | 3 | 0.25576 | 0.29508 | -0.039318 | -0.12594 to 0.067519 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | wti | 5 | 15 | 9 | 9 | 0.26098 | 0.2437 | 0.017283 | -0.026365 to 0.064204 | no better than the baseline | 1 | 1 | -0.014197 | too few |
| mideast-conflict | wti | 20 | 14 | 5 | 4 | 0.3036 | 0.27105 | 0.032543 | -0.075969 to 0.1555 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | wti | 60 | 13 | 7 | 3 | 0.25576 | 0.28902 | -0.033253 | -0.12349 to 0.074123 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | henry_hub | 5 | 12 | 7 | 7 | 0.26037 | 0.2464 | 0.013973 | -0.15256 to 0.20784 | no better than the baseline | 1 | 1 | 0.13849 | too few |
| mideast-conflict | henry_hub | 20 | 11 | 9 | 8 | 0.17695 | 0.24648 | -0.06953 | -0.17913 to 0.15103 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | henry_hub | 60 | 10 | 4 | 5 | 0.27911 | 0.25379 | 0.025325 | -0.043766 to 0.10223 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | usd_nok | 5 | 15 | 14 | 1 | 0.13827 | 0.25551 | -0.11724 | -0.17418 to -0.022077 | beat the baseline | 1 | 1 | -0.20224 | too few |
| mideast-conflict | usd_nok | 20 | 14 | 5 | 9 | 0.30638 | 0.24559 | 0.060791 | -0.09507 to 0.22136 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | usd_nok | 60 | 13 | 5 | 7 | 0.27903 | 0.2502 | 0.028836 | -0.010493 to 0.071953 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | gold | 5 | 9 | 5 | 3 | 0.25577 | 0.26435 | -0.008587 | -0.069529 to 0.066106 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | gold | 20 | 8 | 5 | 3 | 0.25608 | 0.26326 | -0.0071778 | -0.12077 to 0.14323 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | gold | 60 | 7 | 1 | 4 | 0.29036 | 0.25056 | 0.039804 | -0.13321 to 0.19937 | too few | 0 | 0 | — | too few |
| mideast-conflict | spy | 5 | 11 | 5 | 6 | 0.30786 | 0.24984 | 0.058016 | -0.18322 to 0.28306 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | spy | 20 | 10 | 7 | 7 | 0.24045 | 0.21646 | 0.023986 | -0.11119 to 0.24974 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | spy | 60 | 9 | 8 | 8 | 0.10774 | 0.1664 | -0.058658 | -0.13694 to 0.20407 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | defence | 5 | 9 | 4 | 5 | 0.26989 | 0.25009 | 0.019805 | -0.092748 to 0.12623 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | defence | 20 | 8 | 1 | 4 | 0.27243 | 0.27498 | -0.0025474 | -0.18776 to 0.18884 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict | defence | 60 | 7 | 3 | 3 | 0.32926 | 0.3129 | 0.016358 | -0.040052 to 0.073531 | too few | 0 | 0 | — | too few |
| mideast-conflict-ucdp | brent | 5 | 57 | 27 | 31 | 0.26164 | 0.24972 | 0.011918 | -0.017573 to 0.043602 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | brent | 20 | 57 | 26 | 28 | 0.26158 | 0.25134 | 0.01024 | -0.0045406 to 0.026202 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | brent | 60 | 54 (44 separate) | 28 | 31 | 0.25657 | 0.24501 | 0.011552 | -0.0031412 to 0.030491 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | wti | 5 | 57 | 25 | 27 | 0.26168 | 0.25184 | 0.0098392 | -0.015041 to 0.036 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | wti | 20 | 57 | 24 | 28 | 0.25928 | 0.25313 | 0.0061511 | -0.014192 to 0.025992 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | wti | 60 | 54 (44 separate) | 29 | 32 | 0.25897 | 0.24272 | 0.016255 | -0.013415 to 0.046926 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | henry_hub | 5 | 44 | 20 | 26 | 0.2568 | 0.24891 | 0.0078987 | -0.016625 to 0.033109 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | henry_hub | 20 | 44 | 19 | 24 | 0.26363 | 0.25266 | 0.01097 | -0.010077 to 0.032607 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | henry_hub | 60 | 44 (34 separate) | 27 | 23 | 0.23844 | 0.25012 | -0.011676 | -0.053308 to 0.041448 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | usd_nok | 5 | 57 | 32 | 24 | 0.25342 | 0.25133 | 0.0020887 | -0.039279 to 0.050289 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | usd_nok | 20 | 57 | 27 | 30 | 0.28017 | 0.24983 | 0.030341 | -0.031104 to 0.09931 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | usd_nok | 60 | 54 (44 separate) | 29 | 28 | 0.25916 | 0.25045 | 0.0087135 | -0.053146 to 0.07259 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | gold | 5 | 32 | 15 | 15 | 0.26389 | 0.25041 | 0.013473 | -0.03446 to 0.067027 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | gold | 20 | 32 | 12 | 15 | 0.26649 | 0.24746 | 0.019025 | -0.016579 to 0.058515 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | gold | 60 | 30 (22 separate) | 19 | 19 | 0.2502 | 0.22942 | 0.020771 | -0.053834 to 0.12446 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | spy | 5 | 41 | 28 | 28 | 0.22708 | 0.23214 | -0.0050592 | -0.046196 to 0.046843 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | spy | 20 | 41 | 32 | 32 | 0.1833 | 0.20193 | -0.018626 | -0.068066 to 0.038687 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | spy | 60 | 41 (31 separate) | 29 | 29 | 0.21332 | 0.2155 | -0.0021786 | -0.017423 to 0.012783 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | defence | 5 | 29 | 16 | 16 | 0.26174 | 0.25007 | 0.011673 | -0.016027 to 0.043267 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | defence | 20 | 29 | 19 | 19 | 0.24877 | 0.22737 | 0.021402 | -0.046637 to 0.11212 | no better than the baseline | 0 | 0 | — | too few |
| mideast-conflict-ucdp | defence | 60 | 27 (20 separate) | 21 | 21 | 0.18683 | 0.18104 | 0.00579 | -0.049699 to 0.091998 | no better than the baseline | 0 | 0 | — | too few |

## tech-shock

**tech-shock** — DeFiLlama thefts use a fixed rule. Disclosure can lag theft, and hand cases were selected with hindsight.

| List | Asset | Days | n | Tool right | Baseline right | Tool Brier | Baseline Brier | Difference | Interval | Status | Live scored | Live paired | Live difference | Live status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tech-shock | cyber | 5 | 39 (37 separate) | 21 | 22 | 0.25905 | 0.24672 | 0.012327 | -0.0073707 to 0.031384 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | cyber | 20 | 37 (32 separate) | 24 | 24 | 0.24932 | 0.2289 | 0.020419 | -0.044945 to 0.10061 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | cyber | 60 | 6 (4 separate) | 5 | 5 | 0.15846 | 0.18285 | -0.024393 | -0.047931 to 0.076284 | too few | 0 | 0 | — | too few |
| tech-shock | qqq | 5 | 42 (40 separate) | 14 | 21 | 0.26421 | 0.25571 | 0.0084972 | -0.068547 to 0.088254 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | qqq | 20 | 41 (35 separate) | 24 | 24 | 0.25826 | 0.24519 | 0.013066 | -0.032644 to 0.061123 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | qqq | 60 | 13 (5 separate) | 7 | 7 | 0.27409 | 0.26443 | 0.0096643 | -0.020765 to 0.027207 | too few | 0 | 0 | — | too few |
| tech-shock | spy | 5 | 42 (40 separate) | 22 | 23 | 0.25985 | 0.2492 | 0.010642 | -0.016269 to 0.038 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | spy | 20 | 41 (35 separate) | 25 | 25 | 0.26139 | 0.24036 | 0.021036 | -0.025191 to 0.074107 | no better than the baseline | 0 | 0 | — | too few |
| tech-shock | spy | 60 | 13 (5 separate) | 8 | 8 | 0.26015 | 0.23914 | 0.02101 | -0.055165 to 0.073624 | too few | 0 | 0 | — | too few |

## ceo-exit

**ceo-exit** — Hand-picked CEO exits were selected with hindsight; each stock is compared with SPY. Exits close in time share market days, so cases are not fully independent.

| List | Asset | Days | n | Tool right | Baseline right | Tool Brier | Baseline Brier | Difference | Interval | Status | Live scored | Live paired | Live difference | Live status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ceo-exit | vs-spy | 20 | 10 | 1 | 6 | 0.27108 | 0.24605 | 0.025035 | -0.040126 to 0.071795 | no better than the baseline | 0 | 0 | — | too few |
