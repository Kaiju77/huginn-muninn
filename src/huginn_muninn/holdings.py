"""Local holdings CSV and matching historical radar signals."""

import csv
import math
import os
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from src.huginn_muninn.assets import BY_ID, CATEGORY_ASSETS, ROOT


FIELDS = ('name', 'kind', 'amount_nok', 'note')
KINDS = (*BY_ID, 'other')
COLOUR_ORDER = {'red': 0, 'yellow': 1, 'grey': 2, 'green': 3}
MAX_AMOUNT = 1e12  # NOK; keeps totals finite


@dataclass(frozen=True)
class Holding:
    name: str
    kind: str
    amount_nok: float
    note: str = ''


def holdings_path():
    return Path(os.environ.get('HM_HOLDINGS_PATH', ROOT / 'data/private/holdings.csv'))


def radar_path():
    return Path(os.environ.get('HM_RADAR_PATH', ROOT / 'data/radar.json'))


def _validate_row(row):
    errors = []
    name = row.name.strip() if isinstance(row.name, str) else ''
    if not name:
        errors.append('name is required')
    if row.kind not in KINDS:
        errors.append('unknown kind')
    try:
        amount = float(row.amount_nok)
        if isinstance(row.amount_nok, bool) or not math.isfinite(amount) or amount < 0 or amount > MAX_AMOUNT:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        errors.append('amount must be a number from 0 to 1,000,000,000,000')
    if not isinstance(row.note, str):
        errors.append('note must be text')
    if errors:
        raise ValueError(', '.join(errors))
    return Holding(name, row.kind, amount, row.note)


def validate(rows):
    """Return validated holdings, or report every invalid row together."""
    valid, errors = [], []
    for index, row in enumerate(rows, start=1):
        try:
            valid.append(_validate_row(row))
        except ValueError as error:
            errors.append(f'Row {index}: {error}')
    if errors:
        raise ValueError('\n'.join(errors))
    return valid


def load(path=None):
    path = Path(path) if path is not None else holdings_path()
    try:
        with path.open(encoding='utf-8-sig', newline='') as file:
            reader = csv.DictReader(file, strict=True)
            if reader.fieldnames != list(FIELDS):
                raise ValueError('Holdings CSV must have columns name, kind, amount_nok, note')
            rows = []
            errors = []
            for index, row in enumerate(reader, start=1):
                if None in row or any(value is None for value in row.values()):
                    errors.append(f'Row {index}: expected four columns')
                else:
                    try:
                        rows.append(_validate_row(Holding(**row)))
                    except ValueError as error:
                        errors.append(f'Row {index}: {error}')
            if errors:
                raise ValueError('\n'.join(errors))
            return rows
    except FileNotFoundError:
        return []
    except csv.Error as error:
        raise ValueError(f'Invalid holdings CSV: {error}') from error


def save(rows, path=None):
    """Validate the whole table before replacing the local file atomically."""
    rows = validate(rows)
    path = Path(path) if path is not None else holdings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(FIELDS)
            writer.writerows((row.name, row.kind, row.amount_nok, row.note) for row in rows)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def matching_signals(holding, radar_data):
    """One radar row per matching active category, strongest negative first."""
    matches = [(category, asset) for category in radar_data['categories']
               if category['events'] for asset in category['assets']
               if asset['asset_id'] == holding.kind and holding.kind != 'other']
    return sorted(matches, key=lambda match: COLOUR_ORDER[match[1]['colour']])


def signal_totals(matched):
    """Count every holding once, with red taking precedence over green."""
    red, green = 0.0, 0.0
    for holding, signals in matched:
        colours = {asset['colour'] for _, asset in signals}
        if 'red' in colours:
            red += holding.amount_nok
        elif 'green' in colours:
            green += holding.amount_nok
    return red, green


def clean_radar(data):
    """Keep only well-formed parts of radar.json so the page never crashes on a
    hand-edited or half-written file. Raises ValueError if the date is unusable."""
    from datetime import date
    if not isinstance(data, dict):
        raise ValueError('radar data is not an object')
    day = date.fromisoformat(data['date'])
    categories = []
    for category in data.get('categories') or []:
        if not isinstance(category, dict):
            continue
        events = [{'title': str(e.get('title', '')), 'note': str(e.get('note') or '')}
                  for e in (category.get('events') or []) if isinstance(e, dict) and e.get('title')]
        assets = [{'asset_id': str(a.get('asset_id', '')), 'colour': a['colour'],
                   'line': str(a.get('line') or ''), 'label': str(a.get('label') or ''),
                   'relative': a.get('relative') is True,
                   'figures20': _figures(a, '20')}
                  for a in (category.get('assets') or [])
                  if isinstance(a, dict) and a.get('colour') in COLOUR_ORDER]
        categories.append({'label': str(category.get('label', '')),
                           'category_id': str(category.get('category_id') or ''),
                           'events': events, 'assets': assets})
    return day, {'date': day.isoformat(), 'categories': categories}


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return value


def _figures(asset, horizon):
    """(events dict, baseline dict) for one horizon with only finite numbers, or None."""
    try:
        h = asset['horizons'][horizon]
        return tuple({k: _number(v) for k, v in h[side].items() if _number(v) is not None}
                     for side in ('events', 'baseline'))
    except (KeyError, TypeError, AttributeError):
        return None


def plain_reason(category, asset):
    """One plain sentence for a holding card. The full figures stay under Details."""
    what = category['label'] or 'such events'
    figures = asset.get('figures20')
    events, baseline = figures if figures else ({}, {})
    n, rises = events.get('n'), events.get('rises')
    share, low, high = events.get('share'), events.get('ci_low'), events.get('ci_high')
    verb = 'had done better than the S&P 500' if asset.get('relative') else 'was higher'
    if n is None or n < 8 or share is None or low is None or high is None or rises is None:
        cases = f' ({int(n)} so far)' if n is not None else ''
        return f'Too few similar past events ({what}) to compare{cases}.'
    text = (f'After similar past events ({what}), it {verb} 20 days later in {int(rises)} of {int(n)} '
            f'cases ({share:.0%}, 95% CI {low:.0%}-{high:.0%})')
    usual = baseline.get('share')
    text += f', against {usual:.0%} in ordinary 20-day periods.' if usual is not None else '.'
    if asset['colour'] == 'green':
        text += ' That is more often than usual.'
    elif asset['colour'] == 'red':
        text += ' That is less often than usual.'
    elif asset['colour'] == 'yellow':
        text += ' No clear difference from usual.'
    return text


def missing_prices(holding, radar_data):
    """Labels of today's categories that measure this kind of asset but had no
    figures for it (its price file was missing where the radar was made)."""
    out = []
    for category in radar_data['categories']:
        if category.get('category_id') == 'ceo-exit':
            continue  # its figure is single stocks against SPY, not SPY itself
        kinds = CATEGORY_ASSETS.get(category.get('category_id', ''), ())
        if (category['events'] and holding.kind in kinds
                and not any(a['asset_id'] == holding.kind for a in category['assets'])):
            out.append(category['label'])
    return out
