import json
import re
import tempfile
import unittest
from unittest import mock
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from scripts import daily_report
from scripts.daily_report import build
from scripts.fetch_news import parse, url
from scripts.fetch_prices import write_csv
from src.huginn_muninn import ceo_exit, daily
from src.huginn_muninn.assets import BY_ID
from src.huginn_muninn.study import Close, summarize

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / 'data' / 'events' / 'mideast-conflict.csv'


def weekdays(start, count):
    out, d = [], start
    while len(out) < count:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


class MoveTest(unittest.TestCase):
    def test_changes_and_rank(self):
        days = weekdays(date(2020, 1, 1), 300)
        values = [100.0 + (i % 2) * 0.1 for i in range(299)] + [120.0]  # last day jumps
        closes = [Close(d, v) for d, v in zip(days, values)]
        m = daily.move('X', 'u', closes)
        self.assertAlmostEqual(m.change_1d, 120 / values[-2] - 1)
        self.assertAlmostEqual(m.change_5d, 120 / values[-6] - 1)
        self.assertEqual(m.rank_1d, 1.0)  # bigger than every earlier day

    def test_short_history(self):
        m = daily.move('X', 'u', [Close(date(2020, 1, 1), 5.0)])
        self.assertIsNone(m.change_1d)
        self.assertIsNone(m.rank_1d)


