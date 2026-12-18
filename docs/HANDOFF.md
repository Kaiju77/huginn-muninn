# Handoff (updated 18 December 2026)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Where things stand

- v1.0 is public and the daily runs on GitHub keep committing data and the brief to `main` (latest seen: "Daily data and brief 2026-12-05").
- 6 December: this folder is a fresh clone of GitHub `main`. The old local copies (`hm-review`, `hm-event`, the October ledger repo, `hm-01`) are in `projects/archive/huginn-muninn-old/`, with their git branches intact. Nothing in them is missing from GitHub except the parked ledger branches, which stay there.
- Tests: 610 run, 608 passed and 2 Streamlit checks skipped.
- PLAN 5a is built and merged (review round 16, nothing to fix). The Tiingo fetch covers the CEO catalog and nine market assets; the Middle East study covers eight assets. Open: the first real Bitcoin fetch on the daily run (and the first year Tiingo serves), and the Streamlit page check.
- PLAN item 5b-1 (tech and security shocks) is built and reviewed (round 17): 23 cases, measured on Bitcoin, cybersecurity, tech, Nasdaq and S&P 500. The first real figures come from the next daily run with Tiingo prices (`reports/tech-shock.md`). Asked Kai whether it goes on the public site.
- PLAN 6a (tech, security and crypto headlines) is built and reviewed (round 18): six more feeds, `data/news/tech.json`, a "Tech and security" section in the brief. Its base-rate figures are switched off (`TECH_FIGURES_IN_BRIEF` in `scripts/daily_report.py`) until Kai has tested the tech-shock report (Kai, 13 December).
- PLAN 6b (SEC 8-K item 5.02 filings in the brief's CEO section) is built and reviewed (round 19). Kai added the `EDGAR_CONTACT` secret on 13 December; the next daily run should write `data/news/sec_8k.json` (check its TESTING-NOTES line).
- PLAN 6c(i) (crypto thefts from DeFiLlama as a rule-based case list) is built and reviewed (round 20); 601 tests. The daily run refreshes `data/events/tech-shock-defillama.csv` and writes `reports/crypto-hack-comparison.md` (not public); the tech-shock study now uses 32 DeFiLlama theft episodes instead of 5 hand-picked ones. 6c(ii) waits on the UCDP token; 6c(iii) stays later.
- 14 December: `UCDP_TOKEN` is on the repo and the first UCDP run worked: 65 rule-based conflict episodes, 5 agreements with the hand list, and its base rates did no better than the baseline in the backtest (input for item 7). The weekly run (Mondays) keeps it current.
- PLAN 7a and 7b (scorecard, live log for UCDP and DeFiLlama lists) are built and reviewed (round 21), 18 December. The next daily run writes `reports/scorecard.md` and `data/scorecard.json` (not public) and adds the `category` column to the prediction log; its first run logs all eight Middle East assets, so the row count jumps once.
- The last manual daily run restored oil and stock prices. GDELT often returns HTTP 429. PLAN item 4 adds nine public news feeds as a second source.

## Next

PLAN 7c (track record in the brief) is next: a routine build for Codex Sol; it can start now (its tests use their own scorecard data, and the brief falls back when `data/scorecard.json` is missing). Real output shows after the next daily run writes `data/scorecard.json`. Then 7d (CEO exits) for Astra 6.3; the Codex allowance reset on 18 December and next resets around 24 December. Check the 6a, 6b, 6c and 5b-1 TESTING-NOTES lines after the next daily run (`data/news/tech.json`, `data/news/sec_8k.json`, `data/events/tech-shock-defillama.csv`, `reports/crypto-hack-comparison.md`, `reports/tech-shock.md`); the tech-shock report stays off the public site until Kai has tested it. Codex's sandbox still cannot write git: build in a separate clone and import its bundle. Browser checks for 5a and the Streamlit page are still open.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
