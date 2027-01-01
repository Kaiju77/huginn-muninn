# Handoff (updated 2 January 2027)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`. Finished plan items: `docs/archive/PLAN-BUILT.md`.

## Where things stand

- The public site and the daily runs work; the daily run commits data and the brief to `main`.
- Built and reviewed: PLAN items 4, 5a, 5b-1, 5c, 6a, 6b, 6c(i), 7a, 7b, 8, 9, 10, 11, 12, 13a, 13b, 14, 15, 16 (test only), 17, 18, 19 (shorter daily brief, `plain.py`), 20, 21, 22, 23 (My plan until 1 year is left) 24 (tax for a share savings account, ASK) and 25 (growth explained). Last review: round 49. 871 tests, five browser checks.
- The public site (item 15) opens on a front page for employers (`front_page.py`, figures computed at build); the brief is at `brief.html`. Tiingo prices are never written to the log or a report. The twelve old cells were taken out of the public history on 31 December (Kai's yes), so commit ids since 19 December changed: a clone from before that must be made again, never pushed.
- Item 18 (30 December) fixed the must-fix faults from the outside review (`docs/archive/ASTRA-REVIEW-2026-12-29.md`). The daily run now writes the scorecard before the brief, checks itself (`scripts/check_run.py`), and labels a partial run in the brief and on the site (`data/run_status.json`). A partial run ends red on purpose.
- The scorecard so far: 1 of 57 backtest cells beats the baseline (USD/NOK, 5 days). The event signals do not say where to put savings.
- Early-warning test (item 16, `reports/early-warning.md`): warnings before conflicts and shocks do not say what to buy. No page for it; instead My plan (item 17) is the private app's first page. Its new job figures and fall rule in the private `goal.json` are suggestions Kai has not confirmed.
- The private app (Streamlit Community Cloud, repo `Kaiju77/huginn-muninn-private`) is deployed and asks for sign-in. It fetches this repo's `main` within about an hour, so page changes reach it without a deploy. By hand, in the private repo only: the starter, `requirements.txt`, the theme, `private/holdings.csv` and `private/goal.json` (starting values for My goal; keys in PLAN item 12).
- Mission of the private version (VISION, 23 December): long-term growth of Kai's pension and savings, with evidence, never fund picks.
- Fund values (item 14): `private/holdings.csv` has units, the day they were read and an assumed monthly payment; the app gets daily prices from Storebrand's open fund data. Change units and `units_on` together. Ask Kai for new units in early January (bond funds pay out at year end).
- My goal (items 12, 13a, 13b): Kai fills in the numbers on the page. Typed numbers are not kept; to keep one, put it in `private/goal.json`.

## Next

- Kai: which own savings are in an ASK, and what was paid in? Goes in the private `goal.json` as `ask` (`holdings`: exact names, `paid_in`); `paid_in` outside it is then for the rest. Until then the tax treats all as an ordinary account.
- From the outside review only the list of missing pension figures (D2) is not built.
- Eye: recheck of "Today in short" and "Conflicts elsewhere".

0. My plan is "provisional" while the state pension in the private `goal.json` is for a later stop than planned. Two private figures would settle it: NAV's estimate for the planned stop, and `paid_in` (what Kai paid in for the own savings held today; optional).
1. Kai tries the goal slider on My plan and may choose a new goal (`wanted` in the private `goal.json`).
   Kai looks at My goal with the new job switch. Kai's figures are in the private `goal.json`; still missing: NAV's state pension from 67 if work stops at 62 or 65 (Norsk Pensjon could not start it at 62). The eye: lines in TESTING-NOTES are open.
2. The daily run of 27 December passed `python scripts/check_outputs.py`; items 4, 5b-1, 6b and 6c are ticked, and the Bitcoin and JPM/MS fixes work. The tech-shock base rates stay out of the public brief (VISION, 27 December). Open: eye: parts of 5c, 7a and 7c; 7d needs a day with a CEO headline.
3. Later, with Kai: 5d analyst notes (paid API, only when ready); US history since 1871 (PLAN 13c, new source, ask first).

## Known loose ends

- The tax rates in `tax.py` are for 2027: renew them every January (checked against the Ministry's table on 29 December 2026; source in the file).
- A slow source can hold the first load of the savings pages for up to about 3 minutes.
- GitHub starts scheduled runs hours late; GDELT often refuses fetches (HTTP 429).
- `HUMAN_TASKS.md` lists ledger-era decisions; they matter only if the parked ledger returns.
- 6c(iii) and the browser check for 5a are open.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details, Kai's age and amounts included.
- Codex cannot write git in its sandbox; when its allowance is spent, routine builds go to the `builder` subagent.
