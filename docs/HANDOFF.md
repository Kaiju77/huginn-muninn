# Handoff (updated 6 December 2026)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Where things stand

- v1.0 is public and the daily runs on GitHub keep committing data and the brief to `main` (latest seen: "Daily data and brief 2026-12-05").
- 6 December: this folder is a fresh clone of GitHub `main`. The old local copies (`hm-review`, `hm-event`, the October ledger repo, `hm-01`) are in `projects/archive/huginn-muninn-old/`, with their git branches intact. Nothing in them is missing from GitHub except the parked ledger branches, which stay there.
- Tests: 543 run, all pass (1 skipped).
- 13 December: all three secrets are on the repo and a manual daily run succeeded; oil and stock prices work again. GDELT headlines fail on most runs (HTTP 429), so the AI screen and the CEO headline section are often empty; PLAN item 4 (built 13 December, not yet committed or run on the runner) adds 9 public news feeds as a second headline source. `reports/ceo-exit.md` has its first real figures.

## Next

PLAN item 5 (market-impact radar), one step per session: 5a (more assets) first, then 5b, 5c, 5d. Kai chose Claude Opus 5.5 for the notes; no API account until 5d is tested with a stand-in. Open from item 3: the HPQ split note (REVIEW.md round 14), the Streamlit page check. For Kai: the UCDP token.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
