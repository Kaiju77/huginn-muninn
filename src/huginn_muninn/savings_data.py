"""Fetch, validate and cache the four monthly savings sources privately."""

import calendar
import csv
import io
import math
import os
import re
import tempfile
import time
import threading
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import mean

from src.huginn_muninn import savings
from src.huginn_muninn.ingest.client import Client, MAX_BODY_BYTES, live_transport


ROOT = Path(__file__).resolve().parents[2]
DAY = 24 * 60 * 60
HOUR = 60 * 60
MAX_UNPACKED = 2 * MAX_BODY_BYTES
_LOCK = threading.Lock()
FRENCH_URL = 'https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Developed_3_Factors_CSV.zip'
RATE_URL = 'https://data.norges-bank.no/api/data/IR/M.KPRA.SD.R?format=csv&startPeriod=1991-01&locale=en'
OLD_CPI_URL = ('https://data.ssb.no/api/pxwebapi/v2/tables/08981/data?lang=en&valueCodes[Tid]=*'
               '&valueCodes[Maaned]=*&valueCodes[ContentsCode]=KpiIndMnd&outputFormat=csv')
NEW_CPI_URL = ('https://data.ssb.no/api/pxwebapi/v2/tables/14700/data?lang=en&valueCodes[Tid]=*'
               '&valueCodes[VareTjenesteGrp]=00&valueCodes[ContentsCode]=KpiIndMnd&outputFormat=csv')


@dataclass(frozen=True)
class Loaded:
    series: tuple | None
    first: str | None
    last: str | None
    problems: list
    reason: str | None = None


def data_dir():
    if os.environ.get('HM_SAVINGS_DIR'):
        return Path(os.environ['HM_SAVINGS_DIR'])
    if os.environ.get('HM_HOSTED') == '1':
        return Path(tempfile.gettempdir()) / 'hm-savings'
    return ROOT / 'data' / 'private' / 'savings'


def _month(value):
    if not re.fullmatch(r'\d{4}-\d{2}', value):
        raise ValueError('Invalid month.')
    date.fromisoformat(value + '-01')
    return value


def _number(value, positive=False):
    amount = float(value.strip())
    if not math.isfinite(amount) or (positive and amount <= 0):
        raise ValueError('Invalid observation.')
    return amount


def _put(result, month, value):
    if month in result:
        raise ValueError('Duplicate month.')
    result[month] = value


def _nonempty(result):
    if not result:
        raise ValueError('No monthly observations.')
    return result


def _rows(body, delimiter=',', encoding='utf-8-sig'):
    return csv.reader(io.StringIO(body.decode(encoding)), delimiter=delimiter, strict=True)


def parse_french(body):
    if len(body) > MAX_BODY_BYTES:
        raise ValueError('French download is too large.')
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        files = archive.infolist()
        if len(files) != 1 or files[0].is_dir() or files[0].file_size > MAX_UNPACKED:
            raise ValueError('Unexpected French archive size or contents.')
        with archive.open(files[0]) as file:
            raw = file.read(MAX_UNPACKED + 1)
        if len(raw) > MAX_UNPACKED:
            raise ValueError('French CSV is too large.')
    result = {}
    header = False
    for row in _rows(raw, encoding='latin-1'):
        row = [cell.strip() for cell in row]
        if row == ['', 'Mkt-RF', 'SMB', 'HML', 'RF']:
            if header:
                break
            header = True
            continue
        if not header or not any(row):
            continue
        if row[0].startswith('Annual Factors') or re.fullmatch(r'\d{4}', row[0]):
            break
        if len(row) != 5 or not re.fullmatch(r'\d{6}', row[0]):
            raise ValueError('Invalid French monthly row.')
        month = _month(row[0][:4] + '-' + row[0][4:])
        market, risk_free = _number(row[1]), _number(row[4])
        if -99.99 in (market, risk_free):
            continue
        total = market + risk_free
        if total < -100:
            raise ValueError('Invalid French return.')
        _put(result, month, total)
    return _nonempty(result)


