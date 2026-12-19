"""Local holdings CSV and matching historical radar signals."""

import csv
import math
import os
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from src.huginn_muninn.assets import BY_ID, ROOT


FIELDS = ('name', 'kind', 'amount_nok', 'note')
KINDS = (*BY_ID, 'other')
COLOUR_ORDER = {'red': 0, 'yellow': 1, 'grey': 2, 'green': 3}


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
        if isinstance(row.amount_nok, bool) or not math.isfinite(amount) or amount < 0:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        errors.append('amount must be a finite non-negative number')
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
