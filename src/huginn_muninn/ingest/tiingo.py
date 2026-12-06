"""Tiingo daily stock prices (adjusted close). Free plan: personal use only.

The key goes in an ``Authorization: Token ...`` header, never in the URL, so no
URL, log line or error message in this repo can contain it. The prices are
stored under data/prices/stocks/ (gitignored) and are never published; only
figures computed from them are.
"""

import csv
import json
import math
import time
from datetime import date
from urllib.parse import quote, urlsplit

from src.huginn_muninn.ingest.client import ALLOWLIST, FetchRequest, TransportError, live_transport

HOST = 'api.tiingo.com'
START = '2000-01-01'
MIN_ROWS = 200
RETRY_STATUSES = (429, 500, 502, 503, 504)


class TiingoError(Exception):
    """A fetch or parse problem. The message never contains the key or the URL."""


def prices_url(ticker, start=START):
    return (f'https://{HOST}/tiingo/daily/{quote(ticker.strip().lower(), safe="")}/prices'
            f'?startDate={start}&format=json')


def auth_headers(key):
    return (('Authorization', f'Token {key}'), ('Content-Type', 'application/json'))


def parse_prices(body):
    """[(date, adjusted close)] sorted, from a Tiingo daily-prices JSON body."""
    try:
        data = json.loads(body.decode('utf-8') if isinstance(body, bytes) else body)
    except (ValueError, UnicodeDecodeError):
        raise TiingoError('response is not JSON') from None
    if not isinstance(data, list):
        raise TiingoError('unexpected response shape (no price list)')
    rows, seen = [], set()
    for item in data:
        try:
            day = date.fromisoformat(str(item['date'])[:10])
            price = float(item['adjClose'])
        except (KeyError, TypeError, ValueError):
            raise TiingoError('a price row has no usable date or adjClose') from None
        if not math.isfinite(price) or price <= 0:
            raise TiingoError(f'non-positive price on {day}')
        if day in seen:
            raise TiingoError(f'duplicate date {day}')
        seen.add(day)
        rows.append((day, price))
    return sorted(rows)


def live_get(request, sleep=time.sleep, transport=live_transport, waits=(5, 20)):
    """The response body of one allowlisted GET; retries 429 and 5xx."""
    host = (urlsplit(request.url).hostname or '').lower()
    if request.url.split(':', 1)[0] != 'https' or host not in ALLOWLIST:
        raise TiingoError('host is not on the allowlist')
    for attempt in range(len(waits) + 1):
        try:
            response = transport(request)
        except TimeoutError:
            status = None
        except TransportError:
            raise TiingoError('network error') from None
        else:
            status = response.status
            if status == 200:
                return response.body
        if status not in RETRY_STATUSES and status is not None:
            raise TiingoError(f'HTTP {status}')
        if attempt == len(waits):
            raise TiingoError('timeout' if status is None else f'HTTP {status}')
        sleep(waits[attempt])


def fetch_ticker(ticker, key, today, start=START, get=live_get):
    """Validated [(date, adjusted close)] for one ticker. ``get`` takes a
    FetchRequest and returns the body bytes."""
    request = FetchRequest(prices_url(ticker, start), 30, auth_headers(key))
    rows = parse_prices(get(request))
    if len(rows) < MIN_ROWS:
        raise TiingoError(f'only {len(rows)} rows')
    if rows[-1][0] > today:
        raise TiingoError(f'future date {rows[-1][0]}')
    return rows


def write_prices(rows, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.tmp')
    with tmp.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(['date', 'adj_close'])
        for day, price in rows:
            writer.writerow([day.isoformat(), f'{price:.6g}'])
    tmp.replace(out)
