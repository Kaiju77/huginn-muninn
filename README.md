# Huginn & Muninn

When news breaks, what did prices do after similar events in the past? Huginn & Muninn answers that every day from public data, with the uncertainty shown, and then checks whether the answer was any use.

**The result so far: 62 signals tested, one beat the usual pattern** (24 December 2026). That one, USD/NOK five trading days after a Middle East conflict, holds on the hand-picked list but not on the list built by a fixed rule, so it may not last. The tool reports that openly. It does not forecast, recommend or trade.

**[See the site](https://kaiju77.github.io/huginn-muninn/)** · [today's brief](https://kaiju77.github.io/huginn-muninn/brief.html) · [all backtest figures](reports/scorecard.md)

[![The front page: 62 market signals tested, one beat the usual pattern](docs/images/front-page.png)](https://kaiju77.github.io/huginn-muninn/)

## Worth a look

- **A language model kept on a short lead.** It suggests which headlines may be new events. Its answer is treated as untrusted input and validated by code. It cannot add an event or set a probability; a person approves each event. [`ai_screen.py`](src/huginn_muninn/ai_screen.py)
- **A backtest that cannot see the future**, scored against ordinary periods, with intervals widened for the number of signals tested. [`scorecard.py`](src/huginn_muninn/scorecard.py), [the results](reports/scorecard.md)
- **A live log** that records the figures for each new crisis before the period ends and scores them afterwards. [`reports/prediction-log.md`](reports/prediction-log.md)
- **Outside text is escaped in one place**, after a review found that a headline could put HTML on the public page. [`mdsafe.py`](src/huginn_muninn/mdsafe.py)
- **More than 700 tests**, run before every publish, and [a public log of every review and fix](REVIEW.md).

## How it is built

Kai sets the goals, the rules and what counts as evidence, and directs AI coding agents that write most of the code. After each larger change, a separate AI reviewer tries to break it; its findings are fixed, tested and logged. The core uses only Python's standard library. GitHub Actions runs the daily jobs, the tests and the site.

## What it covers

| Events | Compared with | List |
|---|---|---|
| Middle East conflicts since 1988 | Oil, gas, USD/NOK, gold, US shares, energy and defence shares | Picked by hand, plus a second list from a fixed rule on UCDP conflict data |
| Sudden CEO exits | The company's share against the S&P 500 | Picked by hand |
| Technology and security shocks | Bitcoin, technology and cybersecurity shares | Picked by hand, plus crypto thefts from DeFiLlama by a fixed rule; still being checked |

## Method rules

1. **No look-ahead.** An event counts from the first close on or after the day it was public. News first seen at or after 12:00 UTC counts from the next day.
2. **Always n, 95% CI and range**, for the events and for the baseline. Fewer than 8 events gives no percentage.
3. **One event per crisis.** Follow-up events in the same episode are not counted as independent.
4. **Non-overlapping baseline windows.**
5. **Backtest before trusting a probability.**

Details and the decision log are in [`PROJECT_STATE.md`](PROJECT_STATE.md). Every review round and its fixes are in [`REVIEW.md`](REVIEW.md).

## Quick start

Python 3.12, standard library only (Streamlit is needed only for the page).

    python -m unittest discover -s tests          # all tests
    python scripts/event_study.py                 # base rates for every asset, printed
    python scripts/daily_report.py                # the daily brief -> reports/latest.md
    python scripts/backtest.py                    # is it right? -> reports/calibration.md
    python scripts/compare_catalogs.py            # hand-picked vs UCDP rule list
    python scripts/build_site.py                  # the public site -> site/
    pip install -r requirements-app.txt
    streamlit run app/streamlit_app.py            # interactive results page

Live fetches run in GitHub Actions with keys stored as repository secrets. The oil, gas and currency prices in `data/prices/` are committed, so the commands above run without keys. Share, gold and Bitcoin prices come from Tiingo and may not be passed on, so they are not in the repo.

## Architecture

```mermaid
flowchart LR
  subgraph Sources["Free data sources"]
    EIA["EIA API<br/>Brent, WTI, Henry Hub"]
    NB["Norges Bank<br/>USD/NOK"]
    TI["Tiingo<br/>shares, gold, Bitcoin"]
    SE["SEC<br/>company filings"]
    DL["DeFiLlama<br/>crypto thefts"]
    GD["GDELT and news feeds<br/>headlines"]
    UC["UCDP GED<br/>conflict deaths"]
  end
  subgraph Actions["GitHub Actions (scheduled)"]
    FP["fetch-prices<br/>daily 06:23 + 10:47 UTC"]
    FU["fetch-ucdp<br/>weekly"]
    AE["approve-event<br/>manual"]
  end
  subgraph Repo["Repository data"]
    P[("data/prices/*.csv")]
    E[("data/events/<br/>hand-picked list")]
    R[("data/events/<br/>UCDP rule list")]
    C[("candidates.csv")]
    L[("predictions/log.csv")]
  end
  subgraph Engine["Python, standard library"]
    ST["study.py<br/>base rates, n, 95% CI, baseline"]
    CA["calibration.py<br/>walk-forward backtest"]
    SC["candidates + AI screen<br/>(Groq)"]
  end
  subgraph Out["Outputs"]
    BR["reports/latest.md<br/>daily brief"]
    CB["reports/calibration.md"]
    CC["reports/catalog-comparison.md"]
    SI["Public site"]
    ST2["Streamlit page"]
  end
  EIA --> FP --> P
  NB --> FP
  TI --> FP
  SE --> FP
  DL --> FP
  GD --> FP --> SC --> C
  C -- "Kai approves" --> AE --> E
  UC --> FU --> R
  P --> ST
  E --> ST
  R --> ST
  ST --> BR
  ST --> ST2
  ST --> L
  P --> CA
  E --> CA --> CB
  R --> CC
  E --> CC
  BR --> SI
  CB --> SI
  CC --> SI
```

Rules that hold everywhere: no look-ahead (an event counts from the first close on or after the day it was public), one event per crisis episode, and every probability comes with n, a 95% CI, a range and a normal-period baseline.

## Repository layout

| Path | Contents |
|---|---|
| `src/huginn_muninn/` | `study.py` (event study), `calibration.py` (backtest), `predictions.py` (live log), `candidates.py` and `ai_screen.py` (event screens), `ucdp_events.py` (rule-based onsets), `compare.py` |
| `scripts/` | Command-line entry points and fetchers |
| `data/` | Prices, event catalogs, candidates, news, prediction log |
| `reports/` | Generated reports |
| `.github/workflows/` | Scheduled fetches, tests, event approval, the public page |
| `tests/` | Unit and regression tests |

## Limits

- Few events (about 20 independent crises in the main hand-picked list), so the intervals are wide.
- EIA prices arrive a few days late.
- Same-day headlines are context. They do not prove why a price moved.
- The hand-picked lists were chosen with hindsight.

The repository also holds a parked ledger prototype from an earlier direction: [`docs/LEDGER_PROTOTYPE.md`](docs/LEDGER_PROTOTYPE.md).
