"""Event study for sudden CEO exits: the company's stock against the market (SPY).

Pure functions, standard library only; the only I/O is ``load_prices``.

Figures per case (entry rule ``after_news``, see study.py):
- relative return after 5, 20, 60 and 250 trading days: the stock's change minus
  SPY's change over the same two dates;
- first-day move: the close before the news to the entry close, relative to SPY;
- drop to the low: the lowest close from the entry through 60 trading days,
  against the close before the news (0 when it never fell below it), and the
  trading days from the entry to that low;
- recovery: of the cases that closed below the pre-news close on the entry day,
  the share that closed at or above it again within 20 and 60 trading days.

Prices are adjusted closes (splits and dividends), the only series stored.
Baseline: the same stocks in non-overlapping windows that do not overlap the
event windows. Every window start plays the "pre-news close", the next close
the entry. Every share has n, a Wilson 95% interval and the range; below n = 8
there is no percentage (study.summarize). No look-ahead: the window of a case
only contains closes up to the horizon, and cases without that many closes are
left out of that horizon and counted (also when SPY has no close on the
entry or exit date).
"""

from bisect import bisect_left
from pathlib import Path
from typing import NamedTuple, Optional

from src.huginn_muninn.calibration import Prediction
from src.huginn_muninn.catalog import first_per_episode, load_catalog
from src.huginn_muninn.prices import load_closes
from src.huginn_muninn.study import (
    AFTER_NEWS, DEFAULT_MAX_GAP_DAYS, DEFAULT_MIN_N, Summary, event_return,
    overlap_groups, separate_text, sorted_closes, summarize, wilson_interval,
)

CATEGORY = 'ceo-exit'
BENCHMARK = 'SPY'
RELATIVE_ASSET = 'vs-spy'
TRACK_HORIZON = 20
REASONS = ('scandal', 'fired', 'health')
HORIZONS = (5, 20, 60, 250)
LOW_DAYS = 60
RECOVERY_DAYS = (20, 60)
STOCK_PRICES = Path(__file__).resolve().parent.parent.parent / 'data' / 'prices' / 'stocks'
EVENTS = Path(__file__).resolve().parent.parent.parent / 'data' / 'events' / 'ceo-exit.csv'


class Case(NamedTuple):
    event_id: str
    ticker: str
    title: str
    date_public: object
    reason: str
    entry_date: object
    first_day: Optional[float]        # relative to SPY
    relative: tuple                   # ((horizon, change or None), ...)
    drop_to_low: Optional[float]      # <= 0
    days_to_low: Optional[int]
    recovered: tuple                  # ((days, True/False/None), ...); None = no dip or no data
    note: str                         # why a figure is missing, '' if none
    windows: tuple = ()               # ((what, (start, end)), ...): a horizon, 0 for the first day, ('back', days)


class Aggregates(NamedTuple):
    horizons: dict        # horizon -> (events Summary, baseline Summary, excluded count)
    first_day: tuple      # (events Summary, baseline Summary)
    drop: tuple           # (events Summary, baseline Summary) of drop_to_low
    days_to_low: tuple    # (events Summary, baseline Summary)
    recovery: dict        # days -> (events Summary, baseline Summary)


class CeoStudy(NamedTuple):
    cases: tuple
    aggregates: Aggregates
    missing_prices: tuple  # tickers with no price file or no usable history
    prices_to: object


def load_ceo_catalog(path=EVENTS):
    """The ceo-exit catalog; every row needs a ticker and a known reason."""
    events = load_catalog(path, CATEGORY)
    for e in events:
        if not e.ticker:
            raise ValueError(f'{e.event_id}: ticker is empty')
        if e.reason not in REASONS:
            raise ValueError(f'{e.event_id}: reason must be one of {", ".join(REASONS)}')
    return events


def tickers(events):
    """The tickers to fetch: every catalog ticker plus the benchmark, sorted."""
    return sorted({e.ticker for e in events} | {BENCHMARK})


