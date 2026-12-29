"""Local holdings CSV and matching historical radar signals."""

import csv
import math
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

from src.huginn_muninn.assets import BY_ID, CATEGORY_ASSETS, ROOT


FIELDS = ('name', 'kind', 'amount_nok', 'note')
# Optional: a fund whose value follows its daily price (PLAN item 14).
FUND_FIELDS = ('isin', 'units', 'units_on', 'monthly_nok', 'monthly_day')
DEFAULT_DAY = 28  # late in the month, so a payment is not counted before it is made
KINDS = (*BY_ID, 'other')
COLOUR_ORDER = {'red': 0, 'yellow': 1, 'green': 2, 'grey': 3}  # any figure before 'too few'
MAX_AMOUNT = 1e12  # NOK; keeps totals finite


@dataclass(frozen=True)
class Holding:
    name: str
    kind: str
    amount_nok: float
    note: str = ''
    isin: str = ''
    units: float = 0.0
    units_on: str = ''
    monthly_nok: float = 0.0
    monthly_day: int = DEFAULT_DAY


def holdings_path():
    return Path(os.environ.get('HM_HOLDINGS_PATH', ROOT / 'data/private/holdings.csv'))


def radar_path():
    return Path(os.environ.get('HM_RADAR_PATH', ROOT / 'data/radar.json'))


def _amount(value):
    amount = float(value)
    if isinstance(value, bool) or not math.isfinite(amount) or not 0 <= amount <= MAX_AMOUNT:
        raise ValueError
    return amount


def _validate_fund(row, errors):
    """The optional fund columns, with empty cells as their defaults."""
    isin, units_on = (str(value or '').strip() for value in (row.isin, row.units_on))
    units = monthly = 0.0
    day = DEFAULT_DAY
    try:
        units = _amount(row.units or 0)
    except (ValueError, TypeError, OverflowError):
        errors.append('units must be a number from 0')
    try:
        monthly = _amount(row.monthly_nok or 0)
    except (ValueError, TypeError, OverflowError):
        errors.append('monthly_nok must be a number from 0')
    try:
        day = float(DEFAULT_DAY if row.monthly_day in ('', None) else row.monthly_day)
        if day not in range(1, 29):
            raise ValueError
        day = int(day)
    except (ValueError, TypeError, OverflowError):
        errors.append('monthly_day must be a whole number from 1 to 28')
    if isin or units or units_on or monthly:
        if not re.fullmatch(r'[A-Z]{2}[A-Z0-9]{9}[0-9]', isin):
            errors.append('isin must be 12 letters and digits (or clear all the fund cells)')
        if not units and not any(error.startswith('units must') for error in errors):
            errors.append('units is required with an isin')
        try:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', units_on) or date.fromisoformat(units_on) > date.today():
                raise ValueError
        except ValueError:
            errors.append('units_on must be a date like 2026-12-31, not in the future')
    return isin, units, units_on, monthly, day


def _validate_row(row):
    errors = []
    name = row.name.strip() if isinstance(row.name, str) else ''
    if not name:
        errors.append('name is required')
    if row.kind not in KINDS:
        errors.append('unknown kind')
    try:
        amount = _amount(row.amount_nok)
    except (ValueError, TypeError, OverflowError):
        errors.append('amount must be a number from 0 to 1,000,000,000,000')
    if not isinstance(row.note, str):
        errors.append('note must be text')
    fund = _validate_fund(row, errors)
    if errors:
        raise ValueError(', '.join(errors))
    return Holding(name, row.kind, amount, row.note, *fund)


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
            columns = reader.fieldnames or []
            if columns not in (list(FIELDS), list(FIELDS + FUND_FIELDS)):
                raise ValueError('Holdings CSV must have columns name, kind, amount_nok, note'
                                 ' (and for funds: isin, units, units_on, monthly_nok, monthly_day)')
            rows = []
            errors = []
            for index, row in enumerate(reader, start=1):
                if None in row or any(value is None for value in row.values()):
                    errors.append(f'Row {index}: expected {"four" if len(columns) == 4 else "nine"} columns')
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


def check_readings(old, new):
    """New units need a new date, or the payments since the old date are counted twice."""
    before = {row.isin: row for row in old if row.isin}
    for row in new:
        last = before.get(row.isin)
        if last and row.units != last.units and row.units_on == last.units_on != date.today().isoformat():
            raise ValueError(f"{row.name}: the units changed, so also change 'Units read off on' to the day "
                             'you read them.')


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
            writer.writerow(FIELDS + FUND_FIELDS if any(row.isin for row in rows) else FIELDS)
            for row in rows:
                cells = [row.name, row.kind, row.amount_nok, row.note]
                if row.isin:
                    cells += [row.isin, row.units, row.units_on, row.monthly_nok, row.monthly_day]
                elif any(other.isin for other in rows):
                    cells += [''] * len(FUND_FIELDS)
                writer.writerow(cells)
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
        for asset in assets:
            if comparison(asset) is None:
                asset['colour'] = 'grey'  # no colour without figures to back it
        categories.append({'label': str(category.get('label', '')),
                           'category_id': str(category.get('category_id') or ''),
                           'events': events, 'assets': assets})
    return day, {'date': day.isoformat(), 'categories': categories}


def _number(value):
    try:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return None
    except OverflowError:  # an integer too large for a float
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


def comparison(asset):
    """(n, rises, share, ci_low, ci_high, usual share or None) at 20 days, or None
    when there are too few cases or the figures do not make sense together."""
    events, baseline = asset.get('figures20') or ({}, {})
    n, rises = events.get('n'), events.get('rises')
    share, low, high = events.get('share'), events.get('ci_low'), events.get('ci_high')
    if None in (n, rises, share, low, high) or n < 8 or not 0 <= low <= share <= high <= 1:
        return None
    usual = baseline.get('share')
    return n, rises, share, low, high, usual if usual is not None and 0 <= usual <= 1 else None


def how_many(asset, noun=' cases'):
    """The number of cases in words, with the separate periods when some overlap."""
    events = (asset.get('figures20') or ({},))[0]
    groups = events.get('groups')
    return f"{int(events['n'])}{noun}" + (f" in {int(groups)} separate period{'s' * (groups != 1)}" if groups is not None else '')


def plain_reason(category, asset):
    """One plain sentence for a holding, shown under Details."""
    what = category['label'] or 'such events'
    figures = comparison(asset)
    verb = 'had done better than the S&P 500' if asset.get('relative') else 'was higher'
    if figures is None:
        n = (asset.get('figures20') or ({},))[0].get('n')
        cases = f' ({how_many(asset, "")} so far)' if n is not None else ''
        return f'Too few similar past events ({what}) to compare{cases}.'
    n, rises, share, low, high, usual = figures
    text = (f'After similar past events ({what}), it {verb} 20 days later in {int(rises)} of {how_many(asset)} '
            f'({share:.0%}, 95% CI {low:.0%}-{high:.0%})')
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
