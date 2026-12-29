Review by Codex Astra 6.3 (medium), 2026-12-29, read-only on a copy without private data.

# Independent review

Read-only, offline review of the supplied copy. No files changed, no tests run, no private data accessed. Official Norwegian tax rates remain **UNSURE** because outside services were prohibited.

## A. Scores

| Area | Score | Verdict |
|---|---:|---|
| Trust in savings numbers | 7/10 | Good calculations, some consequential assumptions |
| Trust in event statistics | 6/10 | Strong safeguards, uncertainty still understated |
| Usefulness | 7/10 | My plan answers a real question. The brief takes too long |
| Simplicity | 6/10 | Too much repeated evidence |
| Privacy | 8/10 | Good current safeguards, known historical exposure |
| **Overall** | **7/10** | Worth continuing. Fix confidence and freshness first |

## B. Faults, worst first

### 1. Retirement age can silently change — CERTAIN

`goal.py` · `load`, `stop_range`

Suppose someone aged 59 plans to stop at 62. A year later, the minimum allowed stop age becomes 63. The saved choice of 62 becomes invalid and the code substitutes **65**.

That silently adds three working years. At 5,000 kr monthly, that means 180,000 kr extra contributions before returns, plus fewer retirement years.

**Impact: Very high.** The plan can appear healthier because the target changed.

**Smallest fix:** Preserve the chosen age and explain when the historical model cannot calculate it. Never silently move retirement.

### 2. Missing pension figures can make the plan look achievable — CERTAIN

`goal.py` · `pension`, `plan`  
`my_plan.py` · `tracks`, `summary_card`

Stopping at 62 can use the pension estimate for working until 67. The page acknowledges this, but still awards green.

If the estimate is 25,000 kr monthly and the actual entitlement is 21,000 kr, the difference over ages 67–87 is **960,000 kr**.

**Impact: Very high.** Particularly relevant because the handoff identifies missing early-retirement estimates.

**Smallest fix:** Make the status explicitly provisional whenever it depends on a later retirement estimate. Put that qualification beside the status.

### 3. The daily brief can publish yesterday's verdict — CERTAIN

`.github/workflows/fetch-prices.yml` · commit step  
`scripts/daily_report.py` · `load_track_record`

The workflow generates the brief before rebuilding the scorecard.

When a cell moves from seven to eight scored predictions, the published brief can still use the previous verdict while the scorecard shows the new one.

**Impact: High.** Two public pages can disagree after a successful run.

**Smallest fix:** Generate the scorecard before the final brief and radar. Use the same run date throughout.

### 4. Failed runs can publish incomplete results — CERTAIN

`fetch-prices.yml`, `pages.yml` · publication jobs  
`scripts/daily_report.py` · `main`  
`scripts/check_outputs.py` · `check`

A failed scorecard can be committed alongside a fresh brief before the workflow reports failure. Pages runs after completion, including failed runs. Radar writing can fail while returning exit code zero.

The output checker is absent from the daily workflow. It would also accept five equally stale technology price series because it compares them against one another.

**Impact: High.** A report dated today can contain old evidence.

**Smallest fix:** Validate required outputs before committing. Check absolute freshness and matching dates. Publish partial coverage only when explicitly labelled.

### 5. Overlapping event outcomes receive too much statistical weight — CERTAIN

`study.py` · `run_study`  
`calibration.py` · `bootstrap_diff`

Two UCDP episodes dated 3 December 2023 and 4 January 2024 have USD/NOK entry closes just 20 observations apart. Their 60-day outcomes share **40 of 60 trading days**.

The bootstrap resamples them individually. Wilson intervals likewise treat each event as a separate observation.

**Impact: High.** Intervals can be too narrow. This does not establish that the single five-day winner is wrong.

**Smallest fix:** Group overlapping outcome windows for uncertainty calculations and report the independent group count. Retain the existing multiple-testing correction.

### 6. After-tax savings assume away existing gains — CERTAIN

`tax.py` · `gain_share`  
`my_plan.py` · `meaning_body`

A portfolio worth 500,000 kr with 300,000 kr originally invested starts with 200,000 kr of gains. The model treats the entire 500,000 kr as contributed capital.

At its assumed share tax rate, that omits up to **75,680 kr** of tax before other adjustments.

**Impact: High** for established portfolios. Actual liability depends on account type and deductions.

**Smallest fix:** Disclose this assumption beside the after-tax figure. Allow original contributed capital when known.

**Tax rates and statutory treatment: UNSURE.** No official verification performed.

### 7. Radar colours ignore baseline uncertainty — CERTAIN

`radar.py` · `colour`, `asset_rank`

The supplied brief marks Henry Hub red. Its event interval is 12–49%, against a baseline of 50% with an interval of 45–55%.

The colour depends on clearing the baseline point by roughly one percentage point. The backtest itself reports no advantage.

**Impact: Medium.** A weak distinction becomes the first highlighted finding.

**Smallest fix:** Estimate uncertainty in the difference directly. Keep Kai's four colours.

### 8. Rounding can turn a missed goal green — CERTAIN

`my_plan.py` · `tracks`, `ways`

29,951 kr rounds to 30,000 kr and satisfies a 30,000 kr goal. Over 20 years the underlying shortfall is 11,760 kr. My goal compares unrounded contributions and can disagree.

**Impact: Low to medium.**

**Smallest fix:** Compare exact values and round only for display.

### 9. Historical Tiingo exposure — CERTAIN from handoff

`predictions.py` · `publishable`

The handoff records twelve previously committed raw-price cells. Current filtering removes them from new prediction outputs.

**Impact: Existing public-history exposure.** I did not independently inspect repository history.

**Question for Kai:** Should the public history be rewritten to remove those cells?

### What is sound

The inflation conversion, compounded share fees, workplace pension timing, and funding of early retirement gaps are coherent under the stated assumptions. Savings correctly distinguishes overlapping starts from separate periods.

Walk-forward calibration excludes outcomes ending on or after the event date. Baselines use non-overlapping windows. The scorecard applies Bonferroni correction.

I found no current publication path for personal amounts or holdings in the reviewed code. Tiingo keys use headers, and public site generation selects specific reports.

## C. Remove or simplify

- Collapse repeated five-day and twenty-day radar paragraphs into a comparison table.
- Show the strongest relevant movement and its date first. The supplied brief buries gas falling 9.7% on 22 December.
- Put detailed historical comparisons behind expandable sections.
- Keep My plan as the private opening page and the honest backtest result as the employer-facing opening page.

Kai can understand his savings position within a minute once loaded. Today's market significance takes longer.

## D. Missing things worth building

1. A retirement calculation that continues through the final three working years.
2. A visible pension-input completeness check.
3. Account-aware contributed-capital and tax estimates.
4. A daily freshness and coverage indicator.
5. A comparison of each monthly plan against the previous month, explaining what changed.

## E. Priorities

**Must fix before I am satisfied**

- Preserve the chosen retirement age.
- Qualify incomplete pension estimates.
- Correct publication order and validate freshness.
- Account for overlapping event outcomes.
- Disclose existing-gain assumptions and verify tax rates.

**Nice later**

- More careful radar colours.
- Exact goal comparisons.
- Shorter daily brief.
- Monthly plan comparisons.

**Your move:** Have Claude fix retirement-age preservation first. It is the most consequential fault in the private app.