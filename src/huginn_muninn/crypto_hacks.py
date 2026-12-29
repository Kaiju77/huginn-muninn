"""DeFiLlama thefts for the tech-shock study."""

import math
import re
import unicodedata
from datetime import date, timedelta
from typing import NamedTuple

from .assets import CATEGORY_EVENTS
from .catalog import first_per_episode, load_catalog
from .mdsafe import md
from .study import run_study, separate_text

HAND = CATEGORY_EVENTS['tech-shock']
RULE = HAND.with_name('tech-shock-defillama.csv')
MIN_AMOUNT = 100_000_000
EPOCH = date(1970, 1, 1)
# The first Bitcoin block: an earlier date is a data error, not a theft.
FIRST_DAY = date(2009, 1, 3)
KEEP_SHARE = 0.8
EXCLUSION = ('LuBian (28 December 2020) became public only in August 2025, '
             'so markets could not react on the theft date.')


class Theft(NamedTuple):
    day: date
    name: str
    amount: float
    notes: str


def _clean(value):
    if not isinstance(value, str):
        return ''
    return ''.join(c for c in value if unicodedata.category(c) not in ('Cc', 'Cf', 'Cs')).strip()


def parse_rows(rows, today):
    """Return qualifying thefts in deterministic order, the number skipped and
    the number removed by the LuBian exclusion."""
    if not isinstance(rows, list):
        raise ValueError('expected a list')
    cases, excluded = [], 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        amount, stamp = row.get('amount'), row.get('date')
        if type(amount) not in (int, float) or type(stamp) not in (int, float):
            continue
        try:
            if amount < MIN_AMOUNT or not math.isfinite(amount):
                continue
            # UTC calendar days, including pre-1970 timestamps on Windows.
            day = EPOCH + timedelta(days=math.floor(stamp / 86400))
        except (ValueError, OverflowError):
            continue
        name = _clean(row.get('name'))
        if not name or day > today or day < FIRST_DAY:
            continue
        # See EXCLUSION: the public disclosure came years after the theft.
        if name.casefold().startswith('lubian') and day.year == 2020:
            excluded += 1
            continue
        fields = (_clean(row.get(key)) for key in ('classification', 'technique', 'targetType'))
        cases.append(Theft(day, name[:80], amount, ('DeFiLlama: ' + '; '.join(fields))[:160]))
    return sorted(cases), len(rows) - len(cases) - excluded, excluded


def to_catalog_rows(cases):
    rows, used = [], set()
    for case in cases:
        slug = re.sub('[^a-z0-9]+', '-', case.name.lower()).strip('-')[:40].rstrip('-') or 'theft'
        prefix = f'dl-{case.day}-'
        event_id = prefix + slug
        number = 1
        while event_id in used:
            number += 1
            suffix = f'-{number}'
            event_id = prefix + slug[:40 - len(suffix)].rstrip('-') + suffix
        used.add(event_id)
        rows.append(dict(event_id=event_id, date_public=case.day.isoformat(),
                         title=f'{case.name}: about USD {case.amount / 1_000_000:.0f} million stolen',
                         category='tech-shock', region='crypto-hack',
                         source_url='https://defillama.com/hacks', source_checked='no',
                         notes=case.notes))
    # Use the same tie-breaker as first_per_episode for same-day thefts.
    rows.sort(key=lambda row: row['event_id'])
    start = None
    for row in rows:
        day = date.fromisoformat(row['date_public'])
        if start is None or (day - start).days > 30:
            start, episode = day, row['event_id']
        row['episode'] = episode
    return rows


def tech_shock_catalog(hand_path=HAND, rule_path=RULE):
    hand = load_catalog(hand_path, category='tech-shock')
    try:
        rule = load_catalog(rule_path, category='tech-shock')
    except (FileNotFoundError, ValueError):
        # Missing, damaged or (on a clock behind UTC) one day ahead: the hand list stands.
        return hand
    combined = [e for e in hand if e.region != 'crypto-hack'] + rule
    return sorted(combined, key=lambda e: (e.date_public, e.event_id))


def share_text(result):
    """Share higher alongside the normal-period baseline, suppressed below n=8."""
    s, b, h = result.events, result.baseline, result.horizon
    if s.too_few or s.share is None:
        return f'{h} days: too few comparable events (n={s.n}{separate_text(s)})'
    text = (f'{h} days: {s.share * 100:.0f}% (n={s.n}{separate_text(s)}, 95% CI '
            f'{s.ci_low * 100:.0f}-{s.ci_high * 100:.0f}%, range '
            f'{s.low * 100:+.1f}% to {s.high * 100:+.1f}%)')
    if b.share is not None:
        text += f', normal periods {b.share * 100:.0f}% (n={b.n})'
    return text


def comparison_markdown(rule, hand, closes=None, excluded=1):
    lists = [('DeFiLlama', first_per_episode(rule)),
             ('Hand list', first_per_episode(e for e in hand if e.region == 'crypto-hack'))]
    lines = ['# Crypto thefts compared', '',
             'DeFiLlama includes thefts of at least USD 100 million. The first theft starts '
             'an episode that includes the next 30 days. Episodes match within 7 days.', '',
             (f'Excluded from DeFiLlama: {md(EXCLUSION)}' if excluded
              else 'The LuBian exclusion did not apply: DeFiLlama no longer lists that row.'), '']
    for i, (label, episodes) in enumerate(lists):
        other = lists[1 - i][1]
        unmatched = [e for e in episodes if not any(
            abs((e.date_public - o.date_public).days) <= 7 for o in other)]
        lines += [f'## {label}', '',
                  f'{len(episodes)} episodes, {len(episodes) - len(unmatched)} matched, '
                  f'{len(unmatched)} unmatched.', '']
        if unmatched:
            lines += ['Unmatched episodes', '']
            lines += [f'- {e.date_public} {md(e.title)}' for e in unmatched]
            lines.append('')
        if closes:
            lines += ['Bitcoin share higher after entry (after news)', '']
            results = run_study([e.to_event() for e in episodes], closes, horizons=(5, 20))
            lines += [f'- {share_text(r)}' for r in results] + ['']
        else:
            lines += ['No Bitcoin price file yet.', '']
    return '\n'.join(lines)
