"""A generic markdown report for one event category (used by tech-shock).
Pure: results in, text out. Every catalog string is escaped with mdsafe, and
only computed figures appear, never raw prices."""

from collections import Counter

from src.huginn_muninn.mdsafe import md, url
from src.huginn_muninn.study import separate_text


def _pct(x):
    return f'{x * 100:+.1f}%'


def _share(s):
    if s.too_few or s.share is None:
        return 'too few'
    return f'{s.share * 100:.0f}% ({s.ci_low * 100:.0f}% to {s.ci_high * 100:.0f}%)'


def _median(s):
    if s.too_few or s.median is None:
        return ''
    return f'{_pct(s.median)} ({_pct(s.low)} to {_pct(s.high)})'


def _base(s):
    return f'{s.n}', ('too few' if s.too_few or s.share is None
                      else f'{s.share * 100:.0f}% ({s.ci_low * 100:.0f}% to {s.ci_high * 100:.0f}%)')


def render_markdown(title, catalog, asset_results, rule, today=None, prices_to=None):
    """``catalog``: the CatalogEvents studied. ``asset_results``: a list of
    (label, results, asset_prices_to); ``results`` is the list of
    study.HorizonResult for the asset, or None when it has no price file.
    ``prices_to``: latest close date over all assets."""
    lines = [f'# {md(title)}', '',
             '_Historical base rates, not a forecast or advice. You make the decisions._', '']
    if today is not None:
        lines += [f'Generated {today.isoformat()}'
                  + (f'; prices to {prices_to}.' if prices_to else '.'), '']
    missing = [label for label, results, _ in asset_results if results is None]
    lines += [f'{len(catalog)} cases in the study'
              + (f'; no price file for {md(", ".join(missing))}.' if missing else '.'),
              'Entry is the first close on or after the public date. "Higher" means the asset closed above '
              'its entry close after that many trading days. Cases whose periods overlap share price moves and count as one separate period in the interval. '
              'Below 8 there is no percentage. The baseline '
              'is the same asset on ordinary days (non-overlapping windows). A case before the asset\'s first '
              'close, or without enough days after it, is skipped for that asset and counted.', '']
    for label, results, last in asset_results:
        if results is None:
            continue
        lines += [f'## {md(label)}' + (f' (prices to {last})' if last else ''), '',
                  '| Horizon | n | Share higher (95% CI) | Median and range | Skipped | Baseline n | Baseline share (95% CI) |',
                  '|---|---|---|---|---|---|---|']
        for r in results:
            bn, bs = _base(r.baseline)
            lines.append(f'| {r.horizon} trading days | {r.events.n}{separate_text(r.events)} | {_share(r.events)} | '
                         f'{_median(r.events)} | {len(r.skipped)} | {bn} | {bs} |')
        lines.append('')
    if missing:
        lines += ['## No price file yet', ''] + [f'- {md(m)}' for m in missing] + ['']
    kinds = Counter(e.region for e in catalog)
    lines += ['## Cases per kind', '', '| Kind | Cases |', '|---|---|']
    lines += [f'| {md(k)} | {n} |' for k, n in sorted(kinds.items())]
    lines += ['', 'A kind gets figures of its own (the "cases only" tables above) once it has 8 cases.', '',
              '## Cases', '', '| Date | Kind | Event | Source |', '|---|---|---|---|']
    for e in sorted(catalog, key=lambda e: (e.date_public, e.event_id)):
        src = url(e.source_url)
        lines.append(f'| {e.date_public.isoformat()} | {md(e.region)} | {md(e.title)} | '
                     + (f'[source]({src})' if src else '') + ' |')
    lines += ['', '## Selection rule', '', md(rule), '',
              'Known bias: cases picked by hand (all but rule-based lists such as the DeFiLlama thefts) '
              'were chosen with hindsight and may overstate effects; '
              'see `data/events/README.md`. The raw prices are not published.', '']
    return '\n'.join(lines)