def load_prices(events, prices_dir=STOCK_PRICES):
    """({ticker: closes}, [tickers without a file]). The benchmark is under BENCHMARK."""
    prices, missing = {}, []
    for ticker in tickers(events):
        path = Path(prices_dir) / f'{ticker}.csv'
        if path.exists():
            closes = load_closes(path)
            if closes:
                prices[ticker] = closes
                continue
        missing.append(ticker)
    return prices, missing


def _change(closes_by_date, start, end):
    a, b = closes_by_date.get(start), closes_by_date.get(end)
    if a is None or b is None or a <= 0 or b <= 0:
        return None
    return b / a - 1


def _baseline_vs_spy(stock, spy, news, horizon, min_n=DEFAULT_MIN_N):
    """Share of complete, non-overlapping pre-news windows beating SPY; None with
    fewer than ``min_n`` windows (a 0 or 1 from one or two windows is no baseline)."""
    wins = []
    for i in range(horizon, len(stock), horizon):
        start, end = stock[i - horizon], stock[i]
        if end.on >= news:
            break
        benchmark = _change(spy, start.on, end.on)
        if benchmark is not None and start.value > 0 and end.value > 0:
            wins.append(end.value / start.value - 1 > benchmark)
    return sum(wins) / len(wins) if len(wins) >= min_n else None


def walk_forward_vs_spy(events, prices, horizon=TRACK_HORIZON, min_n=DEFAULT_MIN_N):
    """Pool completed exit outcomes across stocks, with a stock-specific baseline."""
    spy = {c.on: c.value for c in sorted_closes(prices.get(BENCHMARK, []))}
    if not spy:
        return []
    stocks = {ticker: sorted_closes(series) for ticker, series in prices.items()
              if ticker != BENCHMARK}
    outcomes, preds = [], []
    for event in first_per_episode(events):
        stock = stocks.get(event.ticker)
        if not stock:
            continue
        r, _ = event_return(stock, event.to_event(), horizon, AFTER_NEWS)
        if r is None:
            continue
        benchmark = _change(spy, r.entry_date, r.exit_date)
        if benchmark is None:
            continue
        change = r.change - benchmark
        done = [(window, won) for window, won in outcomes if window[1] < event.date_public]
        known = [won for _, won in done]
        if len(overlap_groups([window for window, _ in done])) >= min_n:
            base = _baseline_vs_spy(stock, spy, event.date_public, horizon, min_n)
            preds.append(Prediction(event.event_id, horizon, len(known),
                                    sum(known) / len(known), base, change > 0, change, (r.entry_date, r.exit_date)))
        outcomes.append(((r.entry_date, r.exit_date), change > 0))
    return preds


def _dip_figures(closes, pre_index, entry_index):
    """(drop_to_low, days_to_low, {days: recovered or None}) for a window whose
    'pre-news close' is closes[pre_index] and whose entry is closes[entry_index].
    The low is searched only within LOW_DAYS closes after the entry; a figure
    that needs more closes than exist is None. A recovery is only judged when
    the entry close is below the pre-news close."""
    pre = closes[pre_index].value
    entry = closes[entry_index].value
    if pre <= 0 or entry <= 0:
        return None, None, {d: None for d in RECOVERY_DAYS}
    drop = days = None
    if entry_index + LOW_DAYS < len(closes):
        window = closes[entry_index:entry_index + LOW_DAYS + 1]
        low_i = min(range(len(window)), key=lambda i: (window[i].value, i))
        drop = min(0.0, window[low_i].value / pre - 1)
        days = low_i if drop < 0 else None   # no dip, no 'days to the low'
    recovered = {}
    for d in RECOVERY_DAYS:
        if entry >= pre or entry_index + d >= len(closes):
            recovered[d] = None
        else:
            after = closes[entry_index + 1:entry_index + d + 1]
            recovered[d] = any(c.value >= pre for c in after)
    return drop, days, recovered


