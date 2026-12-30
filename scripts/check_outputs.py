"""Check the files the daily and weekly runs wrote (TESTING-NOTES 5b-1, 6a, 6b, 6c, 6c(ii)).

    python scripts/check_outputs.py

Prints one line per failed check and exits 1 if any failed. Run it after a daily
run has been pulled. What only a person can judge (off-topic headlines, unmatched
thefts) stays an "eye:" line in TESTING-NOTES.
"""

import csv
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STALE = timedelta(days=4)  # GitHub starts runs late and skips weekends for prices
PRICES = timedelta(days=7)  # share prices rest over weekends and holidays


def fresh(stamp, now):
    return now - datetime.fromisoformat(stamp) <= STALE


def check(now=None, root=ROOT):
    now = now or datetime.now(timezone.utc)
    failures = []

    def need(ok, text):
        if not ok:
            failures.append(text)

    # 5b-1: tech-shock report
    report = (root / 'reports/tech-shock.md').read_text(encoding='utf-8')
    for asset in ('Bitcoin', 'Cybersecurity (CIBR)', 'Technology (XLK)', 'Nasdaq 100', 'S&amp;P 500'):
        need(f'## {asset} (prices to ' in report, f'tech-shock: no table for {asset}')
    need('cyberattack cases only' in report, 'tech-shock: no cyberattack-only tables')
    need('DeFiLlama' in report and 'episodes' in report, 'tech-shock: no DeFiLlama episode count')
    for part in report.split('## ')[1:]:
        if '(prices to ' in part.split('\n')[0]:
            end = date.fromisoformat(part.split('(prices to ')[1].split(')')[0])
            need(now.date() - end <= PRICES,
                 f'tech-shock: "{part.splitlines()[0]}" stops long before {now.date()}')
    need('adj_close' not in report, 'tech-shock: raw price column in report')

    # 6a: tech headlines
    tech = json.loads((root / 'data/news/tech.json').read_text(encoding='utf-8'))
    need(fresh(tech['fetched_at'], now), 'tech.json: fetched_at is old')
    need(tech.get('sources', {}).get('gdelt') == 'none', 'tech.json: gdelt source is not "none"')
    need(0 < tech.get('sources', {}).get('feeds', 0) <= 15, 'tech.json: feed count out of range')
    brief = (root / 'reports/latest.md').read_text(encoding='utf-8')
    order = [brief.find(h) for h in ('## CEO exits', '## Tech and security', '## Headlines')]
    need(-1 not in order and order == sorted(order), 'brief: sections not CEO, Tech, Headlines')
    section = brief[order[1]:order[2]] if -1 not in order else ''
    need(section.count('\n- [') <= 10, 'brief: more than 10 tech headlines')
    need('%' not in section, 'brief: percentage in the tech section')

    # 20: conflicts outside the Middle East
    world = root / 'data/news/world.json'
    need(world.exists() and fresh(json.loads(world.read_text(encoding='utf-8'))['fetched_at'], now),
         'world.json: missing or old')
    need('### Conflicts elsewhere' in brief, 'brief: no section on conflicts elsewhere')

    # 6b: SEC filings
    sec = json.loads((root / 'data/news/sec_8k.json').read_text(encoding='utf-8'))
    need(fresh(sec['fetched_at'], now), 'sec_8k.json: fetched_at is old')
    need(not sec['companies_failed'], f'sec_8k.json: failed {sec["companies_failed"]}')
    need(not sec['mismatches'], f'sec_8k.json: mismatches {sec["mismatches"]}')
    need('@' not in json.dumps(sec), 'sec_8k.json: contains an @ (contact?)')
    need('8-K item 5.02' in brief or 'Filed with the SEC' in brief, 'brief: no SEC line')

    # 6c: DeFiLlama thefts
    with (root / 'data/events/tech-shock-defillama.csv').open(encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    need(len(rows) >= 40, f'defillama: only {len(rows)} cases')
    need(all(r['source_url'] == 'https://defillama.com/hacks' for r in rows), 'defillama: other source')
    need(not any('lubian' in r['event_id'] for r in rows), 'defillama: LuBian not excluded')
    comparison = (root / 'reports/crypto-hack-comparison.md').read_text(encoding='utf-8')
    need('LuBian' in comparison, 'crypto comparison: LuBian exclusion not named')
    need('5 episodes, 5 matched' in comparison, 'crypto comparison: hand episodes not all matched')

    # 6c(ii): UCDP comparison page
    ucdp = (root / 'reports/catalog-comparison.md').read_text(encoding='utf-8')
    need('hand-picked 19, rule-based 65' in ucdp, 'ucdp: counts changed (check, then update)')
    need('Agreements (same country, within 7 days): **5**' in ucdp, 'ucdp: agreement count changed')
    return failures


def main():
    failures = check()
    for line in failures:
        print('FAIL', line)
    print(f'{len(failures)} failed')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
