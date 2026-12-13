#!/usr/bin/env python3
"""Fetch SEC 8-K filings for the daily brief. A missing list never fails the run."""

import argparse
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn import sec_filings  # noqa: E402

OUT = ROOT / 'data' / 'news' / 'sec_8k.json'


def main(argv=None, out=OUT, **options):
    contact = os.environ.get('EDGAR_CONTACT', '').strip()
    if not contact:
        print('skipped: EDGAR_CONTACT not set')
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument('--today', default=datetime.now(timezone.utc).date().isoformat())
    args = parser.parse_args(argv)
    try:
        result = sec_filings.fetch(date.fromisoformat(args.today), contact, **options)
        sec_filings.write(out, result)
        print(f'{result["companies_checked"]} checked, {len(result["companies_failed"])} failed, '
              f'{len(result["mismatches"])} mismatches, {len(result["filings"])} filings')
    except Exception:
        print('0 filing lists written', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
