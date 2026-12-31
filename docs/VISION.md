# Huginn & Muninn: vision

## What it is

A personal market-intelligence tool. It collects events that can move markets (wars and conflicts, mergers, sanctions, central bank decisions), finds similar events in the past, measures what prices did afterwards, and reports a historical base rate, for example:

> In 18 comparable events, Brent rose within 20 days in 11 (61%, 95% CI 39-80%). Median +4.2%, range -6% to +14%.

It names the assets an event is likely to affect and gives each its own figures. Kai makes every decision; the tool gives no guarantees and places no trades. A public site shows the reports: https://kaiju77.github.io/huginn-muninn/

The method rules are in `PROJECT_STATE.md` ("Method rules (non-negotiable)"): no look-ahead, always n with a 95% CI and a range, a baseline, era split, calibration before trust.

## Who it is for

Kai, for his own decisions. The public site is a portfolio piece framed as "historical base rates", never advice to others.

## Decided

- **2026-11-11:** the product is event study plus historical base rates, with probabilities. This overrides the earlier "no forecasts / no recommendations" rule for Kai's own use.
- **2026-11-11:** the personal ledger, valuation and performance work is parked, not deleted; its code keeps its tests passing and gets no new features. The ingest code is reused. (The old October ledger repos and worktrees are in `projects/archive/huginn-muninn-old/`.)
- **2026-11-11:** quotes and heuristics from well-known investors are labelled commentary next to the numbers, never an input to a probability.
- **2026-11-11:** entry rule `after_news` by default (first close on or after the public date, at most 5 days later); `before_news` is an option, labelled.
- **2026-11-11:** pushing to `main` has Kai's standing OK, once the tests pass.
- **2026-11-12:** the keyword headline screen is recall-first (false alarms accepted). The AI screen uses Groq's free plan first, GitHub Models second.
- **2026-11-14:** v1.0 is public: the clean repo `Kaiju77/huginn-muninn` with Pages on; the old repo is private as `Kaiju77/huginn-muninn-archive`.
- **2026-12-06:** the project moves to Kai's way of working (these docs, the builder, Codex testing). The local folder is `projects/huginn-muninn`, a fresh clone of GitHub `main`.

- **2026-12-06:** next event type is `ceo-exit` (sudden CEO exits on large stocks, measured against the market), as designed in PLAN item 3.
- **2026-12-06:** Tiingo (free account, personal use) is the price source for stocks and crypto; the public site shows only computed figures, not raw Tiingo prices.
- **2026-12-06:** the CEO-exit report (computed figures only) is published on the public site.
- **2026-12-13:** free public news feeds (RSS/Atom, no key, no account) from a few large outlets are a second headline source next to GDELT.
- **2026-12-13:** the main goal: each day, the news events that history says have a good chance of moving stocks and other markets (oil, gold and so on), named with the assets they hit, so Kai can prepare to move assets. The tool still gives base rates and analysis, never orders; Kai decides.
- **2026-12-13:** PLAN 5b starts with tech and security shocks (the quantum-encryption kind); the other event types follow later.
- **2026-12-13:** analyst notes (PLAN 5d) are written by Claude Opus 5.5 through the paid Anthropic API (about $7 a month). The API account is opened only once 5a to 5c work and 5d is tested with a stand-in; until then nothing is paid.
- **2026-12-13:** new reports (starting with tech shocks) stay off the public site until Kai has tested them and seen what they tell him.
- **2026-12-13:** the tool must analyse itself: every base rate it shows is checked later against what happened, and the tool improves from that record. Kai's view: with enough data the predictions can become sound, so collecting more data is central.
- **2026-12-13:** the tool improves by rule-based trust: categories, assets and horizons that have not beaten the baseline out of sample are marked and ranked lower; nothing is fitted to past outcomes. It grows mainly by more data (rule-based case lists). A fitted model may come later, once there is enough data.

- **2026-12-13:** wider data coverage (PLAN item 6) comes before the self-check (item 7).
- **2026-12-15:** a figure is marked "beat the baseline" only by the strict test: the Brier-difference interval corrected for the number of scorecard cells (Bonferroni) lies wholly below 0. Few or no figures will earn the mark for a long time (PLAN 7-1).