def case_figures(event, stock, spy, ticker, reason, max_gap=DEFAULT_MAX_GAP_DAYS):
    """One Case from the stock's and SPY's sorted closes."""
    spy_by_date = {c.on: c.value for c in spy}
    dates = [c.on for c in stock]
    entry_index = bisect_left(dates, event.date_public)
    if entry_index >= len(stock) or (dates[entry_index] - event.date_public).days > max_gap:
        return Case(event.event_id, ticker, event.title, event.date_public, reason, None,
                    None, tuple((h, None) for h in HORIZONS), None, None,
                    tuple((d, None) for d in RECOVERY_DAYS), 'no close after the news')
    entry_date = stock[entry_index].on
    note = ''
    first_day = None
    pre_index = entry_index - 1
    if pre_index < 0 or (event.date_public - dates[pre_index]).days > max_gap:
        note = 'no close before the news'
        drop = days = None
        recovered = {d: None for d in RECOVERY_DAYS}
    else:
        stock_change = stock[entry_index].value / stock[pre_index].value - 1 \
            if stock[pre_index].value > 0 and stock[entry_index].value > 0 else None
        spy_change = _change(spy_by_date, stock[pre_index].on, entry_date)
        if stock_change is not None and spy_change is not None:
            first_day = stock_change - spy_change
        drop, days, recovered = _dip_figures(stock, pre_index, entry_index)
    relative = []
    for h in HORIZONS:
        r, _reason = event_return(stock, event, h, AFTER_NEWS, max_gap)
        rel = None
        if r is not None:
            spy_change = _change(spy_by_date, r.entry_date, r.exit_date)
            if spy_change is not None:
                rel = r.change - spy_change
        relative.append((h, rel))
    windows = [(h, (entry_date, dates[entry_index + h])) for h in HORIZONS if entry_index + h < len(dates)]
    if not note:  # these are measured from the close before the news
        windows += [(0, (dates[pre_index], entry_date))]
        windows += [(('back', d), (dates[pre_index], dates[entry_index + d])) for d in RECOVERY_DAYS
                    if entry_index + d < len(dates)]
    return Case(event.event_id, ticker, event.title, event.date_public, reason, entry_date,
                first_day, tuple(relative), drop, days, tuple(recovered.items()), note, tuple(windows))


def summarize_flags(flags, min_n=DEFAULT_MIN_N, windows=None):
    """Share of True with n, Wilson 95% CI and the too-few rule (no percentage below min_n).
    Overlapping ``windows`` count as one, as in ``study.summarize``."""
    if min_n < DEFAULT_MIN_N:
        raise ValueError(f'min_n cannot be below {DEFAULT_MIN_N}')
    flags = list(flags)
    n, k = len(flags), sum(1 for f in flags if f)
    groups = None if windows is None else len(overlap_groups(windows))
    counted = n if groups is None else groups
    if counted < min_n:
        return Summary(n, k, None, None, None, None, None, None, True, groups)
    low, high = wilson_interval(k * counted / n, counted)
    return Summary(n, k, k / n, low, high, None, None, None, False, groups)


def _overlaps(window, blocked):
    start, end = window
    return any(start <= b_end and b_start <= end for b_start, b_end in blocked)


