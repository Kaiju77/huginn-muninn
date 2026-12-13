# Event catalogs

One CSV per category. Loaded and validated by `src/huginn_muninn/catalog.py`.

| column | meaning |
|---|---|
| `event_id` | unique id, `me-YYYY-short-name` |
| `date_public` | the date the news broke, in European/US trading time. If it broke after the Brent close, use the next day. |
| `episode` | crisis this event belongs to. Events in one episode are not independent; a study counts one per episode (`first_per_episode`). |
| `source_url` | where the date comes from |
| `source_checked` | `yes` once a person (or a web check) has confirmed the link and the date |

## mideast-conflict.csv

28 events in 21 episodes, 1988-2026. All are after 1987-05-20, when EIA daily Brent begins.

**Known bias (read before trusting a number):** the events were chosen by hand from well-known crises. Crises become well known partly *because* oil moved, so this list probably overstates the effect. The list deliberately includes cases where oil fell (2003 invasion of Iraq, 1991 Desert Storm), but the fix is a rule-based list. v2 will rebuild it from UCDP conflict data with a fixed threshold.

## mideast-conflict-ucdp.csv (rule-based, generated)

Built by `scripts/build_ucdp_catalog.py` from `data/ucdp/ged_mideast.csv`, which `scripts/fetch_ucdp.py` downloads from the UCDP GED API (version 26.1, 1989-2025; needs `UCDP_TOKEN`; runs in GitHub Actions). Do not edit by hand; change the rule and rebuild. The rule and its reasons are documented in `src/huginn_muninn/ucdp_events.py`.

**Rule.** For each country (Iran, Iraq, Israel incl. Palestine, Lebanon, Syria, Yemen, Saudi Arabia, Kuwait, UAE, Qatar, Bahrain, Oman, Libya, Jordan), add up GED best-estimate deaths per day. An **onset** is the first day on which the 7-day sum reaches 25, after 90 days in which the 7-day sum stayed below 25. One event per onset. Defaults: all violence types (1-3), rows dated to within a week (`date_prec` <= 3), each row placed on its `date_end` (the last possible date).

- `date_public` = onset day + 1. GED dates are when the violence happened; reports and death tolls reach markets later.
- `episode`: onsets in any country within 30 days of the previous one share an episode, so a regional war counts once in a study.
- Onsets whose 90-day calm period starts before 1989-01-01 (GED's first day) are dropped.
- `source_url` is the UCDP country page; `notes` holds the death count and every rule parameter.

**Limits.** Selection uses GED's retrospective (revised) death counts, not what was known on the day. Final GED stops on 31 Dec of the previous year; recent onsets need the GED Candidate data, not fetched yet.

## ceo-exit.csv (hand-picked, stocks)

22 sudden CEO exits at large US-listed companies, 2004-2026. Extra columns after `notes`: `ticker` and `reason` (`scandal`, `fired` or `health`). Each row has a source link that was opened and checked (`source_checked` = yes).

**Selection rule.** The CEO of a large listed company (S&P 500 or similar) leaves with no succession plan announced beforehand: scandal, firing or forced resignation, sudden death or illness. Excluded: planned retirements and announced transitions; exits announced together with earnings or a guidance cut (the stock move is then mostly the earnings); companies whose ticker no longer trades under the same name.

- `date_public` is the **first trading day whose session could react**: news after the close or on a weekend is dated the next trading day (the real announcement date is in `notes`). The study enters at the first close on or after that date and measures the first day from the close before it.
- One episode per case; the cases are treated as independent.

**Left out, and why** (found while building):
- Uber / Kalanick (June 2017): Uber was not listed until 2019.
- CBS / Moonves (September 2018): the CBS ticker became VIAC, then PARA, then PSKY; the history under one ticker cannot be checked without a Tiingo key.
- Yahoo / Bartz (2011), JC Penney / Johnson (2013), Merrill / O'Neal (2007): delisted or merged.
- Coca-Cola / Ivester (6 December 1999): he announced he would leave the following April, so it was a retirement with notice.
- Intel / Krzanich (June 2018): announced together with a raised quarterly forecast, so the move mixes both (review, 6 December 2026).
- HP / Apotheker (September 2011): the firing leaked a day before the announcement, so the first public day is unclear.
- Campbell / Morrison (May 2018): announced together with a profit warning.

**Known bias.** Picked by hand and with hindsight (the cases are the ones people remember), the sample is small and the companies differ a lot. Some exits came with the successor named (Disney, Starbucks, Intel 2024) and the stock moved on the successor as much as on the exit. Nvidia (12 November 2026) was reversed: the board reinstated Huang on 23 November, and there are under 250 trading days of data, so only the short horizons count. Prices are Tiingo adjusted closes (splits and dividends), stored in `data/prices/stocks/` (gitignored: the free plan is for personal use, so the site never shows them).

## tech-shock.csv (hand-picked, tech and security shocks)

24 rows in 23 episodes, 2014-2026 (Mt. Gox has two rows; the study counts its first). Standard columns; the `region` column holds the **kind**: `cyberattack` (8 episodes), `crypto-hack` (5), `vulnerability` (4), `quantum` (4), `outage` (1), `ai` (1). Every source was opened and the date checked (13 December 2026).

**Selection rule.** A sudden, unscheduled, public technology or security event that the financial press reported as moving a sector or the market, not one company's results: large cyberattacks or breaches with wide reach; critical flaws in widely used software or chips; thefts from major crypto exchanges (over USD 100 million); quantum-computing milestones reported as a step toward breaking encryption; outages of global reach; AI releases that hit tech stocks. Excluded: scheduled launches and conferences, events announced with earnings, slow stories with no clear first public day.

- `date_public` follows the `ceo-exit` rule: the first US trading day whose session could react (the real date and time, where known, are in `notes`). Where the time of day was unclear (Log4Shell), the first full session after it is used.
- Measured on Bitcoin, cybersecurity (CIBR), technology (XLK), Nasdaq 100 and the S&P 500. Cases before an asset's first close are skipped for that asset (CIBR starts in 2015, so the 2014 cases count only on the others).

**Left out, and why:** Bitfinex (August 2016, about USD 72 million, under the USD 100 million line; review round 17); FTX (November 2022, a fraud and collapse rather than a hack); ChatGPT's launch (30 November 2022, no market reaction on the day); single-company breaches with little reach beyond the company (Sony Pictures 2014, Anthem 2015, Change Healthcare 2024); the formal Nature paper on Google's quantum supremacy (23 October 2019, five weeks after the leak, same episode).

**Known bias.** Picked by hand and with hindsight: the cases people remember are the ones where something moved. DeepSeek is dated on the market's first reaction (27 January 2025), not on the model's release a week earlier. The December 2026 encryption warning is dated Thursday 3 December, when stocks reacted; the agencies' statement came on Wednesday 2 December at a time not found. Meltdown is dated on the joint disclosure (3 January 2018); a Register report the day before started the story. The kinds differ a lot, so the pooled figures mix very different events; read the per-kind counts before trusting a pooled share. The newest case (3 December 2026) has too few days for the longer horizons.
