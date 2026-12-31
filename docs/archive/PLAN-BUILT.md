# Finished plan items

Moved from `docs/PLAN.md` on 31 December 2026, unchanged. Numbers are the same as there.

2. **One test fails on Windows.** Built 6 December: the test starts Python with `sys.executable`; 473 run, all pass.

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

8. **My holdings (local only)** (Kai, 19 December: "that's what we want"). Design 19 December.

   *Why:* Kai wants one easy page: what he owns, which of it today's news touches, with colour and reasoning, so he can decide whether to act. The tool never says buy, sell or where to add money (VISION, 19 December).

   *8a. Radar figures as data.* The daily run also writes `data/radar.json`: today's date and, per category, the events (title, link, date, confirmed or not) and per asset the colour, the 5- and 20-day share with n, CI, baseline share, median, range, and track-record status. Computed figures only, never raw prices (so it may be in git, like `data/scorecard.json`). Written by `scripts/daily_report.py` from the same rows as the Radar section, so the two never disagree. Check: `tests/test_radar.py` asserts the JSON matches the Markdown lines for the same rows and holds no close prices.

   *8b. Holdings file.* `data/private/holdings.csv` (columns `name, kind, amount_nok, note`), with `data/private/` in `.gitignore`. `kind` is one of the tool's asset ids (`brent`, `gold`, `spy`, `energy`, `defence`, `tech`, `qqq`, `btc`, `cyber`, `usd_nok`, ...) or `other` ("the tool has no history for this kind of asset"). New `src/huginn_muninn/holdings.py`: load and save with validation (amount a non-negative number, kind known, name not empty; bad rows are reported, never silently dropped). Standard library only. Check: `tests/test_holdings.py`, including a test that `git check-ignore data/private/holdings.csv` says ignored.

   *8c. "My holdings" page in Streamlit.* A third sidebar choice. An editable table (name, kind as a dropdown with plain labels such as "Oil (Brent)", "Energy shares", amount in NOK, note) saved to the file. Below it, from `data/radar.json`: the total; each holding with its colour from today's events (worst case first: if one event gives 🔴 and another 🟢 for the same kind, both are shown), the reasoning line, and the amount; holdings no event touches today ("nothing in today's news has history for this"); `other` holdings ("not covered"). A summary line: "NOK X (Y%) in holdings with a 🔴 today, NOK Z with 🟢, the rest no signal." If `data/radar.json` is older than today: "Radar from <date>; run `git pull` after today's daily run." The page states once: "History after similar events, not advice. You decide." No buy, sell or allocation suggestions anywhere. Check: a Playwright script `e2e/holdings_check.py` (headless, a temporary holdings file via an environment variable, never the real one) asserts the colours, amounts, summary line and the stale-radar notice. eye: is it easy to read at a glance?

   *8 built (19 December 2026):* 8a by the main session (`radar.to_data`, `write_radar_data`, the workflows commit `data/radar.json`); 8b and 8c by Codex Sol, checked in the main session. 651 tests; `e2e/holdings_check.py` passes. Decisions inside: (1) a holding with both a red and a green signal counts as red in the summary; (2) an invalid row blocks saving until it is fixed (nothing is dropped silently); (3) an old radar stays visible under the "Radar from <date>" warning; (4) individual stocks are not a holding kind yet (the CEO figures are "stocks vs SPY", not one company). Left: the eye check, and the first real `data/radar.json` from the daily run.

   *8 simplified (19 December 2026, Kai: "yes, simplify" after seeing it):* today's headlines once at the top (folded), each holding one plain sentence ("After similar past events (Middle East conflict), it was higher 20 days later in 5 of 19 cases (26%, 95% CI 12%-49%), against 50% in ordinary 20-day periods. That is less often than usual."), full figures under Details, and a note when today's category measures that kind but its prices were missing. `radar.json` categories carry a `category_id`. Review round 27; 656 tests.