def parse_rates(body):
    reader = csv.DictReader(io.StringIO(body.decode('utf-8-sig')), delimiter=';', strict=True)
    if not {'TIME_PERIOD', 'OBS_VALUE'}.issubset(reader.fieldnames or ()):
        raise ValueError('Missing policy-rate columns.')
    result = {}
    for row in reader:
        period = _month(row['TIME_PERIOD'].strip())
        amount = _number(row['OBS_VALUE'])
        if amount <= -1200:
            raise ValueError('Invalid policy rate.')
        _put(result, period, amount)
    return _nonempty(result)


def _cpi_values(result, months, cells):
    if len(months) != len(cells):
        raise ValueError('Invalid CPI row length.')
    for month, cell in zip(months, cells):
        if cell.strip() and not re.fullmatch(r'\.+', cell.strip()):
            _put(result, month, _number(cell, positive=True))


def parse_old_cpi(body):
    reader = iter(_rows(body))
    header = next(reader, [])
    if not header or header[0] != 'Maaned':
        raise ValueError('Missing historical CPI header.')
    years = []
    for column in header[1:]:
        match = re.fullmatch(r'KpiIndMnd (\d{4})', column)
        if not match:
            raise ValueError('Invalid historical CPI year.')
        years.append(match[1])
    names = {name.lower(): f'{i:02d}' for i, name in enumerate(calendar.month_name) if i}
    result = {}
    for row in reader:
        if not row:
            continue
        label = row[0].strip().lower()
        if label in ('90', 'annual average'):
            continue
        month = names.get(label, label)
        _cpi_values(result, [_month(year + '-' + month) for year in years], row[1:])
    return _nonempty(result)


def parse_new_cpi(body):
    reader = iter(_rows(body))
    header = next(reader, [])
    if not header or header[0] != 'VareTjenesteGrp':
        raise ValueError('Missing current CPI header.')
    months = []
    for column in header[1:]:
        match = re.fullmatch(r'KpiIndMnd (\d{4})M(\d{2})', column)
        if not match:
            raise ValueError('Invalid current CPI month.')
        months.append(_month(match[1] + '-' + match[2]))
    rows = [row for row in reader if row]
    if len(rows) != 1:
        raise ValueError('Expected one current CPI row.')
    result = {}
    _cpi_values(result, months, rows[0][1:])
    return _nonempty(result)


def join_cpi(old, new):
    overlap = old.keys() & new.keys()
    if len(overlap) < 12:
        raise ValueError('CPI series overlap by fewer than 12 months.')
    scale = mean(new[m] for m in overlap) / mean(old[m] for m in overlap)
    ratios = [new[m] / old[m] for m in overlap]
    average_ratio = mean(ratios)
    if any(abs(ratio / average_ratio - 1) > 0.01 for ratio in ratios):
        raise ValueError('CPI ratios vary by more than 1% over the overlap.')
    first = min(new)
    return {**{m: value * scale for m, value in old.items() if m < first}, **new}


def parse_fx(body):
    reader = iter(_rows(body))
    header = next(reader, [])
    if len(header) != 2 or header[0] != 'date' or header[1] not in ('NOK per USD', 'value'):
        raise ValueError('Missing USD/NOK columns.')
    latest = {}
    for row in reader:
        if not row:
            continue
        if len(row) != 2:
            raise ValueError('Invalid USD/NOK row.')
        day = date.fromisoformat(row[0])
        month = day.isoformat()[:7]
        value = _number(row[1], positive=True)
        if month not in latest or day > latest[month][0]:
            latest[month] = (day, value)
    _nonempty(latest)
    last = max(latest)
    day = latest[last][0]
    if calendar.monthrange(day.year, day.month)[1] - day.day >= 5:
        del latest[last]
    return _nonempty({month: value for month, (_, value) in latest.items()})


