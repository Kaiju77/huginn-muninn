#!/usr/bin/env python3
"""Write the daily brief to reports/latest.md and reports/<date>.md.

    python scripts/daily_report.py [--today 2026-11-11]

Uses data/prices/*.csv, data/events/*.csv and data/news/latest.json.
Missing inputs are reported in the brief, not raised.
"""

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn import ceo_exit, crypto_hacks, daily, plain, radar, world_conflicts  # noqa: E402
from src.huginn_muninn.mdsafe import fold, md, url  # noqa: E402
from src.huginn_muninn.assets import ASSETS, BY_ID, CATEGORY_ASSETS  # noqa: E402
from src.huginn_muninn.catalog import first_per_episode, load_catalog  # noqa: E402
from src.huginn_muninn.prices import load_closes  # noqa: E402
from src.huginn_muninn.study import format_result, run_study, wilson_interval  # noqa: E402
from scripts import check_run  # noqa: E402
from scripts.suggest_events import AI, CANDIDATES, ai_status, read_candidates  # noqa: E402

EVENTS = ROOT / 'data' / 'events' / 'mideast-conflict.csv'
NEWS = ROOT / 'data' / 'news' / 'latest.json'
REPORTS = ROOT / 'reports'
SCORECARD = ROOT / 'data' / 'scorecard.json'
TRACK_LIST = 'mideast-conflict'  # the hand list the event section draws comparables from
STATUS_RANK = {'beat the baseline': 0, 'no better than the baseline': 1, 'too few': 2,
               'worse than the baseline': 3}
NO_TRACK_RECORD = 'Track record not available today.'
# Off until Kai has tested the tech-shock report: the brief is public, so the
# base-rate figures stay out of it. When off, no price file is read for this section.
TECH_FIGURES_IN_BRIEF = False
TECH_FIGURE_ASSETS = ('btc', 'cyber', 'qqq')
TECH_MAX_HITS = 5
NEWS_MAX = 5
DETAILS = 'Details · Prices, comparisons, events and sources'


def pct(x, signed=True):
    if x is None:
        return 'n/a'
    return f'{x * 100:+.1f}%' if signed else f'{x * 100:.0f}%'


def unusual(rank, closes):
    if rank is None:
        return 'n/a'
    history = [abs(b.value / a.value - 1) for a, b in zip(closes, closes[1:-1]) if a.value > 0]
    n = len(history)
    if n < 8:
        return f'too few days (n={n})'
    if rank < 0.80:
        return 'normal'
    low, high = wilson_interval(round(rank * n), n)
    label = f'larger than {rank:.0%} of days'
    if rank >= 0.95:
        label = f'**{label}**'
    return (f'{label} (n={n}, 95% CI {low:.0%}–{high:.0%}, '
            f'range {min(history):.1%} to {max(history):.1%})')


def news_lines(today, news_path):
    """Headlines only if they were fetched on ``today`` (UTC). Anything else is
    either a failed refresh or a past brief, and is said plainly."""
    try:
        news = json.loads(news_path.read_text(encoding='utf-8'))
        fetched = daily.parse_fetched(news['fetched_at'])
        articles = news['articles']
    except (OSError, ValueError, KeyError, TypeError):
        return ['News unavailable.']
    fetched_day = fetched.astimezone(timezone.utc).date()
    if fetched_day != today:
        return [f'No headlines fetched on {today.isoformat()} (the latest fetch is from '
                f'{fetched_day.isoformat()}; today\'s fetch failed or has not run).']
    items = daily.headlines(daily.in_window(articles, fetched))
    if not items:
        return ['News unavailable (the fetch returned no usable headlines).']
    out = [f'Fetched {fetched.strftime("%Y-%m-%d %H:%M")} UTC, covering the previous 36 hours.', '']
    for title, domain, link, _seen in items[:NEWS_MAX]:
        out.append(f'- [{md(title)}]({url(link)}) ({md(domain)})')
    return out


def conflict_news_missing(today, news_path, candidates_path):
    """True when today's conflict headlines or the suggested events could not be read."""
    try:
        news = json.loads(Path(news_path).read_text(encoding='utf-8'))
        fetched = daily.parse_fetched(news['fetched_at']).astimezone(timezone.utc).date()
        read_candidates(candidates_path)
        return fetched != today or not news['articles']
    except (OSError, ValueError, KeyError, TypeError):
        return True


