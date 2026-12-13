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

PLAN item 5b, next event type (M&A, central bank surprises or sanctions), one per session; Kai picks the order. Check `reports/tech-shock.md` after the next daily run (TESTING-NOTES line). Codex allowance was spent on 13 December (reset that afternoon); browser checks for 5a and the Streamlit page wait for it. No Anthropic API account until 5d is tested with a stand-in. Open from item 3: the HPQ split note (REVIEW.md round 14) and the Streamlit page check. For Kai: the UCDP token.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