9. **Private hosted app** (Kai, 20 December: "private Streamlit app"). Design 20 December.

   *Why:* running `git pull` and `streamlit run` every day is clunky. Kai wants one page that is always current, on his phone too, with his holdings kept private.

   *Shape:* a new private repo `Kaiju77/huginn-muninn-private` with three files: `streamlit_app.py` (the starter), `requirements.txt`, `private/holdings.csv`. Streamlit Community Cloud (one private app is free; an app from a private repo is private by default; Kai signs in with Google or an email link) runs the starter. The starter downloads the public repo as a zip from GitHub (no git, no sync job, no Actions minutes), keeps it in a temporary folder, fetches it again when it is over an hour old, and runs the public `app/streamlit_app.py` with `HM_HOLDINGS_PATH` pointing at `private/holdings.csv` and `HM_HOSTED=1`. So code and data follow the public repo by themselves; editing `private/holdings.csv` on GitHub (phone app or web) restarts the app with the new holdings. The starter's source lives in the public repo under `hosted/`, with tests; the private repo holds a copy.

   *Hosted mode (`HM_HOSTED=1`) in the public app:* "My holdings" is the first sidebar choice; the holdings table is shown read-only with the line "To change holdings, edit `private/holdings.csv` in your private GitHub repo; the app restarts with them within a minute or two." (saving inside the hosted app would be lost on restart); the stale-radar notice says "Radar from <date>; today's daily run has not reached this app yet." instead of "run `git pull`". Without `HM_HOSTED` nothing changes. `private/` joins `.gitignore` in the public repo so a stray copy cannot be committed. `requirements-app.txt` stays.

   *Checks:* unit tests for the starter (zip unpacked from a local file, refreshed only when older than an hour, a failed download keeps the last copy and shows an error, a zip with paths outside its folder is refused); `e2e/hosted_check.py` (Playwright: with `HM_HOSTED=1`, My holdings opens first, no Save button, the edit-on-GitHub line, the new stale notice; the old `holdings_check.py` still passes without it). eye: Kai opens the app URL in a private browser window and must be asked to sign in (a forum report from October 2026 says a private app stayed public once); eye: the page on his phone.

   *Kai's steps (only he can do them: accounts, terms, OAuth):* sign in at share.streamlit.io with GitHub, allow it to read the private repo, "Create app" with repo `Kaiju77/huginn-muninn-private`, branch `main`, file `streamlit_app.py`; then the private-window check.

   *9 built (20 December 2026, main session):* `hosted/streamlit_app.py` (starter, standard library), `hosted/requirements.txt`, `hosted/README.md`; hosted mode in `app/streamlit_app.py`; `private/` in `.gitignore`; `tests/test_hosted.py`, `e2e/hosted_check.py` (runs the real starter on a zip of the checkout). Decisions: holdings are read-only in the hosted app (a Save there would vanish on restart; saving through GitHub would need a token, left for later if Kai wants it); a failed update keeps the last copy and retries after 5 minutes. Review round 28; 666 tests. Left: Kai's Streamlit sign-up and deploy, and the private-window check.

10. **A professional look, light and dark** (Kai, 22 December: "improve the look first"). Design 22 December.

   *Theme:* `.streamlit/config.toml` with a light and a dark theme (neutral slate, one blue accent). The app follows the device; the ⋮ menu has System, Light and Dark buttons. No web fonts or outside files. The private repo needs a copy of this file, because Streamlit reads it at start.

   *My holdings, top to bottom:* the total in large type with the radar's date under it; one bar split by colour (rose less often than usual, no clear difference, rose more often than usual, no figures), each part with its amount and share in words, so colour never stands alone; the events, folded, with their count; one card per holding, two across on a computer and one on a phone. A card has the name, amount, a worded colour label, a small 0-100% chart (dot = share after similar events, band = 95% CI, line = usual share) and the counts in words; the full sentence and figures under Details. The list of holdings (or the local editor) comes last, narrow enough for a phone.

   *Rules kept:* no chart and no percentage below n = 8; every holding is counted once, under the colour on its card; no buy, sell or add-money words. The daily run is often hours late, so yesterday's radar shows only its date; the warning comes at two days old.

   *Checks:* unit tests for the page pieces (`tests/test_holdings_view.py`: escaping, n < 8, shares sum); `e2e/holdings_check.py` and `e2e/hosted_check.py` updated, the latter also in dark mode and at phone width with no sideways scroll. eye: does it look right to Kai in both modes?

   *10 built (22 December 2026, main session):* `.streamlit/config.toml`, `src/huginn_muninn/holdings_view.py` (the HTML pieces), the page in `app/streamlit_app.py`. Decisions: the page's own colours derive from the text colour, so a switch works at once; a holding with several signals counts under its most negative one, and "too few" only when nothing else has figures. The other two pages got the theme, not a redesign. Review round 29; 675 tests. Left: Kai's eye on both modes.

