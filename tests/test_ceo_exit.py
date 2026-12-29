import contextlib
import io
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from scripts import build_site, event_study, fetch_news, fetch_stock_prices
from scripts.daily_report import build as build_brief, ceo_lines
from src.huginn_muninn import ceo_exit, report
from src.huginn_muninn.assets import MARKET_ASSETS
from src.huginn_muninn.catalog import CatalogEvent, load_catalog
from src.huginn_muninn.ingest import tiingo
from src.huginn_muninn.ingest.client import ALLOWLIST, FetchRequest, TransportResponse
from src.huginn_muninn.study import Close

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / 'data' / 'events' / 'ceo-exit.csv'
KEY = 'sekret-key-123'


def weekdays(start, count):
    out, d = [], start
    while len(out) < count:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def closes(values, start=date(2020, 1, 1)):
    return [Close(d, float(v)) for d, v in zip(weekdays(start, len(values)), values)]


def event(day, ticker='AAA', n=1, reason='fired', title='Test exit'):
    return CatalogEvent(f'ce-{ticker}-{n}', day, title, 'ceo-exit', 'Tech', f'ep-{ticker}-{n}',
                        'https://example.com/x', True, '', ticker, reason)


class WalkForwardTest(unittest.TestCase):
    def setUp(self):
        # Eight earlier exits, one after the other (review round 41: overlapping ones count once).
        self.spy = closes([100] * 242)
        self.prices = {'SPY': self.spy}
        self.events = []
        for k, ticker in enumerate('ABCDEFGH'):
            self.events.append(event(self.spy[20 * k].on, ticker))
            self.prices[ticker] = closes([100] * (20 * k + 20) + [110])
        # Two completed windows (+10%, then down). The next ends on the news.
        self.prices['AAA'] = closes([100] * 20 + [110] * 20 + [100] * 20
                                    + [120] * 20 + [132, 130] + [140] * 20, self.spy[140].on)
        self.events += [event(self.spy[200].on), event(self.spy[221].on, n=2)]

    def test_cross_stock_history_and_pre_news_baseline(self):
        self.events.append(self.events[0]._replace(event_id='followup'))
        first, second = ceo_exit.walk_forward_vs_spy(reversed(self.events), self.prices)
        self.assertEqual((first.n, second.n), (8, 9))
        self.assertEqual((first.p_event, second.p_event), (1, 1))
        # Two pre-news windows are too few for a baseline (review round 23).
        self.assertIsNone(first.p_baseline)
        self.assertTrue(first.rose and second.rose)
        self.assertAlmostEqual(first.change, .1)

    def test_eight_outcomes_must_close_strictly_before_news(self):
        early = self.events[:8]
        target = self.events[8]
        self.assertEqual(ceo_exit.walk_forward_vs_spy(early[:7] + [target], self.prices), [])
        same_day = target._replace(date_public=self.spy[160].on)
        self.assertEqual(ceo_exit.walk_forward_vs_spy(early + [same_day], self.prices), [])

    def test_overlapping_exits_are_not_eight_examples(self):
        for ticker in 'ABCDEFGH':
            self.prices[ticker] = self.prices['A']
        crowded = [e._replace(date_public=self.spy[0].on) for e in self.events[:8]] + self.events[8:]
        self.assertEqual(ceo_exit.walk_forward_vs_spy(crowded, self.prices), [])

    def test_future_spy_move_changes_only_the_outcome(self):
        before = ceo_exit.walk_forward_vs_spy(self.events, self.prices)
        self.spy[241] = self.spy[241]._replace(value=150)
        after = ceo_exit.walk_forward_vs_spy(self.events, self.prices)
        self.assertEqual(before[0], after[0])
        self.assertEqual(before[1][:5], after[1][:5])
        self.assertFalse(after[1].rose)

    def test_baseline_counts_whole_pre_news_windows_and_needs_eight(self):
        spy = {c.on: c.value for c in self.spy}
        aaa = self.prices['AAA']
        news = self.spy[200].on
        self.assertEqual(ceo_exit._baseline_vs_spy(aaa, spy, news, 20, min_n=2), .5)
        self.assertIsNone(ceo_exit._baseline_vs_spy(aaa, spy, news, 20))
        long = closes([100 + (i // 20) % 2 * 10 for i in range(200)])
        long_spy = {c.on: 100 for c in long}
        self.assertEqual(ceo_exit._baseline_vs_spy(long, long_spy, long[-1].on, 20), 5 / 9)

    def test_invalid_baseline_windows_leave_prediction_unpaired(self):
        self.prices['AAA'][0] = self.prices['AAA'][0]._replace(value=0)
        self.spy.pop(180)
        first, _ = ceo_exit.walk_forward_vs_spy(self.events, self.prices)
        self.assertIsNone(first.p_baseline)


class CatalogTest(unittest.TestCase):
    def test_real_catalog_is_valid(self):
        events = ceo_exit.load_ceo_catalog(CATALOG)
        self.assertGreaterEqual(len(events), 20)
        self.assertLessEqual(len(events), 40)
        for e in events:
            self.assertIn(e.reason, ceo_exit.REASONS)
            self.assertTrue(e.ticker)
            self.assertTrue(e.source_url.startswith('https://'))
            self.assertTrue(e.source_checked)
            self.assertGreaterEqual(e.date_public, date(2000, 1, 1))
        self.assertIn('NVDA', {e.ticker for e in events})
        self.assertEqual(len({e.episode for e in events}), len(events))

    def test_tickers_include_benchmark_once_sorted(self):
        events = [event(date(2020, 1, 1), 'ZZZ'), event(date(2020, 2, 1), 'AAA'),
                  event(date(2020, 3, 1), 'AAA', 2)]
        self.assertEqual(ceo_exit.tickers(events), ['AAA', 'SPY', 'ZZZ'])

    def test_conflict_catalog_still_loads_without_ticker_columns(self):
        rows = load_catalog(ROOT / 'data' / 'events' / 'mideast-conflict.csv')
        self.assertEqual(rows[0].ticker, '')

    def test_unknown_reason_or_missing_ticker_is_refused(self):
        header = 'event_id,date_public,title,category,region,episode,source_url,source_checked,notes,ticker,reason\n'
        for row in ('a,2020-01-02,T,ceo-exit,R,e,https://x.org,yes,,AAA,retired\n',
                    'a,2020-01-02,T,ceo-exit,R,e,https://x.org,yes,,,fired\n'):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'c.csv'
                path.write_text(header + row, encoding='utf-8')
                with self.assertRaises(ValueError):
                    ceo_exit.load_ceo_catalog(path)


class FiguresTest(unittest.TestCase):
    def setUp(self):
        self.days = weekdays(date(2020, 1, 1), 400)

    def make(self, stock_values, spy_values=None):
        spy_values = spy_values or [100.0] * len(stock_values)
        return closes(stock_values), closes(spy_values)

    def test_relative_return_is_stock_minus_spy(self):
        # news on day 10 (index 10); entry close 100; 5 days later 110 (+10%); SPY +4%
        stock = [100.0] * 10 + [100.0, 101, 102, 103, 104, 110] + [110.0] * 20
        spy = [100.0] * 10 + [100.0, 100, 100, 100, 100, 104] + [104.0] * 20
        s, m = self.make(stock, spy)
        case = ceo_exit.case_figures(event(self.days[10]).to_event(), s, m, 'AAA', 'fired')
        self.assertAlmostEqual(dict(case.relative)[5], 0.06, places=9)
        self.assertIsNone(dict(case.relative)[250])

    def test_first_day_uses_close_before_the_news_relative_to_spy(self):
        stock = [100.0] * 10 + [90.0] * 30
        spy = [100.0] * 10 + [98.0] * 30
        s, m = self.make(stock, spy)
        case = ceo_exit.case_figures(event(self.days[10]).to_event(), s, m, 'AAA', 'scandal')
        self.assertAlmostEqual(case.first_day, -0.10 - -0.02, places=9)
        self.assertEqual(case.entry_date, self.days[10])

    def test_drop_to_low_and_days_to_low(self):
        stock = [100.0] * 10 + [95.0, 90.0, 80.0, 85.0] + [90.0] * 70
        s, m = self.make(stock)
        case = ceo_exit.case_figures(event(self.days[10]).to_event(), s, m, 'AAA', 'fired')
        self.assertAlmostEqual(case.drop_to_low, -0.20, places=9)   # vs the close before the news (100)
        self.assertEqual(case.days_to_low, 2)

    def test_no_dip_means_zero_drop_and_no_days(self):
        stock = [100.0] * 10 + [105.0] * 80
        s, m = self.make(stock)
        case = ceo_exit.case_figures(event(self.days[10]).to_event(), s, m, 'AAA', 'fired')
        self.assertEqual(case.drop_to_low, 0.0)
        self.assertIsNone(case.days_to_low)
        self.assertEqual(dict(case.recovered), {20: None, 60: None})   # nothing to recover from

    def test_recovery_within_20_and_60_days(self):
        # dips on day 1, back at 100 on day 30 (after 20, within 60)
        stock = [100.0] * 10 + [90.0] * 29 + [100.0] * 60
        s, m = self.make(stock)
        case = ceo_exit.case_figures(event(self.days[10]).to_event(), s, m, 'AAA', 'fired')
        self.assertEqual(dict(case.recovered), {20: False, 60: True})

    def test_recovery_not_judged_without_enough_days(self):
        stock = [100.0] * 10 + [90.0] * 30
        s, m = self.make(stock)
        case = ceo_exit.case_figures(event(self.days[10]).to_event(), s, m, 'AAA', 'fired')
        self.assertEqual(dict(case.recovered)[60], None)
        self.assertEqual(dict(case.recovered)[20], False)
        self.assertIsNone(case.drop_to_low)   # fewer than 60 closes after the entry

    def test_no_look_ahead_later_prices_do_not_change_earlier_figures(self):
        base = [100.0] * 10 + [90.0, 92, 94, 96, 98, 99] + [100.0] * 100
        changed = base[:16 + 5] + [1.0] * (len(base) - 21)   # after day 10 + 10, prices change
        s1, m = self.make(base)
        s2, _ = self.make(changed)
        ev = event(self.days[10]).to_event()
        a = ceo_exit.case_figures(ev, s1, m, 'AAA', 'fired')
        b = ceo_exit.case_figures(ev, s2, m, 'AAA', 'fired')
        self.assertEqual(a.first_day, b.first_day)
        self.assertEqual(dict(a.relative)[5], dict(b.relative)[5])

    def test_news_after_the_last_close_has_no_figures(self):
        s, m = self.make([100.0] * 30)
        case = ceo_exit.case_figures(event(date(2021, 6, 1)).to_event(), s, m, 'AAA', 'fired')
        self.assertIsNone(case.entry_date)
        self.assertEqual(case.note, 'no close after the news')

    def test_weekend_news_enters_on_next_close(self):
        s, m = self.make([100.0] * 40)
        sunday = date(2020, 1, 19)
        case = ceo_exit.case_figures(event(sunday).to_event(), s, m, 'AAA', 'fired')
        self.assertEqual(case.entry_date, date(2020, 1, 20))


class StudyTest(unittest.TestCase):
    def build(self, n_events, long=True, apart=1):
        n = 700 if long else 40
        prices = {'SPY': closes([100.0 + i * 0.01 for i in range(n)])}
        events = []
        for k in range(n_events):
            ticker = f'T{k}'
            prices[ticker] = closes([100.0 + (i % 7) for i in range(n)])
            events.append(event(weekdays(date(2020, 1, 1), 600)[300 + k * apart], ticker, k + 1))
        return events, prices

    def test_too_few_cases_show_no_percentage(self):
        events, prices = self.build(7)
        study = ceo_exit.run_ceo_study(events, prices)
        for h, (s, b, excluded) in study.aggregates.horizons.items():
            self.assertTrue(s.too_few)
            self.assertIsNone(s.share)
        text = '\n'.join(ceo_exit.format_text(study))
        self.assertIn('too few cases (n=7', text)
        self.assertNotIn('%)', text.split('Baseline')[0])

    def test_eight_cases_give_share_ci_and_range(self):
        events, prices = self.build(8, apart=20)
        study = ceo_exit.run_ceo_study(events, prices)
        s = study.aggregates.horizons[20][0]
        self.assertEqual((s.n, s.groups), (8, 8))
        self.assertFalse(s.too_few)
        self.assertIsNotNone(s.ci_low)
        self.assertIsNotNone(s.low)

    def test_cases_without_enough_days_are_left_out_and_counted(self):
        events, prices = self.build(8, long=False)
        study = ceo_exit.run_ceo_study(events, prices)
        s, b, excluded = study.aggregates.horizons[250]
        self.assertEqual((s.n, excluded), (0, 8))
        self.assertEqual(len(study.cases), 8)

    def test_missing_prices_are_named_not_guessed(self):
        events, prices = self.build(2)
        del prices['T1']
        study = ceo_exit.run_ceo_study(events, prices)
        self.assertEqual(study.missing_prices, ('T1',))
        self.assertEqual(len(study.cases), 1)

    def test_missing_benchmark_gives_no_cases(self):
        events, prices = self.build(2)
        del prices['SPY']
        study = ceo_exit.run_ceo_study(events, prices)
        self.assertEqual(study.cases, ())
        self.assertIn('SPY', study.missing_prices)

    def test_baseline_skips_windows_that_overlap_the_event(self):
        spy = closes([100.0] * 700)
        stock = closes([100.0] * 700)
        entry = stock[300].on
        rel, drops, days, rec = ceo_exit.baseline_figures({'AAA': stock}, spy, {'AAA': [entry]})
        with_event = len(rel[5])
        rel2, *_ = ceo_exit.baseline_figures({'AAA': stock}, spy, {})
        self.assertLess(with_event, len(rel2[5]))

    def test_flags_summary_follows_the_too_few_rule(self):
        self.assertTrue(ceo_exit.summarize_flags([True] * 7).too_few)
        s = ceo_exit.summarize_flags([True] * 6 + [False] * 2)
        self.assertEqual((s.n, s.rises), (8, 6))
        self.assertAlmostEqual(s.share, 0.75)
        with self.assertRaises(ValueError):
            ceo_exit.summarize_flags([True] * 8, min_n=3)


class PublicationTest(unittest.TestCase):
    def test_report_escapes_titles_and_shows_no_raw_prices(self):
        events, prices = StudyTest().build(8)
        events[0] = events[0]._replace(title='Boss <script>alert(1)</script> {{ x }} [a](b)|')
        prices['T0'] = closes([123.456 + (i % 7) for i in range(700)])
        study = ceo_exit.run_ceo_study(events, prices)
        text = ceo_exit.render_markdown(study, events, date(2026, 12, 6))
        self.assertNotIn('<script>', text)
        self.assertNotIn('{{', text)
        self.assertNotIn('123.456', text)
        self.assertIn('not a forecast or advice', text)
        self.assertIn('&lt;script&gt;', text)

    def test_site_publishes_the_ceo_report_but_no_stock_files(self):
        # Kai, 2026-12-06: the CEO-exit report (computed figures only) goes on the site.
        self.assertIn('ceo-exit.md', [src for src, _, _ in build_site.PAGES])
        with tempfile.TemporaryDirectory() as tmp:
            reports = Path(tmp) / 'reports'
            reports.mkdir()
            (reports / 'ceo-exit.md').write_text('# CEO exits {{ x }}', encoding='utf-8')
            out = Path(tmp) / 'site'
            build_site.build(out, reports)
            page = (out / 'ceo-exit.md').read_text(encoding='utf-8')
            self.assertIn('{% raw %}', page)
            self.assertIn('CEO exits', page)
            names = [p.name for p in out.rglob('*') if p.is_file()]
            self.assertFalse(any(n.endswith('.csv') for n in names))

    def test_stock_price_files_are_gitignored(self):
        lines = (ROOT / '.gitignore').read_text(encoding='utf-8').splitlines()
        self.assertIn('data/prices/stocks/', lines)

    def test_event_study_writes_report_only_with_prices(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = event_study.run_ceo_exit(Path(tmp) / 'none', True, reports_dir=Path(tmp) / 'r')
            self.assertEqual(code, 0)
            self.assertIn('no stock prices yet', out.getvalue())
            self.assertFalse((Path(tmp) / 'r' / 'ceo-exit.md').exists())

    def test_event_study_writes_report_with_prices(self):
        events = ceo_exit.load_ceo_catalog(CATALOG)[:9]
        with tempfile.TemporaryDirectory() as tmp:
            prices_dir = Path(tmp) / 'stocks'
            rows = [(d.on, d.value) for d in closes([100 + (i % 5) for i in range(600)], date(2000, 1, 3))]
            for ticker in ceo_exit.tickers(events):
                tiingo.write_prices(rows, prices_dir / f'{ticker}.csv')
            cat = Path(tmp) / 'c.csv'
            cat.write_text(CATALOG.read_text(encoding='utf-8'), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                event_study.run_ceo_exit(prices_dir, True, events_path=cat, reports_dir=Path(tmp) / 'r',
                                         today=date(2026, 12, 6))
            text = (Path(tmp) / 'r' / 'ceo-exit.md').read_text(encoding='utf-8')
            self.assertIn('Historical base rates, not a forecast or advice', text)

    def test_report_rows_for_the_page(self):
        events, prices = StudyTest().build(8)
        study = ceo_exit.run_ceo_study(events, prices)
        rows = report.ceo_aggregate_rows(study)
        self.assertEqual(rows[0]['n'], 8)
        self.assertTrue(report.ceo_case_rows(study))


class TiingoTest(unittest.TestCase):
    def body(self, n=300, start=date(2020, 1, 1)):
        return json.dumps([{'date': d.isoformat() + 'T00:00:00.000Z', 'adjClose': 10 + i * 0.1,
                            'close': 999.0} for i, d in enumerate(weekdays(start, n))]).encode()

    def crypto_body(self):
        friday = date(2020, 10, 23)
        return json.dumps([{'ticker': 'BTCUSD', 'priceData': [
            {'date': (friday + timedelta(days=i)).isoformat() + 'T00:00:00.000Z',
             'close': 400 + i, 'adjClose': 999}
            for i in range(1, -297, -1)
        ]}]).encode()

    def test_host_is_on_the_allowlist_and_url_has_no_key(self):
        self.assertIn('api.tiingo.com', ALLOWLIST)
        url = tiingo.prices_url('NVDA')
        self.assertTrue(url.startswith('https://api.tiingo.com/tiingo/daily/nvda/prices?startDate='))
        self.assertNotIn('token', url.lower())
        self.assertEqual(dict(tiingo.auth_headers(KEY))['Authorization'], f'Token {KEY}')

    def test_parse_uses_adjusted_close(self):
        rows = tiingo.parse_prices(self.body(3))
        self.assertAlmostEqual(rows[0][1], 10.0)
        self.assertEqual(rows[0][0], date(2020, 1, 1))

    def test_parse_rejects_bad_bodies(self):
        for bad in (b'not json', b'{"detail": "Invalid token"}', b'[{"date": "2020-01-01"}]',
                    b'[{"date": "2020-01-01", "adjClose": -1}]',
                    b'[{"date": "2020-01-01", "adjClose": 1}, {"date": "2020-01-01", "adjClose": 2}]'):
            with self.assertRaises(tiingo.TiingoError):
                tiingo.parse_prices(bad)

    def test_live_get_refuses_other_hosts_and_http(self):
        for url in ('https://evil.example.com/x', 'http://api.tiingo.com/x'):
            with self.assertRaises(tiingo.TiingoError):
                tiingo.live_get(FetchRequest(url, 5, ()), transport=lambda r: self.fail('called'))

    def test_live_get_retries_then_gives_a_message_without_url_or_key(self):
        calls = []

        def transport(request):
            calls.append(request)
            return TransportResponse(429, b'slow down', 'live')

        request = FetchRequest(tiingo.prices_url('AAPL'), 5, tiingo.auth_headers(KEY))
        with self.assertRaises(tiingo.TiingoError) as ctx:
            tiingo.live_get(request, sleep=lambda s: None, transport=transport)
        self.assertEqual(len(calls), 3)
        self.assertNotIn(KEY, str(ctx.exception))
        self.assertNotIn('tiingo', str(ctx.exception).lower())

    def test_fetch_sends_the_key_only_in_the_header(self):
        seen = []

        def get(request):
            seen.append(request)
            return self.body()

        rows = tiingo.fetch_ticker('SPY', KEY, date(2026, 12, 6), get=get)
        self.assertEqual(len(rows), 300)
        self.assertNotIn(KEY, seen[0].url)
        self.assertIn(('Authorization', f'Token {KEY}'), seen[0].headers)

    def test_short_history_is_refused(self):
        with self.assertRaises(tiingo.TiingoError):
            tiingo.fetch_ticker('SPY', KEY, date(2026, 12, 6), get=lambda r: self.body(10))

    def test_fetch_crypto_uses_the_daily_endpoint_and_keeps_weekday_closes(self):
        urls = []

        def get(request):
            urls.append(request.url)
            self.assertNotIn(KEY, request.url)
            self.assertIn(('Authorization', f'Token {KEY}'), request.headers)
            return self.crypto_body() if len(urls) == 1 else b'[]'

        rows = tiingo.fetch_crypto('btcusd', KEY, date(2020, 12, 6),
                                   start='2010-01-01', get=get)
        self.assertEqual(len(rows), 213)
        self.assertEqual(rows[:4], [(date(2020, 1, day), price)
                                    for day, price in [(1, 104), (2, 105), (3, 106), (6, 109)]])
        self.assertTrue(all(day.weekday() < 5 for day, _ in rows))
        base = 'https://api.tiingo.com/tiingo/crypto/prices?tickers=btcusd&startDate='
        self.assertEqual(urls, [base + '2010-01-01&resampleFreq=1day',
                                base + '2020-10-25&resampleFreq=1day'])

    def test_crypto_fetches_later_pages_when_tiingo_caps_the_history(self):
        # 18 December 2026: one request stopped at 2023-09-08 (review round 24).
        today = date(2021, 6, 1)
        starts = []

        def get(request):
            start = request.url.split('startDate=')[1].split('&')[0]
            starts.append(start)
            first = date(2020, 1, 1) if start == '2010-01-01' else date.fromisoformat(start)
            days = [first + timedelta(days=i) for i in range(300)]
            return json.dumps([{'ticker': 'btcusd', 'priceData': [
                {'date': day.isoformat(), 'close': 100} for day in days if day <= today]}]).encode()

        rows = tiingo.fetch_crypto('btcusd', KEY, today, start='2010-01-01', get=get)
        self.assertEqual(starts, ['2010-01-01', '2020-10-27'])
        self.assertEqual(rows[0][0], date(2020, 1, 1))
        self.assertEqual(rows[-1][0], today)
        self.assertEqual(len({day for day, _ in rows}), len(rows))

    def test_crypto_stops_after_a_fixed_number_of_pages(self):
        calls = []

        def get(request):
            calls.append(request.url)
            first = date(2000, 1, 1) + timedelta(days=100 * (len(calls) - 1))
            return json.dumps([{'ticker': 'btcusd', 'priceData': [
                {'date': (first + timedelta(days=i)).isoformat(), 'close': 1}
                for i in range(100)]}]).encode()

        tiingo.fetch_crypto('btcusd', KEY, date(2026, 12, 1), get=get)
        self.assertEqual(len(calls), tiingo.CRYPTO_PAGES)

    def test_crypto_rejects_malformed_responses_without_echoing_them(self):
        row = {'date': '2020-01-01', 'close': 1}
        pair = {'ticker': 'btcusd', 'priceData': [row]}
        payloads = [
            {'error': KEY}, [], [None], [pair, pair], [{'priceData': [row]}],
            [{**pair, 'ticker': KEY}], [{**pair, 'priceData': row}],
        ]
        payloads += [[{**pair, 'priceData': bad_rows}] for bad_rows in (
            [None], [{}], [{'date': row['date']}], [{'close': 1}], [row, row],
        )]
        payloads += [[{**pair, 'priceData': [{**row, 'date': bad_date}]}]
                     for bad_date in (None, 123, '2020-02-31', '2020-01-01 garbage')]
        payloads += [[{**pair, 'priceData': [{**row, 'close': close}]}]
                     for close in (KEY, '1', False, None, 0, -1, float('nan'), float('inf'), 10**400)]
        bodies = [b'not json', b'\xff', None] + [json.dumps(value) for value in payloads]
        for index, body in enumerate(bodies):
            with self.subTest(index=index):
                with self.assertRaises(tiingo.TiingoError) as ctx:
                    tiingo.parse_crypto_prices(body)
                self.assertNotIn(KEY, str(ctx.exception))

    def test_crypto_checks_minimum_after_filtering_and_rejects_future_weekends(self):
        today = date(2020, 10, 23)
        with self.assertRaisesRegex(tiingo.TiingoError, 'future'):
            tiingo.fetch_crypto('btcusd', KEY, today, get=lambda _: self.crypto_body())
        rows = [{'date': (date(2020, 1, 1) + timedelta(days=i)).isoformat(), 'close': 1}
                for i in range(200)]
        body = json.dumps([{'ticker': 'btcusd', 'priceData': rows}])
        with self.assertRaisesRegex(tiingo.TiingoError, 'only .* rows'):
            tiingo.fetch_crypto('btcusd', KEY, today, get=lambda _: body)


class FetchScriptTest(unittest.TestCase):
    def run_main(self, env, get, tmp, events=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fetch_stock_prices.main(env=env, get=get, out_dir=Path(tmp), events=events,
                                           today=date(2026, 12, 6))
        return code, out.getvalue(), err.getvalue()

    def test_without_a_key_it_skips_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = self.run_main({}, lambda r: self.fail('no call without a key'), tmp)
            self.assertEqual(code, 0)
            self.assertIn('TIINGO_API_KEY is not set', out)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            code, out, _ = self.run_main({'TIINGO_API_KEY': '  '}, lambda r: self.fail('x'), tmp)
            self.assertEqual(code, 0)

    def test_fetches_catalog_and_market_tickers_once_and_never_prints_the_key(self):
        events = [event(date(2020, 3, 2), 'AAA'), event(date(2020, 4, 1), 'BBB')]
        asked = []

        def get(request):
            asked.append(request.url)
            if '/crypto/prices?' in request.url:
                first = not any('/crypto/' in url for url in asked[:-1])
                return TiingoTest().crypto_body() if first else b'[]'
            return TiingoTest().body()

        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = self.run_main({'TIINGO_API_KEY': KEY}, get, tmp, events)
            self.assertEqual(code, 0)
            expected = {'AAA.csv', 'BBB.csv'} | {f'{asset.series}.csv' for asset in MARKET_ASSETS}
            self.assertEqual({p.name for p in Path(tmp).iterdir()}, expected)
            # One extra request: the crypto history is paged (the second page is empty).
            self.assertEqual(len(asked), len(expected) + 1)
            self.assertEqual(len(set(asked)), len(expected) + 1)
            for text in (out, err, *asked):
                self.assertNotIn(KEY, text)
            self.assertEqual(ceo_exit.load_prices(events, tmp)[1], [])

    def test_a_failing_ticker_is_reported_without_the_key_and_file_is_untouched(self):
        events = [event(date(2020, 3, 2), 'AAA')]

        def get(request):
            if '/aaa/' in request.url:
                raise tiingo.TiingoError(f'boom {KEY}')
            if '/crypto/prices?' in request.url:
                return json.dumps({'error': KEY})
            return TiingoTest().body()

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'AAA.csv').write_text('date,adj_close\n2020-01-01,5\n', encoding='utf-8')
            btc_file = Path(tmp) / 'btcusd.csv'
            tiingo.write_prices([(date(2020, 1, 1), 100)], btc_file)
            before = btc_file.read_bytes()
            code, out, err = self.run_main({'TIINGO_API_KEY': KEY}, get, tmp, events)
            self.assertEqual(code, 1)
            self.assertNotIn(KEY, err)
            self.assertIn('btcusd: not written', err)
            self.assertEqual(btc_file.read_bytes(), before)
            self.assertEqual((Path(tmp) / 'AAA.csv').read_text(encoding='utf-8'),
                             'date,adj_close\n2020-01-01,5\n')
            self.assertTrue((Path(tmp) / 'SPY.csv').exists())


class BriefTest(unittest.TestCase):
    def events(self):
        return ceo_exit.load_ceo_catalog(CATALOG)

    def test_candidates_match_ceo_leaving_headlines_only(self):
        arts = [
            {'title': 'Boeing CEO resigns after safety review', 'url': 'https://a.example/1'},
            {'title': 'Apple CEO steps down, board says', 'url': 'https://a.example/2'},
            {'title': 'Intel CEO praises new chip', 'url': 'https://a.example/3'},
            {'title': 'Boeing wins order', 'url': 'https://a.example/4'},
            {'title': 'Unknown Corp CEO resigns', 'url': 'https://a.example/5'},
        ]
        found = ceo_exit.ceo_candidates(arts, self.events())
        self.assertEqual([t for _, _, t in found], ['BA', 'AAPL'])

    def test_brief_lists_candidate_with_base_rate_line_and_escapes(self):
        today = date(2026, 12, 6)
        fetched = datetime(2026, 12, 6, 6, 0, tzinfo=timezone.utc)
        seen = fetched.strftime('%Y%m%dT%H%M%SZ')
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 'ceo.json').write_text(json.dumps({
                'fetched_at': fetched.isoformat(),
                'articles': [{'title': 'Tesla CEO ousted <b>now</b> {{x}}', 'url': 'https://a.example/t',
                              'domain': 'a.example', 'seendate': seen}]}), encoding='utf-8')
            (tmp / 'latest.json').write_text('{}', encoding='utf-8')
            text = build_brief(today, prices_dir=tmp / 'none', news_path=tmp / 'latest.json',
                               candidates_path=tmp / 'cand.csv', ai_path=tmp / 'ai.json',
                               stock_dir=tmp / 'nostocks')
        self.assertIn('## CEO exits', text)
        self.assertIn('(TSLA)', text)
        self.assertIn('Base rate not available yet', text)
        self.assertNotIn('<b>', text)
        self.assertNotIn('{{x}}', text)

    def test_brief_says_so_when_no_ceo_headlines_were_fetched(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 'latest.json').write_text('{}', encoding='utf-8')
            text = build_brief(date(2026, 12, 6), prices_dir=tmp / 'none', news_path=tmp / 'latest.json',
                               candidates_path=tmp / 'cand.csv', ai_path=tmp / 'ai.json')
        self.assertIn('CEO-exit headlines unavailable today.', text)
        self.assertIn('SEC filings not checked (no EDGAR contact set yet).', text)

    def test_filing_status_and_base_rate_without_headlines(self):
        today = date(2026, 12, 13)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)

            def render(day, hits):
                filings = [dict(company='<b>{{x}}', ticker=ticker, filing_date='2026-12-12',
                                url='https://www.sec.gov/Archives/edgar/data/(x)', mentions_ceo=hit)
                           for ticker, hit in hits]
                (tmp / 'sec_8k.json').write_text(json.dumps(dict(fetched_at=day, filings=filings)))
                return '\n'.join(ceo_lines(today, tmp / 'ceo.json', stock_dir=tmp))

            day = today.isoformat()
            self.assertIn('SEC filings not fetched on 2026-12-13.', render('2026-12-12', []))
            self.assertIn('No 8-K item 5.02 filing', render(day, []))
            hits = [('BA', None), ('MS', False), ('IBM', False)]
            text = render(day, hits)
            self.assertIn('(BA): could not be read; check it', text)
            self.assertIn('Other officer or director filings: MS (2026-12-12), IBM (2026-12-12)', text)
            self.assertNotIn('Base rate', text)
            hits.append(('AAPL', True))
            text = render(day, hits)
            self.assertIn('(AAPL): names the chief executive', text)
            self.assertNotIn('<b>', text)
            self.assertNotIn('{{x}}', text)
            self.assertIn('https://www.sec.gov/Archives/edgar/data/%28x%29', text)
            self.assertEqual(text.count('Base rate not available yet'), 1)
            # Review round 19: only SEC filing documents are linked.
            for bad in ('https://evil.example/phish', 'http://www.sec.gov/x', 'javascript:alert(1)'):
                (tmp / 'sec_8k.json').write_text(json.dumps(dict(fetched_at=day, filings=[dict(
                    company='Apple', ticker='AAPL', filing_date='2026-12-12', url=bad, mentions_ceo=True)])))
                text = '\n'.join(ceo_lines(today, tmp / 'ceo.json', stock_dir=tmp))
                self.assertIn('- Apple, 8-K filed 2026-12-12 (AAPL): names the chief executive', text)
                self.assertNotIn('](', text.split('Filed with the SEC')[1])
            # Review round 19: a deeply nested file does not crash the brief.
            (tmp / 'sec_8k.json').write_text('[' * 100000 + ']' * 100000)
            (tmp / 'ceo.json').write_text('[' * 100000 + ']' * 100000)
            text = '\n'.join(ceo_lines(today, tmp / 'ceo.json', stock_dir=tmp))
            self.assertIn('SEC filings not fetched on 2026-12-13.', text)
            self.assertIn('CEO-exit headlines unavailable today.', text)
            article = dict(title='Tesla CEO resigns', url='https://a.example/t', seendate='20261213T060000Z')
            (tmp / 'ceo.json').write_text(json.dumps(dict(fetched_at=day + 'T07:00:00Z', articles=[article])))
            text = render(day, hits)
            self.assertLess(text.index('(TSLA)'), text.index('Filed with the SEC'))
            self.assertLess(text.index('(AAPL)'), text.index('Base rate'))
            self.assertEqual(text.count('Base rate not available yet'), 1)

    def test_base_rate_line_uses_the_too_few_rule(self):
        events, prices = StudyTest().build(7)
        line = ceo_exit.base_rate_line(ceo_exit.run_ceo_study(events, prices))
        self.assertIn('too few cases', line)
        self.assertIn('not a forecast', line)

    def test_fetch_ceo_headlines_writes_a_separate_file_and_failure_is_not_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'ceo.json'
            with contextlib.redirect_stdout(io.StringIO()):
                ok = fetch_news.fetch_ceo(out, getter=lambda: [{'title': 't', 'url': 'https://x'}],
                                          sleep=lambda s: None)
            self.assertTrue(ok)
            self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['articles'][0]['title'], 't')
            out.unlink()

            def boom():
                raise ValueError('empty')
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(fetch_news.fetch_ceo(out, getter=boom, sleep=lambda s: None))
            self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()


class ReviewFixesTest(unittest.TestCase):
    """Review of 6 December 2026 (REVIEW.md): wording, drop median, catalog rule."""

    def test_common_leaving_words_are_caught(self):
        events = ceo_exit.load_ceo_catalog(CATALOG)
        for title in ('Nvidia CEO Jensen Huang leaves the company',
                      'Boeing CEO ouster confirmed by board',
                      'Apple CEO to step aside, sources say',
                      'Tesla CEO replaced after vote'):
            found = ceo_exit.ceo_candidates([{'title': title, 'url': 'u'}], events)
            self.assertEqual(len(found), 1, title)
        self.assertIn('leaves', fetch_news.CEO_QUERY)

    def test_missing_spy_close_is_named_in_left_out_reason(self):
        events, prices = StudyTest().build(8)
        gone = events[0].date_public
        prices['SPY'] = [c for c in prices['SPY'] if c.on != gone]
        study = ceo_exit.run_ceo_study(events, prices)
        self.assertGreaterEqual(study.aggregates.horizons[5][2], 1)
        self.assertIn('no SPY close', ' '.join(ceo_exit.format_text(study)))

    def test_drop_row_shows_median_when_enough_cases(self):
        events, prices = StudyTest().build(8)
        study = ceo_exit.run_ceo_study(events, prices)
        row = [r for r in report.ceo_aggregate_rows(study) if r['figure'].startswith('drop to the low')][0]
        if study.aggregates.drop[0].n >= 8:
            self.assertIn('median', row['range %'])

    def test_exit_with_raised_forecast_is_not_in_catalog(self):
        ids = {e.event_id for e in ceo_exit.load_ceo_catalog(CATALOG)}
        self.assertNotIn('ce-2018-intc-krzanich', ids)


class RunDateTest(unittest.TestCase):
    """2026-12-13: a run that crossed midnight UTC dated the brief a day after its
    headlines and AI screen, so the brief said "AI screen unavailable"."""

    def test_brief_and_suggestions_use_one_run_date(self):
        text = (ROOT / '.github' / 'workflows' / 'fetch-prices.yml').read_text(encoding='utf-8')
        self.assertIn('RUN_DATE=$(date -u +%F)', text)
        for script in ('scripts/suggest_events.py', 'scripts/daily_report.py'):
            calls = [line for line in text.splitlines() if script in line]
            self.assertTrue(calls)
            for line in calls:
                self.assertIn('--today "$RUN_DATE"', line, line)


class CeoFetchIndependentTest(unittest.TestCase):
    """2026-12-13: GDELT refused the main query (HTTP 429) and the CEO query was
    never tried, so the brief had no CEO headlines."""

    def test_ceo_query_runs_when_main_query_fails(self):
        from unittest import mock
        calls = []
        with mock.patch.object(fetch_news, 'get', side_effect=OSError('429')), \
                mock.patch.object(fetch_news, 'fetch_ceo', side_effect=lambda *a, **k: calls.append(1)), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(fetch_news.main(fetch_feeds=lambda: ([], 0)), 1)
        self.assertEqual(calls, [1])
