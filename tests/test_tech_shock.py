import contextlib
import io
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from scripts import event_study
from src.huginn_muninn import category_report
from src.huginn_muninn.assets import CATEGORY_ASSETS, CATEGORY_EVENTS, ROOT
from src.huginn_muninn.catalog import load_catalog
from src.huginn_muninn.study import Event, run_study, Close

HEADER = 'event_id,date_public,title,category,region,episode,source_url,source_checked,notes\n'


def write_catalog(path, rows):
    lines = [HEADER]
    for i, (day, title, kind, src) in enumerate(rows):
        lines.append(f'ts-{i},{day},"{title}",tech-shock,{kind},ep-{i},{src},no,\n')
    Path(path).write_text(''.join(lines), encoding='utf-8')


def write_prices(path, start=date(2019, 1, 1), days=900):
    rows, d, v = ['date,close\n'], start, 100.0
    for _ in range(days):
        if d.weekday() < 5:
            v *= 1.001 if d.day % 3 else 0.998
            rows.append(f'{d.isoformat()},{v:.4f}\n')
        d += timedelta(days=1)
    Path(path).write_text(''.join(rows), encoding='utf-8')


def run_main(args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = event_study.main(args)
    return code, out.getvalue()


def sample_rows(n):
    base = date(2020, 1, 6)
    kinds = ['cyberattack', 'outage', 'quantum']
    return [((base + timedelta(days=30 * i)).isoformat(), f'Case {i}', kinds[i % 3],
             'https://example.com/a') for i in range(n)]


class TechShockTests(unittest.TestCase):
    def test_config(self):
        self.assertEqual(CATEGORY_ASSETS['tech-shock'], ('btc', 'cyber', 'tech', 'qqq', 'spy'))
        self.assertEqual(CATEGORY_EVENTS['tech-shock'], ROOT / 'data/events/tech-shock.csv')
        self.assertEqual(CATEGORY_EVENTS['mideast-conflict'], ROOT / 'data/events/mideast-conflict.csv')

    def _catalog(self, rows):
        d = tempfile.mkdtemp()
        p = Path(d) / 'c.csv'
        write_catalog(p, rows)
        return load_catalog(p)

    def _results(self, catalog):
        d = Path(tempfile.mkdtemp())
        write_prices(d / 'x.csv')
        from src.huginn_muninn.prices import load_closes
        closes = load_closes(d / 'x.csv')
        return run_study([e.to_event() for e in catalog], closes), closes

    def test_renderer_escapes(self):
        rows = [('2020-01-06', '<script>alert(1)</script> {{ x }} |', 'cyberattack',
                 'https://example.com/x)<img>'),
                ('2020-02-06', 'ok', 'outage', 'https://example.com/a b"<')]
        catalog = self._catalog(rows)
        results, _ = self._results(catalog)
        text = category_report.render_markdown('T <b>', catalog, [('QQQ', results, '2021-01-01')],
                                               'rule <i>', date(2026, 12, 13), '2021-01-01')
        self.assertNotIn('<script>', text)
        self.assertNotIn('<b>', text)
        self.assertNotIn('<i>', text)
        self.assertNotIn('{{', text)
        self.assertNotIn('<img>', text)
        self.assertNotIn('"<', text)
        self.assertIn('Historical base rates, not a forecast or advice', text)
        self.assertIn('data/events/README.md', text)

    def test_too_few_has_no_percentage(self):
        catalog = self._catalog(sample_rows(5))
        results, _ = self._results(catalog)
        text = category_report.render_markdown('T', catalog, [('QQQ', results, None)], 'r')
        row = [l for l in text.splitlines() if l.startswith('| 5 trading days')][0]
        self.assertIn('too few', row)
        self.assertEqual(row.split('|')[3].strip(), 'too few')
        self.assertNotIn('%', row.split('|')[3] + row.split('|')[4])

    def test_enough_cases_show_percentage_and_missing_listed(self):
        catalog = self._catalog(sample_rows(12))
        results, _ = self._results(catalog)
        text = category_report.render_markdown('T', catalog, [('QQQ', results, None), ('Bitcoin', None, None)], 'r')
        row = [l for l in text.splitlines() if l.startswith('| 5 trading days')][0]
        self.assertIn('%', row.split('|')[3])
        self.assertIn('## No price file yet', text)
        self.assertIn('- Bitcoin', text)

    def test_per_kind_counts(self):
        catalog = self._catalog(sample_rows(7))  # cyberattack 3, outage 2, quantum 2
        text = category_report.render_markdown('T', catalog, [], 'r')
        self.assertIn('| cyberattack | 3 |', text)
        self.assertIn('| outage | 2 |', text)
        self.assertIn('| quantum | 2 |', text)

    def test_script_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            write_catalog(d / 'c.csv', sample_rows(12) + [('2018-01-02', 'Early case', 'ai', 'https://example.com/e')])
            (d / 'prices').mkdir()
            write_prices(d / 'prices' / 'spy.csv')
            write_prices(d / 'prices' / 'qqq.csv')
            code, out = run_main(['--category', 'tech-shock', '--events', str(d / 'c.csv'),
                                  '--prices-dir', str(d / 'prices'), '--write-report',
                                  '--reports-dir', str(d / 'reports')])
            self.assertEqual(code, 0)
            text = (d / 'reports' / 'tech-shock.md').read_text(encoding='utf-8')
            self.assertIn('## S&amp;P 500', text)
            self.assertIn('## Nasdaq 100', text)
            self.assertIn('## No price file yet', text)
            self.assertIn('Bitcoin', text)
            self.assertIn('Early case', text)
            self.assertIn('| ai | 1 |', text)
            self.assertNotIn('100.', text.split('## Cases per kind')[0].split('Generated')[0])

    def test_no_prices_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            write_catalog(d / 'c.csv', sample_rows(10))
            (d / 'prices').mkdir()
            code, out = run_main(['--category', 'tech-shock', '--events', str(d / 'c.csv'),
                                  '--prices-dir', str(d / 'prices'), '--write-report',
                                  '--reports-dir', str(d / 'reports')])
            self.assertEqual(code, 0)
            self.assertIn('Nothing written', out)
            self.assertFalse((d / 'reports').exists())

    def test_mideast_default_events_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'p').mkdir()
            code, out = run_main(['--prices-dir', str(Path(d) / 'p')])
            self.assertEqual(code, 0)
            n = len(load_catalog(ROOT / 'data/events/mideast-conflict.csv'))
            self.assertIn(f'({n} in catalog)', out)