def baseline_figures(stocks, spy, event_entries, min_n=DEFAULT_MIN_N):
    """Baseline lists from ordinary days of the same stocks.

    ``stocks`` {ticker: closes}; ``event_entries`` {ticker: [entry dates]}. Windows
    start at index 0, h, 2h, ... of each stock's own closes, and are dropped when
    they overlap [entry, entry + longest horizon] of one of its events."""
    spy_by_date = {c.on: c.value for c in spy}
    rel = {h: [] for h in (1,) + HORIZONS}
    drops, days_low = [], []
    rec = {d: [] for d in RECOVERY_DAYS}
    for ticker, closes in stocks.items():
        dates = [c.on for c in closes]
        blocked = []
        for entry in event_entries.get(ticker, ()):
            i = bisect_left(dates, entry)
            blocked.append((i - 1, i + max(HORIZONS)))
        for h in rel:
            for i in range(0, len(closes) - h, h):
                if _overlaps((i, i + h), blocked):
                    continue
                a, b = closes[i], closes[i + h]
                spy_change = _change(spy_by_date, a.on, b.on)
                if a.value <= 0 or b.value <= 0 or spy_change is None:
                    continue
                rel[h].append((b.value / a.value - 1) - spy_change)
        for i in range(0, len(closes) - 1, LOW_DAYS):
            if _overlaps((i, i + LOW_DAYS + 1), blocked):
                continue
            drop, days, recovered = _dip_figures(closes, i, i + 1)
            if drop is not None:
                drops.append(drop)
                if days is not None:
                    days_low.append(days)
            for d in RECOVERY_DAYS:
                if recovered[d] is not None:
                    rec[d].append(recovered[d])
    return rel, drops, days_low, rec


def run_ceo_study(events, prices, min_n=DEFAULT_MIN_N):
    """The study for ``events`` (CatalogEvent rows with ticker and reason).
    ``prices`` is {ticker: closes} with SPY under BENCHMARK."""
    spy = sorted_closes(prices[BENCHMARK]) if BENCHMARK in prices else None
    cases, missing, used, entries = [], [], {}, {}
    for e in events:
        stock = prices.get(e.ticker)
        if stock is None or spy is None:
            if e.ticker not in missing:
                missing.append(e.ticker)
            continue
        stock = sorted_closes(stock)
        case = case_figures(e.to_event(), stock, spy, e.ticker, e.reason)
        cases.append(case)
        used[e.ticker] = stock
        if case.entry_date is not None:
            entries.setdefault(e.ticker, []).append(case.entry_date)
    if spy is None:
        missing = sorted(set(missing) | {BENCHMARK})
        used = {}
    rel_base, drops_base, days_base, rec_base = (
        baseline_figures(used, spy, entries, min_n) if spy is not None and used
        else ({h: [] for h in (1,) + HORIZONS}, [], [], {d: [] for d in RECOVERY_DAYS}))
    horizons = {}
    for h in HORIZONS:
        found = [c for c in cases if dict(c.relative)[h] is not None]
        values = [dict(c.relative)[h] for c in found]
        horizons[h] = (summarize(values, min_n, [dict(c.windows)[h] for c in found]), summarize(rel_base[h], min_n),
                       len(cases) - len(values))
    found = [c for c in cases if c.first_day is not None]
    first = (summarize([c.first_day for c in found], min_n, [dict(c.windows)[0] for c in found]),
             summarize(rel_base[1], min_n))
    drop = (summarize([c.drop_to_low for c in cases if c.drop_to_low is not None], min_n),
            summarize(drops_base, min_n))
    days = (summarize([float(c.days_to_low) for c in cases if c.days_to_low is not None], min_n),
            summarize([float(x) for x in days_base], min_n))
    recovery = {}
    for d in RECOVERY_DAYS:
        found = [c for c in cases if dict(c.recovered)[d] is not None]
        recovery[d] = (summarize_flags([dict(c.recovered)[d] for c in found], min_n,
                                       [dict(c.windows)['back', d] for c in found]), summarize_flags(rec_base[d], min_n))
    last = max((c.on for closes in prices.values() for c in closes[-1:]), default=None)
    return CeoStudy(tuple(cases), Aggregates(horizons, first, drop, days, recovery),
                    tuple(missing), last)


def load_study(events_path=EVENTS, prices_dir=STOCK_PRICES):
    """The study from the files on disk, or None when SPY or every stock is missing."""
    events = load_ceo_catalog(events_path)
    prices, _ = load_prices(events, prices_dir)
    if BENCHMARK not in prices or not any(e.ticker in prices for e in events):
        return None
    return run_ceo_study(events, prices)


