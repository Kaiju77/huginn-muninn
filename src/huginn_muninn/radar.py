"""The daily radar: historical comparisons, ordering and safe Markdown."""
from dataclasses import dataclass
import math
from datetime import timedelta

from src.huginn_muninn.catalog import first_per_episode
from src.huginn_muninn.mdsafe import md, url
from src.huginn_muninn.study import AFTER_NEWS, Summary, run_study, separate_text

LEGEND = ('🟢 rose more often than usual after such events · 🔴 fell more often than usual · '
          '🟡 no clear difference · ⚪ too few cases to compare. History, not advice; you decide.')
MAX_EVENTS = 5
PENDING = 'unconfirmed, needs your approval'


@dataclass(frozen=True)
class Hit:
    title: str
    link: str
    note: str = ''


@dataclass(frozen=True)
class AssetHistory:
    label: str
    figures: dict  # horizon -> (event Summary, baseline Summary)
    track: tuple | None = None  # (status, n, live)
    relative: bool = False
    asset_id: str = ''


@dataclass(frozen=True)
class Category:
    label: str
    hits: list
    assets: list
    category_id: str = ''  # e.g. 'mideast-conflict'; lets the holdings page see missing assets


def conflict_hits(today, catalog, candidates):
    hits = [Hit(e.title, e.source_url) for e in catalog
            if 0 <= (today - e.date_public).days <= 7]
    days = {today.isoformat(), (today - timedelta(days=1)).isoformat()}
    hits.extend(Hit(r['title'], r['source_url'], PENDING)
                for r in candidates if r['status'] == 'pending' and r['date_public'] in days)
    return hits


def past_events(today, catalog):
    return first_per_episode([e for e in catalog if e.date_public < today])


def study_figures(today, catalog, closes):
    results = run_study([e.to_event() for e in past_events(today, catalog)],
                        [c for c in closes if c.on <= today],
                        horizons=(5, 20), entry=AFTER_NEWS)
    return {r.horizon: (r.events, r.baseline) for r in results}


def difference(events: Summary, baseline: Summary):
    """95% interval for the share after events minus the usual share (Newcombe's method,
    from the two Wilson intervals), so the uncertainty of both counts."""
    gap = events.share - baseline.share
    low = gap - math.hypot(events.share - events.ci_low, baseline.ci_high - baseline.share)
    high = gap + math.hypot(events.ci_high - events.share, baseline.share - baseline.ci_low)
    return round(low, 9), round(high, 9)


def colour(events: Summary, baseline: Summary):
    """Return the colour and how far the interval for the difference is from zero."""
    if events.n < 8 or events.share is None or baseline.share is None:
        return '⚪', None
    low, high = difference(events, baseline)
    if low > 0:
        return '🟢', low
    if high < 0:
        return '🔴', -high
    return '🟡', 0.0


def asset_rank(asset):
    events, baseline = asset.figures[20]
    mark, gap = colour(events, baseline)
    if mark == '⚪':
        return (3, 0, 0)
    median = abs(events.median)
    if asset.track and asset.track[0] == 'worse than the baseline':
        return (2, -gap, -median)
    return (1 if mark == '🟡' else 0, -gap, -median)


def category_rank(category):
    return min((asset_rank(a) for a in category.assets), default=(3, 0, 0))


def unique_hits(hits):
    """Keep the first occurrence of a title (a source may cover several events)."""
    titles, out = set(), []
    for hit in hits:
        title = ' '.join(str(hit.title).split()).casefold()
        if title in titles:
            continue
        titles.add(title)
        out.append(hit)
    return out


def hit_lines(hits):
    hits = unique_hits(hits)
    out = []
    for hit in hits[:MAX_EVENTS]:
        link = url(hit.link)
        label = md(hit.title)
        if link:
            label = f'[{label}]({link})'
        if hit.note:
            label += f' ({md(hit.note)})'
        out.append(f'- {label}')
    if len(hits) > MAX_EVENTS:
        out.append(f'- and {len(hits) - MAX_EVENTS} more')
    return out


def _range(summary):
    return (f'median {summary.median:+.1%}, range {summary.low:+.1%} '
            f'to {summary.high:+.1%}')


def _share(summary):
    return (f'{summary.share:.0%}, 95% CI {summary.ci_low:.0%}-{summary.ci_high:.0%}')


def figure_text(horizon, events, baseline, relative):
    if events.n < 8 or events.share is None:
        return f'{horizon} days: too few cases (n={events.n}{separate_text(events)})'
    verb = 'beat SPY' if relative else 'rose'
    text = (f'after {horizon} days {verb} in {events.rises} of {events.n}{separate_text(events)} '
            f'({_share(events)})' if horizon == 20 else
            f'{horizon} days: {_share(events)} (n={events.n}{separate_text(events)})')
    if baseline.share is None:
        text += f', baseline too few windows (n={baseline.n})'
    else:
        text += (f', usually {baseline.share:.0%} (n={baseline.n}, 95% CI '
                 f'{baseline.ci_low:.0%}-{baseline.ci_high:.0%}, '
                 f'range {baseline.low:+.1%} to {baseline.high:+.1%})')
    return text + '; ' + _range(events)


def asset_line(asset):
    mark, _ = colour(*asset.figures[20])
    text = f'{mark} {md(asset.label)}: ' + '. '.join(
        figure_text(h, *asset.figures[h], asset.relative) for h in (20, 5)) + '.'
    if mark == '🟡':
        text += ' No clear difference.'
    if asset.track is None:
        text += ' Track record not available today.'
    else:
        status, n, live = asset.track
        if status == 'too few':
            text += f' Track record: too few cases to judge ({n}).'
        else:
            where = 'live' if live else 'in the backtest'
            text += f' Track record: {md(status)} {where} ({n} cases).'
    return text


