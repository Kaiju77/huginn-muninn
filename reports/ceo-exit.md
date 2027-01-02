# Sudden CEO exits: the stock against the market (SPY)

_Historical base rates, not a forecast or advice. You make the decisions._

Generated 2027-01-02; prices to 2026-12-31.

21 cases with prices.
Entry is the first close on or after the public date. "Higher" means the stock beat SPY over the same days (adjusted closes). Cases whose periods overlap share market days and count as one separate period in the interval; below 8 there is no percentage. The baseline is the same stocks on ordinary days (windows that avoid the event windows and do not overlap within one stock; different stocks share days, so the baseline interval is a little too narrow). The case list was picked by hand and may overstate effects; see `data/events/README.md`.

## Shares

| Figure | n | Share (95% CI) | Median and range | Baseline n | Baseline share (95% CI) |
|---|---|---|---|---|---|
| Stock higher than SPY after 5 trading days | 21 in 20 separate periods | 38% (20-60%) | median -0.6%, range -13.2% to +11.7% | 22869 | 51% (50-51%) |
| Stock higher than SPY after 20 trading days | 21 in 19 separate periods | 48% (28-69%) | median -0.4%, range -16.3% to +14.5% | 5700 | 51% (50-53%) |
| Stock higher than SPY after 60 trading days (1 left out: too few days since the news, or no SPY close on those dates) | 20 in 17 separate periods | 55% (33-75%) | median +3.3%, range -43.4% to +29.0% | 1886 | 53% (50-55%) |
| Stock higher than SPY after 250 trading days (1 left out: too few days since the news, or no SPY close on those dates) | 20 in 9 separate periods | 65% (34-87%) | median +7.2%, range -51.6% to +83.4% | 435 | 55% (50-60%) |
| First day: stock higher than SPY | 21 | 52% (32-72%) | median +0.6%, range -4.2% to +22.9% | 114500 | 50% (49-50%) |
| Back at the pre-news price within 20 days (of cases below it on day 1) | 10 | 60% (31-83%) |  | 897 | 79% (76-82%) |
| Back at the pre-news price within 60 days (of cases below it on day 1) | 9 in 8 separate periods | 78% (43-94%) |  | 895 | 89% (87-91%) |

## Drop and timing

- Drop to the low within 60 trading days, from the close before the news: n=20, median -3.1%, range -70.9% to +0.0%. Baseline: n=1886, median -6.6%, range -78.6% to +0.0%.
- Trading days from the entry to that low (cases that fell below the pre-news close): n=17, median 16, range 0 to 60. Baseline: n=1702, median 24.
- First-day move relative to SPY: median +0.6%, range -4.2% to +22.9%.

## Cases

