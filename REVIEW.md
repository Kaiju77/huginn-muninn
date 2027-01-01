# Review log

## 2027-01-02: review round 49 (Codex Astra 6.3, low, read-only; the growth explanation on My plan, PLAN item 25; 871 tests)

The amounts are right. Four wordings, all fixed: "what you put in" also held gains in today's savings; tax "will" be higher is now "may"; the sentence about bond funds did not fit a plan with few shares; the yearly fee is only taken from the share part.

## 2026-12-31: review round 48 (main session on Codex Astra's build of PLAN items 23 and 24; 870 tests)

One finding, fixed with a test: the text about the share savings account told how to fill in `goal.json` also when all was filled in, and showed an account of 0 kr when no name matched. Checked: figures without `ask` are identical to the old code on the real history (four made-up plans, with changes, goals and after-tax amounts); income before tax is the same with and without an ASK.

## 2026-12-31: review round 47 (Sonnet reviewer agent; radar colours and exact goal, PLAN item 22; 859 tests)

Five findings, none in the interval or the savings advice. Fixed: "less than 100 kr" could disagree with the amounts shown; a change could read "+0 kr a month. Reaches your goal."; My holdings did not say that the usual share is uncertain too. Left as they are: goals that are not whole hundreds beside rounded amounts, and a difference of under half a krone between My plan and My goal.

## 2026-12-30: review round 46 (Sonnet reviewer agent; My plan compared with a month ago, PLAN item 21; 857 tests)

Four findings, all fixed: rounding could show a part with the wrong sign (payments as a loss), now tested on 5,000 made-up months; the text said that a higher age always lowers the amount, which history does not guarantee; when the stop was over 20 years away a month ago, the page did not say why nothing was compared; and "paid in" did not say that it counts only the monthly payments in the holdings list.

## 2026-12-30: review round 45 (Sonnet reviewer agent; conflicts elsewhere, PLAN item 20; 852 tests)

Nine findings, all fixed; the headlines named in the review are test cases. The first filter reused the Middle East attack words: it listed earthquakes, rail strikes, factory explosions and verbal attacks, dropped strikes that mentioned satellites, and missed massacres, clashes and blasts. It now has its own two word lists. Also fixed: New Mexico and similar names, West Bank news under another country, weapons only mentioned, "nothing found" when only the tech feeds answered, and damaged files that could stop the brief.

## 2026-12-30: review round 44 (main session on Codex Astra's redesign of the brief, PLAN item 19c; 844 tests)

One finding, fixed with a test: the top no longer said how small the typical change behind a signal is. Checked: every distinction from round 43 is kept, all figures are still on the page, `radar.json` code is untouched, and the page at 375 and 1280 pixels in light and dark has no sideways scroll.

## 2026-12-30: review round 43 (Sonnet reviewer agent; plain words at the top of the brief, PLAN item 19b; 838 tests)

Nine findings, all fixed; tests in `tests/test_plain.py`. The main ones: missing news, prices or test results read as "no signal" or "did not pass"; the dollar signal did not say that the wider event list does not confirm it, or that nothing is left after a month; a live result was called a test on past events; the "not confirmed" warning could disappear because of other news; company shares were described as rising instead of beating the market; one asset could count as two signals; the use text spoke of changing money whatever the signal was.

## 2026-12-30: review round 42 (Sonnet reviewer agent; shorter daily brief, PLAN item 19; 830 tests)

One finding, fixed with a test: the same tech headline from several feeds was listed and counted more than once, so the section's "and N more" could disagree with the radar's count. Hostile headlines, missing files, empty days and the output checks held.

## 2026-12-30: review round 41 (Codex Sol; must-fix faults from the outside review, PLAN item 18; 827 tests)

Nine findings. Seven fixed, with tests:

1. Old share prices in a CEO report written today were not noticed. They are now named, and so is a failed rebuild of that report.
2. Approving an event rewrote the brief without the "Partial update" label and with the old verdict. It now keeps both safeguards.
3. The site could be built from a newer commit than the one that was checked, and a second attempt of a run shared the first one's number. The checked commit is built, and the attempt is part of the number.
4. The backtest accepted eight overlapping outcomes as eight examples to learn from.
5. The Backtest page gave an interval for a single group. Below eight groups it now says "too few to compare".
6. The windows for "back at the pre-news price" started a day late.
7. A stop age of 99 typed for a moment moved "Money needed until age" for good. Also the seeded intervals no longer depend on how groups are ordered.

Not fixed: the CEO baseline counts days shared by different shares more than once (grouping would leave almost one group; the report says the interval is a little too narrow), and headlines fetched after midnight UTC in a run that began before it are called missing (as before; rare).

Before the review, a trial of the commit step on a copy of the repo showed that a brief left by an earlier run the same day passed the check. It is now deleted first.

## 2026-12-27: review round 40 (Sonnet reviewer agent; after-tax amounts on My plan, PLAN item 17; 794 tests)

Four findings, all fixed, with a test:

1. "Little or no tax" was said when only the later years were untaxed; the first ten years, with a workplace pension, were not.
2. More saving could show less in hand, because another period became the typical one. Tax is now worked out for every period first.
3. The tax credit for pensions was given as the reason also without a pension.
4. The amount after tax stood next to the worst period, but belonged to the typical one.

## 2026-12-27: review round 39 (Sonnet reviewer agent; goal slider on My plan, PLAN item 17; 785 tests)

Three findings, all fixed, with a test:

1. A lower goal showed today's saving as what it takes, not the smaller amount that is enough.
2. "Half the periods needed more" was shown when none did (as in round 38).
3. The new job did not say that it counts a state pension for working longer than the planned stop.

## 2026-12-27: review round 38 (Sonnet reviewer agent; goal comparison on My plan, PLAN item 17; 784 tests)

Two findings, both fixed, with a test:

1. "Half the periods needed more than this" was shown also when no goal needed more saving.
2. When the state pension counted is for working longer than the planned stop, the card did not say that the saving can be too low.

`e2e/goal_check.py` failed once when run in parallel: it typed in a field before the page had finished a change to it. It now waits.

## 2026-12-26: review round 37 (Sonnet reviewer agent; My plan in plain words, PLAN item 17; 781 tests)

Kai could not tell what the first version said. The page now opens with a short answer in everyday words; the rest is under Show more. Five findings, all fixed, with a test:

1. A goal that was not a whole 100 could give "Not yet" and "0 kr more a month" although it was reached. Amounts are now compared as they are shown.
2. For the same reason the suggested saving could still leave the page red.
3. "Fewer years gives more each month" was untrue when the first years take all the savings.
4. The summary did not say when no state pension was counted.
5. A workplace pension was promised to someone without one.

## 2026-12-25: review round 36 (Sonnet reviewer agent; the My plan page, PLAN item 17; 776 tests)

Eight findings, all fixed, with tests:

1. Old radar and old fund prices were shown as today's. An old radar now shows no figures; old prices are said under This month.
2. Splits and year-end payouts looked like large falls. They no longer count; "Now your rule counts" needs a rule.
3. "Used up" was wrong when the workplace or state pension runs later. The sentence now says what is left and from when.
4. A fund with old prices was mixed into the last month. It is left out.
5. A share fund's fall in early January was read as a payout. Only holdings of the kind "other" can have one.
6. The browser check would have failed on some dates (two payments in a month, 1 January).
7. The world card called a small fund the largest holding. It now names the kind of asset.
8. A new job in the past or cut to the last month was shown as if planned. The first asks for new numbers, the second is left out.

## 2026-12-25: review round 35 (Sonnet reviewer agent; the early-warning test, PLAN item 16)