- **2026-12-13:** new free sources approved for item 6: tech, security and crypto news feeds; SEC EDGAR filings (contact email of Kai's choice, kept as the repo secret `EDGAR_CONTACT`); DeFiLlama's public hacks data.
- **2026-12-13:** the daily brief's "Tech and security" section shows headlines only; the tech-shock base rates (Bitcoin, cybersecurity, Nasdaq) stay out of the public brief until Kai has tested the tech-shock report (switch `TECH_FIGURES_IN_BRIEF`).

- **2026-12-19:** a local-only "My holdings" view: Kai enters what he owns and how much; the tool shows which holdings today's events touch, how much money is in each, and the radar's colour and reasoning. It runs only on Kai's PC; holdings never enter the repo or the public site. It gives no buy, sell or "add money here" calls: the figures are short-term history after events, not investment quality, and none has yet beaten the baseline. This is a new small module, not a revival of the parked ledger.
- **2026-12-19:** the radar colours (Kai's idea): 🟢 rose more often than usual after such events, 🟡 no clear difference, 🔴 fell more often than usual, ⚪ too few cases; no in-between shades while samples are small.

- **2026-12-19:** no automatic dip-buying. Kai sets up his own weekly or monthly buys; the tool keeps its focus on catching the historical event patterns. A later analysis of how Kai sets up his DCA is an idea, not scheduled (`ideas.md`).

- **2026-12-20:** a private hosted app (Kai chose "private Streamlit app"): the same page, always up to date, on Streamlit Community Cloud, deployed from a new private GitHub repo `huginn-muninn-private` that holds only his holdings file and a small starter. It replaces "runs only on Kai's PC" for the holdings view: holdings now sit in that private repo and on Streamlit's servers, behind Kai's login. They still never enter the public repo or site. No buy, sell or add-money calls, as before.

- **2026-12-22:** the app should look professional, simple and stylish, "as if a company was going to use it", and have a dark mode.

- **2026-12-23:** Kai wants help with where to put savings going forward. The event signals are not used for that. Kai said yes to designing a long-term savings page (PLAN item 11): it shows how a monthly plan and a shares/safe split went historically, and never picks funds. Kai approved building it the same day, with the Kenneth French data library (Dartmouth) as a new source: the app fetches it, and its data never enters a repo or the public site.

- **2026-12-23:** the mission of the private version, in Kai's words: "to help my pension and my investments grow", with "valuable intel that I can take as analytical advice"; Kai knows nothing is guaranteed. It serves that with evidence about what drives long-term results (years, monthly amount, split, fees, sitting through falls) and says plainly when news signals add nothing. The earlier rule stands: no buy, sell or fund picks. Kai's amounts never go in this public repo.

- **2026-12-23:** Kai hopes to stop working before the normal pension age, and wants to fill in the numbers on the page. PLAN item 12 (My goal) starts from that; Kai's own age and amounts stay in the private repo.

- **2026-12-24:** Kai wants the app to be "competitive with whatever else is out there". Read as: for Kai's own use, as good a basis for the pension and savings choice as other tools give (PLAN item 13). Not decided: offering it to other people, which would raise questions about advice rules, the French data licence and storing other people's figures.

- **2026-12-24:** Kai wants the app to always know what the holdings are worth, and stays with Kron. The app works the values out from units and daily fund prices (PLAN item 14). Kai also asked about buying through the app; the advice was not to, and nothing is built for it.

- **2026-12-24:** Kai wants the public site ready to show employers (PLAN item 15). The front page leads with the honest test result, not the daily brief. Kai chose to be named only as "Kai" there, with no full name or contact link.
- **2026-12-25:** Kai asked for a serious test of early warnings: signs that build up to a conflict or anything else that may move stocks, and whether buying early and selling again pays (PLAN item 16). A page is built only if the test finds something.
- **2026-12-25:** Kai wants information to work by. A "My plan" page is designed (PLAN item 17): what to do this month, on track or not, what would help most. Kai wants the money to last until 87.
- **2026-12-27:** My plan has a slider for the goal, and shows what is left after tax. The goal itself stays before tax.
- **2026-12-27:** the tech-shock base rates stay out of the public brief (Kai followed the recommendation): none of the 15 backtest cells beats the baseline. Headlines only, `TECH_FIGURES_IN_BRIEF` stays off. Look again only if a cell beats the baseline.
- **2026-12-30:** Kai found the shortened brief still not readable for a layman: "I need it served up to me in simple clear terms", with clear, fast signals, what they mean and how to use them. The brief opens in everyday words (PLAN item 19); figures stand behind a click. The rule of no buy or sell calls stands.
- **2026-12-30:** conflicts outside the Middle East (the US strike on Cuba was missing) are shown in the brief as plain headlines marked "no history yet" (Kai: "Yes, as headlines"). They get no base rates, colours or signals.
- **2026-12-31:** the old Tiingo prices are removed from the public history (Kai: "yes remove if it's not needed").

## Still open


- Event types after tech shocks: M&A, central bank surprises, sanctions.
- Candidate event `c-20261112-hormuz-gulf`: approve or reject.
