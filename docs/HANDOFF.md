# Handoff (updated 13 December 2026)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Where things stand

- v1.0 is public and the daily runs on GitHub keep committing data and the brief to `main` (latest seen: "Daily data and brief 2026-12-05").
- 6 December: this folder is a fresh clone of GitHub `main`. The old local copies (`hm-review`, `hm-event`, the October ledger repo, `hm-01`) are in `projects/archive/huginn-muninn-old/`, with their git branches intact. Nothing in them is missing from GitHub except the parked ledger branches, which stay there.
- Tests: 549 run, 547 passed and 2 Streamlit checks skipped.
- PLAN 5a is built and merged (review round 16, nothing to fix). The Tiingo fetch covers the CEO catalog and nine market assets; the Middle East study covers eight assets. Open: the first real Bitcoin fetch on the daily run (and the first year Tiingo serves), and the Streamlit page check.
- The last manual daily run restored oil and stock prices. GDELT often returns HTTP 429. PLAN item 4 adds nine public news feeds as a second source.

## Next

PLAN item 5b, one event category per session. Kai picks the order (asked 13 December). No Anthropic API account until 5d is tested with a stand-in. Open from item 3: the HPQ split note (REVIEW.md round 14) and the Streamlit page check. For Kai: the UCDP token.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