An independent reviewer recomputed the main figures with its own code; they matched. Findings and fixes:

1. Leaving out shifts within 120 days was not in the written rules and let "credit" pass before market falls. Every shift now counts; it no longer passes.
2. "Onsets with a warning" counted days with the state on. It now counts warnings: 24 of 78, not 37.
3. "No better than usual after the first week" was too strong. The check now leaves out days whose conflict had already come: 8 of 102 against 5%, too few to say.
4. UCDP counts are not available live. Said in the report.
5. "None passed" is not "no effect exists". Said in the report.
6. The oil rule loses on most days, not only after warnings (56% against 63%). Said in the report.

## 2026-12-24: review round 34 (Sonnet reviewer agent; the public front page and README, PLAN item 15; every claim checked against the code)

Checked and held: the counts, the chart's direction, no look-ahead, escaping, no private figures or keys, the site build by inspection.
1. The live log and its report held a few Tiingo closes, which may not be passed on. Prices are no longer written for those assets; scoring reads them from the series. Test: `PrivatePriceTest`. Older commits still held them until the history was rewritten on 31 December 2026.
2. "At most 2.5% by luck" is only true with exact intervals; with 8 to 15 cases they are approximate. Page, README and scorecard say so.
3. The one win does not hold on the rule-based list. Now said beside it. Test: `test_a_win_the_rule_based_list_does_not_share_is_said_beside_it`.
4. The Backtest page shows a smaller set with ordinary intervals. The front page now says so.
5. to 8. Untrue or too strong: allowed hosts for every fetch, every list picked by hand, what the model can add, when the live log records. Reworded.
9. A change to only the front page, the review log or the scorecard did not rebuild the site. Fixed in `pages.yml`.
10. The chart's grey lines were too faint, and its text description did not name the winner. Fixed.

## 2026-12-24: review round 33 (Sonnet reviewer agent; fund values that update themselves, PLAN item 14; 741 tests ran, one expected allowlist failure; 744 after fixes, all OK, all four browser checks pass)

Checked and held: payment days, the editor round trip, old four-column files, only the ISIN leaves the machine, escaping.
1. New units typed with the old date counted payments twice. Now refused. Test: `test_new_units_need_a_new_date`.
2. "The amount read off on (date)" could be untrue. Now "the amount last typed in". Check: `e2e/holdings_check.py`.
3. A bond fund's year-end payout in new units looked like a loss. A sharp year-end fall is now pointed out. Test: `test_a_year_end_fall_is_pointed_out`.
4. An absurd price crashed the page. Test: `test_an_absurd_price_is_a_problem_not_a_crash`.
5. Two identical failing rows were counted as one. 6. The ISIN error now says how to turn a fund row back into a plain one.
Also: a private figure in a test was replaced before the first commit.

## 2026-12-24: review round 32 (Sonnet reviewer agent; My goal with early stop and new job, PLAN items 13a and 13b; 721 tests ran, all OK; 723 after fixes, all four browser checks pass)

Checked and held: wrong-typed starting values, ages 18 and 80, clamping, emptied pension fields, speed, no path or private figure on the page.
1. The new job's saving did not follow later edits of the current saving, so the comparison was silently wrong. Check: `e2e/goal_check.py`.
2. "At most" and "at least" could be false for a new job that borrows the current state pension. Now no bound, and a sentence saying so. Test: `test_new_job_says_when_it_borrows_the_current_state_pension`.
3. A late stop age paid everything out in a year or two and looked like a huge pension. Now explained. Test: `test_a_short_payout_is_explained`.
Also from the main session: one labelled row for now and one for the new job, and a line on what the headline amount means.

## 2026-12-23: review round 31 (Sonnet reviewer agent; the My goal page, PLAN item 12; 715 tests ran, all OK; 718 after fixes, all four browser checks pass)

Checked and held: hostile starting-values files, extreme inputs, the needed amounts against `savings.plan`, phone widths down to 320 px, no path or private figure on the page.
1. "Less in shares means ... a smaller result" is not true for every plan. The page now claims only the smaller fall, and nothing when there are no shares. Tests: `test_no_claim_that_less_in_shares_gave_less`, `test_nothing_about_fewer_shares_when_there_are_none`.
2. A fall of 19.6% read "20% below" next to "no fall of 20% or more". Now rounded down. Test: `test_a_fall_just_under_20_percent_is_not_called_20`.
3. A cleared field silently became the lowest allowed value (fee 0%, age 18). Now it goes back to a real value. Check: `e2e/goal_check.py`.
4. Amounts under the cards could break across lines. Check: `e2e/goal_check.py`.
Also from the main session: "neither ... would have reached it", and "before fees" beside the share figure.

## 2026-12-23: review round 30 (Sonnet reviewer agent; the Long-term savings page, PLAN item 11; 693 tests ran, all OK; 697 after fixes, all three browser checks pass)

Checked and held: partial months stay out; no percentage below 8 separate periods; the French data stays in the ignored folder or the temporary one, outside the site build; table text is escaped. The figures were checked separately against a second calculation on live data.
1. A folder that could not be written took the page down although good copies existed, and showed a local path. Now the copy or the new download is used and no system error text is shown. Tests: `test_folder_that_cannot_be_written_keeps_the_copy_or_the_new_download`, `test_unexpected_error_text_is_not_shown`.
2. A shorter but readable download replaced the full history. Now refused. Test: `test_download_with_lost_months_is_refused`.
3. The phone table's first value had no label. It is now a real table with headings at every width.
4. A huge amount crashed the page. The inputs now have a maximum. Check: `e2e/savings_check.py`.
5. A cached file dated in the future stopped updates. Test: `test_files_dated_in_the_future_do_not_block_a_fetch`.
6. "1 separate 20-year periods" and "1 months" are now correct.
Also: the page says global shares means developed countries, and the browser check compares the worst, middle and best figures with the table.
Noted, no change: a slow source can hold a first load for up to about 3 minutes.

## 2026-12-22: review round 29 (Sonnet reviewer agent; the new look of My holdings, light and dark, PLAN item 10; 674 tests ran, all OK; 675 after fixes, both browser checks pass)

Checked and held: names, notes, labels and headlines are escaped; no chart or percentage below n = 8; every holding is counted once and the parts add up; the editor works with no file yet.
1. Switching to dark in the menu left some text and chart colours in the light version until a reload. The page's colours now derive from the text colour. Check: `e2e/hosted_check.py` switches in the menu.
2. A holding with "too few cases" from one category and figures from another counted as "No figures". Figures now come before "too few" (`COLOUR_ORDER`), and a colour without valid figures behind it becomes grey. Test: `test_too_few_in_one_category_does_not_hide_figures_from_another`.
3. The bar could read as the holdings' own rise or fall. A line above it now says what it shows.
4. A number too large for a float in radar.json crashed the page. Test: `test_huge_number_in_radar_file_is_ignored`.
Noted, no change: in the local editor, a new row with an empty required cell is dropped by Streamlit while the page says "Holdings saved." (older than this change).

## 2026-12-20: review round 28 (Sonnet reviewer agent; the private hosted app's starter and hosted mode, PLAN item 9; 665 tests ran, all OK; 666 after fixes, both browser checks pass)