SOURCES = (
    ('Kenneth R. French data library', 'developed_factors.zip', FRENCH_URL, parse_french),
    ('Norges Bank', 'policy_rate.csv', RATE_URL, parse_rates),
    ('Statistics Norway historical CPI', 'cpi_08981.csv', OLD_CPI_URL, parse_old_cpi),
    ('Statistics Norway current CPI', 'cpi_14700.csv', NEW_CPI_URL, parse_new_cpi),
)

# The first month each source must hold for a history that starts in January 1991.
FIRST_NEEDED = {'Kenneth R. French data library': '1991-01', 'Norges Bank': '1991-01',
                'Statistics Norway historical CPI': '1990-12'}


def _fetch(url, directory):
    # Client stores the HTTP response before parsing. Keep that scratch copy
    # in the private cache, then atomically publish only validated bodies.
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        client = Client(lambda request: live_transport(request, max_bytes=MAX_BODY_BYTES), scratch)
        result = client.fetch(url)
        if not result.ok:
            raise ValueError('Download failed.')
        return result.body


def _atomic_write(path, body):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(body)
            file.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def _read(path, parse):
    with path.open('rb') as file:
        body = file.read(MAX_BODY_BYTES + 1)
    if len(body) > MAX_BODY_BYTES:
        raise ValueError('Cached file is too large.')
    return parse(body)


def _younger(path, now, limit):
    """False for a file dated in the future, so a wrong clock cannot freeze the cache."""
    return 0 <= now - path.stat().st_mtime < limit


def _complete(name, parsed, cached):
    """Refuse a download that lost history; it must never replace a fuller copy."""
    if min(parsed) > FIRST_NEEDED.get(name, '9999-12') or (cached and cached.keys() - parsed.keys()):
        raise ValueError('Download is missing earlier months.')


def _save(path, body):
    try:
        _atomic_write(path, body)
    except OSError:
        pass  # A folder that cannot be written only costs a new download next time.


def _cached(source, directory, offline, now):
    name, filename, url, parse = source
    path = directory / filename
    retry = directory / (filename + '.failed')
    cached = None
    try:
        cached = _read(path, parse)
        fresh = _younger(path, now, DAY)
    except Exception:
        fresh = False
    if cached and fresh:
        return cached, None
    waiting = retry.exists() and _younger(retry, now, HOUR)
    if not offline and not waiting:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            body = _fetch(url, directory)
            if len(body) > MAX_BODY_BYTES:
                raise ValueError('Download is too large.')
            parsed = parse(body)
            _complete(name, parsed, cached)
        except Exception:
            _save(retry, b'failed')
        else:
            _save(path, body)
            try:
                retry.unlink(missing_ok=True)
            except OSError:
                pass
            return parsed, None
    if cached:
        return cached, f'{name} is on its last copy (through {max(cached)}).'
    raise ValueError(f'{name} is missing or could not be read.')


def load():
    """Return validated common history or a readable failure, with stale-copy notes."""
    problems = []
    try:
        directory = data_dir()
        offline = os.environ.get('HM_SAVINGS_OFFLINE') == '1'
        with _LOCK:
            sources = []
            for source in SOURCES:
                values, problem = _cached(source, directory, offline, time.time())
                sources.append(values)
                if problem:
                    problems.append(problem)
            shares, rates, old_cpi, new_cpi = sources
            fx_path = ROOT / 'data' / 'prices' / 'usd_nok.csv'
            # Offline checks can supply a made-up daily series alongside the raw fixtures.
            if offline and (directory / 'usd_nok.csv').is_file():
                fx_path = directory / 'usd_nok.csv'
            try:
                fx = parse_fx(fx_path.read_bytes())
            except Exception:
                raise ValueError('USD/NOK is missing or could not be read.') from None
            series = savings.build_series(shares, rates, fx, join_cpi(old_cpi, new_cpi))
        return Loaded(series, series[0].month, series[-1].month, problems)
    except ValueError as error:
        return Loaded(None, None, None, problems, str(error))
    except Exception:
        return Loaded(None, None, None, problems, 'The savings history could not be read.')