class TechShockKindTests(unittest.TestCase):
    def test_kind_with_eight_cases_gets_its_own_table(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            base = date(2020, 1, 6)
            rows = [((base + timedelta(days=30 * i)).isoformat(), f'Case {i}',
                     'cyberattack' if i < 8 else 'outage', 'https://example.com/a') for i in range(11)]
            write_catalog(d / 'c.csv', rows)
            (d / 'prices').mkdir()
            write_prices(d / 'prices' / 'spy.csv')
            code, _ = run_main(['--category', 'tech-shock', '--events', str(d / 'c.csv'),
                                '--prices-dir', str(d / 'prices'), '--write-report',
                                '--reports-dir', str(d / 'reports')])
            self.assertEqual(code, 0)
            text = (d / 'reports' / 'tech-shock.md').read_text(encoding='utf-8')
            self.assertIn('S&amp;P 500: cyberattack cases only', text)
            self.assertNotIn('outage cases only', text)



class ReviewRound17Test(unittest.TestCase):
    def assert_refused(self, args):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            event_study.main(args)
        self.assertEqual(caught.exception.code, 2)
        return err.getvalue()

    def test_variant_runs_cannot_overwrite_the_report(self):
        for extra in (['--entry', 'before_news'], ['--era', '2020-01-01:2026-12-31'],
                      ['--all-events'], ['--assets', 'btc']):
            with self.subTest(extra=extra):
                self.assertIn('published report',
                              self.assert_refused(['--category', 'tech-shock', '--write-report'] + extra))

    def test_mideast_write_report_is_refused(self):
        self.assertIn('ceo-exit and tech-shock only', self.assert_refused(['--write-report']))

    def test_ceo_exit_gets_reports_dir_and_events(self):
        seen = {}
        original = event_study.run_ceo_exit
        event_study.run_ceo_exit = lambda *a, **k: seen.update(k) or 0
        try:
            event_study.main(['--category', 'ceo-exit', '--write-report',
                              '--reports-dir', 'X', '--events', 'E.csv'])
        finally:
            event_study.run_ceo_exit = original
        self.assertEqual(seen, {'events_path': Path('E.csv'), 'reports_dir': Path('X')})

    def test_catalog_crypto_thefts_are_over_the_line(self):
        ids = {e.event_id for e in load_catalog(CATEGORY_EVENTS['tech-shock'], category='tech-shock')}
        self.assertNotIn('ts-2016-bitfinex', ids)


if __name__ == '__main__':
    unittest.main()