Checked and held: zips with `..`, absolute or drive paths, several top folders or symlink entries are refused or unpacked harmlessly; a three-version refresh picks up new code each time; `private/` is ignored at any depth; hosted mode never shows "git pull" or the Save form and is set only by the starter.
1. A failed update made every click wait up to 60 s on a dead network. Now a failure is remembered and retried after 5 minutes, with the note still shown. Test: `test_failed_download_keeps_the_last_copy_and_says_so`.
2. No limit on unpacked size. Now refused above 1 GB. Test: `test_zip_that_unpacks_too_large_is_refused`.
3. A missing holdings file showed an empty table silently. Hosted mode now says "No holdings file found yet." with the edit instructions.
4. A failed first download showed a traceback; now a plain "reload in a minute" message.
5. The temp folder was not resolved (Windows short names); now resolved.
Noted, no change: sessions refreshing at the same moment each download once (harmless for one person); the "Radar from" date uses the server's UTC date.

## 2026-12-19: review round 27 (Sonnet reviewer agent; simpler holdings cards: headlines once, one plain sentence per holding, figures under Details, a note when prices are missing; 655 tests ran, all OK, browser check passed; 656 after fixes)

Checked and held: odd radar.json values (booleans, NaN, strings, missing horizons, null ids) give "Too few ..." without a crash; the missing-prices note only appears when today's category measures that kind and has no figures for it, never for CEO exits; colour words match the colour; holding names and headlines stay literal text; no buy, sell or move wording. Findings:
1. A hand-edited radar.json with n = 3 and a share printed a percentage. `plain_reason` now checks n < 8 itself. Test: `test_edited_file_with_small_n_shows_no_percentage`.
2. "rose within 20 days" was wrong: the study counts the change at day 20. Now "was higher 20 days later" (and "had done better than the S&P 500"). Tests updated.
Noted, no change: a headline starting with `#` renders as a small heading inside its bullet (cosmetic).

## 2026-12-19: review round 26 (Sonnet reviewer agent; the My holdings page, PLAN 8b and 8c; 649 tests ran, all OK, browser check passed; 651 after fixes)

Checked and held: `data/private/` is ignored by git and nothing in the site builder or workflows reads holdings; titles, notes and labels render as literal text; red beats green in the summary; zero total gives 0%; negative, NaN and infinite amounts are refused; no buy, sell or move wording. Findings:
1. A hand-edited or half-written `data/radar.json` (event without a title, asset without a line, an event that is a string) crashed the page. `holdings.clean_radar` now keeps only well-formed parts. Test: `test_malformed_radar_parts_are_dropped_not_crashing`.
2. Two amounts of 1e308 each passed validation and the total showed "NOK inf (nan%)". Amounts are now capped at NOK 1,000,000,000,000. Test: `test_huge_amounts_are_refused`.
Noted, no change: `nok()` trims zeros in a roundabout way, but its output is right.

## 2026-12-19: review round 25 (Sonnet reviewer agent; the radar, PLAN 5c and 8a; 640 tests ran, all OK; 643 after fixes)

Checked and held: no look-ahead (future candidates, headlines, filings and closes stay out); the colour edges; markup in titles and links is neutralised in the Markdown; malformed news, filing and scorecard files do not crash; `data/radar.json` holds no raw prices; ordering as designed. Findings:
1. `data/radar.json` carried event links unchecked (a `javascript:` link from a candidate row). Links now go through `url()`; titles stay raw text for the page to escape. Test: `test_data_links_are_cleaned`.
2. A malformed `candidates.csv` or price file crashed the whole brief, and the radar file was written before the brief. The radar now drops a broken price file's asset, survives a bad candidates file, falls back to "Radar unavailable today", and `radar.json` is written after the brief; the event screen also survives a bad candidates file. Test: `test_radar_survives_bad_candidates_and_price_file`.
3. A grey mark could sit on a line with a percentage (enough cases but too few baseline windows), while the legend said "too few cases". The legend now says "too few cases to compare". Test: `test_legend_says_grey_means_cannot_compare`.

## 2026-12-19: review round 24 (main session; testing the 5b-1, 6a, 6b, 6c and UCDP lines against the 18 December run; 626 tests ran, all OK; 628 after fixes)

1. Bitcoin prices stopped at 2023-09-08: one Tiingo crypto request returns about 4,400 days at most, so every theft since then was missing from the Bitcoin figures. The fetch now asks again from the day after the last close, up to 6 pages. Tests: `test_crypto_fetches_later_pages_when_tiingo_caps_the_history`, `test_crypto_stops_after_a_fixed_number_of_pages`.
2. JPMorgan and Morgan Stanley failed in the SEC check every day (57 of 59 checked). Their submission files are most likely larger than the 3 MB limit; it is now 30 MB with a 30-second timeout. Not confirmed until the next run (the check needs the EDGAR contact). Test: the oversized case now follows `JSON_LIMIT`.
Noted, no change: the tech feed filter let in one off-topic headline ("RFK Jr ... tried to exploit it") on the word "exploit".
New check script: `scripts/check_outputs.py` (the automatic parts of those five lines).

## 2026-12-19: review round 23 (Sonnet reviewer agent; CEO exits in the scorecard and the brief, PLAN item 7d; 625 tests ran, all OK; 626 after fixes)

Checked and held: no look-ahead (only exits whose 20-day exit date is before the news; baseline windows end before the news); outcome is the stock's change minus SPY's over the same dates; the CEO cell joins the backtest Bonferroni family only with 8 or more paired cases and never the live one; missing catalog, SPY or stock prices give no cell and no crash; the brief line sits right after the CEO base rate; other cells unchanged. Findings:
1. A stock with one or two pre-news windows got a baseline of exactly 0 or 1. Now a baseline needs at least 8 windows, else the case is left unpaired. Test: `test_baseline_counts_whole_pre_news_windows_and_needs_eight`.
2. Exits close in time share market days, so cases are not fully independent. Added to the scorecard note for `ceo-exit`.
Noted, no change: a malformed CEO catalog stops the scorecard run, as for the other catalogs.

## 2026-12-14: review round 21 (main session; first real UCDP run, PLAN item 6c(ii); 601 tests ran, all OK; 602 after the fix)

1. The comparison table showed a 2011 Libya crisis paired with a Syria onset: an episode match only needed the two episodes to share a country, and the shown pair was the nearest dates in any country. Now the shown pair must itself share a country (`compare._closest`); the agreement count stays 5, the chance figure moves from 1.2 to 0.8. Test: `test_round21_shown_pair_shares_a_country`.

## 2026-12-18: review round 22 (Sonnet reviewer agent; track record in the brief, PLAN item 7c; 617 tests ran, all OK; 619 after fixes)

Checked and held: nothing from the scorecard is printed except whitelisted statuses and integer counts, so it cannot inject markup; ordering is stable and changes no figure; malformed files (non-list, nulls, strings, bool or NaN counts) give "Track record not available today."; existing tests pass with or without the real file. Findings, fixed (tests in `TrackRecordTest`):
1. A live "too few" at 8 or more rows (no interval) replaced a backtest verdict. Now the backtest verdict stays. Test: `test_round22_live_too_few_keeps_backtest`.
2. A float or string horizon was truncated or accepted. Now the file counts as broken. Test: `test_round22_non_integer_horizon_is_broken`.
3. The new test class sat after the `__main__` guard. Moved the guard to the end.
Noted, no change: duplicate cells take the last one.

; scorecard and live log for rule-based lists, PLAN items 7a and 7b; 609 tests ran, all OK; 610 after fixes)

