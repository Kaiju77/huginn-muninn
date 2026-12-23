# Handoff (updated 22 December 2026)

For the next session. Read `CLAUDE.md`, then `docs/VISION.md` and `docs/PLAN.md`. The way of working is in `~/.claude/CLAUDE.md`.

## Where things stand

- v1.0 is public and the daily runs on GitHub keep committing data and the brief to `main` (latest seen: "Daily data and brief 2026-12-05").
- 6 December: this folder is a fresh clone of GitHub `main`. The old local copies (`hm-review`, `hm-event`, the October ledger repo, `hm-01`) are in `projects/archive/huginn-muninn-old/`, with their git branches intact. Nothing in them is missing from GitHub except the parked ledger branches, which stay there.
- Tests: 619 run, 617 passed and 2 Streamlit checks skipped.
- PLAN 5a is built and merged (review round 16, nothing to fix). The Tiingo fetch covers the CEO catalog and nine market assets; the Middle East study covers eight assets. Open: the first real Bitcoin fetch on the daily run (and the first year Tiingo serves), and the Streamlit page check.
- PLAN item 5b-1 (tech and security shocks) is built and reviewed (round 17): 23 cases, measured on Bitcoin, cybersecurity, tech, Nasdaq and S&P 500. The first real figures come from the next daily run with Tiingo prices (`reports/tech-shock.md`). Asked Kai whether it goes on the public site.
- PLAN 6a (tech, security and crypto headlines) is built and reviewed (round 18): six more feeds, `data/news/tech.json`, a "Tech and security" section in the brief. Its base-rate figures are switched off (`TECH_FIGURES_IN_BRIEF` in `scripts/daily_report.py`) until Kai has tested the tech-shock report (Kai, 13 December).
- PLAN 6b (SEC 8-K item 5.02 filings in the brief's CEO section) is built and reviewed (round 19). Kai added the `EDGAR_CONTACT` secret on 13 December; the next daily run should write `data/news/sec_8k.json` (check its TESTING-NOTES line).
- PLAN 6c(i) (crypto thefts from DeFiLlama as a rule-based case list) is built and reviewed (round 20); 601 tests. The daily run refreshes `data/events/tech-shock-defillama.csv` and writes `reports/crypto-hack-comparison.md` (not public); the tech-shock study now uses 32 DeFiLlama theft episodes instead of 5 hand-picked ones. 6c(ii) waits on the UCDP token; 6c(iii) stays later.
- 14 December: `UCDP_TOKEN` is on the repo and the first UCDP run worked: 65 rule-based conflict episodes, 5 agreements with the hand list, and its base rates did no better than the baseline in the backtest (input for item 7). The weekly run (Mondays) keeps it current.
- PLAN 7a and 7b (scorecard, live log for UCDP and DeFiLlama lists) are built and reviewed (round 21), 18 December. The next daily run writes `reports/scorecard.md` and `data/scorecard.json` (not public) and adds the `category` column to the prediction log; its first run logs all eight Middle East assets, so the row count jumps once.
- PLAN 5c (radar at the top of the brief, colour-coded) and item 8 (local-only My holdings page reading `data/radar.json`) are built and reviewed (rounds 25-27), 19 December; 656 tests; cards simplified after Kai saw them, `e2e/holdings_check.py` passes. Streamlit and Playwright's headless browser are now installed on this PC.
- PLAN item 9 (private hosted app) is built and reviewed (round 28), 20 December; 666 tests. The private repo `Kaiju77/huginn-muninn-private` holds the starter and Kai's holdings file; Kai deploys it on Streamlit Community Cloud himself (sign-up, OAuth), then checks in a private window that it asks for sign-in.
- PLAN item 10 (professional look for My holdings, light and dark) is built and reviewed (round 29), 22 December; 675 tests. The private repo holds copies of the starter, `requirements.txt` and `.streamlit/config.toml`. Kai has deployed the app and confirmed that a private window asks for sign-in (22 December). Holdings are entered in the private repo (23 December). Left: Kai looks at the page on the phone.
- PLAN item 11 (long-term savings page) is built and reviewed (round 30), 23 December; 697 tests. The app fetches its history itself (cache in `data/private/savings/`, or a temporary folder when hosted). Next: Kai looks at it on the phone.
- Kai set the mission of the private version on 23 December (VISION). Proposed next item, waiting for Kai's years to retirement: an overview of pension and savings together (split, his own horizon, what a change in monthly amount, fee or split did historically, and whether a current fall is within the normal range).
- The last manual daily run restored oil and stock prices. GDELT often returns HTTP 429. PLAN item 4 adds nine public news feeds as a second source.

## Next

19 December: tested 5b-1, 6a, 6b, 6c and UCDP against the 18 December run (review round 24, 628 tests). UCDP passes. Two fixes wait on the next daily run: Bitcoin prices stopped at 2023-09-08 (the crypto fetch is now paged) and JPM and MS failed the SEC check (size limit raised). After that run, `python scripts/check_outputs.py` should print "0 failed"; then tick 5b-1, 6b and 6c, and check the 7a-7d lines (`reports/scorecard.md`, `reports/latest.md`). 6a is ticked (Kai accepts the odd off-topic headline). Also check the new 5c and 8 lines once the run writes `data/radar.json`. Next in the plan: 5d (analyst note per radar event, paid API, Kai opens the account only when it is ready); otherwise the next item is chosen with Kai once the first scorecard shows which categories beat the baseline. Codex Astra 6.3 resets around 24 December; its sandbox cannot write git (build in a separate clone and apply its patch). Browser checks for 5a and the Streamlit page are still open.

## Known loose ends

- GitHub starts scheduled runs hours late; GDELT sometimes refuses fetches (retries log the status).
- `HUMAN_TASKS.md` lists ledger-era decisions (EDGAR contact, FRED, SSB); they matter only if the parked ledger returns.

## Practical notes

- Pull before working: the daily workflow commits to `main` every day.
- The repo is public: never commit keys, private financial data or personal details.
