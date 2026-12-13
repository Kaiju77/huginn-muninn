import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import build_crypto_hacks as build, daily_report, event_study
from src.huginn_muninn import crypto_hacks as hacks
from src.huginn_muninn.catalog import COLUMNS, load_catalog
from src.huginn_muninn.ingest.client import TransportResponse
from src.huginn_muninn.study import Close

START = date(2020, 1, 1)
TODAY = date(2022, 1, 1)


def row(offset=0, name='Exchange', amount=100_000_000):
    return dict(date=1577836800 + offset * 86400, name=name, amount=amount)


def response(data, status=200):
    return TransportResponse(status, json.dumps(data).encode(), 'fixture')


class RuleTests(unittest.TestCase):
    def test_boundary_and_bad_rows(self):
        rows = [row(), row(amount=100_000_000.5), row(amount=99_999_999), row(amount=None),
                row(amount='150000000'), row(1), row(name='LuBian'), row(name=' \t'),
                row(name=None), None, dict(row(), date='0'), dict(row(), date=True),
                dict(row(), date=10**50), dict(row(), date=1577836800 + 86399)]
        cases, skipped = hacks.parse_rows(rows, START)
        self.assertEqual(skipped, len(rows) - 3)
        self.assertEqual([c.amount for c in cases], [100_000_000, 100_000_000, 100_000_000.5])
        self.assertTrue(all(c.day == START for c in cases))

    def test_episodes_use_first_day_inclusive(self):
        cases, _ = hacks.parse_rows([row(31), row(30), row()], TODAY)
        a, b, c = hacks.to_catalog_rows(cases)
        self.assertEqual(a['episode'], 'dl-2020-01-01-exchange')
        self.assertEqual(b['episode'], a['event_id'])
        self.assertEqual(c['episode'], c['event_id'])
        self.assertNotEqual(c['episode'], a['episode'])

    def test_slug_collisions_and_field_limits(self):
        names = ['A!', 'A', 'A-2', 'x' * 90, 'x' * 91, '!!!']
        cases, _ = hacks.parse_rows([row(name=n) for n in names], TODAY)
        rows = hacks.to_catalog_rows(cases)
        ids = {r['event_id'] for r in rows}
        self.assertEqual(len(ids), len(names))
        self.assertIn('dl-2020-01-01-a-2', ids)
        for r in rows:
            self.assertRegex(r['event_id'], r'^dl-2020-01-01-[a-z0-9-]{1,40}$')
            self.assertLessEqual(len(r['title'].split(':')[0]), 80)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / 'rule.csv'
        self.report = self.root / 'comparison.md'
        self.hand = self.root / 'hand.csv'
        self.prices = self.root / 'btcusd.csv'
        self.hand.write_text(','.join(COLUMNS) + '\n'
                             'h,2020-01-08,Seven,tech-shock,crypto-hack,h,https://example.org,no,\n'
                             'j,2020-02-18,Eight,tech-shock,crypto-hack,j,https://example.org,no,\n'
                             'k,2020-04-01,Other,tech-shock,outage,k,https://example.org,no,\n',
                             encoding='utf-8')
        self.rows = [row(i * 40) for i in range(10)]

    def refresh(self, *responses):
        transport, sleep = Mock(side_effect=responses), Mock()
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            code = build.main(['--today', TODAY.isoformat()], out=self.out, report=self.report,
                              hand=self.hand, prices=self.prices, transport=transport, sleep=sleep)
        self.assertEqual(code, 0)
        self.assertNotIn('private', log.getvalue())
        return transport, sleep

    def test_failures_keep_old_catalog(self):
        self.out.write_bytes(b'old')
        for failure in [OSError('private'), response({'private': []}), response(self.rows[:9]),
                        response([], 302), TransportResponse(200, b'invalid', 'fixture'),
                        TransportResponse(200, b' ' * build.LIMIT + b'[]', 'fixture')]:
            with self.subTest(failure=type(failure)):
                transport, sleep = self.refresh(failure)
                self.assertEqual(transport.call_count, 1)
                sleep.assert_not_called()
                self.assertEqual(self.out.read_bytes(), b'old')
                self.assertFalse(self.report.exists())

    def test_one_retry_then_failure(self):
        self.out.write_bytes(b'old')
        transport, sleep = self.refresh(response([], 599), response([], 500))
        sleep.assert_called_once_with(5)
        self.assertEqual(transport.call_count, 2)
        self.assertEqual(self.out.read_bytes(), b'old')

    def test_retry_success_and_untrusted_text(self):
        self.rows[1].update(name='A\n\x00<script>{{private}}|[link]', classification='C\r',
                            technique='X\x7f', targetType='t' * 200, source='https://bad.example')
        transport, sleep = self.refresh(response([], 429), response(self.rows))
        sleep.assert_called_once_with(5)
        request = transport.call_args.args[0]
        self.assertEqual((request.url, request.timeout), ('https://api.llama.fi/hacks', 15))
        self.assertEqual(transport.call_args.kwargs['max_bytes'], 5_000_000)
        events = load_catalog(self.out)
        self.assertEqual(len(events), 10)
        event = events[1]
        self.assertEqual(event.source_url, 'https://defillama.com/hacks')
        self.assertFalse(event.source_checked)
        self.assertTrue(event.title.startswith('A<script>'))
        self.assertTrue(event.notes.startswith('DeFiLlama: C; X; t'))
        self.assertEqual(len(event.notes), 160)
        text = self.report.read_text(encoding='utf-8')
        for unsafe in ('<script>', '{{', '[link]', '\x00', 'bad.example'):
            self.assertNotIn(unsafe, text)
        self.assertIn('&lt;script&gt;', text)
        self.assertIn('LuBian', text)
        self.assertIn('August 2025', text)

    def test_hand_fallback_and_replacement(self):
        self.assertEqual(hacks.tech_shock_catalog(self.hand, self.out), load_catalog(self.hand))
        self.refresh(response(self.rows))
        catalog = hacks.tech_shock_catalog(self.hand, self.out)
        self.assertEqual([e.event_id for e in catalog if not e.event_id.startswith('dl-')], ['k'])
        self.assertEqual(len(catalog), 11)

    def test_comparison_includes_seven_days_but_excludes_eight(self):
        self.refresh(response(self.rows))
        text = self.report.read_text(encoding='utf-8')
        self.assertIn('10 episodes, 1 matched, 9 unmatched', text)
        self.assertIn('2 episodes, 1 matched, 1 unmatched', text)
        self.assertIn('2020-02-18 Eight', text)
        self.assertNotIn('Seven', text)
        self.assertNotIn('Other', text)
        self.assertIn('No Bitcoin price file yet', text)

    def test_bitcoin_comparison_and_small_sample(self):
        self.refresh(response(self.rows))
        closes = [Close(START + timedelta(days=i), 100 + i) for i in range(500)]
        text = hacks.comparison_markdown(load_catalog(self.out), load_catalog(self.hand), closes)
        for h in (5, 20):
            self.assertIn(f'{h} days: 100% (n=10, 95% CI', text)
            self.assertIn(f'{h} days: too few comparable events (n=2)', text)
        self.assertEqual(text.count('normal periods'), 2)
        self.assertEqual(text.count('range'), 2)

    def test_study_and_brief_defaults_and_overrides(self):
        self.refresh(response(self.rows))
        self.prices.write_text('date,close\n' + ''.join(
            f'{START + timedelta(days=i)},{100 + i}\n' for i in range(500)), encoding='utf-8')
        catalog = hacks.tech_shock_catalog(self.hand, self.out)
        args = ['--category', 'tech-shock', '--write-report', '--prices-dir', str(self.root),
                '--reports-dir', str(self.root)]
        with patch.object(hacks, 'tech_shock_catalog', return_value=catalog) as combined, \
                redirect_stdout(io.StringIO()):
            self.assertEqual(event_study.main(args), 0)
            text = (self.root / 'tech-shock.md').read_text(encoding='utf-8')
            self.assertIn('DeFiLlama', text)
            self.assertIn('10 episodes', text)
            self.assertIn('n=11', daily_report.tech_figure_lines(TODAY, self.root)[0])
            self.assertEqual(event_study.main(args + ['--events', str(self.hand)]), 0)
            self.assertIn('n=3', daily_report.tech_figure_lines(TODAY, self.root, self.hand)[0])
            self.assertEqual(combined.call_count, 2)