Checked and held: category keys match between the log rows and the scorecard's live lookup (UCDP rows carry `mideast-conflict-ucdp`); the Bonferroni bootstrap tail never indexes out of range and the default 95% interval is unchanged; the real `log.csv` reads without the column and rewrites with only `category` added; no tech rows reach the public log report; the workflow step mirrors the prediction-log failure pattern; the scorecard takes about 12 s for 24 cells (about 30 s expected for all). Findings, fixed:
1. Log rows sorted without the category, so file order could depend on input order. `sort_key` now includes it.
2. The scorecard's "by luck alone" line was confusing. It now says the chance of any false "beat" is at most 0.025, and how many cells the plain 95% test would pass by luck.
3. The "theft older than 21 days" rule was only tested with a theft outside the 90-day window. Added a 25-day-old theft (`tests/test_list_predictions.py`).
4. No test that a backfill refuses the live log or live report. Added.
Noted, no change: the first live run logs all eight Middle East assets (the brief used four), so row counts jump once; the scorecard runs before the prediction log, so live columns lag one day; a hand-picked tech case that opens an episode means a later rule theft in that episode is not logged live.

## 2026-12-13: review round 20 (Opus 5.5 reviewer agent; DeFiLlama crypto thefts, PLAN item 6c(i); 595 tests ran, all OK; 601 after fixes)

