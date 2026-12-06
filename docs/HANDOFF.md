# Handoff (updated 6 December 2026)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Where things stand

- v1.0 is public and the daily runs on GitHub keep committing data and the brief to `main` (latest seen: "Daily data and brief 2026-12-05").
- 6 December: this folder is a fresh clone of GitHub `main`. The old local copies (`hm-review`, `hm-event`, the October ledger repo, `hm-01`) are in `projects/archive/huginn-muninn-old/`, with their git branches intact. Nothing in them is missing from GitHub except the parked ledger branches, which stay there.
- Tests: 473 run, all pass (the Windows-only failure is fixed).
- The repo has no secrets: oil and gas prices stopped at 11 November and the AI screen is off. Kai has to add `EIA_API_KEY` and `GROQ_API_KEY`.

## Next

PLAN item 3 (CEO exits) is designed. Building waits for Kai: OK on the category, OK on Tiingo, and the `TIINGO_API_KEY` secret. Then hand it to the builder. Also confirm item 1: the next daily run fetches prices again once the keys are in.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