def conflicts_elsewhere(today, path):
    """Attacks outside the Middle East in today's headlines, or None when they were not read."""
    try:
        news = json.loads(Path(path).read_text(encoding='utf-8'))
        fetched = daily.parse_fetched(news['fetched_at'])
        if fetched.astimezone(timezone.utc).date() != today:
            return None
        articles = news['articles']
        if not isinstance(articles, list) or not all(
                isinstance(a, dict) and isinstance(a.get('seendate'), str) for a in articles):
            return None
        return world_conflicts.conflicts(daily.in_window(articles, fetched))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        return None


def candidate_lines(today, path, ai_path=AI):
    # Pending candidates first reported today or yesterday (a candidate is dated
    # by its earliest report, which can be the day before the fetch).
    days = {today.isoformat(), (today - timedelta(days=1)).isoformat()}
    try:
        rows = [r for r in read_candidates(path)
                if r['status'] == 'pending' and r['date_public'] in days]
    except (OSError, ValueError, KeyError, TypeError):
        return ['## Event screen', '', 'Event candidates unavailable today (the file could not be read).', '']
    ai = ai_status(today, ai_path)
    out = ['## Event screen', '']
    if ai is not None:
        out.append(f'AI screen ({md(ai.get("provider", ""))} {md(ai["model"])}) read {md(ai["headlines"])} relevant headlines; '
                   f'every result is checked by code (region, cited headlines, 2+ sites).')
    else:
        out.append('AI screen unavailable today; the keyword screen was used '
                   '(an escalation word plus a region, 3+ sites).')
    out.append('')
    if rows:
        out += ['**Possible new events (need your approval):**', '']
        for r in rows:
            hint = f', may belong to episode {md(r["episode_hint"])}' if r['episode_hint'] else ''
            kind = f'{r.get("event_type")}, ' if r.get('event_type') else ''
            out.append(f'- `{md(r["candidate_id"])}`: [{md(r["title"])}]({url(r["source_url"])}) '
                       f'({md(kind)}{md(r["n_sites"])} sites{hint})')
        out += ['', 'To add one: GitHub, then Actions, then **approve-event**, then Run '
                'workflow, and paste the id.', '']
    else:
        out += ['No new conflict escalation found today.', '']
    if ai is not None and ai.get('notes'):
        out += fold('Other reports outside the conflict study', [
            f'- {md(n["title"])} ({md(n["event_type"]).replace("_", "-")}, '
            f'{md(n["region"])}, [source]({url(n["url"])}))' for n in ai['notes']])
    return out


def _ceo_headlines(today, ceo_news_path, ceo_events_path, *, radar_only=False):
    try:
        events = ceo_exit.load_ceo_catalog(ceo_events_path or ceo_exit.EVENTS)
        news = json.loads(Path(ceo_news_path).read_text(encoding='utf-8'))
        fetched = daily.parse_fetched(news['fetched_at'])
        articles = daily.in_window(news['articles'], fetched)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return [], ['CEO-exit headlines unavailable today.', '']
    if fetched.astimezone(timezone.utc).date() != today:
        return [], [f'No CEO-exit headlines fetched on {today.isoformat()}.', '']
    if radar_only:
        articles = [a for a in articles if daily.seen_at(a).date() <= today]
    found = ceo_exit.ceo_candidates(articles, events)
    if not found:
        return [], ['No headline today about a CEO leaving a large listed company.', '']
    return found, []


def _ceo_comparison(study):
    if study is None:
        return ceo_exit.base_rate_line(None)
    results = study.aggregates
    shares = results.horizons[20][0]
    recovery = results.recovery[60][0]
    parts = [ceo_exit.share_text(shares, 'higher than SPY after 20 days')]
    if shares.share is not None:
        parts.append(f'range {shares.low:+.1%} to {shares.high:+.1%} relative to SPY')
    first = results.first_day[0]
    if first.n:
        parts.append(f'first day median {first.median:+.1%}, range {first.low:+.1%} to {first.high:+.1%}')
    parts.append(ceo_exit.share_text(recovery, 'back at the pre-news price within 60 days after a drop'))
    if recovery.share is not None:
        outcomes = 'no to yes' if 0 < recovery.rises < recovery.n else ('yes only' if recovery.rises else 'no only')
        parts.append('observed range: ' + outcomes)
    return 'After comparable sudden CEO exits: ' + '; '.join(parts) + '. Historical, not a forecast.'