def _pct(x):
    return 'n/a' if x is None else f'{x * 100:+.1f}%'


def share_text(s: Summary, label):
    """One phrase: the share with n, 95% CI and range, or the too-few message."""
    if s.n == 0:
        return f'{label}: no cases with enough price history.'
    if s.too_few:
        return f'{label}: too few cases (n={s.n}{separate_text(s)}, need at least {DEFAULT_MIN_N}).'
    return (f'{label}: {s.rises} of {s.n}{separate_text(s)} ({s.share * 100:.0f}%, 95% CI '
            f'{s.ci_low * 100:.0f}-{s.ci_high * 100:.0f}%)')


def _range_text(s: Summary):
    if s.n == 0 or s.median is None:
        return ''
    return f'median {_pct(s.median)}, range {_pct(s.low)} to {_pct(s.high)}'


def format_text(study):
    """Plain-text lines for the command line (no markdown escaping needed)."""
    a = study.aggregates
    out = [f'{len(study.cases)} cases with prices'
           + (f'; no prices for {", ".join(study.missing_prices)}' if study.missing_prices else '')]
    for h, (s, b, excluded) in a.horizons.items():
        line = share_text(s, f'{h} trading days, stock higher than SPY')
        if s.n:
            line += f'; {_range_text(s)}'
        if excluded:
            line += f'; {excluded} cases left out (not enough days after the news, or no SPY close on those dates)'
        line += '. Baseline: ' + (f'{b.n} windows, {b.rises} higher ({b.share * 100:.0f}%)'
                                  if b.share is not None else f'too few windows (n={b.n})')
        out.append(line)
    s, b = a.first_day
    out.append(share_text(s, 'First day, stock higher than SPY')
               + (f'; {_range_text(s)}' if s.n else ''))
    s, b = a.drop
    out.append(f'Drop to the low within {LOW_DAYS} days (vs the close before the news): n={s.n}'
               + (f'; {_range_text(s)}' if s.n else ''))
    s, b = a.days_to_low
    out.append(f'Days to the low: n={s.n}'
               + (f', median {s.median:.0f}, range {s.low:.0f} to {s.high:.0f}' if s.n else ''))
    for d, (s, b) in a.recovery.items():
        out.append(share_text(s, f'Back at the pre-news price within {d} days (of cases that '
                                 f'closed below it on day 1)'))
    return out


def _cell(x):
    return '' if x is None else _pct(x)


def _summary_row(label, pair, kind='share'):
    s, b = pair
    if kind in ('share', 'flag'):
        cell = 'too few' if s.too_few else f'{s.share * 100:.0f}% ({s.ci_low * 100:.0f}-{s.ci_high * 100:.0f}%)'
        base = ('too few' if b.too_few else
                f'{b.share * 100:.0f}% ({b.ci_low * 100:.0f}-{b.ci_high * 100:.0f}%)')
    rng = _range_text(s) if kind != 'flag' else ''
    return f'| {label} | {s.n}{separate_text(s)} | {cell} | {rng} | {b.n} | {base} |'


