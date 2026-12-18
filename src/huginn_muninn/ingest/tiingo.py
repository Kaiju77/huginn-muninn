"""Tiingo daily stock (adjusted close) and crypto (close) prices.

The key goes in an ``Authorization: Token ...`` header, never in the URL, so no
URL, log line or error message in this repo can contain it. The prices are
stored under data/prices/stocks/ (gitignored) and are never published; only
figures computed from them are.
"""

import csv
import http.client
import json
import math
import time
from datetime import date, datetime, timedelta
from urllib.parse import quote, urlencode, urlsplit

from src.huginn_muninn.ingest.client import ALLOWLIST, FetchRequest, TransportError, live_transport

HOST = 'api.tiingo.com'
START = '2000-01-01'
MIN_ROWS = 200
# Tiingo returns at most about 4,400 days of crypto per request (the 18 December
# run stopped at 2023-09-08), so the history is fetched in pages.
CRYPTO_PAGES = 6
RETRY_STATUSES = (429, 500, 502, 503, 504)


class TiingoError(Exception):
    """A fetch or parse problem. The message never contains the key or the URL."""


def prices_url(ticker, start=START):
    return (f'https://{HOST}/tiingo/daily/{quote(ticker.strip().lower(), safe="")}/prices'
            f'?startDate={start}&format=json')


def crypto_prices_url(ticker, start=START):
    query = urlencode({'tickers': ticker.strip().lower(), 'startDate': start,
                       'resampleFreq': '1day'})
    return f'https://{HOST}/tiingo/crypto/prices?{query}'


def auth_headers(key):
    if not key.isascii() or not key.isprintable():
        raise TiingoError('invalid API key format')
    return (('Authorization', f'Token {key}'), ('Content-Type', 'application/json'))


def _price_list(body):
    try:
        data = json.loads(body.decode('utf-8') if isinstance(body, bytes) else body)
    except (ValueError, TypeError, RecursionError):
        raise TiingoError('response is not JSON') from None
    if not isinstance(data, list):
        raise TiingoError('unexpected response shape (no price list)')
    return data


def parse_prices(body):
    """[(date, adjusted close)] sorted, from a Tiingo daily-prices JSON body."""
    data = _price_list(body)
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


def parse_crypto_prices(body, ticker='btcusd'):
    """Sorted daily closes for the single crypto ticker requested."""
    data = _price_list(body)
    if len(data) != 1 or not isinstance(data[0], dict):
        raise TiingoError('expected one crypto ticker in the response')
    pair = data[0]
    symbol, prices = pair.get('ticker'), pair.get('priceData')
    if not isinstance(symbol, str) or symbol.lower() != ticker.strip().lower():
        raise TiingoError('unexpected crypto ticker')
    if not isinstance(prices, list):
        raise TiingoError('expected a crypto price list')

    rows = {}
    for row in prices:
        if not isinstance(row, dict):
            raise TiingoError('expected a crypto price object')
        timestamp, close = row.get('date'), row.get('close')
        try:
            day = (date.fromisoformat(timestamp) if len(timestamp) == 10
                   else datetime.fromisoformat(timestamp).date())
            if type(close) not in (int, float):
                raise ValueError
            price = float(close)
        except (TypeError, ValueError, OverflowError):
            raise TiingoError('a crypto price row has no usable date or close') from None
        if not math.isfinite(price) or price <= 0:
            raise TiingoError('invalid crypto close')
        if day in rows:
            raise TiingoError('duplicate crypto price date')
        rows[day] = price
    return sorted(rows.items())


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
        except (TransportError, OSError, http.client.HTTPException, ValueError):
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
    return _validate_history(parse_prices(get(request)), today)


def fetch_crypto(ticker, key, today, start=START, get=live_get):
    """Validated weekday closes for one crypto ticker."""
    headers = auth_headers(key)
    closes, page_start = {}, start
    for _ in range(CRYPTO_PAGES):
        body = get(FetchRequest(crypto_prices_url(ticker, page_start), 30, headers))
        if closes and _price_list(body) == []:
            break  # nothing after the last page
        page = parse_crypto_prices(body, ticker)
        new = [row for row in page if not closes or row[0] > max(closes)]
        if not new:
            break
        closes.update(new)
        last = max(closes)
        if last >= today - timedelta(days=7):
            break
        page_start = (last + timedelta(days=1)).isoformat()
    rows = sorted(closes.items())
    if rows and rows[-1][0] > today:
        raise TiingoError('future crypto price date')
    return _validate_history([row for row in rows if row[0].weekday() < 5], today)


def _validate_history(rows, today):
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
