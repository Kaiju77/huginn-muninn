#!/usr/bin/env python3
"""Check what the daily run wrote, before it is committed (PLAN item 18).

    python scripts/check_run.py --today 2026-12-30 [--failed scorecard ...] [--run-id ID]
    python scripts/check_run.py --publish-after ID | --fail-if-partial

The first form ends with 1 when nothing may be committed: the brief is missing or
not from today. Anything else that failed or is old is written to
data/run_status.json and as a "Partial update" line in the brief, so a partial run
is never shown as a complete one. The second form is for the site: it ends with 0
only when the status on main is from that failed run and carries a label. The last
one ends the daily run as failed when it was partial.
"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn.assets import ASSETS  # noqa: E402

STATUS = Path('data/run_status.json')
LABEL = '**Partial update.**'
MAX_AGE = {'eia': 14, 'norges-bank': 7}  # days; EIA publishes a week late, the krone's rate rests over Easter
SHARES_AGE = 7
FAILED = {
    'prices': 'At least one price series could not be fetched.',
    'stocks': 'At least one share price could not be fetched.',
    'scorecard': 'The scorecard could not be rebuilt: the front page shows an older one.',
    'backtest': 'The Backtest page could not be rebuilt and is from an earlier run.',
    'ceo': 'The CEO exits page could not be rebuilt and is from an earlier run.',
    'log': 'The Live log could not be updated and is from an earlier run.',
}


def _text(path):
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, ValueError):
        return ''


def _last_price(path):
    try:
        return date.fromisoformat(_text(path).strip().splitlines()[-1].split(',')[0])
    except (IndexError, ValueError):
        return None


def blocking(today, root=ROOT):
    """Why nothing may be committed, or None."""
    title = f'# Daily market brief, {today.isoformat()}\n'
    for name in ('latest', today.isoformat()):
        if not _text(root / f'reports/{name}.md').startswith(title):
            return f'reports/{name}.md is missing or not from {today.isoformat()}'
    return None


def problems(today, failed=(), root=ROOT):
    """What is missing or old in this run, in plain sentences."""
    found = [FAILED[name] for name in FAILED if name in failed]
    days = {today.isoformat(), (today + timedelta(days=1)).isoformat()}  # a run may pass midnight UTC

    def dated(path, start):
        lines = [line for line in _text(root / path).splitlines() if line.startswith(start)]
        return bool(lines) and lines[0][len(start):][:10] in days

    for name, path, start in (('scorecard', 'reports/scorecard.md', 'Generated '),
                              ('ceo', 'reports/ceo-exit.md', 'Generated '),
                              ('log', 'reports/prediction-log.md', '# Prediction log, ')):
        if name not in failed and not dated(path, start):
            found.append(FAILED[name])
    prices = re.search(r'; prices to (\d{4}-\d\d-\d\d)', _text(root / 'reports/ceo-exit.md'))
    if prices and (today - date.fromisoformat(prices.group(1))).days > SHARES_AGE:
        found.append(f'The share prices behind the CEO exits page stop on {prices.group(1)}.')
    try:
        radar = json.loads(_text(root / 'data/radar.json'))['date']
    except (ValueError, KeyError, TypeError):
        radar = None
    if radar != today.isoformat():
        found.append('The radar data for the holdings page could not be updated.')
    for asset in ASSETS:
        last = _last_price(root / 'data' / 'prices' / f'{asset.asset_id}.csv')
        if last is None:
            found.append(f'{asset.label} has no readable prices.')
        elif (today - last).days > MAX_AGE[asset.source]:
            found.append(f'{asset.label} prices stop on {last.isoformat()}.')
    return found


def label(text, found):
    """The brief with one line under its title that says what is old; none without problems."""
    lines = [line for line in text.split('\n') if not line.startswith(LABEL)]
    if found:
        lines[1:1] = ['', f'{LABEL} {" ".join(found)}']
    return '\n'.join(lines)


def run(today, failed=(), run_id='', root=ROOT):
    """(why nothing may be committed or None, problems). Writes the status and the label."""
    stop = blocking(today, root)
    if stop:
        return stop, []
    found = problems(today, failed, root)
    for name in ('latest', today.isoformat()):
        path = root / f'reports/{name}.md'
        path.write_text(label(_text(path), found), encoding='utf-8')
    status = {'date': today.isoformat(), 'run_id': str(run_id), 'problems': found}
    (root / STATUS).write_text(json.dumps(status, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return None, found


def load_status(root=ROOT):
    """The status of the last committed run; no problems when there is none."""
    try:
        status = json.loads((Path(root) / STATUS).read_text(encoding='utf-8'))
        if isinstance(status['problems'], list) and all(isinstance(p, str) for p in status['problems']):
            return {'date': str(status['date']), 'run_id': str(status['run_id']), 'problems': status['problems']}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {'date': '', 'run_id': '', 'problems': []}


def may_publish(run_id, root=ROOT):
    """A failed run may be published only when it committed a labelled result."""
    status = load_status(root)
    return bool(run_id) and status['run_id'] == str(run_id) and bool(status['problems'])


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--today', type=date.fromisoformat)
    p.add_argument('--failed', action='append', default=[], choices=sorted(FAILED))
    p.add_argument('--run-id', default='')
    p.add_argument('--publish-after', metavar='RUN_ID')
    p.add_argument('--fail-if-partial', action='store_true')
    a = p.parse_args(argv)
    if a.publish_after is not None:
        ok = may_publish(a.publish_after)
        print('The failed run committed a labelled partial result.' if ok else
              'The failed run committed nothing with a label; nothing is published.')
        return 0 if ok else 1
    if a.fail_if_partial:
        found = load_status()['problems']
        print('Published as a partial update: ' + ' '.join(found) if found else 'Complete.')
        return 1 if found else 0
    if a.today is None:
        p.error('--today is required')
    stop, found = run(a.today, a.failed, a.run_id)
    if stop:
        print(f'::error::nothing is committed: {stop}')
        return 1
    for text in found:
        print(f'::warning::{text}')
    print(f'{len(found)} problems')
    return 0


if __name__ == '__main__':
    sys.exit(main())
