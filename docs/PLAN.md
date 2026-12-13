# Huginn & Muninn: plan

The older roadmap is `ROADMAP.md`; the step-by-step history is `NEXT.md`; review findings are in `REVIEW.md`. From 6 December 2026 this file is the plan.

## Done

- v1 (11 November 2026): catalog `data/events/mideast-conflict.csv`, prices for Brent, WTI, Henry Hub and USD/NOK, the event-study engine (`study.py`), the Streamlit page, the daily brief (`reports/latest.md`), event suggestions and the `approve-event` workflow.
- 12 November: AI headline screen (Groq), walk-forward backtest (`reports/calibration.md`), live prediction log, the rule-based UCDP catalog and its comparison with the hand list. Review rounds 1 to 13, every finding fixed.
- 14 November: v1.0 public (site and clean repo).

## Next

1. **Kai's open setup (from NEXT.md 14i2), check first.** Secrets `EIA_API_KEY` and `GROQ_API_KEY` on the new repo (without them prices and the AI screen stop updating; the daily runs on GitHub show whether they work); the UCDP token request, then `UCDP_TOKEN`; decide candidate `c-20261112-hormuz-gulf`. The next session checks the latest daily run and the brief, and asks Kai only for what is still missing.
   - 13 December: all three secrets (`EIA_API_KEY`, `GROQ_API_KEY`, `TIINGO_API_KEY`) are on the repo; a manual fetch-prices run succeeded (oil to 8 December, stocks to 11 December, Groq screen ran). GDELT refused the headline fetch (HTTP 429, rate limit on shared GitHub runner addresses) on most runs from 8 to 13 December, so the brief fell back to old headlines and said "AI screen unavailable". Fixed: the workflow uses one run date even past midnight UTC, and the CEO headline query runs even when the main query fails. Open: a more reliable headline source (asked Kai 13 December). Still open: UCDP token, candidate `c-20261112-hormuz-gulf`.
   - 6 December check: the repo has no secrets at all (`gh secret list` is empty) and `fetch-prices` failed on 5 December; the brief still shows oil closes from 11 November and "AI screen unavailable". Waiting on Kai.