def render_markdown(study, events=None, today=None):
    """reports/ceo-exit.md. Everything from the catalog is escaped (mdsafe); no
    raw prices appear, only computed figures."""
    from src.huginn_muninn.mdsafe import md, url
    links = {e.event_id: e.source_url for e in (events or [])}
    a = study.aggregates
    lines = ['# Sudden CEO exits: the stock against the market (SPY)', '',
             '_Historical base rates, not a forecast or advice. You make the decisions._', '']
    if today is not None:
        lines += [f'Generated {today.isoformat()}; prices to {study.prices_to}.', '']
    lines += [f'{len(study.cases)} cases with prices'
              + (f'; no prices for {md(", ".join(study.missing_prices))}.' if study.missing_prices else '.'),
              'Entry is the first close on or after the public date. "Higher" means the stock beat SPY over '
              'the same days (adjusted closes). Cases whose periods overlap share market days and count as one separate period in the interval; '
              'below 8 there is no percentage. The baseline is the '
              'same stocks on ordinary days (windows that avoid the event windows and do not overlap within one stock; '
              'different stocks share days, so the baseline interval is a little too narrow). '
              'The case list was picked by hand and may overstate effects; see `data/events/README.md`.', '',
              '## Shares', '',
              '| Figure | n | Share (95% CI) | Median and range | Baseline n | Baseline share (95% CI) |',
              '|---|---|---|---|---|---|']
    for h, (s, b, excluded) in a.horizons.items():
        left = f' ({excluded} left out: too few days since the news, or no SPY close on those dates)' if excluded else ''
        lines.append(_summary_row(f'Stock higher than SPY after {h} trading days{left}', (s, b)))
    lines.append(_summary_row('First day: stock higher than SPY', a.first_day))
    for d, (s, b) in a.recovery.items():
        lines.append(_summary_row(f'Back at the pre-news price within {d} days (of cases below it on day 1)',
                                  (s, b), 'flag'))
    s, b = a.drop
    lines += ['', '## Drop and timing', '',
              f'- Drop to the low within {LOW_DAYS} trading days, from the close before the news: '
              f'n={s.n}, ' + (_range_text(s) if s.n else 'no data')
              + f'. Baseline: n={b.n}, ' + (_range_text(b) if b.n else 'no data') + '.']
    s, b = a.days_to_low
    lines.append(f'- Trading days from the entry to that low (cases that fell below the pre-news close): n={s.n}'
                 + (f', median {s.median:.0f}, range {s.low:.0f} to {s.high:.0f}' if s.n else '')
                 + (f'. Baseline: n={b.n}, median {b.median:.0f}.' if b.n else '.'))
    s, b = a.first_day
    lines.append(f'- First-day move relative to SPY: {_range_text(s) if s.n else "no data"}.')
    lines += ['', '## Cases', '',
              '| Date | Ticker | Reason | Event | First day | 5d | 20d | 60d | 250d | Drop to low | Days to low | Source |',
              '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c in sorted(study.cases, key=lambda c: c.date_public):
        rel = dict(c.relative)
        src = url(links.get(c.event_id, ''))
        lines.append(
            f'| {c.date_public.isoformat()} | {md(c.ticker)} | {md(c.reason)} | {md(c.title)} | '
            f'{_cell(c.first_day)} | ' + ' | '.join(_cell(rel[h]) for h in HORIZONS)
            + f' | {_cell(c.drop_to_low)} | {"" if c.days_to_low is None else c.days_to_low} | '
            + (f'[source]({src})' if src else '') + ' |')
    lines += ['', 'First day and horizons are relative to SPY. A blank cell means there were not enough days '
              'yet after the news. The raw Tiingo prices are not published.', '']
    return '\n'.join(lines)


# Headlines about a CEO leaving. Recall first: a person reads each hit.
LEAVES = ('resign', 'ousted', 'oust ', 'steps down', 'step down', 'stepping down', 'fired', 'forced out',
          'forced to leave', 'exits', 'departs', 'removed', 'dismiss', 'terminated', 'dies', 'death of',
          'abruptly', 'out as ceo', 'ceo out', 'quits', 'sacked', 'leaves', 'leaving', 'exit',
          'ouster', 'replaced', 'step aside', 'steps aside')
# Well-known large companies beyond the catalog's own: name -> ticker.
LARGE_COMPANIES = {
    'apple': 'AAPL', 'microsoft': 'MSFT', 'amazon': 'AMZN', 'alphabet': 'GOOGL', 'google': 'GOOGL',
    'meta': 'META', 'facebook': 'META', 'tesla': 'TSLA', 'nvidia': 'NVDA', 'berkshire': 'BRK-B',
    'jpmorgan': 'JPM', 'jp morgan': 'JPM', 'goldman': 'GS', 'bank of america': 'BAC', 'exxon': 'XOM',
    'chevron': 'CVX', 'walmart': 'WMT', 'costco': 'COST', 'procter': 'PG', 'johnson & johnson': 'JNJ',
    'pfizer': 'PFE', 'merck': 'MRK', 'unitedhealth': 'UNH', 'coca-cola': 'KO', 'pepsico': 'PEP',
    'nike': 'NKE', 'oracle': 'ORCL', 'salesforce': 'CRM', 'netflix': 'NFLX', 'ibm': 'IBM',
    'cisco': 'CSCO', 'verizon': 'VZ', 'at&t': 'T', 'comcast': 'CMCSA', 'visa': 'V', 'mastercard': 'MA',
    'general electric': 'GE', 'ford': 'F', 'general motors': 'GM', 'lockheed': 'LMT', 'amd': 'AMD',
    'qualcomm': 'QCOM', 'broadcom': 'AVGO', 'paypal': 'PYPL', 'uber': 'UBER', 'airbnb': 'ABNB',
}
CEO_WORDS = ('ceo', 'chief executive')


# Names the headlines use for the catalog's companies.
CATALOG_NAMES = {
    'HPQ': ('hp', 'hewlett-packard', 'hewlett packard'), 'BA': ('boeing',), 'MS': ('morgan stanley',),
    'HD': ('home depot',), 'MCD': ("mcdonald's", 'mcdonalds'), 'AAPL': ('apple',),
    'BBY': ('best buy',), 'C': ('citigroup', 'citi'), 'TGT': ('target',), 'WFC': ('wells fargo',),
    'EFX': ('equifax',), 'LULU': ('lululemon',), 'WYNN': ('wynn resorts', 'wynn'),
    'INTC': ('intel',), 'DIS': ('disney',), 'SBUX': ('starbucks',), 'KR': ('kroger',),
    'NVDA': ('nvidia',),
}


def _company_names(events):
    """{lowercase name: ticker} for the catalog's tickers and the large-company list."""
    names = dict(LARGE_COMPANIES)
    for e in events:
        for name in CATALOG_NAMES.get(e.ticker, ()):
            names[name] = e.ticker
    return names


def leaving_ceo(low):
    """A CEO word and a leaving word, each starting at a word boundary
    ("exit" must not match inside "Brexit")."""
    import re

    def starts(w):
        return re.search(r'(?<![a-z])' + re.escape(w), low)
    return any(starts(w) for w in CEO_WORDS) and any(starts(w) for w in LEAVES)


def ceo_candidates(articles, events):
    """[(title, url, ticker)] for headlines that say a CEO leaves a company in the
    catalog or the large-company list. It never sets a probability."""
    import re
    names = _company_names(events)
    out, seen = [], set()
    for a in articles:
        if not isinstance(a, dict):
            continue
        title = (a.get('title') or '').strip()
        low = title.lower() + ' '
        if not title or title.lower() in seen:
            continue
        if not leaving_ceo(low):
            continue
        ticker = None
        for name, tk in names.items():
            if name and re.search(r'(?<![a-z])' + re.escape(name) + r'(?![a-z])', low):
                ticker = tk
                break
        if ticker is None:
            continue
        seen.add(title.lower())
        out.append((title, a.get('url', ''), ticker))
    return out


def base_rate_line(study):
    """One short line of the category's base rate for the brief."""
    if study is None:
        return 'Base rate not available yet (no stock prices; needs the Tiingo key).'
    s = study.aggregates.horizons[20][0]
    f = study.aggregates.first_day[0]
    r = study.aggregates.recovery[60][0]
    parts = [share_text(s, 'higher than SPY after 20 days')]
    if f.n:
        parts.append(f'first day {_range_text(f)}')
    parts.append(share_text(r, 'back at the pre-news price within 60 days'))
    return 'After comparable sudden CEO exits: ' + '; '.join(parts) + '. Historical, not a forecast.'