def category_events(hits):
    """Events by name; the unconfirmed ones only as a count, since the event screen lists them."""
    out = hit_lines([h for h in hits if h.note != PENDING])
    pending = sum(h.note == PENDING for h in hits)
    if pending:
        out.append(f'- {pending} unconfirmed, listed under "Event screen" below')
    return out


def _comparison(s, *, event):
    if s.n < 8 or s.share is None:
        return f'Too few cases (n={s.n}{separate_text(s)})'
    count = f' · {s.rises} of {s.n}' if event else ''
    typical = f'median {s.median:+.1%} · ' if event else ''
    return (f'**{s.share:.0%}** · n={s.n}{separate_text(s)}{count}<br />'
            f'95% CI {s.ci_low:.0%}–{s.ci_high:.0%}<br />'
            f'{typical}range {s.low:+.1%} to {s.high:+.1%}')


def _record(track):
    if track is None:
        return 'Test unavailable'
    status, n, live = track
    if status == 'too few':
        return f'Too few to test ({n})'
    verdict = {'beat the baseline': 'Beat the usual pattern',
               'no better than the baseline': 'No better than usual',
               'worse than the baseline': 'Worse than usual'}.get(status, md(status))
    return f'{verdict} ({"live" if live else "past events"}, {n} cases)'


def asset_lines(assets):
    if not assets:
        return []
    relative = assets[0].relative
    measure = 'Beat the US market (SPY)' if relative else 'Price rose'
    out = [f'| {measure} | After similar events | In ordinary periods |',
           '|---|---|---|']
    for asset in sorted(assets, key=asset_rank):
        mark, _ = colour(*asset.figures[20])
        direction = {'🟢': 'Beat SPY more often' if asset.relative else 'Rose more often',
                     '🔴': 'Trailed SPY more often' if asset.relative else 'Fell more often',
                     '🟡': 'No clear difference', '⚪': 'Too few cases'}[mark]
        for days in (20, 5):
            events, baseline = asset.figures[days]
            label = f'**{md(asset.label)}** · {days} days'
            if days == 20:
                label += f'<br />{mark} {direction}<br />{_record(asset.track)}'
            usual = _comparison(baseline, event=False) if events.n >= 8 and events.share is not None else '—'
            out.append(f'| {label} | {_comparison(events, event=True)} | {usual} |')
    return out + ['']


def render(categories, tech_count=None, tech_enabled=False):
    out = ['## Radar', '']
    active = [c for c in categories if c.hits]
    if not active and not tech_count:
        out += ['No new event today that the tool has history for.', '']
    if any(c.assets for c in active):
        out += ['Compare the same number of trading days after similar news and in ordinary periods. '
                'The colours describe the 20-day comparison only, and count the uncertainty of both shares. '
                'A difference alone is not a signal.', '',
                LEGEND, '',
                'The percentages show how often prices rose or shares beat the market. '
                'n counts cases. The 95% CI shows uncertainty about that share. '
                'The median is the middle change and the range runs from the lowest to the highest change.', '']
    for category in sorted(active, key=category_rank):
        out += [f'**{md(category.label)}**', '', *category_events(category.hits), '']
        if category.assets:
            out += asset_lines(category.assets)
        else:
            out += ['No price files available.', '']
    if not tech_enabled and tech_count:
        out += [f'{tech_count} tech and security headlines; base rates are not '
                'shown in this brief.', '']
    return out


def _summary_data(s: Summary):
    out = {'n': s.n, 'rises': s.rises}
    if s.groups is not None and s.groups < s.n:
        out['groups'] = s.groups
    if s.n >= 8 and s.share is not None:
        out.update(share=s.share, ci_low=s.ci_low, ci_high=s.ci_high)
    for key in ('median', 'low', 'high'):
        value = getattr(s, key)
        if s.n >= 8 and value is not None and math.isfinite(value):
            out[key] = value
    return out


def to_data(today, categories, asset_ids=None):
    """The radar as plain data for data/radar.json: computed figures only, the
    same rows and colours as the Markdown. asset_ids maps a label to its id."""
    asset_ids = asset_ids or {}
    data = {'date': today.isoformat(), 'categories': []}
    for category in sorted([c for c in categories if c.hits], key=category_rank):
        assets = []
        for asset in sorted(category.assets, key=asset_rank):
            mark, _ = colour(*asset.figures[20])
            assets.append({
                'asset_id': asset.asset_id or asset_ids.get(asset.label, ''),
                'label': asset.label,
                'colour': {'🟢': 'green', '🔴': 'red', '🟡': 'yellow', '⚪': 'grey'}[mark],
                'relative': asset.relative,
                'line': asset_line(asset),
                'horizons': {str(h): {'events': _summary_data(asset.figures[h][0]),
                                      'baseline': _summary_data(asset.figures[h][1])}
                             for h in (5, 20)},
                'track': None if asset.track is None else {
                    'status': asset.track[0], 'n': asset.track[1], 'live': asset.track[2]},
            })
        data['categories'].append({
            'label': category.label,
            'category_id': category.category_id,
            'events': [{'title': str(h.title), 'link': url(h.link), 'note': str(h.note)}
                       for h in unique_hits(category.hits)],
            'assets': assets,
        })
    return data
