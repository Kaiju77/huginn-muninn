# Handoff (updated 6 December 2026)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Where things stand

- v1.0 is public and the daily runs on GitHub keep committing data and the brief to `main` (latest seen: "Daily data and brief 2026-12-05").
- 6 December: this folder is a fresh clone of GitHub `main`. The old local copies (`hm-review`, `hm-event`, the October ledger repo, `hm-01`) are in `projects/archive/huginn-muninn-old/`, with their git branches intact. Nothing in them is missing from GitHub except the parked ledger branches, which stay there.
- Tests: 518 run, all pass (review round 14 fixes included).
- The repo has no secrets: oil and gas prices stopped at 11 November and the AI screen is off. Kai has to add `EIA_API_KEY` and `GROQ_API_KEY`.

## Next

PLAN item 3 (CEO exits) is built, reviewed (round 14) and pushed, but not yet run on real prices. Waiting on Kai: the repo secret `TIINGO_API_KEY`, and whether `reports/ceo-exit.md` goes on the public site (decision 6; asked 6 December). Then run the fetch-prices workflow, check `reports/ceo-exit.md` and the HPQ split note in REVIEW.md round 14. Then Codex tests the new TESTING-NOTES line. Also item 1: the next daily run fetches oil prices again once `EIA_API_KEY` is in.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
