#!/usr/bin/env python3
"""Run the event study for every asset with a price file and print the results.

    python scripts/event_study.py
    python scripts/event_study.py --assets brent wti --entry before_news
    python scripts/event_study.py --era 2015-01-01:2026-12-31
    python scripts/event_study.py --category ceo-exit [--write-report]
    python scripts/event_study.py --category tech-shock [--write-report]
"""

import argparse
from collections import Counter
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn import ceo_exit, category_report, crypto_hacks  # noqa: E402
from src.huginn_muninn.assets import BY_ID, CATEGORY_ASSETS, CATEGORY_EVENTS, category_assets  # noqa: E402
from src.huginn_muninn.catalog import first_per_episode, load_catalog  # noqa: E402
from src.huginn_muninn.prices import load_closes  # noqa: E402
from src.huginn_muninn.study import ENTRY_RULES, format_result, run_study  # noqa: E402


def parse_era(text):
    start, end = text.split(':')
    return date.fromisoformat(start), date.fromisoformat(end)


def run_ceo_exit(prices_dir, write_report, events_path=None, reports_dir=None, today=None):
    """Print the ceo-exit study; with ``write_report`` also write reports/ceo-exit.md.
    No stock prices (no Tiingo key yet) is a clear message and exit 0."""
    events = ceo_exit.load_ceo_catalog(events_path or ceo_exit.EVENTS)
    prices, _missing = ceo_exit.load_prices(events, prices_dir or ceo_exit.STOCK_PRICES)
    if ceo_exit.BENCHMARK not in prices or not any(e.ticker in prices for e in events):
        print(f'{len(events)} ceo-exit cases in the catalog, but no stock prices yet '
              '(needs TIINGO_API_KEY and scripts/fetch_stock_prices.py). Nothing written.')
        return 0
    study = ceo_exit.run_ceo_study(events, prices)
    print('\n'.join(ceo_exit.format_text(study)))
    print('\nHistorical base rates, not a forecast or advice.')
    if write_report:
        out = Path(reports_dir or ROOT / 'reports')
        out.mkdir(parents=True, exist_ok=True)
        text = ceo_exit.render_markdown(study, events, today or date.today())
        (out / 'ceo-exit.md').write_text(text, encoding='utf-8')
    return 0


MIN_KIND_CASES = 8
TECH_SHOCK_TITLE = 'Technology and security shocks: what happened to Bitcoin, security stocks, tech and the market'
TECH_SHOCK_RULE = (
    'For other shocks, the hand list uses a sudden, unscheduled, public technology or security event '
    'that the financial press reported as moving '
    'a sector or the market, not one company\'s results: large cyberattacks or breaches with wide reach; '
    'critical flaws in widely used software or chips; '
    'quantum-computing milestones reported as a step toward breaking encryption; outages of global reach; '
    'AI releases that hit tech stocks. Excluded: scheduled launches and conferences, events announced with '
    'earnings, and slow stories with no clear first public day. The public date is the first US trading day '
    'whose session could react.')


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--category', choices=CATEGORY_ASSETS, default='mideast-conflict')
    p.add_argument('--write-report', action='store_true',
                   help='ceo-exit, tech-shock: write reports/<category>.md')
    p.add_argument('--events', type=Path, default=None,
                   help='default: the category\'s catalog (CATEGORY_EVENTS)')
    p.add_argument('--assets', nargs='*', choices=sorted(BY_ID))
    p.add_argument('--prices-dir', type=Path, help='read <asset>.csv from here instead')
    p.add_argument('--entry', choices=ENTRY_RULES, default='after_news')
    p.add_argument('--era', type=parse_era)
    p.add_argument('--reports-dir', type=Path, help='write reports here instead of reports/')
    p.add_argument('--all-events', action='store_true',
                   help='count every event, not one per episode')
    a = p.parse_args(argv)
    if a.write_report:
        if a.category == 'mideast-conflict':
            p.error('--write-report works for ceo-exit and tech-shock only')
        # The published report states one method; a variant run must not overwrite it.
        if a.entry != 'after_news' or a.era or a.all_events or a.assets:
            p.error('--write-report writes the published report: use it without '
                    '--entry, --era, --all-events or --assets')
    if a.category == 'ceo-exit':
        return run_ceo_exit(a.prices_dir, a.write_report, events_path=a.events,
                            reports_dir=a.reports_dir)
    if a.category == 'tech-shock' and a.events is None:
        catalog = crypto_hacks.tech_shock_catalog()
    else:
        catalog = load_catalog(a.events or CATEGORY_EVENTS[a.category])
    chosen = catalog if a.all_events else first_per_episode(catalog)
    events = [e.to_event() for e in chosen]
    assets = [BY_ID[i] for i in a.assets] if a.assets else category_assets(a.category)
    print(f'{len(chosen)} events ({len(catalog)} in catalog), entry {a.entry}'
          + (f', era {a.era[0]} to {a.era[1]}' if a.era else ''))
    report_rows, kind_rows, any_prices = [], [], False
    # A kind gets its own figures once it has MIN_KIND_CASES cases in the study.
    kinds = Counter(e.region for e in chosen) if a.category == 'tech-shock' else Counter()
    big_kinds = sorted(k for k, n in kinds.items() if n >= MIN_KIND_CASES)
    for asset in assets:
        path = asset.csv_path
        if a.prices_dir:
            path = a.prices_dir / f'{asset.asset_id}.csv'
            if not path.exists():
                path = a.prices_dir / asset.csv_path.name
        if not path.exists():
            print(f'\n{asset.label}: no price file yet ({path.name}).')
            report_rows.append((asset.label, None, None))
            continue
        any_prices = True
        closes = load_closes(path)
        print(f'\n{asset.label} ({asset.unit}), prices {closes[0].on} to {closes[-1].on}')
        results = run_study(events, closes, entry=a.entry, era=a.era)
        report_rows.append((asset.label, results, closes[-1].on.isoformat()))
        for kind in big_kinds:
            subset = [e.to_event() for e in chosen if e.region == kind]
            kind_rows.append((f'{asset.label}: {kind} cases only',
                              run_study(subset, closes, entry=a.entry, era=a.era),
                              closes[-1].on.isoformat()))
        for result in results:
            print(format_result(result, asset.label))
            for event_id, reason in result.skipped:
                print(f'  skipped {event_id}: {reason}')
    print('\nHistorical base rates, not a forecast or advice.')
    if a.category == 'tech-shock' and a.write_report:
        if not any_prices:
            print('No price file for any tech-shock asset yet (needs TIINGO_API_KEY and '
                  'scripts/fetch_stock_prices.py). Nothing written.')
            return 0
        out = Path(a.reports_dir or ROOT / 'reports')
        out.mkdir(parents=True, exist_ok=True)
        latest = max(r[2] for r in report_rows if r[1] is not None)
        if a.events:
            source = f'the supplied catalog ({a.events.name})'
        elif any(e.region == 'crypto-hack' and e.event_id.startswith('dl-') for e in chosen):
            source = ('DeFiLlama (at least USD 100 million, UTC theft dates, '
                      'grouped within 30 days of the first theft, excluding LuBian)')
        else:
            source = 'the hand list (major exchanges, over USD 100 million)'
        unit = 'cases' if a.all_events else 'episodes'
        rule = f"Crypto thefts from {source}, {kinds['crypto-hack']} {unit}. {TECH_SHOCK_RULE}"
        text = category_report.render_markdown(TECH_SHOCK_TITLE, chosen, report_rows + kind_rows,
                                               rule, date.today(), latest)
        (out / 'tech-shock.md').write_text(text, encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