Checked and held: hostile rows (non-dict, bool, NaN, inf, huge or millisecond timestamps, line separators, markup and CSV-breaking characters in names) are skipped or cleaned and the CSV round-trips through `load_catalog`; slug clashes stay unique; episodes group within 30 days of the first theft; the comparison report is escaped; oversized bodies are refused; the exit code is always 0; the commit loop carries only changed files. Findings, all fixed (tests in `tests/test_crypto_hacks.py`, class `ReviewRound20`):
1. A slowly trickling answer could stall the daily run (the timeout is per read). The step now has `continue-on-error` and a 5-minute limit.
2. A damaged or (on a clock behind UTC) future-dated theft file crashed the tech-shock study. Now it falls back to the hand list.
3. The LuBian exclusion matched the exact name only. Now any name starting with "lubian" in 2020; the count is printed and the report claims the exclusion only when it applied.
4. Dates before 3 January 2009 (Bitcoin's first block) were accepted. Now skipped.
5. A partial answer with 10 to 40 cases replaced the full list. Now the old file is kept when the new list has under 80% of its rows.
6. When the comparison report failed, the new catalog was kept next to an old report with a wrong message. The report is now built before the catalog moves; both stay as they were, and the message says so.
7. Wording: the tech-shock report says "cases" with `--all-events`, and the hindsight note now says rule-based lists are the exception.

## 2026-12-13: review round 19 (Opus 5.5 reviewer agent; SEC 8-K item 5.02 filings, PLAN item 6b; 584 tests ran, all OK; 585 after fixes)

Checked and held: the `EDGAR_CONTACT` value never reaches stdout, stderr, files or error text (HTTP errors, redirects, CRLF in the contact, an echoed User-Agent); the fetch script exits 0 on hostile JSON; the 3-day window; markup in company, ticker and date is escaped; a malformed `sec_8k.json` falls back to "not fetched". Findings, all fixed (tests in `tests/test_ceo_exit.py` and `tests/test_sec_filings.py`):
1. A filing link was any http(s) URL from the file. Now only `https://www.sec.gov/Archives/edgar/data/` links; anything else is shown as text without a link.
2. A deeply nested `sec_8k.json` or `ceo.json` crashed the whole brief (RecursionError). Now "unavailable".
3. An echoed contact in another letter case would have been written to the public file. The check ignores case.
4. Non-ASCII digits passed the accession number check. Now ASCII digits only.
5. The workflow step could fail or stall the daily run. Now `continue-on-error` and a 10-minute limit.

## 2026-12-13: review round 18 (Opus 5.5 reviewer agent; tech and security headlines, PLAN item 6a; 574 tests ran, all OK; 576 after fixes)

Checked and held: escaping of hostile titles, links and domains in the brief; malformed `tech.json` never crashes the section; no look-ahead in the figure lines; old `tech.json` kept when every feed fails. Found by Claude before the review: the figure lines looked for Bitcoin and Nasdaq prices beside the oil series, not in `data/prices/stocks/` (fixed, test). Review findings, all fixed with tests in `tests/test_feeds.py` and `tests/test_daily_report.py`:
1. An error writing `tech.json` crashed the news run before `latest.json` and `ceo.json` were written. Now logged and skipped.
2. Bare "exchange" counted as a crypto word ("stock exchange ... theft"). Removed; "stablecoin" added.
3. Missed: phishing, "security flaw", "hackers stole". Added (a flaw or bug counts only with a security, software or chip word). Left as is, recall first: bare "quantum" and "hacks" can catch off-topic headlines; a person reads each hit.
4. An item with no title or link printed as "[None]()". Now dropped.
5. The figure lines (switched off) showed share, n and CI only. Now also the range and the normal-period share, as every probability must.

## 2026-12-13: review round 17 (Opus 5.5 reviewer agent; tech and security shocks, PLAN item 5b-1; 562 tests ran, all OK)

Checked and held: escaping of titles, kinds, labels and URLs; too-few rule (no percentage below n = 8, also in the per-kind tables); no raw prices; the workflow step cannot block the daily commit; no catalog date on a weekend or US holiday. Findings, all fixed (tests in `tests/test_tech_shock.py`, `ReviewRound17Test`):
1. `--write-report` with `--entry`, `--era`, `--all-events` or `--assets` wrote a report whose text described the default method. Now refused (exit 2).
2. Bitfinex (2016, about USD 72 million) broke the catalog's own USD 100 million line for crypto thefts. Removed; listed under "Left out".
3. The December 2026 encryption warning is dated on Thursday's reaction; the statement's time of day was not found. Noted in the row and in the README's known bias.
4. Meltdown is dated on the joint disclosure, a day after the first Register report. Noted the same way.
5. `--reports-dir` and `--events` were ignored for ceo-exit. Now passed through.
6. `--write-report` with mideast-conflict did nothing silently. Now refused.

## 2026-12-13: review round 16 (Sonnet 5.5; market assets, PLAN item 5a; 549 tests ran, all OK; nothing to fix)

- Tried malformed Tiingo crypto bodies (not JSON, wrong shape, wrong ticker, bool/None/non-finite closes, duplicate and future dates, too few weekday rows): each raises `TiingoError`, no crash.
- Key: only in the header; error texts are fixed strings or the exception type. SPY is fetched once and shared by the CEO study and the S&P 500 asset (no case clash on Windows).
- Scripts that iterate `ASSETS` are unchanged; `fetch_prices.py` still rejects market ids (exit 2). Funds that start late skip earlier events.
- Noted, not changed: `starts_by` is not checked for Tiingo series (the study skips events before the first close); one bad row fails the whole Bitcoin fetch (strict on purpose).

## 2026-12-13: review round 15 (Opus 5.5; news feeds, PLAN item 4; 536 tests ran, all OK)

Checked and held: DOCTYPE/ENTITY refusal in every encoding tried, size cap while reading, https and allowlist only, no redirects, GDELT date format, run outcomes (exit 1 only when GDELT and every feed fail), escaping of feed titles, no test touches the network or `data/news`. Findings, all fixed with tests in `tests/test_feeds.py` (`ReviewRound15Test`):

1. Important: one item dated year 9999 raised OverflowError and discarded every feed; dates now fail per item and any error fails only its own feed.
2. Title tag stripping was quadratic on many `<`; pattern fixed.
3. The relevance filter missed plurals, "gas", Equinor and pure oil-market headlines (Brent, crude, WTI, OPEC); widened, generic news still rejected.
4. Atom used `updated` before `published`, so edited old stories looked new; now `published` first.
5. The per-read timeout let a slow feed hold the run; a 60-second limit per download, and a refused redirect's error is closed.
6. "exit" matched inside "Brexit" in the CEO check; leaving words now start at a word boundary (feeds and `ceo_candidates`).

## 2026-12-06: review round 14 (Opus 5.5; CEO exits, PLAN item 3; 514 tests ran, all OK; nothing important found)

Checked and held: entry and horizon windows, relative returns against SPY on the same dates, the too-few rule, the baseline skipping event windows, the Tiingo key kept to a header, raw stock prices gitignored and unpublished, markup escaped in the brief, the conflict path unchanged. Four nits, all fixed with tests in `tests/test_ceo_exit.py` (`ReviewFixesTest`):

1. The CEO headline screen missed "leaves", "ouster", "step aside", "replaced"; added to the word list and the GDELT query.
2. A missing SPY close was reported as "too few days since the news"; the reason now names both causes.
3. The drop-to-the-low row said "median" but showed only the range; it now shows the median (and the baseline median) when n is 8 or more.
4. Intel 2018 was announced with a raised forecast, which the selection rule excludes; removed (21 cases).

Open, to check once the Tiingo key exists: whether HPQ's adjusted closes handle the 2015 HP/HPE split (it would only affect one baseline window).

## 2026-11-14: review round 13 (Fable 5.2; public page, news retry, README; 466 tests ran, all OK)

All 10 findings fixed; regression tests in `tests/test_review_round13.py`.

1. P1: a news headline could inject HTML, a kramdown attribute list or Liquid into the public page (and a stray Liquid tag would stop the site building). One shared escaper (`src/huginn_muninn/mdsafe.py`) now covers headlines, model output, catalog titles and links in every report, and the site wraps each report in Liquid `raw`.
2. P2: low-level network errors (cut-off reads, resets, TLS) skipped the GDELT retry and ended in a traceback. They are retried and reported now.
3. and 4. P2: the README described the UCDP list and the public page as if they existed. It now says both are pending.
5. and 6. P3: README wording on the 12:00 UTC cutoff and "on or after" made consistent with the code.
7. P3: the Pages guard hid every failure. It now skips only when Pages is not enabled (HTTP 404) and fails on anything else.
8. P3: a failing commit could be published, and the write permissions were workflow-wide. The pages job runs the tests first; write permissions are on the deploy job only.
9. and 10. P3: permanent HTTP errors (400/401/403/404) are no longer retried; error responses are closed.

## 2026-11-12: review round 12 (Fable 5.2; crisis-list comparison; 451 tests ran, all OK)

No P1 found: no price look-ahead, no double counting, and `--events` cannot overwrite `reports/calibration.md`. All 9 findings fixed, with regression tests in `tests/test_compare.py` (`test_round12_*`, and a test that builds the UCDP list through `to_catalog_rows`).

1. P2: matching ran on episode openers only, so real agreements (Lebanon 2006, Desert Storm 1991) showed as misses. Matching is now per episode: any event of one within 7 days of any event of the other.
2. P2: matching used dates only, so unrelated crises (Kuwait 1990 vs an Israel onset) counted as agreement. Countries must now overlap (Gulf/Red Sea/Gaza mapped to GED countries). The report also prints how many agreements the same test finds with UCDP dates moved 2-12 months (luck).
3. P2: hand events outside UCDP coverage (1988; 2025-26 after final GED) counted as "rule misses". Counts now use the common window, stated in the report; outside events are listed separately.
4. P3: `list_note` called every non-default list rule-based. It now goes by the rows' category, and the UCDP note mentions that death counts are revised later.
5. P3: titles and ids went raw into markdown. Escaped now.
6. P3: a failed comparison left an old report next to new data, and the report was committed every week. It is now rebuilt only when UCDP data changed, with a stub on failure.
7. P3: greedy matching could let one close pair block two agreements. Replaced by a maximum one-to-one matching.
8. P3: empty or tiny lists gave odd text ("0 comparisons"). Now "too few events" / "no price files" / "list is empty".
9. P3: `--events` with a missing file gave a traceback. Now a clean usage error.

## 2026-11-12: review round 11 (Fable 5.2; 438 tests ran, all OK)

The reviewer verified the core numbers as clean: no look-ahead or double counting in `study.py`, `calibration.py`, `daily_report.py` or `predictions.score`, and no data loss in the workflows.

1. P1: the round 10 fix for finding 3 skipped an episode once the event itself had rows. The krone is published before oil, so oil and gas would never have been logged. Now an episode is skipped only if a *different* event of it is logged.
2. P2: many small imprecise UCDP rows, judged one by one, never blocked a "calm" onset. Imprecise rows are spread over their range and added to the precise deaths; the calm check uses the combined window sums.
3. and 4. P2: labour, sport, price and business vetoes still dropped real strikes. Following the recall-first principle, the sport veto is removed, and only phrases that cannot describe an attack still veto ("strikes $20bn LNG deal", "go on strike", "strikes gold", "price rockets" unless followed by fired/hit/launched, "charm offensive"). Football false alarms are accepted.
5. and 6. P2/P3: same-story detection was either too loose (one shared round-up link) or too strict (a rejected story revived). Same story now means 2 or more shared links, or the only link of a single-link row.
7. P3: a late EIA batch dropped a horizon with no trace. It is now a visible void row.

Regression tests: `tests/test_review_round11.py`. Earlier tests were updated where round 11 deliberately changed behaviour.

## 2026-11-12: review round 10 (Fable 5.2; 425 tests ran, all OK; 6 of 11 round-9 fixes held)

**Principle adopted for the keyword screen:** prefer a false alarm (Kai ignores it with one click) to a missed attack. Only clear labour, business, price and sport phrases veto an ambiguous word. The AI screen and Kai do the precise sorting. This ends the vocabulary back-and-forth of rounds 6-10.

1. P1: any imprecise UCDP row with 1 death blocked a war's onset. Only fuzzy rows whose deaths, spread over their range, could reach the threshold within one window block an onset.
2. P2: the ±2-day same-story match dropped different stories (a repeated headline days later; one shared round-up link). Across days, a story now only matches if most of its article links are shared; a title match counts only within the same slot.
3. P2: a crisis was predicted twice if its opener was approved after a follow-up. Episodes that already have rows in the log are skipped.
4. P2: the 10-day entry cap was close to EIA's lag and dropped oil and gas rows for good. The cap is 21 days, and the report explains the lag.
5. P2: sport phrases vetoed real strikes ("Israel strikes back at Iran", "Grand Prix track"). These were removed (recall first).
6. P2: the BACKFILL label went only to stdout, and a backfill could overwrite the live report. The label is now written in the file, and the live report path is refused.
7. P3: ceasefire-deal phrasing gaps, and some new false positives. "strike … deal" is now a business deal only when every word in between is a deal modifier ($20bn, LNG, supply, long-term…). Accepted false alarm: "Kuwait strikes over pay deal…".
8. P3: "Iraqi oil rockets: militia fires…" was read as a price move. "oil" was removed from the price-subject list ("oil price rockets" still matches via "price").
9. P3: a hand-edited `date_public` stopped candidate suggestions. Unreadable dates never match and no longer crash.
10. P3: fuzzy rows ending up to 6 days before the calm start were ignored. The check now reaches back one window.
11. P3: the report wording now says a crisis is logged once (its opener).

Regression tests: `tests/test_review_round10.py`.

## 2026-11-12: review round 9 (independent reviewer on Fable 5.2; 410 tests ran, all OK)

1. P1: `--today` in the past filled the live log with fake "live" predictions built on a hindsight catalog (Brier 0.136 vs 0.294). The live log now only moves forward in real time. A backfill needs `--backfill-to FILE`, can never write the live log, and its report is labelled BACKFILL.
2. P1: one crisis was predicted and scored several times (the Twelve-Day War and the US strikes share an episode). Only the event that opens its episode is predicted (`first_of_episodes`).
3. P2: rows were recorded when most of the outcome was already known (late first run or late approval). Not recorded if the entry close is more than 10 days old.
4. P2: "Israel strikes Gaza despite ceasefire deal" was vetoed as a business deal. Words like despite, after, amid, on and over between "strike" and "deal" now keep it an escalation.
5. P2: one story spanning midnight or the 12:00 cutoff became two candidates. Same-story detection now looks at this region within 2 days either side.
6. P2: urllib forwarded the UCDP token header on a redirect to any host. Redirects are refused.
7. P3: a truncated UCDP response crashed with a traceback. `IncompleteRead`/`HTTPException` now give a clean, retried error.
8. P3: a damaged prediction log failed silently behind `|| true`. The failure is now flagged, and the run turns red after committing everything else.
9. P3: "strikes twice", "strikes gold" and "oil price rockets" passed. These are handled as sport or price phrases; "rockets fired at Israel" still counts.
10. P3: the 1989 truncation was 6 days short. The first allowed onset is `data_start + calm + window - 1`.
11. P3: imprecise GED rows were dropped before the calm check, so a noisy month looked calm. Imprecise rows with deaths now block a "calm" onset. Generated rows are `source_checked=no`.

Regression tests: `tests/test_review_round9.py`. The builders' tests were updated where behaviour changed on purpose.

## 2026-11-12: review round 8 (independent reviewer agent; 349 tests ran, all OK)

Three of the round 7 fixes held. Round 8 found new problems in the rest, and the fix is simpler rather than more patches:

1. P2: ids were duplicated when an AI candidate replaced a suffixed rejected row. The replacement now keeps that row's own id, and suffixes take the next free number.
2. P2: one story became several candidates across the morning and backup runs (new earliest headline, AI re-title, order flip). Candidates now store all supporting article URLs (`urls` column), and "same story" means a shared URL or the same title.
3. P2: splitting a region into stories by wording split single events (wire services word them differently). **Decision:** the keyword screen gives one candidate per region and day, and the AI screen separates events. Splitting by wording is removed.
4. P2: business deals ("Qatar strikes $20bn LNG supply deal") passed as escalations. Up to four words may now sit between "strike" and "deal". "Israel strikes Gaza as unions call general strike" counts, because only ambiguous words that sit inside a labour or business phrase are vetoed.
5. P3: the 19:00 UTC cutoff was 30 minutes late in summer for Brent, and wrong for the USD/NOK fixing (14:15 CET). **Decision:** the cutoff is now 12:00 UTC, which is safe for all four assets. It is conservative and can miss part of a first-day reaction, but it never peeks ahead.
6. P3: sport verbs ("striker rockets…") bypassed the sport veto. "rockets", "drones" and "missiles" were removed from the casualty override.
7. P3: the backtest caveat counts were hardcoded. They are now computed.

Also, from the reviewer's notes: `write_candidates` is now atomic.

Regression tests: `tests/test_review_round8.py`. Round 7 tests were updated where round 8 deliberately changed behaviour.

## 2026-11-12: review round 7 (independent reviewer agent; 340 tests ran, all OK)

1. P1: the round 6 date fix overcorrected. News first seen in the evening was dated that same day, so the `after_news` entry was a close printed before the news. For example, the 2025-06-12 22:00 UTC strike on Iran showed +13.5% at 5 days instead of +3.6%. News first seen at or after 19:00 UTC (around the Brent close) is now dated the next day.
2. P1: overlapping fetch windows could give a new story an existing id, and it was dropped silently. Same slot plus same story (same URL or title) is skipped; a different story gets a suffix (`-2`), and approval carries the suffix into the `event_id`.
3. P1/P2: an approval pushed during the daily run made its rebase fail, and the day's data was lost. The daily commit now saves what it fetched, resets to `main`, rebuilds candidates, the brief and the backtest on top, and retries up to 3 times.
4. P2: one-candidate-per-story hid a second story in the same region. A region is split into stories by shared headline words, but only when every part independently has 3 or more sites.
5. P2: the backtest understated noise. It now shows a 95% bootstrap interval for the Brier difference, the baseline's side-right count, the 12-comparisons caveat and the hindsight-curated-events caveat.
6. P3: vocabulary. Added "shells" (but not "Shell"). The sport veto is lifted when casualty words appear. Labour and business vetoes only match phrases next to "strike", and "struck a deal" is handled.
7. P3: `--date 20261111` wrote a malformed row. It must now be YYYY-MM-DD.
8. P3: the episode hint was rendered with mangled quotes. Fixed.

Regression tests: `tests/test_review_round7.py`.

## 2026-11-12: review round 6 (independent reviewer agent; 317 tests ran, all OK)

From now on, reviews are done by an independent reviewer agent in the cloud workspace: fresh context, all tests run, no temp-dir limits.

1. P1: a candidate was dated by the fetch day, not the first report, so the first day's reaction was lost. Candidates are now dated by their earliest `seendate`, the brief lists candidates from today and yesterday, and approval takes an optional `--date`.
2. P1: weekends were never screened (weekday cron with a 24-hour news window). The workflow now runs every day.
3. P2: the sport filter matched "League", "team" and "match" in real news, and one such headline sank a whole AI event. The filter now uses sport-only words, and sport headlines are dropped from support instead of rejecting the event.
4. P2: the keyword list missed "struck", "shelling" and "raid", and raised false alarms on labour strikes, "strikes deal" and "charm offensive". These are added or handled.
5. P2: a rejected candidate came back when the earliest headline changed. Only an AI candidate replaces a rejected keyword one.
6. P2: approvals shared a concurrency group and could be cancelled silently. The group is removed; the approval retries up to 3 times if `main` moved.
7. P2: one story naming two regions became two candidates. Regions whose articles were mostly used already are skipped.
8. P3: a hand-made event with the same id was treated as a resumed approval. This is now an error.
9. P3: candidate and note titles could inject markdown links. They are escaped.
10. P3: "24 hours" wording was wrong (the window is 36h), and a `fetched_at` without a zone crashed. Both fixed, and the suggest step is `continue-on-error`.

Regression tests: `tests/test_review_round6.py`.

## 2026-11-12: Codex review round 5 (event screen, AI screen, approval)

1. P2: old or future articles could appear as today's headlines and candidates. `daily.in_window` now keeps only articles seen in the 36 hours before the fetch, everywhere (brief, keyword screen, AI screen).
2. P2: `{"articles":[null]}` or `[{}]` overwrote good news. `parse` now keeps only articles with a title and an http URL, and fails if none remain.
3. P2: the AI could attach a story to unrelated headlines or cite numbers that don't exist. Every cited number must exist, the region must appear in the cited headlines themselves, and 2 or more of those sites are required.
4. P2: an AI result that was entirely rejected suppressed the keyword screen. When the AI rejected anything, keyword candidates for uncovered regions are added.
5. P2: a curl timeout crashed the AI step and the whole job. `TimeoutExpired`/`OSError` are caught, `main` catches everything, and the step is `continue-on-error`.
6. P2: "attacking" and "Yemeni" were missing. Added, with other -ing forms.
7. P3: sport headlines ("football team launches offensive") became conflict candidates. They are now excluded, in both screens.
8. P2: Norwegian supply news was filtered out. Equinor, Johan Sverdrup, the North Sea and Norway are now relevant, and the GDELT query includes them.
9. P2: approval wasn't atomic. The catalog and candidate file are swapped in with `os.replace`, and a retry after a half-finished approval completes it.

Regression tests: `tests/test_codex_round5.py`, one class per finding.

## 2026-11-11: Codex review round 4 (daily brief)

1. P2: a past brief could show headlines from later. Headlines now appear only when they were fetched on the brief's own date.
2. P2: the quiet-day fallback named a future event. It now uses only events on or before the brief's date.
3. P2: a failed news refresh looked successful. A brief with no fetch from today now says "today's fetch failed or has not run" and shows no old headlines.
4. P2: an empty or malformed GDELT response became "no news" and overwrote the cache. `parse` now raises, so the old file is kept and the step is marked failed.

Regression tests: `CodexRound4Test` in `tests/test_daily_report.py`.

## 2026-11-11: Codex review round 3 (four assets, page, workflow)

1. P2: the page showed a baseline share without n and range. `report.base_rate_rows` now includes `baseline n` and `baseline range %`.
2. P2: a truncated response could overwrite good history. `validate` now rejects data that is stale (latest date over 21 days old), starts after the asset's `starts_by`, or would start later, end earlier or have under 99% of the rows already on disk.
3. P2: `| tee` hid a failing study (no pipefail). The study step now runs in bash with `set -o pipefail`, so a failure stops the job before the commit.

Regression tests: `CodexRound3Test` in `tests/test_prices_pipeline.py`. 261 tests OK. Codex couldn't check WTI, Henry Hub or USD/NOK data because the workflow hadn't run yet.

## 2026-11-11: Codex review round 2 (catalog and loader)

1. P2: Desert Fox began about 22:00 GMT on 16 Dec 1998, after the Brent close. `date_public` changed to 1998-12-17, with the UK Parliament research paper as the source.
2. P2: the Libya uprising was public on 16 Feb 2011 (Benghazi clashes); 17 Feb was the planned day of rage. Changed to 2011-02-16.
3. P2: the Kuwait invasion and Desert Storm are one crisis. Merged into episode `1990-gulf-war` (21 episodes now).
4. P2: malformed CSV rows (extra or missing field, unterminated quote) were accepted silently. Both loaders now parse strictly and check the field count.
5. P3: a UTF-8 BOM broke the header. Both loaders now read `utf-8-sig`.

Regression tests: `CodexRound2Test` in `tests/test_catalog.py` and `PriceCsvStrictnessTest` in `tests/test_brent_pipeline.py`. 243 tests OK.

## 2026-11-11: Codex review of `study.py` (commit b642be3)

All five findings were P2. Each is fixed and has a regression test in `CodexReviewRegressionTest` in `tests/test_study.py`.

1. The era baseline included windows starting after the era ended (the slice happened after invalid windows were dropped). Fixed: windows are filtered by start date before anything else.
2. The baseline line had no n, CI or range. Fixed: the baseline now prints n, rises, share, Wilson CI, median and range, or "too few windows".
3. `min_n` could be set below 8. Fixed: `ValueError`.
4. A horizon of 0, a negative or non-integer horizon, or an empty horizon list passed when there were no events. Fixed: validated up front.
5. NaN/inf prices reached the statistics. Fixed: `sorted_closes` and `summarize` reject non-finite values.

Also adopted: the baseline uses non-overlapping windows, because overlapping windows understate the uncertainty in a Wilson CI (Codex note).

Not a code issue: 107 errors and the failed HTTP check in Codex's run came from its read-only sandbox, which can't create temp directories. Outside the sandbox: 220 tests OK, e2e 12/12.


Independent review on 2026-10-11 approved NOTE-01. Reviewer `9f54c300-bce2-448f-bc4f-edc0ec9d0208` read the observed restatement, the hypothesis label, the citation gates, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 195 tests, 195 passed, exit code 0. This verdict covers notes on the entered book. It is not native acceptance, a recommendation, or a filing match. The synthetic 10.25 rate remains the ledger rate. The listening desk was not restarted.

Independent review on 2026-10-11 approved PRICE-01. Reviewer `205dc4e4-7f9f-48cc-a38e-8a79d0059c51` read the accept form, the refusal gates, the evidence loader, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 190 tests, 190 passed, exit code 0. This verdict covers one explicit accept of a stored observation as an entered price. It is not native acceptance, a recommendation, or a ledger rate change. The synthetic 10.25 rate remains the ledger rate. The listening desk was not restarted.

Independent review on 2026-10-11 approved VALUE-01. Reviewer `8e1b27f5-d9e5-48d4-afad-f638572be7c4` read the two-date split, the unavailable gates, the locked fee example, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 186 tests, 186 passed, exit code 0. This verdict covers the entered performance page. It is not native acceptance, a recommendation, or a brokerage connection. The synthetic 10.25 rate remains the ledger rate. The listening desk was not restarted.

Independent review on 2026-10-11 approved ONBOARD-02. Reviewer `7f37206a-eb44-4416-b904-0ac8267e14b3` read the entered prices, the valuation page, the zero-subtotal sentence, the cash-snapshot overlap, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. An earlier review, `27c4a0ad-95f3-4283-8c02-a883f06c35fd`, rejected the slice because a known NOK subtotal of zero did not show "Allocation is incomplete." That sentence is on the page after the repair. The parent sandbox discovered 178 tests, 178 passed, exit code 0. This verdict covers entered prices and valuation on a selected date. It is not native acceptance, a performance attribution, or a brokerage connection. The synthetic 10.25 rate remains the ledger rate. The listening desk was not restarted.

Independent review on 2026-10-11 approved ONBOARD-01. Reviewer `4290b454-c3f9-4657-aaa3-858d55e48ad3` read the entered book, the ISIN check, the activity mapping, the manual-balance rules, the synthetic separation, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 167 tests, 167 passed, exit code 0. This verdict covers the entered portfolio workflow. It is not native acceptance, a brokerage connection, or a valuation. The synthetic demo remains separate. The listening desk was not restarted.

Independent review on 2026-10-11 approved INGEST-11. Reviewer `03aa61c5-c3d3-44ef-9f33-332065d20934` read the missing-series count, the cache-count sentence, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 154 tests, 154 passed, exit code 0. This verdict covers those page notes. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate. The cap remains 500.

Independent review on 2026-10-11 approved INGEST-10. Reviewer `8a53642d-f76a-4fcd-985c-3f1fd545f043` read the cache count, the cap constant, the series quality flags, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 153 tests, 153 passed, exit code 0. This verdict covers the cache count and the quality labels. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate. The cap remains 500. This note does not approve INGEST-10.

Independent review on 2026-10-11 approved INGEST-09. Reviewer `1b77f2bb-714f-4adf-9e95-67699efad7cf` read the series due labels, the calendar-day sentence, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 151 tests, 151 passed, exit code 0. This verdict covers those page notes. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate. This note does not approve INGEST-09.

Independent review on 2026-10-11 approved INGEST-08. Reviewer `05ef935a-e39b-4b92-990a-0807c762b6bc` read the USD/NOK gap, the inventory freshness labels, the unchanged freshness rule, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 150 tests, 150 passed, exit code 0. This verdict covers the labeled gap and the freshness labels. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate.

Independent review on 2026-10-11 approved INGEST-07. Reviewer `93b4999a-71c0-4cca-9ca6-522a66b33861` read the separate policy-rate and NOWA note, the allowlist section, the client constant, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 150 tests, 150 passed, exit code 0. This verdict covers those page notes. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate.

Independent review on 2026-10-11 approved INGEST-06. Reviewer `836d93f4-c13a-499b-879f-5a9daf50a79f` read the retrieval dates on the series inventory, the static six-series list, the refresh request order, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 146 tests, 146 passed, exit code 0. This verdict covers those page notes and the named request list. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate.

Independent review on 2026-10-11 approved INGEST-05. Reviewer `a3090eaf-710a-40ca-8a86-d26c3075a5c4` read the USD/NOK ledger section, the future-date sentence, the freshness rule, the evidence page, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 145 tests, 145 passed, exit code 0. This verdict covers the newest stored USD/NOK note beside 10.25 and the future-date sentence. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate.

Independent review on 2026-10-11 approved INGEST-04. Reviewer `20fd508e-2a5f-49a3-a4fb-f8c2d0ce9594` read the CPI sentence, the series inventory, the freshness rule, the evidence page, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 137 tests, 137 passed, exit code 0. This verdict covers the monthly CPI sentence and the stored-series inventory. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate. Rendering of stored revisions already existed before this diff.

Independent review on 2026-10-11 approved INGEST-03. Reviewer `b30fc8b7-9c31-4500-837a-3243f3be9cc5`. This checkout adds the NOWA chart, the two-source EUR/NOK difference, and the one Statistics Norway CPI cell. That work is not approved by this note.

INGEST-02 was independently reviewed on 2026-10-11. Reviewer `b892e214-6e19-40b9-a2e4-bf70978f63ff` read the refresh, the rate parsers, the revision merge, the due status, the policy chart, the fixtures, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch. The parent sandbox discovered 130 tests, 130 passed, exit code 0. This verdict covers the five-series manual refresh. It is not a live-refresh acceptance or a ledger change. The synthetic 10.25 rate remains the ledger rate.

INGEST-01 was independently reviewed on 2026-10-11. Reviewer `d9738456-8e9c-486d-9b05-cab7ecd21d30` read the ingest package, the evidence identity rule, the evidence page, the registry, the recorded HTTP fixtures, the tests, and the parent receipt. Verdict: approve. The reviewer did not rerun the suite and did not fetch from a public host. The parent sandbox before that review discovered 123 tests, 123 passed, exit code 0. After the review, the evidence page was given a sentence that separates `live_retrieval` rows from `synthetic_fixture` rows, and the evidence-page test was pointed at an empty cache so a local refresh cannot change the fixture assertion. A later parent sandbox discovered 123 tests, 123 passed, exit code 0. This verdict covers the read-only ingestion layer. It is not a live-retrieval pass, a ledger change, or production financial readiness. The synthetic 10.25 fixture remains the ledger rate.

EVIDENCE-01 was independently reviewed on 2026-10-11. Reviewer `607f9f92-2ef6-49c8-a699-0e3e8ab9e120` read the evidence module, both fixtures, the tests, the evidence page, and the parent receipt. Verdict: approve. The parent sandbox discovered 104 tests, 104 passed, exit code 0. A later parent rerun after a wording clarification also discovered 104 tests, exit code 0. The reviewer did not rerun the suite. This verdict covers the offline evidence register only. Live fetch stays off. The recorded fixture is synthetic. The page is not a recommendation. It is not production financial readiness.

DESK-01 was independently reviewed on 2026-10-11. Reviewer `a9e2c765-84f1-45a7-8305-122f1f424958` read the performance replay, the allocation module, the desk, the fixture targets, the waveform script, the tests, and the parent receipt. Verdict: approve. The parent sandbox discovered 89 tests, 89 passed, exit code 0. The reviewer did not rerun the suite. This verdict covers the synthetic desk only. It is not production financial readiness. Speech recognition is not implemented. The allocation rows are arithmetic gaps, not recommendations.

HM-01, discoverable accounting tests and explicit incomplete valuation, was independently reviewed on 2026-10-10. Kai then accepted it as a reviewed implementation.

Reviewer task `77d339bf-8bdf-4aaf-bfe9-2147630b425f` read the accounting module, the discoverable tests, `docs/OFFLINE_FOUNDATION.md`, `PROJECT_STATE.md`, `NEXT.md`, the preserved candidate baseline, the canonical Huginn & Muninn handoff, and both unittest receipts. Verdict: approve.

The parent sandbox rerun used image `sha256:1ec077c900d954b540018818f0dea239d7c3ffcf7638f49e090cbf14832d061f`, with the checkout copied into container scratch and the network disabled. `python -m unittest discover -s tests -v` ran 8 tests, all passed, exit code 0.

This verdict covers that bounded slice only. It does not complete the broader accounting foundation. Currency compatibility, as-of checks, per-holding provenance, conversion, and valuation, exposure, and analytical coverage remain unfinished. `complete=true` means every stored holding is a Decimal. Non-finite Decimal values still count as known. The branch is not integrated into the canonical repository, deployed, or financially activated.

The HM-01 walkthrough demonstrates that accepted slice. It does not extend the 2026-10-10 HM-01 approval to currency, as-of, provenance, conversion, or coverage.

HM-01-WALKTHROUGH was independently reviewed on 2026-10-10. Reviewer `0261868b-647f-4cf2-91bc-db9b8ea7e0e0` read the walkthrough, its tests, the accounting module, the status documents, the HM-02 proposal, the canonical handoff, and the baseline and parent receipts. Verdict: approve. The parent sandbox rerun discovered 13 tests, 13 passed, exit code 0. The reviewer did not rerun the suite. This verdict covers the demonstration only. It does not implement or approve HM-02.

HM-02 is implemented in this checkout at `a6c692fb9af18794c1acf7bd038847e8bd7d726a`. Independent review on 2026-10-10 approved it. Reviewer `ed959b8d-9104-4874-a4f1-e085511cdf02` read the snapshot, its tests, the unchanged accounting module, the status documents, and the parent receipt. Verdict: approve. The parent sandbox rerun discovered 26 tests, 26 passed, exit code 0. A later clean-tree rerun of that same commit also discovered 26 tests, 26 passed, exit code 0. The reviewer did not rerun the suite. This verdict covers the qualified snapshot only. It does not authorize conversion, transactions, forecasts, recommendations, or HM-03.

The accounting ledger in `src/huginn_muninn/ledger.py` was independently reviewed on 2026-10-10. Reviewer `6e908566-155a-4fbf-9755-3d40359c1995` read the ledger, its tests, the walkthrough, the unchanged HM-01 and HM-02 modules, and the parent receipt. Verdict: approve. The parent sandbox discovered 57 tests, 57 passed, exit code 0. The reviewer did not rerun the suite. This verdict covers the synthetic ledger only. It does not authorize tax lots, recommendations, forecasts, or a further phase. At that review, a repeated statement row kept the first amount. PROTOTYPE-01 later changes that behavior, and its own review is recorded separately.

PROTOTYPE-01 was independently reviewed on 2026-10-10. Reviewer `55bf7095-d00c-40fd-a475-d7d8b1b5932c` read the ledger changes, the prototype, the fixture, the tests, the decimal and local-prototype notes, and the parent receipt. Verdict: approve. The parent sandbox discovered 75 tests, 75 passed, exit code 0. A later parent rerun, after table cells were kept on one line, again discovered 75 tests, exit code 0. The reviewer did not rerun the suite. This verdict covers the synthetic paper ledger only. It is not production financial readiness. A rejected event id still cannot be reused. The pages do not accept a new price or FX rate; those stay in the fixture. There is no cost basis.

## Historical

The following sentence is the earlier review note. It is not the current HM-01 verdict.

All completed planning artifacts retained with hashes. A bounded synthetic-data offline accounting foundation contract is saved for review. Architecture and implementation remain unapproved.