| Date | Ticker | Reason | Event | First day | 5d | 20d | 60d | 250d | Drop to low | Days to low | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2004-04-19 | MCD | health | McDonald's CEO Jim Cantalupo dies of a heart attack | -2.6% | +1.8% | +0.9% | +6.6% | +13.1% | -7.8% | 23 | [source](https://mcdonalds.mediaroom.com/2004-04-19-McDonalds-Chairman-and-CEO-Jim-Cantalupo-Passes-Away) |
| 2005-02-09 | HPQ | fired | HP board forces out CEO Carly Fiorina | +7.7% | -3.8% | -6.0% | -0.7% | +35.9% | -1.5% | 29 | [source](https://www.npr.org/2005/02/09/4492176/hewlett-packard-ousts-chief-executive-fiorina) |
| 2005-03-07 | BA | scandal | Boeing CEO Harry Stonecipher resigns at the board's request over an affair | -0.2% | +0.3% | +3.4% | +11.4% | +21.2% | -2.8% | 7 | [source](https://www.sec.gov/Archives/edgar/data/0000012927/000119312505046669/dex991.htm) |
| 2005-06-13 | MS | fired | Morgan Stanley CEO Philip Purcell announces he will step down | +1.7% | +0.3% | +3.4% | -0.4% | +13.2% | +0.0% |  | [source](https://money.cnn.com/2005/06/13/news/fortune500/moragnstanley_ceo/index.htm) |
| 2007-01-03 | HD | fired | Home Depot CEO Robert Nardelli resigns | +2.4% | -3.3% | -2.3% | -10.9% | -38.0% | -8.0% | 60 | [source](https://money.cnn.com/2007/01/03/news/companies/home_depot/) |
| 2010-08-09 | HPQ | scandal | HP CEO Mark Hurd resigns after an investigation of his conduct | +1.3% | -0.6% | -3.3% | -5.4% | -31.5% | -9.2% | 14 | [source](https://fortune.com/2010/08/06/hp-ceo-mark-hurd-steps-down-amid-sexual-harassment-claims/) |
| 2011-08-25 | AAPL | health | Steve Jobs resigns as Apple CEO | +0.9% | -2.1% | +10.0% | -5.1% | +55.2% | -1.7% | 30 | [source](https://www.apple.com/newsroom/2011/08/24Steve-Jobs-Resigns-as-CEO-of-Apple/) |
| 2012-04-10 | BBY | scandal | Best Buy CEO Brian Dunn resigns during an investigation of his conduct | -4.2% | +1.2% | -5.4% | +2.4% | +2.6% | -19.9% | 28 | [source](https://money.cnn.com/2012/04/10/markets/best-buy/index.htm) |
| 2012-10-16 | C | fired | Citigroup CEO Vikram Pandit steps down abruptly | +0.6% | +1.9% | +1.3% | +12.5% | +15.8% | -6.6% | 31 | [source](https://www.npr.org/sections/thetwo-way/2012/10/16/162995393/citigroup-ceo-vikram-pandit-steps-down) |
| 2014-05-05 | TGT | scandal | Target CEO Gregg Steinhafel steps down after the data breach | -3.6% | -1.1% | -6.8% | -1.8% | +23.2% | -10.1% | 16 | [source](https://www.pbs.org/newshour/economy/target-stock-tumbles-ceo-resigns) |
| 2016-10-13 | WFC | scandal | Wells Fargo CEO John Stumpf retires after the fake-accounts scandal | -0.9% | -0.0% | +14.5% | +16.1% | +5.9% | -1.8% | 2 | [source](https://newsroom.wf.com/press-release/corporate-and-financial/wells-fargo-chairman-ceo-john-stumpf-retires-board-directors) |
| 2017-09-26 | EFX | scandal | Equifax CEO Richard Smith retires after the data breach | +0.9% | +2.6% | -0.4% | +4.8% | +7.0% | +0.0% |  | [source](https://www.npr.org/sections/thetwo-way/2017/09/26/553693826/equifax-chief-steps-down-after-massive-data-breach) |
| 2018-02-06 | LULU | scandal | Lululemon CEO Laurent Potdevin resigns for breaching the code of conduct | -0.4% | -0.6% | +2.1% | +29.0% | +83.4% | -1.0% | 2 | [source](https://money.cnn.com/2018/02/05/news/companies/lululemon-ceo-resigns/index.html) |
| 2018-02-07 | WYNN | scandal | Steve Wynn resigns as CEO and chairman of Wynn Resorts | +9.2% | -7.9% | -1.1% | +9.1% | -28.2% | -0.2% | 3 | [source](https://investors.wynnresorts.com/news-releases/news-release-details/wynn-resorts-ceo-steps-down) |
| 2019-11-04 | MCD | fired | McDonald's fires CEO Steve Easterbrook over a relationship with an employee | -3.1% | +1.8% | +2.3% | +9.0% | +7.5% | -2.7% | 0 | [source](https://fortune.com/2019/11/03/mcdonalds-ceo-steve-easterbrook-out-relationship-employee/) |
| 2019-12-23 | BA | fired | Boeing CEO Dennis Muilenburg resigns during the 737 MAX crisis | +2.8% | -3.7% | -9.1% | -43.4% | -51.6% | -70.9% | 60 | [source](https://boeing.mediaroom.com/2019-12-23-boeing-announces-leadership-changes) |
| 2022-11-21 | DIS | fired | Disney board removes CEO Bob Chapek and brings back Bob Iger | +6.7% | -3.1% | -7.7% | +4.1% | -19.6% | -8.3% | 25 | [source](https://www.nbcnews.com/pop-culture/pop-culture-news/why-disney-replaced-ceo-brought-back-bob-iger-rcna58156) |
| 2024-08-13 | SBUX | fired | Starbucks replaces CEO Laxman Narasimhan with Chipotle CEO Brian Niccol | +22.9% | -5.5% | +0.7% | -8.6% | -19.8% | +0.0% |  | [source](https://www.cbsnews.com/news/starbucks-new-ceo-brian-niccol-chipotle-laxman-narasimhan) |
| 2024-12-02 | INTC | fired | Intel CEO Pat Gelsinger leaves; reported as forced out by the board | -0.7% | -13.2% | -13.6% | -2.0% | +67.4% | -20.7% | 13 | [source](https://newsroom.intel.com/corporate/intel-ceo-news-dec-2024) |
| 2025-03-03 | KR | scandal | Kroger CEO Rodney McMullen resigns after an investigation of his personal conduct | -1.2% | +11.7% | +11.5% | +7.2% | -7.0% | -3.5% | 2 | [source](https://www.nbcnews.com/business/business-news/kroger-chairman-ceo-resigns-investigation-personal-conduct-rcna194499) |
| 2026-11-12 | NVDA | scandal | Nvidia CEO Jensen Huang resigns after reports of an affair and a suspected foreign intelligence effort | -4.0% | -6.7% | -16.3% |  |  |  |  | [source](https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000082/nvidiaannouncesceotransiti.htm) |

First day and horizons are relative to SPY. A blank cell means there were not enough days yet after the news. The raw Tiingo prices are not published.