def ceo_lines(today, ceo_news_path, ceo_events_path=None, stock_dir=None, scorecard_path=SCORECARD):
    """Independent headline and filing checks, with one shared base rate."""
    found, status = _ceo_headlines(today, ceo_news_path, ceo_events_path)
    out = ['## CEO exits', ''] + status
    if found:
        out += ['**Possible CEO exits (check the headline; a person decides):**', '']
        for title, link, ticker in found:
            out.append(f'- [{md(title)}]({url(link)}) ({md(ticker)})')
        out.append('')
    lines, ceo_hit = _filing_lines(today, Path(ceo_news_path).with_name('sec_8k.json'))
    out += lines
    if found or ceo_hit:
        study = ceo_exit.load_study(ceo_events_path or ceo_exit.EVENTS, stock_dir or ceo_exit.STOCK_PRICES)
        track = load_track_record(scorecard_path, event_list=ceo_exit.CATEGORY)
        line = NO_TRACK_RECORD if track is None else track_line(
            ceo_exit.RELATIVE_ASSET, [ceo_exit.TRACK_HORIZON], track)
        out += [_ceo_comparison(study), '', line, '']
    return out


SEC_FILING_PREFIX = 'https://www.sec.gov/Archives/edgar/data/'


def _read_filings(today, path):
    unavailable = [f'SEC filings not fetched on {today.isoformat()}.', '']
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if daily.parse_fetched(data['fetched_at']).date() != today:
            return [], unavailable
        filings = data['filings']
        if not isinstance(filings, list):
            return [], unavailable
    except FileNotFoundError:
        return [], ['SEC filings not checked (no EDGAR contact set yet).', '']
    except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError):
        return [], unavailable
    if not filings:
        return [], ['No 8-K item 5.02 filing from these companies in the last 3 days.', '']
    if any(not isinstance(filing, dict) or not all(
            key in filing for key in ('ticker', 'filing_date', 'company', 'url', 'mentions_ceo'))
            for filing in filings):
        return [], unavailable
    return filings, []


def _filing_lines(today, path):
    filings, status = _read_filings(today, path)
    if not filings:
        return status, False
    out = ['**Filed with the SEC (8-K item 5.02: an officer or director leaves or joins; '
           'a person reads the filing):**', '']
    others = []
    ceo_hit = False
    for filing in filings:
        ticker, filed = md(filing['ticker']), md(filing['filing_date'])
        if filing['mentions_ceo'] is False:
            others.append(f'{ticker} ({filed})')
            continue
        if filing['mentions_ceo'] is True:
            ceo_hit = True
            note = 'names the chief executive'
        else:
            note = 'could not be read; check it'
        label = f'{md(filing["company"])}, 8-K filed {filed}'
        link = filing['url']
        if isinstance(link, str) and link.startswith(SEC_FILING_PREFIX):
            label = f'[{label}]({url(link)})'   # only SEC filing documents are linked
        out.append(f'- {label} ({ticker}): {note}')
    if others:
        out += ['', 'Other officer or director filings: ' + ', '.join(others)]
    return out + [''], ceo_hit


def tech_figure_lines(today, stock_dir=None, events_path=None):
    """One line per asset: share higher after 5 and 20 trading days following
    past tech-shock events (the tech-shock study, entry after_news)."""
    catalog = load_catalog(events_path) if events_path else crypto_hacks.tech_shock_catalog()
    events = [e.to_event() for e in first_per_episode(catalog) if e.date_public <= today]
    out = []
    for asset_id in TECH_FIGURE_ASSETS:
        asset = BY_ID[asset_id]
        # Tiingo files live in data/prices/stocks/<TICKER>.csv, not with the EIA series.
        path = (Path(stock_dir) / asset.csv_path.name) if stock_dir else asset.csv_path
        if not path.exists():
            out.append(f'- {asset.label}: no price file yet.')
            continue
        closes = [c for c in load_closes(path) if c.on <= today]
        if len(closes) < 2:
            out.append(f'- {asset.label}: no price file yet.')
            continue
        results = {r.horizon: r for r in run_study(events, closes, horizons=(5, 20))}
        out.append(f'- {md(asset.label)}, share higher after '
                   f'{crypto_hacks.share_text(results[5])}; {crypto_hacks.share_text(results[20])}.')
    return out