11. **Long-term savings page** (Kai, 23 December: "yes, design it"). Design 23 December; Kai approved it and the new source the same day ("yes, build it").

   *Why:* Kai wants help with long-term saving. The event signals cannot give that (one of 62 backtest cells beats the baseline). This page answers a different question: "if I save this much a month for this long, with this split, how has that gone before?" It compares choices; it never names a fund, says buy or sell, or calls a split the right one.

   *Inputs:* amount already saved (default 0), amount per month, years (3 to 20), share in global shares (0-100% in steps of 10, the rest in safe interest), yearly fee on the shares part (default 0.3%, editable). Nothing is saved, and holdings are not read into it.

   *Page, top to bottom (a sidebar choice "Long-term savings", in both the local and the hosted app):* (1) what you would have paid in, and the result from the worst, the middle and the best start month, in today's kroner, each with its start and end date; (2) one chart: paid in as a line, the worst-to-best band and the middle over the years; (3) "the hard part": the split's deepest fall from a top, when, and how many months until it was back (or "not yet"); (4) a table with the same plan at 100, 80, 60, 40 and 0% shares, so the choice is seen as a trade; (5) what is not covered.

   *Data (monthly, from January 1991):*
   - Global shares: "Developed 3 Factors" from the Kenneth French data library (Mkt-RF plus RF: value-weighted developed markets, US dollars, dividends included; from July 1990). **New host: `mba.tuck.dartmouth.edu`.** Its terms allow statistics and charts but no redistribution of the data. So the file never enters either repo, a report or the public site: the app fetches it itself, at most once a day, into `data/private/` locally or the starter's temporary folder when hosted. Tests use made-up numbers.
   - Kroner: month-end USD/NOK, already in `data/prices/usd_nok.csv`.
   - Safe interest: Norges Bank's key policy rate (`IR/M.KPRA.SD.R`, from January 1991) as a stand-in for a savings account or money-market fund; real accounts have often paid something different.
   - Prices: Statistics Norway's consumer price index (closed table 08981 to 2025, joined to the current table 14700; the builder checks the overlap before joining).
   - No free, long Norwegian bond history was found (Norges Bank's generic government yields start in 2019), so bond funds, high yield included, are "not covered", not approximated.

   *Method:* new pure module `src/huginn_muninn/savings.py`, standard library. Monthly real NOK returns; fee taken monthly; payments at the start of each month, and assumed to rise with prices, so all amounts are in today's kroner; monthly rebalancing; no tax. Every start month that has the full number of years after it is run. Years not complete in the data are never filled in.

   *Honesty rules:* overlapping starts are not separate evidence. The page shows how many separate periods the history holds (about 3 for 10 years, 1 for 20). Below 8 it shows no percentage or chance, only worst, middle and best, labelled "too few separate periods for a probability". With 8 or more (3 and 4 years) it also shows the share of separate periods that ended above what was paid in, with n and 95% CI. Standing line: "History since 1991, not a forecast. The future can be worse than the worst case here." Longer than 20 years is not offered, because the data cannot support it. The baseline is the 0% shares row.

   *If a source fails:* the last copy is used, with its month shown; with no copy, the page says what is missing and shows no figures.

   *Checks:* `tests/test_savings.py`: hand-worked small cases, constant returns against the annuity formula, fee, a fall and recovery, no recovery yet, incomplete years left out, separate-period count, no percentage below 8, CPI join, broken or empty source file; a test that the French file's path is ignored by git. `e2e/savings_check.py` (Playwright, made-up data through an env path): inputs change the figures, the five table rows, the standing line, no buy/sell/recommend words, dark mode, phone width with no sideways scroll. eye: does Kai understand it in a minute, and does the worst case feel clear?

   *Build:* 11a data and `savings.py`; 11b the page. Later, if Kai wants it: a second view on US history since 1871 (Shiller), which holds about 15 separate 10-year periods.

   *11 built (23 December 2026):* `savings.py` and `savings_data.py`, the page in `app/streamlit_app.py`, `e2e/savings_check.py`. Built by Codex Sol; checked in the main session against a separate calculation on live data (all 45 amounts and 5 falls equal). Decisions: (1) the middle is a real start month (the lower median); (2) falls are measured after price rises, so safe interest falls too when prices rise faster; (3) a download that lost months never replaces a fuller copy; (4) the comparison stays a side-by-side table on the phone. Known: a slow source can hold the page for up to about 3 minutes on a first load, after which it says what is missing. Review round 30. Left: Kai's eye.

12. **My goal page** (Kai, 23 December: "I don't know, make it something I can fill in"). Design 23 December.

   *Why:* Kai wants the pension and savings to grow and hopes to stop working early. Item 11 shows how a plan went; this page starts from the goal: "if I stop at this age, what could the savings pay me each month, and what would close the gap?" It compares choices with history. It never names a fund, says buy or sell, or says a goal will be met.

   *Inputs (all editable, plain words):* age now; age to stop (from 3 to 20 years ahead, the same limit as item 11); already saved; saved per month, employer's part included (help text: Kron or the payslip shows it); wanted per month from the day of stopping, before tax, in today's kroner; other pensions per month (help text: norskpensjon.no and NAV's calculator); years the savings should last (5 to 30, default 10); share in global shares (0-100% in steps of 10, default 100); yearly fee on shares (default 0.3%).

   *Starting values:* an optional `goal.json` in the same folder as the holdings file (so `private/goal.json` in the private repo, `data/private/goal.json` locally; `HM_GOAL_PATH` overrides, for tests). Keys, all optional: `age` with `age_on` (a date; whole years since then are added), `stop_age`, `monthly`, `wanted`, `other_pensions`, `payout_years`, `share`, `fee` (both in percent). A missing, broken or out-of-range value falls back to the default for that field; it never takes the page down. "Already saved" starts at the total of My holdings when there is one. Without a file: age 45, stop at 65, 0 a month, 0 wanted, 0 other. The page says typed numbers last until it is closed, and never puts them in the address bar, a log or a file.

   *Page, top to bottom (sidebar choice "My goal"; hosted order: My holdings, My goal, Long-term savings, the rest):*
   1. For the chosen stop age: what the savings could pay per month from the worst, middle and best start, with the size of the savings under each.
   2. The gap, when "wanted" is filled in: wanted minus other pensions is what the savings must pay. In words: how much that takes in total, and whether the middle and the worst start reached it. Then what closes it: the monthly amount with which the middle start would have reached it, and the amount with which even the worst start would have. If other pensions already cover it, say so.
   3. "Stopping earlier or later": a table with the chosen age and those of 62, 65 and 67 that are within 3-20 years: savings and monthly payment from the worst and the middle start, and the monthly saving needed for the goal (middle start) when there is one.
   4. "The last years before you stop": what the middle result would be if the mix's deepest fall since 1991 came right at the end. In words: less in shares has meant a smaller fall; the Long-term savings page shows what each mix gave in return. (Changed in review round 31: "a smaller result" is not true for every plan.)
   5. "Where global shares are now": how far below their top they were at the end of the last month in the data (today's kroner), and how many separate falls of 20% or more there have been since 1991, with the deepest and its recovery. No percentage chance.
   6. How many separate periods the history holds, the standing line of item 11, and what is not covered: tax, the state pension's rules, returns after stopping, periods over 20 years.

   *Method (`src/huginn_muninn/goal.py`, pure, standard library; reuses `savings.py`):* a pot pays `pot / (12 * years)` a month: it is assumed only to keep up with prices after stopping. For one start month the result is `a * already saved + b * monthly`, so the monthly amount needed is exact, not searched: `(target - a * saved) / b`, never below 0; "worst start" takes the largest over all starts, "middle start" the smallest amount at which the item 11 middle (lower median) reaches the target. Shown rounded up to the next 100 kr. A separate fall runs from a top until the value is back at that top; one not yet back counts.

   *Honesty rules:* those of item 11. No chance of reaching the goal is shown: below 8 separate periods there is none to show, and the page never implies one ("would have reached", never "will reach").

   *Checks:* `tests/test_goal.py`: hand-worked payments; the needed amount put back into `savings.plan` gives the target for both middle and worst, and 1 kr less does not; target already met gives 0; constant returns against the annuity formula; falls counted (none, one, two, one still open); starting values (missing file, broken file, wrong types, NaN, out of range, `age_on` in the past and in the future). `e2e/goal_check.py` (made-up data): inputs change figures, gap shown only when wanted is above 0, starting values read from a file, the total of holdings used, no typed number in the address, no buy/sell/recommend words, dark mode, phone width without sideways scroll. eye: does Kai see in a minute what an earlier stop would take?

   *12 built (23 December 2026):* `goal.py`, the page in `app/streamlit_app.py`, `e2e/goal_check.py`. Built by the `builder` subagent (Codex was out of allowance). Checked in the main session on live data: the amounts needed equal a separate search for six cases, and the results equal item 11's. Decisions: (1) with nothing saved and nothing monthly, a goal still shows the monthly amount it would take; (2) no percentage at any length, also not for 3 and 4 years; (3) "where global shares are now" is before fees and rounded down; (4) typed numbers survive a look at another view, and a cleared field goes back to a real value. Review round 31. Left: Kai's eye.

14. **Fund values that update themselves** (Kai asked for it on 24 December 2026; design the same day).

   *Why:* Kron offers customers no connection that we found, but it shows how many units of each fund you own. Units times the fund's daily price is the value, so only purchases and sales need a hand.

   *Source:* Storebrand's open fund data service (`api.fund.storebrand.no/open/funddata/data`, no key), which its own public fund pages use. One request per fund (ISIN) returns every daily price since the fund started. Only the ISIN is sent, never units or amounts. It is undocumented and can change without notice, so a failure must never hide a holding.

   *Holdings file:* five optional columns after `note`: `isin`, `units`, `units_on` (the day the units were read off), `monthly_nok` and `monthly_day` (1 to 28). The first three belong together. Files with the old four columns still load. `amount_nok` stays the last amount read off, used when there is no price.

   *Method:* value = (units + units bought since) x latest price. A monthly payment after `units_on` buys at the first price on or after its day; until that price exists it is not counted. Payments are assumed, and the page says how much is assumed. The updated amounts are used on My holdings and My goal.

   *Safety:* prices cached for 6 hours, a failed download is tried again after an hour, funds are fetched at the same time. A download must hold the right ISIN, positive prices, no future dates and nothing older than the copy we have. A jump of more than 25% between two prices since `units_on` (a split or an error) is not used: the amount read off is shown, with the reason. Prices older than 10 days are flagged.

   *Built 24 December 2026:* `fund_prices.py`, the fund columns in `holdings.py`, both pages. The units times the source's price gave the same amounts as Kron for all of Kai's funds. Decisions: (1) amounts are shown in whole kroner; (2) the note says "last typed in", since the amount and the units can be from different days; (3) new units with the old date are refused, or payments would count twice; (4) many bond funds pay out in new units at year end and the price falls by that much, so a fall of more than 2% in one step then is pointed out, not corrected. Left: sales and extra purchases need new units by hand.

   *Checks:* `tests/test_fund_prices.py`; `e2e/holdings_check.py` (value, price date and assumed payments on the card, a fund without a price keeps its amount with a note). eye: do the values match Kron?

15. **A public site to show employers** (Kai asked for it on 24 December 2026; designed and built the same day).

   *Why:* a visitor landed on a wall of the day's headlines, with nothing on what the project is or shows, and the page was wider than a phone.

   *What:* a front page that opens with the result ("N market signals tested. One beat the usual pattern."), a chart of every judged backtest cell with its interval, the steps from headline to figure, three problems with links to their code, how it is built, and what it cannot do. The daily brief moves to `brief.html`. All pages share one look, light and dark. The README opens with the same result.

   *Rules:* every figure is computed at build time from the repo; no visitor tracking, outside fonts or scripts; the tech-shock report stays off the site (Kai, 13 December), so its cells are counted and drawn but not named; Kai's surname, contact details and private figures are not on it. It says openly that AI coding agents write most of the code.

   *Files:* `src/huginn_muninn/front_page.py`, `scripts/build_site.py`. *Checks:* `tests/test_build_site.py`. eye: would Kai be comfortable explaining every sentence in an interview?

16. **Early-warning test** (Kai asked for it on 25 December 2026: "run serious test on past conflicts. But not only conflicts, anything that might effect stocks"). Rules written and committed before any result was seen.

   *Question:* do warning signs come before conflicts and market shocks often enough to be useful, counting the times the signs came and nothing happened? And would buying early, and selling again if it does not rise, have paid?

   *Data (research only, never committed):* UCDP deaths per day (in the repo, seven countries); the newspaper index of geopolitical risk, threats and acts apart (Caldara and Iacoviello, daily); US economic policy uncertainty (daily); VIX, yield curve, credit spread and jobless claims (FRED); Brent (in the repo); daily returns of the US market and 49 US industries (Kenneth R. French). Period 1990 to 30 October 2026. A signal uses only days up to its own day; purchases are at the next day's close.

   *Signals (state is on when):* 1 `fear`: VIX above 30. 2 `curve`: 10-year minus 3-month rate below 0. 3 `credit`: Baa spread up 0.5 points in 60 trading days. 4 `downtrend`: market below its 200-day average. 5 `oil_jump`: Brent up 25% in 60 trading days. 6 `war_threats`: 7-day average of the threat index above the 95th percentile of the year before. 7 `war_acts`: the same for acts. 8 `policy`: 30-day average of policy uncertainty, same percentile rule. 9 `jobs`: 4-week average of claims 10% above its lowest in 26 weeks, known 7 days late. 10 `hot_market`: market up 30% in 250 trading days. 11 `deaths_rising`: in any of the seven countries that is not already in conflict, deaths in 28 days at least 10 and at least double the 28 days before. A warning is the first day the state is on, and at least 60 trading days after the last warning of that signal.

   *Test A, conflicts:* per country, only on days when it is calm (no week with 25 deaths in the last 90 days). Warnings: `deaths_rising`; `some_deaths` (at least 10 in 28 days); `war_threats`. Outcome: a new onset by the catalog's own rule within 30 and 90 days. Shown: how often the warning came true, how often it was false, the usual chance for the same countries, and how many onsets had a warning.

   *Test B, shocks:* within 60 trading days, the US market falls 10% or more below the warning day's close; Brent rises 20% or more above it.

   *Test C, what to buy:* for each signal, each of the 49 industries and the market, the return over 20 and 60 trading days against the same asset's usual return. Then the ten best pairs of 1990-2007 are followed in 2008-2026.

   *Test D, "buy early and sell if it does not rise":* buy oil, defence, gold miners and the whole market at each warning; sell after 20 trading days if not up, otherwise hold to 60. Also with a sale at the first close 5% down. Cost 0.5% for buying and selling together. Compared with the same rule started on every other day, and with simply holding the market.

   *Judging:* chance level by shifting the warnings in time against the outcomes (keeps their spacing). A result counts only if it passes at 5% after allowing for every cell in its test (largest value over all cells), and points the same way in 1990-2007 and 2008-2026. Fewer than 8 warnings: "too few". No rule is changed after seeing results; anything added later is labelled as such.

   *If something passes:* design a "What could happen next" page with Kai. If not: record it, and build no page.

   *Run 25 December 2026* (`reports/early-warning.md`, review round 35). Two warnings passed, neither usable for buying: rising deaths come before a conflict (20% against 6% within 30 days, mostly in the first week, and the counts are published too late), and fear comes before big oil moves in both directions. No pair of a warning and an industry passed. Advice to Kai: build no prediction page. Kai decides. Test A spaces warnings 90 calm days apart; the rules did not name a spacing for it.

19. **A shorter daily brief** (outside review, section on usefulness; asked for on 30 December 2026).

   *What:* the brief shows what is new and what differs; the repeated evidence is behind a click (`mdsafe.fold`, a `<details>` block that works on the site and on GitHub). Radar: assets with a clear difference (green, red) in full, the others by name with their figures folded; unconfirmed events only as a count, since the event screen lists them. Recent events: the moves since the news in one line, the base rates and track records folded. "Also noted" folded. At most 5 tech and 5 GDELT headlines (was 10 and 8). No computed figure is removed or changed, and `data/radar.json` is the same.

   *Checks:* `tests/test_radar.py`, `tests/test_daily_report.py`. eye: is the brief quick to read on the phone, and do the folds open?

   *Built 30 December 2026:* as designed. The brief for 29 December goes from about 2,660 words to about 670 before opening anything. Older dated briefs are left as they were. The first brief in the new form comes with the next daily run. Review round 42.

   *19b. Plain words first* (Kai, 30 December: not readable for a layman). `plain.py` writes "Today in short" at the top: is there a signal, what happened (at most 3), big price moves, what it can be used for, and what the page does not follow. Rules only, no model. A signal is named only when its scorecard cell beats the baseline; a green or red radar colour without that is called a curiosity. When the wider UCDP list does not confirm a signal, it says so; missing news, prices or test results are said and never read as "nothing". No frequency is given there, so none stands without its n, interval and range. All the rest is in one fold. eye: does Kai understand it within a minute?

   *19c. Professional look* (Kai, 30 December: "use astra 6.3 to make it professional yet simple to understand for anyone"). Built by Codex Astra 6.3 (medium), reviewed in the main session; 844 tests. The day's answer is the headline; then what happened, price moves, how to use it and its limits; the details in one fold, with the radar as a table and the biggest price move first. Its own styling (`.brief` in `front_page.py`), other pages unchanged. Decisions: figures moved from the top to the details, except the typical size of a signal, which was put back; "larger than 95% of days" and the CEO comparison now carry n, interval and range; every past figure is still on the page and `radar.json` is unchanged.

20. **Conflicts elsewhere, as headlines** (Kai, 30 December 2026; the US strike on Cuba was missing).

   *What:* `world_conflicts.py` keeps headlines from the news feeds about armed violence in a place outside the Middle East (fixed word lists; about 28 places or regions, and one that is not listed is not seen). Words that can only mean violence count alone; "strike", "attack" and "explosion" do not count next to weather, accident, labour, sport, politics or business words. `fetch_news.py` writes `data/news/world.json` in the daily run. The brief gets "Conflicts elsewhere" after "What happened": at most 3 places with one headline each, most reported first, the others by name, and "No history yet". Nothing here reaches the radar, the signals or a figure. Not read and nothing found are said differently.

   *Checks:* `tests/test_world_conflicts.py`, `scripts/check_outputs.py`. eye: does the list name the conflicts Kai has heard about that day?

   *Built 30 December 2026.* No new source: the same feeds as before, no extra request. Left: GDELT is not asked about these places. Review round 45.

21. **My plan compared with a month ago** (outside review, `docs/archive/ASTRA-REVIEW-2026-12-29.md`, section D5; asked for on 30 December 2026). Design 30 December.

   *What:* the section under Show more, now "What changed since last month", first shows the plan: the typical income a month as the page would have shown it a month ago, the income now, and what made the difference: payments, the market, and a year less to save when the age went up in the month. It says so when the goal's status changed. The change in kroner stays below it. "In short" is not changed.

   *How:* nothing is stored. The savings a month ago come from units, fund prices and assumed payments (`change`, item 17), own savings and workplace pension apart; the plan is worked out again with them. Today's numbers in `goal.json` count for both months, and the page says that a change made there does not show. A holding that cannot be compared counts with today's amount both times and is named. Amounts are to the nearest 100 kr, and the lines add up as shown.

   *Checks:* `tests/test_my_plan.py` (the amount a month ago equals the plan worked out by hand; the parts add up; a birthday; nothing to compare), `e2e/plan_check.py` (then plus the parts equals now, now equals "In short"). eye: does Kai see why the figure moved?

   *Built 30 December 2026:* `month_ago`, `shares_of` and `month_body` in `my_plan.py`, `plan_since` in `app/streamlit_app.py`. Decisions: (1) it stands under Show more, not in "In short", to keep the top simple; (2) the age a month ago comes from `age_on`; (3) the parts are taken one at a time, age, payments, market, and rounded so that none changes sign; (4) paid in counts only the monthly payments in the holdings list, and the page says so. Left: changes in `goal.json` are not compared, as that would need last month's file. Review round 46.

22. **Radar colours and exact goal** (outside review, faults 7 and 8; Kai, 31 December 2026: "Fix both"). Design 31 December.

   *(1) Radar colours.* A colour now needs the difference between the share after events and the usual share to be clear, counting the uncertainty of both: Newcombe's 95% interval for a difference, made from the two Wilson intervals that are already shown (so overlapping events still count as one group). Green when it lies wholly above zero, red wholly below, else yellow. The four colours and their meaning (VISION, 19 December) are the same. The order within a colour follows the edge of the same interval.

   *(2) Exact goal.* My plan compares whole kroner with the goal (half a krone for calculation noise), as My goal does; rounding to 100 kr is only for display. When the amount shown equals the goal but does not reach it, the page says that less than 100 kr is missing.

   *Checks:* `tests/test_radar.py` (the edges, a published worked example of the interval, a case that was red only against the baseline point), `tests/test_my_plan.py` (29,951 does not reach 30,000; the advice still reaches it), `e2e/plan_check.py`.

   *Built 31 December 2026:* `difference` and `colour` in `radar.py`; `reaches` and `missing` in `my_plan.py`. *Effect:* none of the colours in the radar of 30 December changed; Henry Hub gas stays red, but only just (its interval against the usual share is -39 to -0.4 points). My holdings says that the usual share is uncertain too. Left: a goal that is not a whole hundred can still stand beside a rounded amount up to 50 kr off. Review round 47.
