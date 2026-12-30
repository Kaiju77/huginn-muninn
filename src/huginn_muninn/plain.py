"""The top of the daily brief in everyday words: what happened, whether history has
anything useful to say, and what that means. Rules only, no model. It names no percentage
for how often something rose or fell: those stand below with their uncertainty."""
from src.huginn_muninn.mdsafe import md, url
from src.huginn_muninn.radar import PENDING, colour, unique_hits
from src.huginn_muninn.world_conflicts import MAX_PLACES

MAX_EVENTS = 3
BEAT = 'beat the baseline'
FAILED = ('no better than the baseline', 'worse than the baseline')
NEWS = {'mideast-conflict': 'Middle East conflict news', 'tech-shock': 'tech and security shocks'}
UNUSUAL = 0.95  # larger than this share of earlier days
NAMES = {'brent': 'Oil (Brent)', 'wti': 'US oil (WTI)', 'henry_hub': 'US natural gas',
         'usd_nok': 'The dollar against the krone', 'gold': 'Gold', 'spy': 'US shares',
         'energy': 'Energy shares', 'defence': 'Defence shares', 'btc': 'Bitcoin',
         'cyber': 'Cybersecurity shares', 'tech': 'Technology shares', 'qqq': 'Nasdaq shares'}
AFTER = {5: 'the week', 20: 'the month'}  # trading days
KRONE = {True: 'A stronger dollar costs more kroner. Dollar savings are then worth more in kroner.',
         False: 'A weaker dollar costs fewer kroner. Dollar savings are then worth less in kroner.'}
COVERS = ('We compare Middle East conflicts and chief executives leaving large companies with past events. '
          'Tech and security news and conflicts elsewhere are headlines only.')
NO_HISTORY = 'No history yet: we have no past cases to compare these with, so they are news, not signals.'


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
        return (f'In {AFTER[horizon]} after a sudden change of chief executive, **the company’s shares** '
                f'did {"better" if up else "worse"} than the US market more often than usual')
    news = NEWS.get(category.category_id, 'similar news')
    return (f'**{_name(asset.asset_id, asset.label)}** '
            f'{"rose" if up else "fell"} more often than usual in {AFTER[horizon]} after {news}')


def _tested_line(category, asset, horizon, live, other):
    against = ' against the market' if asset.relative else ''
    line = (_pattern(category, asset, horizon) + f'. The typical change was {asset.figures[horizon][0].median:+.1%}'
            f'{against}, and it did not go that way every time.')
    if horizon == 5 and colour(*asset.figures[20])[0] == '🟡':
        line += ' After a month there is no clear difference.'
    evidence = 'This held up in our live record' if live else 'It passed our test on past events'
    if other in FAILED:
        evidence += ', but a wider list of events did not confirm it'
    if all(h.note == PENDING for h in category.hits):
        evidence += '. Today’s news is not confirmed yet'
    return [line, '', evidence + '.', '']


def _untested_line(category, asset, status):
    why = ('but this did not pass our test.' if status in FAILED else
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


def _elsewhere(conflicts):
    """Conflicts outside the Middle East, by name only; None when they were not read."""
    if conflicts is None:
        return ['Headlines about conflicts elsewhere could not be read today.']
    if not conflicts:
        return ['We found no headlines about attacks elsewhere today.']
    out = []
    for c in conflicts[:MAX_PLACES]:
        link = url(c.link)
        title = f'[{md(c.title)}]({link})' if link else md(c.title)
        out.append(f'- **{md(c.place)}** · {title} ({c.n} headline{"" if c.n == 1 else "s"})')
    if len(conflicts) > MAX_PLACES:
        out.append('- Also in the news: ' + ', '.join(md(c.place) for c in conflicts[MAX_PLACES:]))
    return out + ['', NO_HISTORY]


def _moves(moves):
    known = [(asset_id, m) for asset_id, m in moves if m.rank_1d is not None and m.change_1d is not None]
    if not known:
        return ['Prices are not available today.']
    out = []
    for asset_id, m in sorted(known, key=lambda pair: -abs(pair[1].change_1d)):
        if m.rank_1d >= UNUSUAL and m.change_1d:
            out.append(f'- **{m.change_1d:+.1%} · {m.on.day} {m.on:%B %Y}** · {_name(asset_id, m.label)} '
                       f'{"rose" if m.change_1d > 0 else "fell"} in one day.')
    return out or ['No unusually large moves in the latest prices we could check.']


def in_short(categories, tracks, moves, second=None, news_missing=False, elsewhere=None):
    """``categories`` from the radar (None when it could not be read), ``tracks`` and
    ``second`` {category id: track record or None} for the main and the wider event list,
    ``moves`` [(asset id, daily.Move)], ``news_missing`` when today's news was not read,
    ``elsewhere`` the conflicts outside the Middle East (None when not read)."""
    active = [c for c in categories or [] if c.hits]
    tested, untested = signals(active, tracks, second or {})
    scored = any((tracks.get(c.category_id) or {}).get((a.asset_id, h), ('',))[0] in FAILED
                 for c in active for a in c.assets for h in (5, 20))
    if tested:
        answer = 'One weak signal today' if len(tested) == 1 else f'{len(tested)} weak signals today'
        out = [f'## {answer}', '']
        for result in tested:
            out += _tested_line(*result)
    elif categories is None:
        out = ['## We cannot say today', '', 'The comparison with past events is not available today.', '']
    elif not active and news_missing:
        out = ['## We cannot say today', '', 'We need the missing reports to check for a signal.', '']
    elif not active:
        out = ['## No signal today', '', 'We found no new reports that we could compare with past events.', '']
    elif not scored:
        assets = [a for c in active for a in c.assets]
        if not assets:
            reason = 'We have no prices to compare.'
        elif all(events.share is None or baseline.share is None
                 for a in assets for events, baseline in a.figures.values()):
            reason = 'There are too few past cases with prices to make a comparison.'
        else:
            reason = 'We lack test results or enough past cases to judge the pattern.'
        out = ['## We cannot say today', '', reason, '']
    else:
        out = ['## No signal today', '', 'Prices showed no reliable pattern after similar news.', '']
    if news_missing:
        out += ["**Today’s conflict news could not be read.** Some reports may be missing.", '']
    for category, asset, status in untested:
        out += [_untested_line(category, asset, status), '']
    if active:
        out += ['### What happened', '', *_events(active), '']
    out += ['### Conflicts elsewhere', '', *_elsewhere(elsewhere), '']
    out += ['### Notable price moves', '', *_moves(moves), '', '### How to use this', '']
    dollar = next((a.figures[h] for _, a, h, _, _ in tested if a.asset_id == 'usd_nok'), None)
    if dollar:
        out += [KRONE[dollar[0].share > dollar[1].share]
                + ' This matters mostly if you are exchanging money anyway.', '']
    else:
        out += ['Use the dates to check which prices are current. A headline alone cannot explain a move.', '']
    out += ['History only. Not a forecast or advice to buy or sell. '
            'This brief gives no reason to change long-term savings.', '']
    return out + ['### Limits of this brief', '', COVERS, '']
