# Handoff (updated 13 December 2026)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Where things stand

- v1.0 is public and the daily runs on GitHub keep committing data and the brief to `main` (latest seen: "Daily data and brief 2026-12-05").
- 6 December: this folder is a fresh clone of GitHub `main`. The old local copies (`hm-review`, `hm-event`, the October ledger repo, `hm-01`) are in `projects/archive/huginn-muninn-old/`, with their git branches intact. Nothing in them is missing from GitHub except the parked ledger branches, which stay there.
- Tests: 562 run, 560 passed and 2 Streamlit checks skipped.
- PLAN 5a is built and merged (review round 16, nothing to fix). The Tiingo fetch covers the CEO catalog and nine market assets; the Middle East study covers eight assets. Open: the first real Bitcoin fetch on the daily run (and the first year Tiingo serves), and the Streamlit page check.
- PLAN item 5b-1 (tech and security shocks) is built and reviewed (round 17): 23 cases, measured on Bitcoin, cybersecurity, tech, Nasdaq and S&P 500. The first real figures come from the next daily run with Tiingo prices (`reports/tech-shock.md`). Asked Kai whether it goes on the public site.
- The last manual daily run restored oil and stock prices. GDELT often returns HTTP 429. PLAN item 4 adds nine public news feeds as a second source.

## Next

PLAN item 6 (wider data coverage), designed 13 December; Kai approved all three sources; build 6a first, one part per session (6a, 6b, 6c). Then item 7 (self-check, rule-based trust, Kai 13 December), then the rest of 5b. Check `reports/tech-shock.md` after the next daily run (TESTING-NOTES line); it stays off the public site until Kai has tested it. Codex browser checks for 5a and the Streamlit page wait for the Codex allowance. For Kai: the UCDP token, and the `EDGAR_CONTACT` secret before 6b goes live.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
