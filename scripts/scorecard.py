#!/usr/bin/env python3
"""Build the unpublished historical and live scorecard."""

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.prediction_log import load_lists, load_prices, write_atomic  # noqa: E402
from src.huginn_muninn import ceo_exit, predictions, scorecard  # noqa: E402


def ceo_predictions(data, today):
    path = data / 'events' / 'ceo-exit.csv'
    if not path.exists():
        return None
    events = ceo_exit.load_ceo_catalog(path)
    prices, _ = ceo_exit.load_prices(events, data / 'prices' / 'stocks')
    known = {ticker: predictions.known_closes(series, today) for ticker, series in prices.items()}
    if not known.get(ceo_exit.BENCHMARK) or not any(known.get(e.ticker) for e in events):
        return None
    return ceo_exit.walk_forward_vs_spy(events, known)


def run(today, root=ROOT):
    data = root / 'data'
    lists = load_lists(data / 'events' / 'mideast-conflict.csv')
    prices = load_prices(today, data / 'prices')
    log = data / 'predictions' / 'log.csv'
    rows = predictions.from_csv(log.read_text(encoding='utf-8')) if log.exists() else []
    # Run before prediction_log, with today's newly available outcomes.
    known = [r for r in rows if r.made_on <= today and
             (r.scored_on is None or r.scored_on <= today)]
    cells = scorecard.build(lists, prices, predictions.score(known, prices, today),
                            ceo=ceo_predictions(data, today))
    write_atomic(data / 'scorecard.json', json.dumps(cells, indent=2, allow_nan=False) + '\n')
    write_atomic(root / 'reports' / 'scorecard.md', scorecard.markdown(cells, today))
    return cells


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--today', type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    run(parser.parse_args().today)