def _tech_headlines(today, tech_news_path):
    try:
        news = json.loads(Path(tech_news_path).read_text(encoding='utf-8'))
        fetched = daily.parse_fetched(news['fetched_at'])
        articles = daily.in_window(news['articles'], fetched)
    except (OSError, ValueError, KeyError, TypeError):
        return [], ['Tech and security headlines unavailable today.', '']
    if fetched.astimezone(timezone.utc).date() != today:
        return [], [f'No tech and security headlines fetched on {today.isoformat()}.', '']
    articles = [a for a in articles if isinstance(a, dict) and a.get('title') and a.get('url')]
    articles.sort(key=daily.seen_at, reverse=True)
    return articles, []


def tech_lines(today, tech_news_path, stock_dir=None, events_path=None):
    """Headlines about hacks, breaches, ransomware, outages, quantum and crypto
    thefts from the tech and security feeds. A pointer for a person; it sets no
    probability. The base-rate figures only appear when TECH_FIGURES_IN_BRIEF."""
    out = ['## Tech and security', '']
    articles, status = _tech_headlines(today, tech_news_path)
    if status:
        return out + status
    if not articles:
        out += ['No tech or security headline today.', '']
    else:
        out += ['**Tech and security headlines (check the headline; a person decides):**', '']
        # One line per title, as the radar counts them.
        hits = radar.unique_hits([radar.Hit(a['title'], a['url'], a.get('domain', '')) for a in articles])
        for h in hits[:TECH_MAX_HITS]:
            out.append(f'- [{md(h.title)}]({url(h.link)}) ({md(h.note)})')
        if len(hits) > TECH_MAX_HITS:
            out.append(f'- and {len(hits) - TECH_MAX_HITS} more')
        out.append('')
    if not TECH_FIGURES_IN_BRIEF:
        return out + ['Base rates for tech and security shocks are not shown in this brief.', '']
    out += ['After comparable past tech and security shocks (historical, not a forecast):', '']
    out += tech_figure_lines(today, stock_dir, events_path)
    return out + ['']


def load_track_record(path=SCORECARD, event_list=TRACK_LIST):
    """{(asset_id, horizon): (status, n, live)} from the scorecard, or None if the
    file is missing or broken. The live verdict replaces the backtest once at least
    eight live rows carry both probabilities."""
    try:
        cells = json.loads(Path(path).read_text(encoding='utf-8'))
        out = {}
        for c in cells:
            if c['event_list'] != event_list:
                continue
            # A live "too few" (no interval despite 8 rows) does not replace the backtest.
            live = c['live_paired_n'] >= 8 and c['live_status'] != 'too few'
            status, n = (c['live_status'], c['live_paired_n']) if live else (c['status'], c['n'])
            if status == 'too few':
                n = c.get('groups', n)  # overlapping cases count once
            horizon = c['horizon']
            if (status not in STATUS_RANK or not isinstance(n, int) or isinstance(n, bool)
                    or not isinstance(horizon, int) or isinstance(horizon, bool)):
                return None
            out[str(c['asset_id']), horizon] = (status, n, live)
        return out
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None


def track_part(record):
    status, n, live = record
    if status == 'too few':
        return f'too few cases to judge ({n})'
    where = 'live' if live else 'in the backtest'
    return f'{status} {where} ({n} cases)'


def track_line(asset_id, horizons, track):
    parts = [f'{h} days: ' + (track_part(track[asset_id, h]) if (asset_id, h) in track
                              else 'not scored yet') for h in horizons]
    return 'Track record: ' + '; '.join(parts) + '.'


