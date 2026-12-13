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


def write_catalog(rows, out, today, render=None):
    """Check and move the catalog into place; return its events and the text
    render(events) gives, built before the move so a failure changes nothing."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.tmp')
    try:
        with tmp.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        events = load_catalog(tmp, category='tech-shock', today=today)
        text = render(events) if render else None
        tmp.replace(out)
        return events, text
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None, out=hacks.RULE, report=REPORT, hand=hacks.HAND,
         prices=BY_ID['btc'].csv_path, **options):
    parser = argparse.ArgumentParser()
    parser.add_argument('--today', default=datetime.now(timezone.utc).date().isoformat())
    try:
        today = date.fromisoformat(parser.parse_args(argv).today)
        cases, skipped, excluded = hacks.parse_rows(fetch(**options), today)
        print(f'{len(cases)} cases, {skipped} skipped, {excluded} excluded (LuBian)')
        old = 0
        if out.exists():
            with out.open(encoding='utf-8') as handle:
                old = max(sum(1 for _ in handle) - 1, 0)
        if len(cases) < 10 or len(cases) < hacks.KEEP_SHARE * old:
            print(f'old catalog kept ({len(cases)} cases now, {old} before)')
            return 0
        rows = hacks.to_catalog_rows(cases)
        hand_events = load_catalog(hand, category='tech-shock', today=today)
        closes = [c for c in load_closes(prices) if c.on <= today] if prices.exists() else None
        # The report is built before the catalog moves, so they never disagree.
        events, text = write_catalog(
            rows, out, today,
            render=lambda ev: hacks.comparison_markdown(ev, hand_events, closes, excluded))
        print(f'{len(first_per_episode(events))} episodes')
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(text, encoding='utf-8')
    except SystemExit:
        return 0
    except Exception as err:
        print(f'crypto thefts: old catalog and report kept ({type(err).__name__})', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