2. **One test fails on Windows.** Built 6 December: the test starts Python with `sys.executable`; 473 run, all pass.
3. **v2a: sudden CEO exits on large stocks** (design 6 December; building waits for Kai's OK on the questions below).

   *Why first:* it is Kai's own case (Nvidia, 12 November 2026) and asks the clearest question: after a sudden CEO exit, does the stock fall and come back, how far and how often?

   *Category* `ceo-exit`: a CEO of a large listed company (S&P 500 or similar) leaves with no announced succession plan: scandal, firing, sudden death or illness. Planned retirements are excluded. Hand list of 20 to 40 cases since about 2000, each with the public date and a source link (start: HP 2010, Uber 2017, Intel 2018, Wynn 2018, CBS 2018, McDonald's 2019, Boeing 2019, Nvidia 2026). Each case records ticker, date, reason (scandal / fired / health) and source; `data/events/ceo-exit.csv` with the same rules as the conflict catalog.

   *Asset:* the company's own stock, measured against the market (SPY) so a falling market is not read as an event effect. Entry `after_news`.

   *Figures per case and in total* (each with n, 95% CI and range; "too few" below n = 8): share of cases higher relative to the market after 5, 20, 60 and 250 trading days; the first-day move; the drop to the low and how many days that took; and the share that got back to the pre-news price within 20 and 60 days (the "dip and rebound" question). Baseline: the same stock on random days with no event.

   *Prices:* a new free source for stocks. Proposal: Tiingo, free account with a key (about 1,000 requests a day, adjusted daily prices back decades, also covers crypto, which v2b needs; limits to be confirmed on its pricing page). The free plan is for personal use, so the public site shows only the computed figures, never the raw Tiingo prices, and the price files stay out of the repo if its terms require it. Secret `TIINGO_API_KEY`; host `api.tiingo.com` added to the allowlist. Rejected: Yahoo/yfinance (unofficial, terms do not allow it, breaks without notice); Alpha Vantage (25 requests a day is too few); CoinGecko free (crypto only, one year of history).

   *Brief and page:* when a headline in the daily screen names a CEO leaving a listed company, the brief shows it as a candidate with that stock's base rate next to it. The Streamlit page gets the category.

   *Needs from Kai:* (a) OK to add `ceo-exit` as a category; (b) OK to use Tiingo, then a free Tiingo account and its key as the repo secret `TIINGO_API_KEY`.

   **Built 6 December 2026; first real run 13 December** (21 cases with prices; `reports/ceo-exit.md` and the site page are live). Catalog `data/events/ceo-exit.csv` (21 cases after review, every source opened; selection rule and exclusions in `data/events/README.md`); `src/huginn_muninn/ceo_exit.py` (the study), `ingest/tiingo.py` and `scripts/fetch_stock_prices.py` (key in a header, files in gitignored `data/prices/stocks/`, skips with exit 0 without a key); `scripts/event_study.py --category ceo-exit [--write-report]` writes `reports/ceo-exit.md`; the daily workflow runs these only when the secret exists; the brief has a "CEO exits" section fed by a second GDELT query (`data/news/ceo.json`); the Streamlit page has a category switch (not run here: streamlit is not installed on this machine).

   *Decisions inside item 3:*
   1. Prices are Tiingo adjusted closes for everything, including the "back at the pre-news price" question (raw prices are not stored). Dividends are therefore not read as drops.
   2. `date_public` in the catalog is the first trading day whose session could react (after-close and weekend news go to the next trading day), the same rule as the conflict catalog; the real announcement date is in `notes`.
   3. Drop to the low = lowest close from the entry through 60 trading days against the close before the news (0 if it never fell below it); days to the low only for cases that did fall.
   4. Recovery is judged only for cases whose entry close was below the pre-news close, and means a close at or above it within 20 or 60 trading days after the entry. Cases that rose on day 1 have nothing to recover and are not counted.
   5. Baseline: the same stocks, non-overlapping windows from each stock's first close, dropping any window that overlaps an event window (entry minus 1 to entry plus 250). For drop and recovery each window start plays the close before the news and the next close the entry.
   6. The `reports/ceo-exit.md` report is on the public site as "CEO exits" (Kai, 6 December). It holds computed figures only; raw Tiingo prices are never published.
   7. The catalog is 21 cases (22 built; Intel 2018 removed in review as it came with a raised forecast). Nvidia is dated 12 November (the press release's date; Wikipedia says the board acted on 11 November) and was reversed on 23 November; kept in with a note.
   8. The headline screen for the brief uses its own GDELT query (`fetch_news.py` writes `data/news/ceo.json`) because the existing oil/Middle East query would never return CEO headlines. A hit needs "CEO" or "chief executive", a leaving word, and a company from a fixed list (the catalog's companies plus about 45 well-known large ones). Recall first; a person reads each hit.
   9. `load_catalog` now accepts the two extra columns `ticker` and `reason` (conflict catalogs unchanged).

   *Afterwards (v2b, not designed yet):* tech and security shocks (the quantum-encryption case: Bitcoin down, security stocks up) and M&A (acquirer and target).

4. **Second headline source: free news feeds** (design 13 December; Kai approved the feeds the same day).

   *Why:* GDELT refused the fetch (HTTP 429) on most daily runs from 8 to 13 December, so the AI screen, the event suggestions and the CEO section had no headlines.

   *What:* `src/huginn_muninn/ingest/feeds.py` reads a fixed list of public RSS/Atom feeds (world and business sections of a few large outlets; each feed opened and checked before it goes on the list; no key, no account). Standard library only (`xml.etree`), with a size cap and any document with a DOCTYPE or entity refused. Each feed host goes on the allowlist. Items become the same article records GDELT gives (title, url, domain, seendate), keep only the last 48 hours, are de-duplicated by URL and title, and are merged into `data/news/latest.json` (the conflict query's keyword filter applied) and `data/news/ceo.json` (the CEO words applied). A failing feed is skipped and logged without the URL query; the run never fails because of a feed. When GDELT fails, the feeds alone fill the files, so the brief has fresh headlines.

   *Rules kept:* headlines are escaped where published; the 3+ sites rule for suggestions is unchanged (feeds count by their own domain); a feed never sets a probability.

   *Built (13 December 2026):* `ingest/feeds.py` (9 feeds, all opened and valid on 13 December: BBC World and Business, Guardian World and UK Business, Al Jazeera all, NYT World and Business, CNBC World and Business; France 24 and NPR also worked but were left out to keep the list short; none dropped as broken). `fetch_news.py` now runs GDELT, then the feeds once, then writes `latest.json` and `ceo.json` with `"sources": {"gdelt": "ok"|"failed", "feeds": n}`. GDELT failing with any feed ok gives fresh files and exit 0; exit 1 only when GDELT and every feed fail (old file kept). 16 new tests in `tests/test_feeds.py`; three older tests got the feed fetch injected so they never touch the network.

   Decisions inside item 4:
   1. Relevance filter for feed items in `latest.json`: a region word from `candidates.REGIONS` and (an escalation word or an energy word: oil, crude, brent, opec, natural gas, lng, pipeline, refinery, tanker), or a Norway/North Sea word and an energy word. Mirrors GDELT's QUERY without all of world news.
   2. Filter for `ceo.json`: a CEO word and a leaving word (`ceo_exit.CEO_WORDS`, `LEAVES`); the company check stays in `ceo_candidates`.
   3. Feed fetch uses its own small fetch in `feeds.py` (https only, allowlisted host, no redirects, 2 MB cap, 20 s timeout) rather than `ingest.client.Client`, which writes a response cache and caps at 1 MB (the Guardian feeds are about 150 KB, but the cache is not wanted for news). The five feed hosts are on `ALLOWLIST`; `test_ingest.py` asserts the exact list and was updated.
   4. Feed `domain` is the article link's host without `www.` (as GDELT gives it); `sourcecountry` is empty. The 3+ sites rule is unchanged.
   5. If GDELT's CEO query fails but feeds worked, `ceo.json` is still written (even with zero items), so the brief reads "no CEO headline today" rather than "unavailable".
   *First real run 13 December:* GDELT refused both queries (HTTP 429); the 9 feeds gave 5 relevant headlines, the Groq screen read them and suggested `c-20261212-gaza` (approved by Kai, dated 11 December). Review round 15 fixes are in (REVIEW.md).

5. **Market-impact radar** (design 13 December, from Kai's goal in VISION). Built in four steps, each its own session:

   *5a. More assets* (Tiingo, already approved): gold (GLD), S&P 500 (SPY), Nasdaq 100 (QQQ), Bitcoin (Tiingo crypto), and sector funds: energy (XLE), defence (ITA), cybersecurity (CIBR), technology (XLK), banks (KBE). Each category gets a category-to-assets table, so an event is measured on every asset it plausibly touches.

   *5a design (13 December):*
   - `assets.py`: `ASSETS` stays the four EIA/Norges Bank series, so `fetch_prices.py`, the brief's price table, the backtest, the prediction log and the catalog comparison do not change. A new tuple `MARKET_ASSETS` holds the Tiingo series with `source` `'tiingo'` (funds) or `'tiingo-crypto'` and `series` = the Tiingo ticker: `gold` GLD (Gold, GLD fund), `spy` SPY (S&P 500), `qqq` QQQ (Nasdaq 100), `btc` btcusd (Bitcoin), `energy` XLE, `defence` ITA, `cyber` CIBR, `tech` XLK, `banks` KBE. Their `csv_path` is `data/prices/stocks/<TICKER>.csv` (gitignored, never published), so SPY shares the file the CEO study already uses (one name, no case clash on Windows). `starts_by` per fund from its launch year (CIBR 2015, ITA 2006, KBE 2005, GLD 2004, others 2000 or earlier; Bitcoin the first year Tiingo serves). `ALL_ASSETS = ASSETS + MARKET_ASSETS`; `BY_ID` covers all.
   - `CATEGORY_ASSETS = {'mideast-conflict': (brent, wti, henry_hub, usd_nok, gold, spy, energy, defence), 'ceo-exit': ('spy',)}` plus `category_assets(name)`. The CEO study keeps measuring each case's own stock against SPY; 5b adds rows for its categories (QQQ, Bitcoin, CIBR, XLK, KBE are fetched now so 5b can use them).
   - `ingest/tiingo.py`: a crypto fetch (`/tiingo/crypto/prices?tickers=btcusd&startDate=…&resampleFreq=1day`, key in the header as now), parsing `priceData[].close`. Bitcoin trades every day; only weekday closes are kept, so "5 days" spans the same calendar week for every asset and weekend news meets Monday's close, as the catalog's date rule says.
   - `fetch_stock_prices.py` fetches the CEO catalog tickers plus every `MARKET_ASSETS` series, each once. A failing series leaves its file and makes exit 1, as now.
   - `event_study.py --category mideast-conflict` runs over `category_assets` (files missing: "no price file yet", as now); `--assets` accepts every id. The daily workflow already prints this study into the run log, so the new assets show there after the next run.
   - Streamlit: the asset picker lists every asset in `ALL_ASSETS` with a file.
   - Not in 5a: the brief and the public site (5c puts the new assets in the brief's radar), the backtest and prediction log.

   *5a built 13 December:* the daily Tiingo fetch covers the CEO catalog and nine market assets with one SPY file. The Middle East study defaults to its eight mapped assets, `--assets` can select any registered ID, and Streamlit offers assets with local files. The public price fetcher still accepts only the original four IDs. Bitcoin history is requested from 2010 to pick up all available closes. Tiingo's first returned year remains to be confirmed on an authenticated run. The Streamlit browser check is open.

   *5b. More event types*, each with a hand list of past cases (n >= 8 before a percentage is shown): tech and security shocks (the quantum-encryption case), mergers and takeovers (acquirer and target), central bank surprises, sanctions and trade restrictions. One per session, Kai picks the order.

   *5b-1 design: tech and security shocks (13 December; Kai chose this type first).*
   - *Category* `tech-shock`, catalog `data/events/tech-shock.csv` with the standard nine columns (the conflict format; `load_catalog` unchanged). The `region` column holds the kind: `cyberattack`, `vulnerability`, `crypto-hack`, `quantum`, `outage`, `ai`.
   - *Selection rule:* a sudden, unscheduled, public technology or security event that the financial press reported as moving a sector or the market, not one company's results: large cyberattacks or breaches with wide reach; critical flaws in widely used software or chips; thefts from major crypto exchanges (over USD 100 million); quantum-computing milestones reported as a step toward breaking encryption; outages of global reach; AI releases that hit tech stocks. Excluded: scheduled launches and conferences, events announced with earnings, and slow stories with no clear first public day. Each source opened and checked; 20 to 30 cases since about 2010.
   - *Date rule* as in `ceo-exit`: `date_public` is the first US trading day whose session could react (after-close and weekend news go to the next trading day; the real date in `notes`). One episode per case unless two rows are the same crisis.
   - *Assets:* `CATEGORY_ASSETS['tech-shock'] = ('btc', 'cyber', 'tech', 'qqq', 'spy')`. The quantum question (Bitcoin down, security stocks up) is read off the `btc` and `cyber` rows. Cases before an asset's first close (CIBR mid-2015, Bitcoin about 2014 on Tiingo) are skipped for that asset and listed as skipped.
   - *Figures:* the existing `run_study` (after_news entry; share higher after 5, 20 and 60 trading days with n, 95% CI, median and range; the asset's own non-overlapping baseline). Per kind only the count of cases; a kind's own figures only when it reaches n = 8.
   - *Script:* `event_study.py --category tech-shock [--write-report]`; each category has a default catalog path (`CATEGORY_EVENTS`), so `--events` is no longer needed. `--write-report` writes `reports/tech-shock.md` through a small generic renderer (`category_report.py`): per asset a table of horizons against the baseline, the case list (date, kind, title, source link, all escaped), the selection rule and the known bias. Computed figures only, never raw Tiingo prices.
   - *Daily workflow:* with the Tiingo secret, the run writes and commits `reports/tech-shock.md` next to `ceo-exit.md` (also in the retry loop).
   - *Site:* the report goes on the public site only after Kai's OK (asked when built).
   - Not in 5b-1: the brief's radar (5c) and headline matching for this category.

   *5b-1 built 13 December:* catalog `data/events/tech-shock.csv` (24 rows, 23 episodes, 2014-2026: 8 cyberattacks, 5 crypto thefts, 4 flaws, 4 quantum, 1 outage, 1 AI; every source opened); `category_report.py`; `event_study.py --category tech-shock [--write-report]`; the daily run writes `reports/tech-shock.md` once Tiingo prices exist. No real figures yet: the prices live only on the GitHub runner. Review round 17 fixes are in. Codex was out of allowance, so the builder subagent built the code.
   Decisions inside 5b-1:
   1. The newest case is Kai's own: the NSA/CISA/ONCD encryption warning, dated Thursday 3 December 2026 (stocks moved that day; the statement came Wednesday at an unknown time).
   2. DeepSeek is dated 27 January 2025, the market's first reaction, not the model's release a week earlier (a hindsight choice, named in the README).
   3. Kinds with 8 or more cases get their own table per asset; today only cyberattacks (8).
   4. `--write-report` only with the default method (after_news, full period, one per episode, the mapped assets), so the published text always matches its figures.
   5. The report is not on the public site; that waits for Kai.

   *5c. Radar at the top of the daily brief:* each new event from the screen is placed in a category; for each affected asset the historical base rate (share up/down after 5 and 20 days, median move, n, 95% CI, range, against the baseline). Ranked by how large and how consistent the past moves were; below n = 8 it says "too few" and shows no ranking score.

   *5d. Analyst note per radar event* (needs Kai's OK on the model, below): a short written note, as an analyst would write it: what happened, which assets are exposed and why, the tool's own figures quoted, what would change the picture, and the main risks. The numbers come only from the tool and are checked by code against it; the note never invents a probability and never says buy or sell.

   *Decided 13 December:* Claude Opus 5.5 writes the notes (paid API). Build and test 5d against a stand-in; ask Kai to open the API account (with a monthly spend limit) and add the `ANTHROPIC_API_KEY` secret only when it is ready to go live.

6. **Wider data coverage** (Kai, 13 December: before the self-check). Design 13 December; Kai approved all three sources the same day.

   *Why:* the screen only catches Middle East/energy and CEO headlines from general world and business feeds; tech and security news is missed (the 3 December encryption warning would not have been caught); the case lists are small and hand-picked.

   *6a. Tech, security and crypto headlines.* Add public RSS feeds to `ingest/feeds.py` (each opened and checked at build, short list): technology sections of outlets already used (BBC, Guardian), a security news site (for example The Record or BleepingComputer), CISA's advisories feed, and one crypto news feed (for example CoinDesk). A third headline file `data/news/tech.json` with a tech-shock filter (hack, breach, ransomware, zero-day, vulnerability, outage, quantum, encryption, exchange plus stolen/hacked). The brief gets a "Tech and security" section listing hits with the tech-shock base rates for Bitcoin, cybersecurity and Nasdaq next to them (the 5c radar later ranks them).

   *6a build design (13 December).*
   - Feeds, each opened on 13 December with the project's User-Agent (HTTP 200, valid RSS, no DOCTYPE, under 1 MB): BBC Technology `https://feeds.bbci.co.uk/news/technology/rss.xml`; Guardian Technology `https://www.theguardian.com/uk/technology/rss` (the `/technology/rss` address redirects, and feeds follow no redirects); The Record `https://therecord.media/feed`; BleepingComputer `https://www.bleepingcomputer.com/feed/`; CISA alerts `https://www.cisa.gov/cybersecurity-advisories/alerts.xml` (the "all advisories" feed is 860 KB of mostly industrial-control notices); Decrypt `https://decrypt.co/feed` for crypto (CoinDesk answered HTTP 429 twice). They join `FEEDS`; new hosts `therecord.media`, `www.bleepingcomputer.com`, `www.cisa.gov`, `decrypt.co` go on `ALLOWLIST`. One fetch per run; every item passes all three filters (a big hack in a BBC Business item counts).
   - `tech_relevant(title)` in `fetch_news.py`, whole words as `_has_word`: any of hack, hacks, hacked, hacker(s), hacking, ransomware, zero-day, cyberattack(s), cyber-attack(s), cyber attack, malware, vulnerability/vulnerabilities, exploit(s)/exploited, quantum, encryption, outage(s); "breach" only with data, security, cyber, customer, records or systems; a crypto word (crypto, bitcoin, ethereum, exchange, defi, wallet, token) with stolen, drained, heist or theft. "outage" does not count when the title has power, electricity or blackout. CISA's routine "Adds ... Known Exploited Vulnerabilit... to Catalog" items are dropped.
   - `data/news/tech.json` (same shape as `ceo.json`, `sources` `{"gdelt": "none", "feeds": n}`): feeds only, no GDELT query (GDELT already refuses most runs). Written whenever at least one feed worked, even with zero items; not written (old file kept) when every feed failed. The run's exit code rule is unchanged.
   - Brief: a "Tech and security" section after "CEO exits", read like `ceo_lines` (unavailable / not fetched today / no hit / hits). Hits are listed newest first, at most 10, escaped, with the source domain. Under them one base-rate line per asset (Bitcoin, cybersecurity CIBR, Nasdaq 100) from the tech-shock study at 5 and 20 days (share higher with n and 95% CI, "too few" below 8), or "no price file yet". A switch `TECH_FIGURES_IN_BRIEF` (off) keeps those figures out of the public brief until Kai has tested the tech-shock report; while off the section says the base rates are not published yet.

   *6a built 13 December:* six feeds added (15 in all), `tech_relevant` and `data/news/tech.json` in `fetch_news.py`, a "Tech and security" section in the brief after "CEO exits"; figures switched off (`TECH_FIGURES_IN_BRIEF`). Codex's allowance was spent, so the builder subagent built it. Review round 18 fixes are in; 576 tests.
   Decisions inside 6a:
   1. `tech.json` has `query` "feeds only (tech_relevant)"; the section reads headlines from the last 36 hours, as the CEO section does.
   2. Filter changes from the review: no bare "exchange" (stock exchange is not crypto); "phishing", "stole" and "stablecoin" added; a flaw or bug counts only with a security, software, chip, processor, critical or attackers word.
   3. With the switch on, the figures use the first case per episode dated on or before the brief's day, and show share higher after 5 and 20 days with n, 95% CI, range and the normal-period share.

   *6b. SEC filings for CEO exits.* EDGAR (free, official) publishes every 8-K; item 5.02 is "departure of officers". A daily fetch of the 8-K index, filtered to item 5.02 and the companies in the CEO screen's list, adds a filing-based CEO hit to the brief (more reliable than headlines). EDGAR requires a User-Agent with a contact email: stored as the repo secret `EDGAR_CONTACT`, never in the code. Host `www.sec.gov` on the allowlist.

   *6b build design (13 December).*
   - Source: EDGAR's submissions API, `https://data.sec.gov/submissions/CIK##########.json` (10 digits), one request per company; each lists recent filings with `form`, `filingDate`, `acceptanceDateTime`, `accessionNumber`, `items` (for example "5.02,9.01") and `primaryDocument`, plus the company's `name` and `tickers`. Checked on 13 December: 11 to 305 KB per company. `data.sec.gov` is already on the allowlist; `www.sec.gov` is added for the filing documents.
   - Companies: every ticker in `ceo_exit.LARGE_COMPANIES` and `ceo_exit.CATALOG_NAMES` (59). A new module `src/huginn_muninn/sec_filings.py` holds `CIKS` (ticker to CIK), checked against SEC's `company_tickers.json` on 13 December: AAPL 320193, ABNB 1559720, AMD 2488, AMZN 1018724, AVGO 1730168, BA 12927, BAC 70858, BBY 764478, BRK-B 1067983, C 831001, CMCSA 1166691, COST 909832, CRM 1108524, CSCO 858877, CVX 93410, DIS 1744489, EFX 33185, F 37996, GE 40545, GM 1467858, GOOGL 1652044, GS 886982, HD 354950, HPQ 47217, IBM 51143, INTC 50863, JNJ 200406, JPM 19617, KO 21344, KR 56873, LMT 936468, LULU 1397187, MA 1141391, MCD 63908, MRK 310158, MS 895421, MSFT 789019, META 1326801, NFLX 1065280, NKE 320187, NVDA 1045810, ORCL 1341439, PEP 77476, PFE 78003, PG 80424, PYPL 1633917, QCOM 804328, SBUX 829224, T 732717, TGT 27419, TSLA 1318605, UBER 1543151, UNH 731766, V 1403161, VZ 732712, WFC 72971, WMT 104169, WYNN 1174922, XOM 2115436 (the new ExxonMobil holding company). A test checks every ticker in those two lists has a CIK. At run time, a response whose `tickers` does not contain the ticker is skipped and named as a mismatch.
   - Filter: `form` exactly "8-K" (amendments skipped), "5.02" among `items`, `filingDate` within the last 3 calendar days up to the run date (weekends and late runs). For each hit, the primary document at `https://www.sec.gov/Archives/edgar/data/<cik>/<accession without dashes>/<primaryDocument>` is fetched (cap 2 MB), tags stripped and entities unescaped; `mentions_ceo` is true when the text has "chief executive officer" or the whole word "CEO", false when not, null when the document could not be fetched.
   - Fetch rules: https only, host on `ALLOWLIST`, no redirects, 15 s timeout, at least 0.2 s between requests (SEC allows 10 per second), one retry after 5 s on 429/5xx, cap 3 MB for the JSON. User-Agent `HuginnMuninn/1.0 <EDGAR_CONTACT>`, read from the environment; the contact is never printed, logged or written to a file (errors name host and status only).
   - `scripts/fetch_sec_filings.py --today` writes `data/news/sec_8k.json`: `fetched_at`, `source` "data.sec.gov submissions", `companies_checked`, `companies_failed` (tickers), `mismatches` (tickers), `filings` (ticker, company, cik, filing_date, accepted, accession, items, url, mentions_ceo), sorted newest first. Written when at least one company answered, even with no filings; not written (old file kept) when all failed. Without `EDGAR_CONTACT` it prints "skipped: EDGAR_CONTACT not set" and writes nothing. It always exits 0 (a missing filing list must not fail the daily run); it prints counts only.
   - Workflow: a step "Fetch SEC 8-K filings (only when the secret exists)" after "Fetch headlines", with `EDGAR_CONTACT: ${{ secrets.EDGAR_CONTACT }}` and `--today "$RUN_DATE"`; the commit step already adds `data/news`.
   - Brief: the "CEO exits" section keeps its headline lines as they are, then adds a filings part in every case: file missing: "SEC filings not checked (no EDGAR contact set yet)."; fetched on another day: "SEC filings not fetched on <date>."; no filing in the last 3 days: "No 8-K item 5.02 filing from these companies in the last 3 days."; otherwise "**Filed with the SEC (8-K item 5.02: an officer or director leaves or joins; a person reads the filing):**" and one line per filing with `mentions_ceo` true or null: "- [Company, 8-K filed <date>](url) (TICKER): names the chief executive" (or "could not be read; check it"), and one line "Other officer or director filings: TICKER (date), ..." for the false ones. The ceo-exit base-rate line appears once, after headlines or filings, when either part has a CEO hit. Everything escaped (`mdsafe`).
   - The ledger-era `ingest/edgar.py` stays as it is.

   *6b built 13 December:* `src/huginn_muninn/sec_filings.py`, `scripts/fetch_sec_filings.py`, a workflow step, and a filings part in the brief's "CEO exits" section; `www.sec.gov` on the allowlist. Built by Codex (Astra 6.3); its commits were recovered from a bundle because its sandbox could not write git. Review round 19 fixes are in; 585 tests. It does nothing until Kai adds the `EDGAR_CONTACT` secret.
   Decisions inside 6b:
   1. The 3-day window is the run date and the two days before it.
   2. A malformed company response counts as failed; a document cut off or too large counts as "could not be read".
   3. Only links to SEC filing documents are shown; any other link in the file is shown as plain text.

   *6c. Rule-based case lists.* (i) Crypto thefts from DeFiLlama's public hacks data (free, no key): every theft over USD 100 million becomes a `crypto-hack` case automatically, replacing the hand-picked rows of that kind (the hand list stays for comparison, as with UCDP). (ii) UCDP for conflicts, already built, waits only on Kai's `UCDP_TOKEN`. (iii) Later: EDGAR 8-K 5.02 history as a rule-based CEO list.

   Not in item 6: intraday prices (paid), central bank and sanctions sources (with their event types in 5b).

   *Needs from Kai:* for 6b, the repo secret `EDGAR_CONTACT` (an email of his choice) before its first real run; 6b skips cleanly without it.

7. **Self-check and learning** (Kai, 13 December; rule-based trust chosen the same day, full design next; after item 6).

   *Today:* the walk-forward backtest (`calibration.py`) and the live prediction log (`predictions.py`) already score base rates against what happened, but only for the Middle East category and the oil series, and the live log has 0 rows so far.

   *Wanted:* every base rate the radar shows (all categories and assets) is logged on the day and scored when its horizon passes; a scorecard shows per category, asset and horizon whether the tool beat the baseline (Brier score, hit rate, calibration), with n. The tool then improves from that record. Open question for Kai: rule-based trust (categories and assets that have not beaten the baseline out of sample are marked and ranked lower; nothing is fitted) or a fitted model on the outcomes (needs far more data, risks fitting noise). More data: rule-based catalogs (like UCDP) where they exist, so the case lists grow without hand-picking.

## Later ideas (not scheduled)

- See `ideas.md` (investor-commentary panel, CEO exits) and `ROADMAP.md` v3 (live intake).