def track_rank(asset_id, horizons, track):
    """Sort key: horizon statuses ranked beat, no better, too few, worse, best first."""
    return sorted(STATUS_RANK[track[asset_id, h][0]] if (asset_id, h) in track
                  else STATUS_RANK['too few'] for h in horizons)


def _radar_assets(today, category, catalog, prices_dir, stock_dir, scorecard_path):
    track = load_track_record(scorecard_path, event_list=category) or {}
    out = []
    for asset_id in CATEGORY_ASSETS[category]:
        asset = BY_ID[asset_id]
        if asset.source in ('tiingo', 'tiingo-crypto'):
            path = Path(stock_dir) / asset.csv_path.name if stock_dir else asset.csv_path
        else:
            path = Path(prices_dir) / asset.csv_path.name if prices_dir else asset.csv_path
        if path.exists():
            try:
                figures = radar.study_figures(today, catalog, load_closes(path))
            except (OSError, ValueError, KeyError, TypeError, IndexError):
                continue  # a broken price file drops that asset, not the brief
            out.append(radar.AssetHistory(asset.label, figures, track.get((asset_id, 20)),
                                          asset_id=asset_id))
    return out


def _radar_ceo_assets(today, ceo_events_path, stock_dir, scorecard_path):
    events = radar.past_events(today, ceo_exit.load_ceo_catalog(ceo_events_path or ceo_exit.EVENTS))
    prices, _ = ceo_exit.load_prices(events, stock_dir or ceo_exit.STOCK_PRICES)
    prices = {ticker: [c for c in closes if c.on <= today] for ticker, closes in prices.items()}
    if not prices.get(ceo_exit.BENCHMARK) or not any(prices.get(e.ticker) for e in events):
        return []
    study = ceo_exit.run_ceo_study(events, prices)
    figures = {h: study.aggregates.horizons[h][:2] for h in (5, 20)}
    track = load_track_record(scorecard_path, event_list=ceo_exit.CATEGORY) or {}
    return [radar.AssetHistory('Stocks vs SPY', figures,
                               track.get((ceo_exit.RELATIVE_ASSET, 20)), relative=True,
                               asset_id=ceo_exit.RELATIVE_ASSET)]


def radar_lines(today, catalog, candidates_path, ceo_news_path, tech_news_path,
                prices_dir=None, stock_dir=None, ceo_events_path=None, tech_events_path=None,
                scorecard_path=SCORECARD):
    categories, tech_count = radar_categories(
        today, catalog, candidates_path, ceo_news_path, tech_news_path, prices_dir, stock_dir,
        ceo_events_path, tech_events_path, scorecard_path)
    return radar.render(categories, tech_count=tech_count, tech_enabled=TECH_FIGURES_IN_BRIEF)


def radar_categories(today, catalog, candidates_path, ceo_news_path, tech_news_path,
                     prices_dir=None, stock_dir=None, ceo_events_path=None, tech_events_path=None,
                     scorecard_path=SCORECARD):
    """(categories, tech headline count or None) for today's radar."""
    categories = []
    try:
        hits = radar.conflict_hits(today, catalog, read_candidates(candidates_path))
    except (OSError, ValueError, KeyError, TypeError):
        hits = radar.conflict_hits(today, catalog, [])
    if hits:
        assets = _radar_assets(today, 'mideast-conflict', catalog, prices_dir, stock_dir, scorecard_path)
        categories.append(radar.Category('Middle East conflict', hits, assets, 'mideast-conflict'))

    found, _ = _ceo_headlines(today, ceo_news_path, ceo_events_path, radar_only=True)
    hits = [radar.Hit(title, link, ticker) for title, link, ticker in found]
    filings, _ = _read_filings(today, Path(ceo_news_path).with_name('sec_8k.json'))
    for filing in filings:
        try:
            filed = date.fromisoformat(filing['filing_date'])
        except (TypeError, ValueError):
            continue
        if not 0 <= (today - filed).days <= 2 or filing['mentions_ceo'] is not True:
            continue
        link = filing['url']
        if not isinstance(link, str) or not link.startswith(SEC_FILING_PREFIX):
            link = ''
        hits.append(radar.Hit(f'{filing["company"]}, 8-K filed {filed}', link,
                              f'{filing["ticker"]}: names the chief executive'))
    if hits:
        assets = _radar_ceo_assets(today, ceo_events_path, stock_dir, scorecard_path)
        categories.append(radar.Category('CEO exits', hits, assets, ceo_exit.CATEGORY))

    articles, tech_status = _tech_headlines(today, tech_news_path)
    hits = radar.unique_hits([radar.Hit(a['title'], a['url']) for a in articles
                              if daily.seen_at(a).date() <= today])
    if hits and TECH_FIGURES_IN_BRIEF:
        tech_catalog = (load_catalog(tech_events_path) if tech_events_path
                        else crypto_hacks.tech_shock_catalog())
        assets = _radar_assets(today, 'tech-shock', tech_catalog, prices_dir, stock_dir, scorecard_path)
        categories.append(radar.Category('Tech and security', hits, assets, 'tech-shock'))
    return categories, (None if tech_status else len(hits))


