#!/usr/bin/env python3
"""Fetch adjusted daily closes from Tiingo for the ceo-exit catalog's tickers and SPY.

    python scripts/fetch_stock_prices.py

Needs the environment variable TIINGO_API_KEY (a GitHub secret). Without it
this prints one line and exits 0, so the daily workflow keeps working. The
files go to data/prices/stocks/ (gitignored: Tiingo's free plan is for
personal use, so the raw prices are never published). The key is sent in a
header; no URL or key is ever printed. A failed ticker leaves its file
untouched and makes the exit code 1.
"""

import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn.ceo_exit import STOCK_PRICES, load_ceo_catalog, tickers  # noqa: E402
from src.huginn_muninn.ingest import tiingo  # noqa: E402


def main(argv=None, env=None, get=tiingo.live_get, out_dir=STOCK_PRICES, events=None, today=None):
    key = ((env if env is not None else os.environ).get('TIINGO_API_KEY') or '').strip()
    if not key:
        print('TIINGO_API_KEY is not set: stock prices skipped (ceo-exit study not updated).')
        return 0
    today = today or date.today()
    wanted = tickers(events if events is not None else load_ceo_catalog())
    failed = 0
    for ticker in wanted:
        try:
            rows = tiingo.fetch_ticker(ticker, key, today, get=get)
        except tiingo.TiingoError as err:
            print(f'{ticker}: not written ({str(err).replace(key, "***")})', file=sys.stderr)
            failed += 1
            continue
        tiingo.write_prices(rows, Path(out_dir) / f'{ticker}.csv')
        print(f'{ticker}: {len(rows)} rows, {rows[0][0]} to {rows[-1][0]}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