class HeadlinesTest(unittest.TestCase):
    def test_dedupe_and_order(self):
        arts = [{'title': 'Oil A', 'seendate': '20261110T100000Z', 'url': 'u1', 'domain': 'd'},
                {'title': 'oil a', 'seendate': '20261110T090000Z', 'url': 'u2', 'domain': 'd'},
                {'title': 'Iran B', 'seendate': '20261110T110000Z', 'url': 'u3', 'domain': 'd'},
                {'title': '', 'seendate': '20261110T120000Z', 'url': 'u4', 'domain': 'd'}]
        self.assertEqual([h[0] for h in daily.headlines(arts)], ['Iran B', 'Oil A'])

    def test_off_topic_headlines_dropped(self):
        arts = [{'title': 'Sensex zooms 1,100 pts on global cues', 'seendate': '1', 'url': 'u', 'domain': 'd'},
                {'title': 'Tanker involved in incident in Strait of Hormuz', 'seendate': '2',
                 'url': 'u', 'domain': 'd'},
                {'title': 'Asian shares rise on AI chip demand', 'seendate': '3', 'url': 'u', 'domain': 'd'}]
        self.assertEqual([h[0] for h in daily.headlines(arts)],
                         ['Tanker involved in incident in Strait of Hormuz'])

    def test_gdelt_parse_and_url(self):
        body = json.dumps({'articles': [{'title': 'T', 'url': 'https://x', 'domain': 'x',
                                         'seendate': '20261110T100000Z', 'extra': 1}]}).encode()
        self.assertEqual(parse(body)[0]['title'], 'T')
        self.assertNotIn('extra', parse(body)[0])
        self.assertIn('mode=ArtList', url())
        self.assertIn('timespan=1d', url())


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        days = weekdays(date(1987, 5, 20), 10200)
        write_csv([(d, 50 + i * 0.001) for i, d in enumerate(days)],
                  self.dir / 'brent.csv', 'USD/barrel')
        self.news = self.dir / 'news.json'

    def tearDown(self):
        self.tmp.cleanup()

    def test_price_table_orders_by_size_and_keeps_uncertainty(self):
        days = weekdays(date(2026, 1, 1), 12)
        for label, size in [('brent', 3), ('wti', -7)]:
            write_csv(list(zip(days, [100] * 11 + [100 + size])), self.dir / f'{label}.csv', 'USD/barrel')
        text = build(days[-1], self.dir, EVENTS, self.news)
        table = text.split('## Prices')[1].split('## Radar')[0]
        self.assertLess(table.index('| WTI |'), table.index('| Brent |'))
        self.assertIn(f'| WTI | {days[-1]} | 93 USD/barrel | -7.0%', table)
        self.assertIn('n=10, 95% CI 72%–100%, range 0.0% to 0.0%', table)
        self.assertEqual(daily_report.unusual(1, [Close(d, 100) for d in days[:9]]), 'too few days (n=7)')

    def test_no_look_ahead_for_a_past_date(self):
        text = build(date(2026, 3, 20), self.dir, EVENTS, self.news)
        self.assertIn('| Brent | 2026-03-20 |', text)
        self.assertIn('2026 Iran war begins (2026-02-28)', text)
        self.assertIn('14 trading days since the news', text)  # Mon 2 Mar to Fri 20 Mar

    def test_recent_event_uses_only_earlier_comparables_and_shows_ci(self):
        text = build(date(2026, 3, 20), self.dir, EVENTS, self.news)
        self.assertIn('in 20 comparable events', text)  # 21 episodes minus its own
        self.assertIn('95% CI', text)
        self.assertIn('Baseline', text)

    def test_event_figures_are_folded_and_the_moves_stay_visible(self):
        text = build(date(2026, 3, 20), self.dir, EVENTS, self.news)
        inside = text.split(f'<summary>{daily_report.DETAILS}</summary>')[1].rstrip().removesuffix('</details>')
        shown = re.sub(r'<details markdown="1">\n.*?\n</details>\n', '', inside, flags=re.S)
        self.assertNotIn('details', shown)
        self.assertRegex(shown, r'Since the news: Brent [+-][\d.]+% \(14 trading days\)')
        self.assertNotIn('comparable events', shown)
        self.assertIn('comparable events', text)
        self.assertIn('</summary>\n\n**', text)  # GitHub needs the blank line to read Markdown

    def test_quiet_day_and_missing_inputs(self):
        text = build(date(2026, 11, 11), self.dir, EVENTS, self.news)
        self.assertIn('No catalog events in the last 90 days', text)
        self.assertIn('| WTI | no data yet', text)
        self.assertIn('News unavailable.', text)
        self.assertIn('Not a forecast or advice', text)

    def test_plain_words_first_then_the_radar_folded(self):
        text = build(date(2026, 11, 11), self.dir, EVENTS, self.news)
        self.assertTrue(text.startswith('# Daily market brief, 2026-11-11\n\n## We cannot say today'))
        self.assertIn('Not a forecast or advice', text.split('<details')[0])
        self.assertIn(f'<summary>{daily_report.DETAILS}</summary>\n\n## Prices\n', text)
        self.assertEqual(text.count('<details'), text.count('</details>'))
        self.assertLess(text.index('## Prices'), text.index('## Radar'))

    def test_radar_survives_bad_candidates_and_price_file(self):
        # Review round 25: a malformed candidates.csv or price file crashed the brief.
        bad = self.dir / 'bad_candidates.csv'
        bad.write_text('a,b\n1,2\n', encoding='utf-8')
        text = build(date(2026, 11, 11), self.dir, EVENTS, self.news, candidates_path=bad)
        self.assertIn('## Radar', text)
        self.assertIn('## Prices', text)
        prices = self.dir / 'broken'
        prices.mkdir()
        (prices / BY_ID['wti'].csv_path.name).write_text('date,value\n2020-01-01,abc\n')
        catalog = daily_report.load_catalog(EVENTS)
        recent = max(e.date_public for e in catalog)
        lines = daily_report.radar_lines(recent, catalog, bad, self.dir / 'ceo.json', self.news,
                                         prices_dir=prices, stock_dir=prices)
        self.assertIn('## Radar', lines)
        self.assertNotIn('WTI', '\n'.join(lines))
        with mock.patch.object(daily_report, 'radar_categories', side_effect=KeyError('status')):
            text = build(date(2026, 11, 11), self.dir, EVENTS, self.news)
        self.assertIn(daily_report.RADAR_UNAVAILABLE, text)

    def write_news(self, fetched_at, titles=('Tanker hit [update]',)):
        self.news.write_text(json.dumps({
            'fetched_at': fetched_at.isoformat(),
            'articles': [{'title': x, 'url': f'https://n/{i}', 'domain': 'n',
                          'seendate': '20261111T060000Z'} for i, x in enumerate(titles)]}))

    def test_headlines_fetched_today_are_shown(self):
        self.write_news(datetime(2026, 11, 11, 6, 30, tzinfo=timezone.utc))
        text = build(date(2026, 11, 11), self.dir, EVENTS, self.news)
        self.assertIn('- [Tanker hit (update)](https://n/0) (n)', text)
        self.assertIn('Fetched 2026-11-11 06:30 UTC', text)