def build(today, prices_dir=None, events_path=EVENTS, news_path=NEWS, recent_days=90,
          candidates_path=None, ai_path=None, ceo_news_path=None, ceo_events_path=None,
          stock_dir=None, tech_news_path=None, tech_events_path=None, scorecard_path=SCORECARD):
    candidates_path = candidates_path or CANDIDATES
    ai_path = ai_path or AI
    ceo_news_path = ceo_news_path or Path(news_path).parent / 'ceo.json'
    tech_news_path = tech_news_path or Path(news_path).parent / 'tech.json'
    catalog = load_catalog(events_path)
    top = [f'# Daily market brief, {today.isoformat()}', '']
    try:
        categories, tech_count = radar_categories(
            today, catalog, candidates_path, ceo_news_path, tech_news_path, prices_dir, stock_dir,
            ceo_events_path, tech_events_path, scorecard_path)
        details = radar.render(categories, tech_count=tech_count, tech_enabled=TECH_FIGURES_IN_BRIEF)
    except RADAR_ERRORS:
        categories, details = None, ['## Radar', '', RADAR_UNAVAILABLE, '']
    loaded, moves, rows = {}, [], []
    lines = ['## Prices', '',
             '| Asset | Latest close | Price | 1 day | 5 days | Size of daily move vs history |',
             '|---|---|---|---|---|---|']
    for asset in ASSETS:
        path = (prices_dir / f'{asset.asset_id}.csv') if prices_dir else asset.csv_path
        if not path.exists():
            rows.append((1, f'| {md(asset.label)} | no data yet | | | | |'))
            continue
        # No look-ahead: a brief for ``today`` only sees closes up to today.
        closes = [c for c in load_closes(path) if c.on <= today]
        if len(closes) < 2:
            rows.append((1, f'| {md(asset.label)} | no data on or before {today.isoformat()} | | | | |'))
            continue
        loaded[asset.asset_id] = closes
        m = daily.move(asset.label, asset.unit, closes)
        moves.append((asset.asset_id, m))
        row = (f'| {md(asset.label)} | {m.on.isoformat()} | {m.close:g} {md(asset.unit)} | '
               f'{pct(m.change_1d)} | {pct(m.change_5d)} | {unusual(m.rank_1d, closes)} |')
        rows.append((-abs(m.change_1d) if m.change_1d is not None else 1, row))
    lines.extend(row for _, row in sorted(rows, key=lambda pair: pair[0]))
    lines += ['', 'EIA publishes a few days late, so the latest close can be several days old.', '']

    lines += details
    lines += ['## Recent events', '', f'Last {recent_days} days.', '']
    recent = daily.recent_events(catalog, today, recent_days)
    if not recent:
        earlier = [e for e in catalog if e.date_public <= today]  # no future events
        latest = (f' Latest: {md(max(earlier, key=lambda e: e.date_public).title)} '
                  f'({max(e.date_public for e in earlier).isoformat()}).') if earlier else ''
        lines += [f'No catalog events in the last {recent_days} days.{latest}', '']
    track = load_track_record(scorecard_path) if recent else None
    if recent and track is None:
        lines += [NO_TRACK_RECORD, '']
    for event in recent:
        comparable = [e for e in first_per_episode(catalog)
                      if e.episode != event.episode and e.date_public < event.date_public]
        source = url(event.source_url)
        lines += [f'### {md(event.title)} ({event.date_public.isoformat()})', '',
                  f'[Source]({source})' if source else 'Source unavailable.', '']
        blocks, since = [], []
        for asset_id in ('brent', 'wti', 'henry_hub', 'usd_nok'):
            if asset_id not in loaded:
                continue
            asset = BY_ID[asset_id]
            ctx = daily.event_context(event, comparable, loaded[asset_id])
            since.append(f'{asset.label} {pct(ctx.change_since)} ({ctx.days_since} trading days)')
            block = [f'**{asset.label}**: {ctx.days_since} trading days since the news, '
                     f'{pct(ctx.change_since)} since then. After comparable past events:']
            block += [f'- {format_result(r, asset.label)}' for r in ctx.results]
            horizons = [r.horizon for r in ctx.results]
            if track is not None:
                block += ['', track_line(asset_id, horizons, track)]
            blocks.append(((track_rank(asset_id, horizons, track) if track is not None else []),
                           block + ['']))
        if blocks:
            lines += [f'Since the news: {", ".join(since)}.', '']
            blocks.sort(key=lambda b: b[0])  # stable: ties keep today's order
            lines += fold('Similar past events',
                          [line for _, block in blocks for line in block][:-1])

    lines += candidate_lines(today, candidates_path, ai_path)
    lines += ceo_lines(today, ceo_news_path,
                       ceo_events_path, stock_dir, scorecard_path)
    lines += tech_lines(today, tech_news_path,
                        stock_dir, tech_events_path)
    lines += ['## Headlines (GDELT)', '']
    lines += news_lines(today, news_path)
    lines += ['', 'Headlines from the same day are context. They do not prove why a price moved.', '']
    tracks = {c.category_id: load_track_record(scorecard_path, event_list=c.category_id)
              for c in categories or []}
    second = {name: load_track_record(scorecard_path, event_list=f'{name}-ucdp') for name in tracks}
    short = plain.in_short(categories, tracks, moves, second,
                           conflict_news_missing(today, news_path, candidates_path),
                           conflicts_elsewhere(today, Path(news_path).with_name('world.json')))
    return '\n'.join(top + short + fold(DETAILS, lines))


