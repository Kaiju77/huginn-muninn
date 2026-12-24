"""Daily fund prices, and what a holding's units are worth today (PLAN item 14).

Only a fund's ISIN is ever sent; units and amounts stay on this machine.
"""

import json
import math
import os
import re
import tempfile
import time
from bisect import bisect_left, bisect_right
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

from src.huginn_muninn.holdings import MAX_AMOUNT
from src.huginn_muninn.savings_data import HOUR, ROOT, _fetch, _read, _save, _younger


URL = 'https://api.fund.storebrand.no/open/funddata/data?fields=isin,navHistory&isin='
FRESH = 6 * HOUR
MAX_JUMP = 0.25  # between two prices: more is a split or an error, not a market move
OLD_DAYS = 10
PAYOUT_DROP = 0.02  # a one-step fall this large at year end is often a payout in new units


@dataclass(frozen=True)
class Value:
    amount: float
    units: float        # with the assumed purchases
    price: float
    price_date: date
    paid: float         # assumed payments counted since the units were read off
    payout: date | None = None  # a year-end fall that looks like a payout in new units


def prices_dir():
    if os.environ.get('HM_FUND_PRICES_DIR'):
        return Path(os.environ['HM_FUND_PRICES_DIR'])
    if os.environ.get('HM_HOSTED') == '1':
        return Path(tempfile.gettempdir()) / 'hm-fund-prices'
    return ROOT / 'data' / 'private' / 'fund-prices'


def parse(body, isin, today=None):
    """[(date, price)] in date order, or ValueError."""
    latest = (today or date.today()) + timedelta(days=1)  # the server's clock may be ahead
    try:
        fund, = json.loads(body.decode('utf-8'))['funds']
        if fund['isin'] != isin:
            raise ValueError
        series = []
        for day, price in fund['navHistory'].items():
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day) or date.fromisoformat(day) > latest:
                raise ValueError
            if isinstance(price, bool) or not isinstance(price, (int, float)):
                raise ValueError
            if not math.isfinite(price) or price <= 0:
                raise ValueError
            series.append((date.fromisoformat(day), float(price)))
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        raise ValueError('Invalid fund prices.') from None
    if not series:
        raise ValueError('No fund prices.')
    return sorted(series)


def prices(isin, now=None):
    """The fund's daily prices, from the cache when it is fresh or nothing better comes."""
    if not re.fullmatch(r'[A-Z]{2}[A-Z0-9]{9}[0-9]', isin):
        raise ValueError('Invalid ISIN.')
    now = time.time() if now is None else now
    directory = prices_dir()
    path, retry = directory / f'{isin}.json', directory / f'{isin}.failed'
    cached = None
    try:
        cached = _read(path, lambda body: parse(body, isin))
        if _younger(path, now, FRESH):
            return cached
    except (OSError, ValueError):
        pass
    try:
        waiting = _younger(retry, now, HOUR)
    except OSError:
        waiting = False
    if not waiting and os.environ.get('HM_FUND_PRICES_OFFLINE') != '1':
        try:
            directory.mkdir(parents=True, exist_ok=True)
            body = _fetch(URL + isin, directory)
            fetched = parse(body, isin)
            if cached and (fetched[-1][0] < cached[-1][0] or fetched[0][0] > cached[0][0]):
                raise ValueError('Older or shorter than the copy we have.')
        except Exception:
            _save(retry, b'failed')
        else:
            _save(path, body)
            return fetched
    if cached:
        return cached
    raise ValueError('No price could be fetched.')


def payments(row, today):
    """The assumed payment days after the units were read off, through today."""
    read = date.fromisoformat(row.units_on)
    year, month = read.year, read.month
    while row.monthly_nok and (day := date(year, month, row.monthly_day)) <= today:
        if day > read:
            yield day
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)


def value(row, series, today=None):
    """What the units are worth at the latest price, with assumed monthly purchases."""
    days = [day for day, _ in series]
    start = max(0, bisect_right(days, date.fromisoformat(row.units_on)) - 1)
    used = [price for _, price in series[start:]]
    if any(abs(after / before - 1) > MAX_JUMP for before, after in zip(used, used[1:])):
        raise ValueError('The price jumped by more than 25% between two days, which can be a split or an error.')
    payout = None
    for (_, before), (day, after) in zip(series[start:], series[start + 1:]):
        if (day.month, day.day) >= (12, 27) or (day.month, day.day) <= (1, 8):
            if after / before - 1 < -PAYOUT_DROP:
                payout = day
    units, paid = row.units, 0.0
    for day in payments(row, today or date.today()):
        index = bisect_left(days, day)
        if index < len(series):  # a price on or after the payment exists
            units += row.monthly_nok / series[index][1]
            paid += row.monthly_nok
    last_day, last = series[-1]
    if not units * last <= MAX_AMOUNT:
        raise ValueError('The value is too large to be right.')
    return Value(units * last, units, last, last_day, paid, payout)


def update(rows, today=None):
    """(rows with today's amounts in whole kroner, {updated row: Value}, {row: why it was not updated})."""
    funds = sorted({row.isin for row in rows if row.isin})
    if not funds:
        return list(rows), {}, {}

    def attempt(isin):
        try:
            return prices(isin)
        except Exception as error:
            return str(error) if isinstance(error, ValueError) else 'No price could be fetched.'

    with ThreadPoolExecutor(max_workers=4) as pool:
        found = dict(zip(funds, pool.map(attempt, funds)))
    out, values, problems = [], {}, {}
    for row in rows:
        if row.isin:
            series = found[row.isin]
            try:
                if isinstance(series, str):
                    raise ValueError(series)
                worth = value(row, series, today)
                row = replace(row, amount_nok=float(round(worth.amount)))
                values[row] = worth
            except ValueError as error:
                problems[row] = str(error)
        out.append(row)
    return out, values, problems
