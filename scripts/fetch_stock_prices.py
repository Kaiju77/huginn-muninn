#!/usr/bin/env python3
"""Fetch daily closes from Tiingo for the CEO-exit catalog and market assets.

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

from src.huginn_muninn.assets import MARKET_ASSETS  # noqa: E402
from src.huginn_muninn.ceo_exit import STOCK_PRICES, load_ceo_catalog, tickers  # noqa: E402
from src.huginn_muninn.ingest import tiingo  # noqa: E402


def main(argv=None, env=None, get=tiingo.live_get, out_dir=STOCK_PRICES, events=None, today=None):
    key = ((env if env is not None else os.environ).get('TIINGO_API_KEY') or '').strip()
    if not key:
        print('TIINGO_API_KEY is not set: stock and crypto prices skipped.')
        return 0
    today = today or date.today()
    catalog_tickers = tickers(events if events is not None else load_ceo_catalog())
    wanted = {ticker: None for ticker in catalog_tickers}
    wanted.update((asset.series, asset) for asset in MARKET_ASSETS)
    failed = 0
    for ticker, asset in sorted(wanted.items()):
        try:
            if asset is not None and asset.source == 'tiingo-crypto':
                rows = tiingo.fetch_crypto(ticker, key, today, start=asset.starts_by, get=get)
            else:
                rows = tiingo.fetch_ticker(ticker, key, today, get=get)
            tiingo.write_prices(rows, Path(out_dir) / f'{ticker}.csv')
        except tiingo.TiingoError as err:
            print(f'{ticker}: not written ({str(err).replace(key, "***")})', file=sys.stderr)
            failed += 1
            continue
        except OSError as err:
            print(f'{ticker}: not written ({type(err).__name__})', file=sys.stderr)
            failed += 1
            continue
        print(f'{ticker}: {len(rows)} rows, {rows[0][0]} to {rows[-1][0]}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
