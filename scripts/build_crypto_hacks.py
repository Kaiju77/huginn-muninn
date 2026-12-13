#!/usr/bin/env python3
"""Refresh the DeFiLlama catalog and compare it with the hand list."""

import argparse
import csv
import json
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn import crypto_hacks as hacks  # noqa: E402
from src.huginn_muninn.assets import BY_ID  # noqa: E402
from src.huginn_muninn.catalog import COLUMNS, first_per_episode, load_catalog  # noqa: E402
from src.huginn_muninn.ingest import client  # noqa: E402
from src.huginn_muninn.prices import load_closes  # noqa: E402

URL = 'https://api.llama.fi/hacks'
LIMIT = 5_000_000
REPORT = ROOT / 'reports' / 'crypto-hack-comparison.md'


def fetch(transport=client.live_transport, sleep=time.sleep):
    parts = urlsplit(URL)
    if parts.scheme != 'https' or parts.netloc not in client.ALLOWLIST:
        raise ValueError('not allowlisted')
    request = client.FetchRequest(URL, 15, (('User-Agent', 'HuginnMuninn/1.0'),))
    for attempt in range(2):
        response = transport(request, max_bytes=LIMIT)
        if response.status == 200 and len(response.body) <= LIMIT:
            return json.loads(response.body)
        if attempt or not (response.status == 429 or 500 <= response.status < 600):
            raise OSError('fetch failed')
        sleep(5)


def write_catalog(rows, out, today):
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.tmp')
    try:
        with tmp.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        events = load_catalog(tmp, category='tech-shock', today=today)
        tmp.replace(out)
        return events
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None, out=hacks.RULE, report=REPORT, hand=hacks.HAND,
         prices=BY_ID['btc'].csv_path, **options):
    parser = argparse.ArgumentParser()
    parser.add_argument('--today', default=datetime.now(timezone.utc).date().isoformat())
    try:
        today = date.fromisoformat(parser.parse_args(argv).today)
        cases, skipped = hacks.parse_rows(fetch(**options), today)
        print(f'{len(cases)} cases, {skipped} skipped')
        if len(cases) < 10:
            return 0
        events = write_catalog(hacks.to_catalog_rows(cases), out, today)
        print(f'{len(first_per_episode(events))} episodes')
        hand_events = load_catalog(hand, category='tech-shock')
        closes = [c for c in load_closes(prices) if c.on <= today] if prices.exists() else None
        text = hacks.comparison_markdown(events, hand_events, closes)
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(text, encoding='utf-8')
    except SystemExit:
        return 0
    except Exception:
        print('0 completed refreshes', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