class CodexRound4Test(unittest.TestCase):
    """Regression tests for the 2026-11-11 Codex review, round 4."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        days = weekdays(date(1987, 5, 20), 10200)
        write_csv([(d, 50 + i * 0.001) for i, d in enumerate(days)],
                  self.dir / 'brent.csv', 'USD/barrel')
        self.news = self.dir / 'news.json'
        self.news.write_text(json.dumps({
            'fetched_at': '2026-11-11T06:30:00+00:00',
            'articles': [{'title': 'November headline', 'url': 'https://n/1',
                          'domain': 'n', 'seendate': '20261111T060000Z'}]}))

    def tearDown(self):
        self.tmp.cleanup()

    def test_1_past_brief_shows_no_future_headlines(self):
        text = build(date(2026, 3, 20), self.dir, EVENTS, self.news)
        self.assertNotIn('November headline', text)
        self.assertIn('No headlines fetched on 2026-03-20', text)

    def test_2_quiet_day_fallback_has_no_future_events(self):
        text = build(date(1980, 1, 1), self.dir, EVENTS, self.news)
        self.assertNotIn('2026', text.split('## Recent events')[1].split('## Headlines')[0])

    def test_3_failed_refresh_today_is_reported(self):
        text = build(date(2026, 11, 12), self.dir, EVENTS, self.news)  # yesterday's cache
        self.assertNotIn('November headline', text)
        self.assertIn("today's fetch failed or has not run", text)

    def test_4_empty_or_malformed_gdelt_is_a_failure(self):
        for body in (b'', b'{}', b'{"error":"backend unavailable"}',
                     b'{"articles": []}', b'{"articles": "x"}', b'[]'):
            with self.assertRaises(ValueError, msg=body):
                parse(body)


class TechLinesTest(unittest.TestCase):
    TODAY = date(2026, 12, 13)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.news = self.dir / 'tech.json'

    def write(self, articles, fetched='2026-12-13T08:00:00+00:00'):
        self.news.write_text(json.dumps({'fetched_at': fetched, 'articles': articles}),
                             encoding='utf-8')

    def art(self, title, hour, url='https://www.bleepingcomputer.com/n/1', domain='bleepingcomputer.com'):
        return {'title': title, 'url': url, 'domain': domain,
                'seendate': f'20261213T{hour:02d}0000Z', 'sourcecountry': ''}

    def text(self, **kw):
        return '\n'.join(daily_report.tech_lines(self.TODAY, self.news, **kw))

    def test_unavailable_and_not_fetched_today_and_no_hit(self):
        self.assertIn('unavailable', self.text())
        self.write([], fetched='2026-12-12T08:00:00+00:00')
        self.assertIn('No tech and security headlines fetched on 2026-12-13', self.text())
        self.write([])
        text = self.text()
        self.assertIn('No tech or security headline today', text)
        self.assertIn('not shown in this brief', text)

    def test_same_title_from_several_feeds_is_listed_once(self):
        self.news.write_text(json.dumps({'fetched_at': f'{self.TODAY}T12:00:00+00:00', 'articles': [
            {'title': 'Ransomware hit X', 'url': f'https://x/{i}', 'domain': 'x',
             'seendate': f'{self.TODAY:%Y%m%d}T100000Z'} for i in range(7)]}), encoding='utf-8')
        text = self.text()
        self.assertEqual(text.count('Ransomware hit X'), 1)
        self.assertNotIn('more', text)

    def test_hits_newest_first_capped_at_five_with_domain(self):
        self.write([self.art(f'Ransomware hit {i}', i % 7 + 1, f'https://x.example/{i}') for i in range(12)])
        text = self.text()
        self.assertEqual(text.count('\n- ['), 5)
        self.assertRegex(text, r'\n- and \d+ more\n')
        self.assertIn('(bleepingcomputer.com)', text)
        self.assertLess(text.index('Ransomware hit 6'), text.index('Ransomware hit 5'))

    def test_malicious_title_link_and_domain_are_escaped(self):
        self.write([self.art('Hack <script>alert(1)</script> [x](javascript:alert(1)) {{ y }}', 5,
                             url='javascript:alert(1)', domain='evil<b>.example')])
        text = self.text()
        self.assertIn('Hack', text)
        for bad in ('<script', '](javascript:', '{{', '<b>'):
            self.assertNotIn(bad, text)

    def test_items_without_title_or_url_are_dropped(self):
        # Review round 18: a null title was printed as "[None]()".
        bad = [dict(self.art('x', 5), title=None), dict(self.art('Hack y', 5), url=None), 'junk']
        self.write(bad)
        text = self.text()
        self.assertNotIn('None', text)
        self.assertIn('No tech or security headline today', text)

    def test_switch_off_loads_no_prices(self):
        self.write([self.art('Zero-day in router firmware', 5)])
        with mock.patch.object(daily_report, 'TECH_FIGURES_IN_BRIEF', False), \
                mock.patch.object(daily_report, 'load_closes', side_effect=AssertionError('prices read')):
            text = self.text(stock_dir=self.dir)
        self.assertIn('Zero-day', text)
        self.assertIn('Base rates for tech and security shocks are not shown in this brief', text)
        self.assertNotIn('95% CI', text)

    def test_switch_on_shows_figure_lines(self):
        self.write([self.art('Zero-day in router firmware', 5)])
        events = self.dir / 'events.csv'
        rows = ['event_id,date_public,title,category,region,episode,source_url,source_checked,notes']
        days = weekdays(date(2015, 1, 5), 20 * 40)
        starts = days[10::60][:10]
        for i, d in enumerate(starts):
            rows.append(f'e{i},{d.isoformat()},Event {i},tech-shock,vulnerability,ep{i},'
                        'https://example.com/x,yes,test')
        events.write_text('\n'.join(rows) + '\n', encoding='utf-8')
        write_csv([(d, 100 + i * 0.1) for i, d in enumerate(days)], self.dir / BY_ID['btc'].csv_path.name, 'USD')
        write_csv([(d, 100 + i * 0.1) for i, d in enumerate(days[:80])], self.dir / BY_ID['qqq'].csv_path.name, 'USD')
        with mock.patch.object(daily_report, 'TECH_FIGURES_IN_BRIEF', True):
            text = self.text(stock_dir=self.dir, events_path=events)
        self.assertNotIn('not shown in this brief', text)
        self.assertIn('historical, not a forecast', text)
        btc = [l for l in text.splitlines() if l.startswith('- Bitcoin')][0]
        self.assertIn('5 days: 100% (n=10', btc)
        self.assertIn('95% CI', btc)
        self.assertIn('20 days', btc)
        self.assertIn('range', btc)   # review round 18: range and baseline, as every probability shows
        self.assertIn('normal periods', btc)
        self.assertIn('too few comparable events', [l for l in text.splitlines() if 'Nasdaq' in l][0])
        self.assertIn('no price file yet', [l for l in text.splitlines() if 'ybersecurity' in l][0])

    def test_default_price_paths_are_the_tiingo_stock_files(self):
        # Regression: the figures once looked for btc.csv beside the EIA series.
        seen = []
        with mock.patch.object(daily_report, 'TECH_FIGURES_IN_BRIEF', True), \
                mock.patch.object(Path, 'exists', lambda p: seen.append(p) or False):
            daily_report.tech_figure_lines(self.TODAY)
        self.assertEqual([p for p in seen], [BY_ID[a].csv_path for a in ('btc', 'cyber', 'qqq')])
        self.assertTrue(all(p.parent.name == 'stocks' for p in seen))

    def test_build_includes_section_after_ceo(self):
        text = build(self.TODAY, self.dir, EVENTS, self.dir / 'latest.json', tech_news_path=self.news)
        self.assertLess(text.index('## CEO exits'), text.index('## Tech and security'))
        self.assertLess(text.index('## Tech and security'), text.index('## Headlines (GDELT)'))

    def test_radar_tech_switch_and_future_headline(self):
        future = dict(self.art('Future ransomware', 1), seendate='20261214T000000Z')
        self.write([self.art('Zero-day <b> {{x}}', 22), future],
                   fetched='2026-12-13T23:30:00+00:00')
        events = self.dir / 'events.csv'
        events.write_text(
            'event_id,date_public,title,category,region,episode,source_url,source_checked,notes\n'
            'e1,2020-01-01,Event,tech-shock,vulnerability,ep1,https://example.com/x,yes,test\n',
            encoding='utf-8')
        (self.dir / BY_ID['tech'].csv_path.name).write_text('date,value\n2020-01-01,100\n')
        args = (self.TODAY, [], self.dir / 'candidates.csv', self.dir / 'ceo.json', self.news)
        with mock.patch.object(daily_report, 'TECH_FIGURES_IN_BRIEF', False), \
                mock.patch.object(daily_report, 'load_closes', side_effect=AssertionError('prices read')):
            hidden = '\n'.join(daily_report.radar_lines(*args, stock_dir=self.dir, tech_events_path=events))
        self.assertIn('1 tech and security headlines; base rates are not shown', hidden)
        self.assertNotIn('Zero-day', hidden)
        with mock.patch.object(daily_report, 'TECH_FIGURES_IN_BRIEF', True):
            visible = '\n'.join(daily_report.radar_lines(*args, stock_dir=self.dir, tech_events_path=events))
        self.assertIn('Zero-day &lt;b&gt;', visible)
        self.assertIn('Technology (XLK)', visible)
        self.assertNotIn('Future ransomware', visible)
        self.assertNotIn('base rates are not shown', visible)

    def test_radar_ceo_headlines_and_filings(self):
        ceo_news = self.dir / 'ceo.json'
        ceo_news.write_text(json.dumps({
            'fetched_at': '2026-12-13T23:30:00Z',
            'articles': [self.art('Tesla CEO resigns', 23),
                         dict(self.art('Apple CEO resigns', 23), seendate='20261214T000000Z')]}))
        filings = [dict(company=company, ticker=ticker, filing_date=day,
                        url=f'https://www.sec.gov/Archives/edgar/data/{ticker}', mentions_ceo=hit)
                   for company, ticker, day, hit in [
                       ('Boeing', 'BA', '2026-12-12', True),
                       ('Future filing', 'F', '2026-12-14', True),
                       ('Other officer', 'MS', '2026-12-13', False)]]
        (self.dir / 'sec_8k.json').write_text(json.dumps({
            'fetched_at': '2026-12-13T23:30:00Z', 'filings': filings}))
        text = '\n'.join(daily_report.radar_lines(
            self.TODAY, [], self.dir / 'candidates.csv', ceo_news, self.news, stock_dir=self.dir))
        self.assertIn('**CEO exits**', text)
        self.assertIn('Tesla CEO resigns', text)
        self.assertIn('Boeing, 8-K filed 2026-12-12', text)
        self.assertNotIn('Apple CEO resigns', text)
        self.assertNotIn('Future filing', text)
        self.assertNotIn('Other officer', text)



class TrackRecordTest(unittest.TestCase):
    """PLAN 7c: one track-record line per asset block, ordered by status."""
    TODAY = date(2026, 3, 20)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        days = weekdays(date(1987, 5, 20), 10200)
        for asset_id in ('brent', 'wti', 'henry_hub', 'usd_nok'):
            write_csv([(d, 50 + i * 0.001) for i, d in enumerate(days)],
                      self.dir / f'{asset_id}.csv', BY_ID[asset_id].unit)
        self.news = self.dir / 'news.json'
        self.card = self.dir / 'scorecard.json'

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def cell(asset, horizon, status, n=13, live_status='too few', live_paired_n=0,
             event_list='mideast-conflict'):
        return dict(category='mideast-conflict', event_list=event_list, asset_id=asset,
                    horizon=horizon, n=n, status=status, live_n=live_paired_n,
                    live_paired_n=live_paired_n, live_status=live_status)

    def write(self, statuses, **extra):
        cells = [self.cell(a, h, s, **extra.get(a, {})) for a, s in statuses.items()
                 for h in (5, 20, 60)]
        self.card.write_text(json.dumps(cells))

    def brief(self):
        return build(self.TODAY, self.dir, EVENTS, self.news, scorecard_path=self.card)

    def order(self, text):
        section = text.split('2026 Iran war begins', 1)[1].split('\n## ', 1)[0]
        labels = [BY_ID[a].label for a in ('brent', 'wti', 'henry_hub', 'usd_nok')]
        return sorted(labels, key=lambda label: section.index(f'**{label}**'))

    def test_ceo_comparison_includes_both_observed_ranges(self):
        study = mock.Mock()
        study.aggregates.horizons = {20: (summarize([-.05, .02] * 5),)}
        study.aggregates.first_day = (summarize([.01] * 10),)
        study.aggregates.recovery = {60: (ceo_exit.summarize_flags([True, False] * 5),)}
        line = daily_report._ceo_comparison(study)
        self.assertIn('range -5.0% to +2.0% relative to SPY', line)
        self.assertIn('observed range: no to yes', line)
        self.assertEqual(line.count('95% CI'), 2)

    def test_ceo_track_record_follows_base_rate(self):
        (self.dir / 'ceo.json').write_text(json.dumps({
            'fetched_at': '2026-03-20T06:00:00+00:00',
            'articles': [dict(title='Tesla CEO resigns', url='https://a.example/t',
                              domain='a.example', seendate='20260320T060000Z')]}))
        for ticker in ('SPY', 'MCD'):
            (self.dir / f'{ticker}.csv').write_text('date,value\n2004-04-19,100\n2004-04-20,101\n')
        cell = self.cell('vs-spy', 20, 'beat the baseline', event_list='ceo-exit')
        for content, expected in [
                (None, 'Track record not available today.'),
                ('{', 'Track record not available today.'),
                ('[]', 'Track record: 20 days: not scored yet.'),
                (json.dumps([cell]), 'Track record: 20 days: beat the baseline in the backtest (13 cases).')]:
            with self.subTest(content=content):
                if content is not None:
                    self.card.write_text(content)
                text = build(self.TODAY, self.dir, EVENTS, self.news, stock_dir=self.dir,
                             scorecard_path=self.card)
                section = text.split('## CEO exits', 1)[1].split('## ', 1)[0]
                paragraphs = section.strip().split('\n\n')
                self.assertTrue(paragraphs[-2].startswith('After comparable sudden CEO exits:'))
                self.assertEqual(paragraphs[-1], expected)

    def test_the_four_lines(self):
        self.write({'brent': 'beat the baseline', 'wti': 'no better than the baseline',
                    'henry_hub': 'worse than the baseline', 'usd_nok': 'too few'},
                   henry_hub={'n': 14}, usd_nok={'n': 5})
        text = self.brief()
        self.assertIn('Track record: 5 days: beat the baseline in the backtest (13 cases); '
                      '20 days: beat the baseline in the backtest (13 cases); '
                      '60 days: beat the baseline in the backtest (13 cases).', text)
        self.assertIn('5 days: no better than the baseline in the backtest (13 cases)', text)
        self.assertIn('5 days: worse than the baseline in the backtest (14 cases)', text)
        self.assertIn('5 days: too few cases to judge (5)', text)
        self.assertNotIn('Track record not available today.', text)
        self.assertIn('\n\nTrack record:', text)  # its own paragraph, not part of a bullet

    def test_ordering_beat_no_better_too_few_worse(self):
        self.write({'brent': 'worse than the baseline', 'wti': 'too few',
                    'henry_hub': 'no better than the baseline', 'usd_nok': 'beat the baseline'})
        self.assertEqual(self.order(self.brief()),
                         [BY_ID[a].label for a in ('usd_nok', 'henry_hub', 'wti', 'brent')])

    def test_ties_keep_todays_order(self):
        self.write({a: 'no better than the baseline'
                    for a in ('brent', 'wti', 'henry_hub', 'usd_nok')})
        self.assertEqual(self.order(self.brief()),
                         [BY_ID[a].label for a in ('brent', 'wti', 'henry_hub', 'usd_nok')])

    def test_live_overrides_backtest_at_eight(self):
        self.write({'brent': 'no better than the baseline', 'wti': 'no better than the baseline',
                    'henry_hub': 'no better than the baseline', 'usd_nok': 'no better than the baseline'},
                   brent={'live_status': 'beat the baseline', 'live_paired_n': 8},
                   wti={'live_status': 'too few', 'live_paired_n': 7})
        text = self.brief()
        self.assertIn('5 days: beat the baseline live (8 cases)', text)
        wti = text.split('**WTI**', 1)[1].split('\n**', 1)[0]
        self.assertIn('no better than the baseline in the backtest (13 cases)', wti)
        self.assertNotIn('live (', wti)
        self.assertEqual(self.order(text)[0], 'Brent')

    def test_missing_or_broken_file(self):
        before = None
        for content in (None, '{not json', '{"a": 1}', '[{"event_list": "mideast-conflict"}]',
                        json.dumps([self.cell('brent', 5, 'great')])):
            if content is not None:
                self.card.write_text(content)
            text = self.brief()
            self.assertIn('Track record not available today.', text, content)
            self.assertNotIn('Track record:', text)
            self.assertIn('95% CI', text)
            body = text.replace('Track record not available today.\n\n', '')
            if before is None:
                before = body
            self.assertEqual(body, before)  # figures and order unchanged

    def test_figures_do_not_change(self):
        no_card = build(self.TODAY, self.dir, EVENTS, self.news,
                        scorecard_path=self.dir / 'missing.json')
        self.write({'brent': 'worse than the baseline', 'wti': 'beat the baseline',
                    'henry_hub': 'too few', 'usd_nok': 'no better than the baseline'})
        with_card = self.brief()
        figures = lambda t: sorted(l for l in t.splitlines() if l.startswith('- '))
        self.assertEqual(figures(no_card), figures(with_card))

    def test_other_lists_and_missing_cells(self):
        cells = [self.cell('brent', 5, 'beat the baseline', event_list='mideast-conflict-ucdp')]
        self.card.write_text(json.dumps(cells))
        text = self.brief()
        self.assertIn('Track record: 5 days: not scored yet; 20 days: not scored yet; '
                      '60 days: not scored yet.', text)

    def test_round22_live_too_few_keeps_backtest(self):
        self.write({a: 'beat the baseline' for a in ('brent', 'wti', 'henry_hub', 'usd_nok')},
                   brent={'live_status': 'too few', 'live_paired_n': 8})
        brent = self.brief().split('**Brent**', 1)[1].split('\n**', 1)[0]
        self.assertIn('5 days: beat the baseline in the backtest (13 cases)', brent)

    def test_round22_non_integer_horizon_is_broken(self):
        for horizon in (5.7, '5', True):
            cell = self.cell('brent', 5, 'beat the baseline')
            cell['horizon'] = horizon
            self.card.write_text(json.dumps([cell]))
            self.assertIn('Track record not available today.', self.brief(), horizon)


if __name__ == '__main__':
    unittest.main()
