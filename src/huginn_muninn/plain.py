"""The top of the daily brief in everyday words: what happened, whether history has
anything useful to say, and what that means. Rules only, no model. It names no percentage
for how often something rose or fell: those stand below with their uncertainty."""
from src.huginn_muninn.mdsafe import md, url
from src.huginn_muninn.radar import PENDING, colour, unique_hits

MAX_EVENTS = 3
BEAT = 'beat the baseline'
FAILED = ('no better than the baseline', 'worse than the baseline')
NEWS = {'mideast-conflict': 'conflict news from the Middle East', 'tech-shock': 'tech and security shocks'}
UNUSUAL = 0.95  # larger than this share of earlier days
NAMES = {'brent': 'Oil (Brent)', 'wti': 'US oil (WTI)', 'henry_hub': 'US natural gas',
         'usd_nok': 'The dollar against the krone', 'gold': 'Gold', 'spy': 'US shares',
         'energy': 'Energy shares', 'defence': 'Defence shares', 'btc': 'Bitcoin',
         'cyber': 'Cybersecurity shares', 'tech': 'Technology shares', 'qqq': 'Nasdaq shares'}
AFTER = {5: 'the week', 20: 'the month'}  # trading days
KRONE = {True: 'A stronger dollar makes dollars dearer to buy and dollar investments worth more in kroner.',
         False: 'A weaker dollar makes dollars cheaper to buy and dollar investments worth less in kroner.'}
COVERS = ('This page follows conflicts in the Middle East, bosses leaving large companies, and tech and '
          'security news. Conflicts elsewhere are not covered.')


def _name(asset_id, label):
    return NAMES.get(asset_id) or md(label)


def signals(categories, tracks, second):
    """(tested, untested), one entry per asset: those with a horizon that beat the normal
    pattern when tested, and clear radar colours that did not (with their test status)."""
    tested, untested = [], []
    for category in categories:
        track = tracks.get(category.category_id) or {}
        wider = second.get(category.category_id) or {}
        for asset in category.assets:
            for horizon in (5, 20):
                events, baseline = asset.figures[horizon]
                if events.n < 8 or None in (events.share, baseline.share) or events.share == baseline.share:
                    continue
                status, _, live = track.get((asset.asset_id, horizon), ('', 0, False))
                if status == BEAT:
                    other = wider.get((asset.asset_id, horizon), ('',))[0]
                    tested.append((category, asset, horizon, live, other))
                    break
            else:
                if colour(*asset.figures[20])[0] in '🟢🔴':
                    untested.append((category, asset, track.get((asset.asset_id, 20), ('',))[0]))
    return tested, untested


def _pattern(category, asset, horizon):
    events, baseline = asset.figures[horizon]
    up = events.share > baseline.share
    if asset.relative:
        return (f'- **Shares of companies whose boss left suddenly** have done '
                f'{"better" if up else "worse"} than the US market more often than usual in {AFTER[horizon]} after')
    return (f'- **{_name(asset.asset_id, asset.label)}** has {"risen" if up else "fallen"} more often than usual '
            f'in {AFTER[horizon]} after {NEWS.get(category.category_id, "such news")}')


def _tested_line(category, asset, horizon, live, other):
    events, baseline = asset.figures[horizon]
    line = _pattern(category, asset, horizon) + '. '
    line += 'It has held up in our live record. ' if live else 'This passed our test on past events. '
    if other in FAILED:
        line += 'But it did not pass on a second, wider list of events, so it may not last. '
    if horizon == 5 and colour(*asset.figures[20])[0] == '🟡':
        line += 'After a month there is no clear difference. '
    against = ' against the market' if asset.relative else ''
    line += (f'Over {AFTER[horizon]}, the middle result was {events.median:+.1%}{against}, but single cases ran from '
             f'{events.low:+.1%} to {events.high:+.1%}.')
    return line + (f' {KRONE[events.share > baseline.share]}' if asset.asset_id == 'usd_nok' else '')


def _untested_line(category, asset, status):
    why = ('but this did not pass our test. Treat it as a curiosity.' if status in FAILED else
           'but there are too few cases to test it.' if status == 'too few' else
           'but there is no test result for it today.')
    return f'{_pattern(category, asset, 20)}, {why}'


def _events(categories):
    out = []
    for category in categories:
        hits = unique_hits(category.hits)
        for hit in hits[:MAX_EVENTS]:
            link = url(hit.link)
            text = f'[{md(hit.title)}]({link})' if link else md(hit.title)
            out.append(f'- {text}' + (' (not confirmed yet)' if hit.note == PENDING else ''))
        if len(hits) > MAX_EVENTS:
            out.append(f'- and {len(hits) - MAX_EVENTS} more')
    return out


def _moves(moves):
    known = [(asset_id, m) for asset_id, m in moves if m.rank_1d is not None and m.change_1d is not None]
    if not known:
        return ['Prices are not available today.']
    out = []
    for asset_id, m in known:
        if m.rank_1d >= UNUSUAL and m.change_1d:
            out.append(f'- **{_name(asset_id, m.label)}** {"rose" if m.change_1d > 0 else "fell"} '
                       f'{abs(m.change_1d):.1%} on {m.on.day} {m.on:%B}, an unusually big day.')
    return out or ['No unusually big price moves in oil, gas or the krone on the latest day we have.']


def in_short(categories, tracks, moves, second=None, news_missing=False):
    """``categories`` from the radar (None when it could not be read), ``tracks`` and
    ``second`` {category id: track record or None} for the main and the wider event list,
    ``moves`` [(asset id, daily.Move)], ``news_missing`` when today's news was not read."""
    out = ['## Today in short', '']
    if news_missing:
        out += ["**Today's conflict news could not be read, so something may be missing.**", '']
    if categories is None:
        return out + ['The comparison with past events is not available today.', '',
                      '**Big price moves**', '', *_moves(moves), '', COVERS, '']
    active = [c for c in categories if c.hits]
    tested, untested = signals(active, tracks, second or {})
    scored = any((tracks.get(c.category_id) or {}).get((a.asset_id, h), ('',))[0] in FAILED
                 for c in active for a in c.assets for h in (5, 20))
    if tested:
        answer = '**One weak signal today.**' if len(tested) == 1 else f'**{len(tested)} weak signals today.**'
        if any(all(h.note == PENDING for h in t[0].hits) for t in tested):
            answer += ' It rests on news that is not confirmed yet.'
    elif not active:
        answer = ('We cannot say whether there is a signal.' if news_missing else
                  '**No signal today.** Nothing new that we have history for.')
    elif not scored:
        answer = '**We cannot say today.** Prices or test results are missing, or there are too few past cases.'
    else:
        answer = '**No signal today.** There is news, but history does not show a reliable pattern after it.'
    out += [answer, '']
    lines = [_tested_line(*t) for t in tested] + [_untested_line(*u) for u in untested]
    if lines:
        out += [*lines, '']
    if active:
        out += ['**What happened**', '', *_events(active), '']
    use = 'Background only. There is nothing here to act on, and no reason to change long-term savings.'
    if any(t[1].asset_id == 'usd_nok' for t in tested):
        use = ('Worth knowing if you are changing money between kroner and dollars anyway. The pattern is small '
               'and often fails. It is no reason to change long-term savings.')
    out += ['**Big price moves**', '', *_moves(moves), '', '**What you can use it for**', '', use, '']
    return out + [COVERS, '']
