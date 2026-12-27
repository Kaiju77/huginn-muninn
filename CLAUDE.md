# Working on Huginn & Muninn (for any coding agent or developer)

Read `docs/VISION.md` (what it is and what Kai has decided), `docs/PLAN.md` (what to build, in order) and `docs/HANDOFF.md` (where things stand) first, and the method rules in `PROJECT_STATE.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Run and test

```
git pull                                     the daily workflow commits to main every day
python -m unittest discover -s tests         all tests pass before and after every change (about 55 s)
    faster (17 s): the same with -p "test_[a-c]*.py", "test_[d-h]*.py", "test_[i-q]*.py", "test_[r-z]*.py",
    as four commands for `brief.mjs --parallel`; add up the four test counts
python scripts/event_study.py --category mideast-conflict --asset brent
streamlit run app/streamlit_app.py           the results page (requirements-app.txt)
python e2e/hosted_check.py                   browser check for the private hosted app (runs hosted/streamlit_app.py)
python e2e/holdings_check.py                 browser check for the My holdings page (Playwright)
python e2e/savings_check.py                  browser check for the Long-term savings page
python e2e/goal_check.py                     browser check for the My goal page
python e2e/plan_check.py                     browser check for the My plan page
```

Python, standard library only for the core (Streamlit only for the page).

## Layout

| Path | What it is | Rule of thumb |
| --- | --- | --- |
| `src/huginn_muninn/study.py`, `calibration.py`, `compare.py`, `predictions.py` | Event study, backtest, catalog comparison, prediction log | Pure functions; every probability with n, 95% CI and range; no look-ahead |
| `src/huginn_muninn/catalog.py`, `candidates.py`, `ai_screen.py`, `ucdp_events.py` | Event catalogs, headline screening, suggested events | Model output is validated before use; it never sets a probability |
| `src/huginn_muninn/savings.py`, `savings_data.py`, `goal.py`, `my_plan.py`, `tax.py` | Long-term savings, My goal and My plan pages: history of a monthly plan | The French library's data may not be redistributed: never commit or publish it |
| `src/huginn_muninn/holdings.py`, `fund_prices.py` | My holdings: the list, and fund values from units times a daily price | Only the ISIN may be sent; a failed price never hides a holding |
| `src/huginn_muninn/prices.py`, `assets.py`, `ingest/` | Price series and the allowlisted fetch client | New hosts go on the allowlist; never print a URL with a key |
| `src/huginn_muninn/ledger.py`, `onboarding.py`, `prototype.py`, `desk.py` (and accounting, snapshot, allocation, evidence) | The parked ledger prototype | Keep its tests passing; no new features |
| `scripts/` | Command-line entry points used by the workflows | Thin; logic lives in `src/` |
| `research/` | One-off tests (needs numpy, pandas and outside data, never committed) | Rules go in PLAN before the first run |
| `data/`, `reports/` | Events, prices, the daily brief and reports | Written by the workflows; the site publishes only the front page (`front_page.py`) and the five reports in `scripts/build_site.py` PAGES |
| `.github/workflows/` | Tests, daily prices and brief, UCDP, approve-event, Pages | Keys are repo secrets only |
| `docs/` | VISION, PLAN, HANDOFF, TESTING-NOTES; older docs and `docs/archive/` | Kai's decisions go in VISION, dated |
| `PROJECT_STATE.md`, `ROADMAP.md`, `NEXT.md`, `REVIEW.md`, `ideas.md` | Method rules, older roadmap, history, review log, ideas | New ideas go in `ideas.md`; review findings in `REVIEW.md` |

## Conventions

- Every probability shown has n, a 95% CI and a range; below n = 8, "too few" and no percentage. No look-ahead. Compare with the baseline.
- Base rates are history, never "buy now". Investor quotes are labelled commentary, never an input.
- Plain, functional names in code (the product name stays as Kai chose it).
- Reviews: after each change set, an independent reviewer agent (fresh context, runs all tests, tries to break things); fix every finding with a regression test and log it in `REVIEW.md`. Codex is optional for an outside check (`docs/CODEX_AUTOMATION.md`).
- Commit small, with a message that says what changed for Kai. Pushing to `main` has Kai's standing OK once the tests pass.

## Things that have bitten us

- Old QA once "passed" with 0 tests run. Check the test count.
- Tests that start `python3` fail on Windows (exit 9009); use `sys.executable`.
- A headline injected markup into the public page (review round 13); escape everything published (`mdsafe.py`).
- GitHub starts scheduled runs hours late.
- Holdings live only in `data/private/` (gitignored). Tests and check scripts use `HM_HOLDINGS_PATH` and `HM_RADAR_PATH`, never the real file.
- The brief prints emoji (the radar's colours); a Windows console needs UTF-8 output, which `main` sets.

## Ask Kai before

Changing a decision in `docs/VISION.md`, adding a dependency or external service, anything that costs money (paid APIs included), deleting data, force-pushing, deploying or publishing anything new, widening the sprint (a new category or asset). Never commit keys, private financial data or personal details: the repo is public.