RADAR_DATA = ROOT / 'data' / 'radar.json'
RADAR_ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError)
RADAR_UNAVAILABLE = 'Radar unavailable today (an input file could not be read).'


def write_radar_data(today, path=RADAR_DATA, **paths):
    """data/radar.json for the local holdings page: computed figures only."""
    news_path = paths.get('news_path', NEWS)
    categories, _ = radar_categories(
        today, load_catalog(paths.get('events_path', EVENTS)),
        paths.get('candidates_path') or CANDIDATES,
        paths.get('ceo_news_path') or Path(news_path).parent / 'ceo.json',
        paths.get('tech_news_path') or Path(news_path).parent / 'tech.json',
        paths.get('prices_dir'), paths.get('stock_dir'), paths.get('ceo_events_path'),
        paths.get('tech_events_path'), paths.get('scorecard_path', SCORECARD))
    data = radar.to_data(today, categories)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + '\n',
                          encoding='utf-8')
    return data


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--today', type=date.fromisoformat, default=date.today())
    p.add_argument('--no-track-record', action='store_true',
                   help='the scorecard failed today: say so instead of showing its old verdict')
    p.add_argument('--keep-status', action='store_true',
                   help='outside the daily run: keep the label of a partial last run')
    a = p.parse_args(argv)
    kept = check_run.load_status()['problems'] if a.keep_status else []
    old_scores = a.no_track_record or check_run.FAILED['scorecard'] in kept
    scores = REPORTS / 'no-scorecard-today' if old_scores else SCORECARD
    text = check_run.label(build(a.today, scorecard_path=scores), kept)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / 'latest.md').write_text(text, encoding='utf-8')
    (REPORTS / f'{a.today.isoformat()}.md').write_text(text, encoding='utf-8')
    try:
        write_radar_data(a.today, scorecard_path=scores)
    except RADAR_ERRORS as e:
        print(f'radar.json not written: {type(e).__name__}', file=sys.stderr)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')  # the radar's colour marks on a Windows console
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
