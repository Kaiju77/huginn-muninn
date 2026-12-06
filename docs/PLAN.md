# Huginn & Muninn: plan

The older roadmap is `ROADMAP.md`; the step-by-step history is `NEXT.md`; review findings are in `REVIEW.md`. From 6 December 2026 this file is the plan.

## Done

- v1 (11 November 2026): catalog `data/events/mideast-conflict.csv`, prices for Brent, WTI, Henry Hub and USD/NOK, the event-study engine (`study.py`), the Streamlit page, the daily brief (`reports/latest.md`), event suggestions and the `approve-event` workflow.
- 12 November: AI headline screen (Groq), walk-forward backtest (`reports/calibration.md`), live prediction log, the rule-based UCDP catalog and its comparison with the hand list. Review rounds 1 to 13, every finding fixed.
- 14 November: v1.0 public (site and clean repo).

## Next

1. **Kai's open setup (from NEXT.md 14i2), check first.** Secrets `EIA_API_KEY` and `GROQ_API_KEY` on the new repo (without them prices and the AI screen stop updating; the daily runs on GitHub show whether they work); the UCDP token request, then `UCDP_TOKEN`; decide candidate `c-20261112-hormuz-gulf`. The next session checks the latest daily run and the brief, and asks Kai only for what is still missing.
2. **One test fails on Windows:** `test_review_round7.P3StrictDate.test_compact_date_rejected` gets exit code 9009 (a command not found on Windows). Make it start Python with `sys.executable` so it passes on Kai's PC and on GitHub.
3. **v2: more events, more assets** (`ROADMAP.md`): the next category, with Kai choosing which (`ceo-exit-scandal` in `ideas.md`, M&A, sanctions, central bank surprises). Design it here before building.

## Later ideas (not scheduled)

- See `ideas.md` (investor-commentary panel, CEO exits) and `ROADMAP.md` v3 (live intake).
