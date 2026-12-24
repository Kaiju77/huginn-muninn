import json
import os
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from src.huginn_muninn import fund_prices, holdings
from src.huginn_muninn.holdings import Holding
from src.huginn_muninn.ingest.client import ALLOWLIST

ISIN = 'NO0000000001'
TODAY = date(2026, 6, 30)


def body(history, isin=ISIN):
    return json.dumps({'funds': [{'isin': isin, 'navHistory': history}]}).encode()


def fund(units=10, units_on='2026-01-15', monthly=0, day=28, amount=1000):
    return Holding('Fund', 'other', amount, '', ISIN, units, units_on, monthly, day)


def series(*pairs):
    return [(date.fromisoformat(day), price) for day, price in pairs]


class ParseTest(unittest.TestCase):
    def test_sorted_series(self):
        got = fund_prices.parse(body({'2026-02-02': 101.5, '2026-02-01': 100}), ISIN, TODAY)
        self.assertEqual(got, series(('2026-02-01', 100.0), ('2026-02-02', 101.5)))

    def test_refuses_bad_answers(self):
        bad = [body({'2026-02-01': 100}, 'NO0000000002'), body({}), body({'2026-02-01': 0}),
               body({'2026-02-01': -5}), body({'2026-02-01': True}), body({'2026-02-01': '100'}),
               body({'2026-02-01': None}), body({'2026-07-02': 100}), body({'20260201': 100}),
               body({'2026-02-30': 100}), body([]), b'{"funds": []}', b'{"funds": [{}]}', b'[]',
               b'<html>', b'\xff', b'{"funds": [{"isin": "NO0000000001", "navHistory": {"2026-02-01": NaN}}]}',
               b'{"funds": [{"isin": "NO0000000001", "navHistory": {"2026-02-01": 1' + b'0' * 400 + b'}}]}']
        for raw in bad:
            with self.subTest(raw=raw[:90]), self.assertRaises(ValueError):
                fund_prices.parse(raw, ISIN, TODAY)


class ValueTest(unittest.TestCase):
    def test_units_times_latest_price(self):
        got = fund_prices.value(fund(), series(('2026-01-14', 100), ('2026-06-29', 110)), TODAY)
        self.assertEqual((got.amount, got.units, got.paid, got.price_date), (1100, 10, 0, date(2026, 6, 29)))

    def test_payments_buy_at_the_first_price_on_or_after_their_day(self):
        prices = series(('2026-01-15', 100), ('2026-01-27', 90), ('2026-01-30', 100), ('2026-02-28', 125))
        got = fund_prices.value(fund(monthly=500), prices, date(2026, 2, 28))
        self.assertAlmostEqual(got.units, 10 + 5 + 4)
        self.assertEqual(got.paid, 1000)

    def test_payment_without_a_price_yet_is_not_counted(self):
        got = fund_prices.value(fund(monthly=500), series(('2026-01-15', 100), ('2026-01-27', 100)), date(2026, 1, 28))
        self.assertEqual((got.units, got.paid), (10, 0))

    def test_payment_days(self):
        def days(read, day, today):
            return [d.isoformat() for d in fund_prices.payments(fund(units_on=read, monthly=1, day=day), today)]
        # The day the units were read off is already in them; the next payment is a month later.
        self.assertEqual(days('2026-01-15', 15, date(2026, 3, 14)), ['2026-02-15'])
        self.assertEqual(days('2026-01-15', 16, date(2026, 1, 16)), ['2026-01-16'])
        self.assertEqual(days('2026-11-20', 10, date(2027, 1, 31)), ['2026-12-10', '2027-01-10'])
        self.assertEqual(days('2026-01-15', 28, date(2026, 1, 27)), [])
        self.assertEqual(list(fund_prices.payments(fund(), TODAY)), [])

    def test_a_jump_after_the_reading_is_refused_and_one_before_is_not(self):
        with self.assertRaisesRegex(ValueError, '25%'):
            fund_prices.value(fund(), series(('2026-01-15', 100), ('2026-02-01', 10)), TODAY)
        with self.assertRaisesRegex(ValueError, '25%'):
            fund_prices.value(fund(), series(('2026-01-15', 100), ('2026-02-01', 1000), ('2026-02-02', 100)), TODAY)
        prices = series(('2025-01-01', 1000), ('2026-01-14', 100), ('2026-02-01', 80))
        self.assertEqual(fund_prices.value(fund(), prices, TODAY).amount, 800)

    def test_a_year_end_fall_is_pointed_out(self):
        def payout(*prices):
            return fund_prices.value(fund(units_on='2025-12-20'), series(*prices), TODAY).payout
        self.assertEqual(payout(('2025-12-19', 100), ('2025-12-30', 100), ('2025-12-31', 95)), date(2025, 12, 31))
        self.assertIsNone(payout(('2025-12-19', 100), ('2025-12-31', 98.5)))
        self.assertIsNone(payout(('2025-12-19', 100), ('2026-02-02', 95)))
        self.assertIsNone(payout(('2025-01-01', 100), ('2025-01-02', 90), ('2025-12-19', 90), ('2026-01-02', 90)))

    def test_an_absurd_price_is_a_problem_not_a_crash(self):
        with patch.object(fund_prices, 'prices', return_value=series(('2026-01-15', 1e308))):
            rows, values, problems = fund_prices.update([fund()], TODAY)
        self.assertEqual((rows, values, list(problems)), ([fund()], {}, [fund()]))

    def test_units_read_after_the_last_price(self):
        got = fund_prices.value(fund(units_on='2026-06-30'), series(('2026-06-28', 100), ('2026-06-29', 101)), TODAY)
        self.assertEqual(got.amount, 1010)


class CacheTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / 'prices'
        env = patch.dict(os.environ, {'HM_FUND_PRICES_DIR': str(self.folder)})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop('HM_FUND_PRICES_OFFLINE', None)

    def fetch(self, answer, now=None):
        with patch.object(fund_prices, '_fetch', side_effect=answer if callable(answer) else [answer]) as call:
            try:
                return fund_prices.prices(ISIN, now), call.call_count
            except ValueError:
                return None, call.call_count

    def test_only_the_isin_is_sent_to_an_allowed_host(self):
        with patch.object(fund_prices, '_fetch', return_value=body({'2026-02-01': 100})) as call:
            fund_prices.update([fund(units=123.4567, amount=98765)], TODAY)
        self.assertEqual(call.call_args.args[0],
                         'https://api.fund.storebrand.no/open/funddata/data?fields=isin,navHistory&isin=' + ISIN)
        self.assertIn('api.fund.storebrand.no', ALLOWLIST)

    def test_fresh_copy_is_not_fetched_again_and_an_old_one_is(self):
        self.assertEqual(self.fetch(body({'2026-02-01': 100}))[1], 1)
        self.assertEqual(self.fetch(body({'2026-02-01': 100}))[1], 0)
        got, calls = self.fetch(body({'2026-02-01': 100, '2026-02-02': 102}), time.time() + fund_prices.FRESH + 60)
        self.assertEqual((len(got), calls), (2, 1))

    def test_failure_keeps_the_copy_and_waits_an_hour(self):
        self.fetch(body({'2026-02-01': 100, '2026-02-02': 101}))
        later = time.time() + fund_prices.FRESH + 60
        old = later - fund_prices.FRESH - 60
        for answer in (b'<html>', body({'2026-02-01': 100}), body({'2026-02-02': 101})):
            (self.folder / f'{ISIN}.failed').unlink(missing_ok=True)
            got, calls = self.fetch(answer, later)
            self.assertEqual((len(got), calls), (2, 1), answer)
        os.utime(self.folder / f'{ISIN}.failed', (later, later))
        self.assertEqual(self.fetch(b'', later + 60)[1], 0)
        self.assertEqual(self.fetch(b'', later + 3700)[1], 1)
        self.assertLess(old, later)

    def test_nothing_cached_and_no_answer(self):
        self.assertEqual(self.fetch(b''), (None, 1))

    def test_offline_never_fetches(self):
        with patch.dict(os.environ, {'HM_FUND_PRICES_OFFLINE': '1'}):
            self.assertEqual(self.fetch(body({'2026-02-01': 100})), (None, 0))

    def test_one_failing_fund_leaves_the_rest(self):
        other = Holding('Other', 'other', 77, '', 'NO0000000002', 1, '2026-01-01')
        plain = Holding('Plain', 'gold', 5)

        def answer(url, directory):
            if url.endswith(ISIN):
                return body({'2026-01-15': 100, '2026-06-29': 100.26})
            raise ValueError('Download failed.')
        with patch.object(fund_prices, '_fetch', side_effect=answer):
            rows, values, problems = fund_prices.update([plain, fund(), other], TODAY)
        self.assertEqual([row.amount_nok for row in rows], [5, 1003, 77])
        self.assertEqual((list(values), list(problems)), ([rows[1]], [other]))

    def test_no_funds_no_fetch(self):
        with patch.object(fund_prices, '_fetch') as call:
            self.assertEqual(fund_prices.update([Holding('Gold', 'gold', 5)]), ([Holding('Gold', 'gold', 5)], {}, {}))
        call.assert_not_called()


class FundColumnsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'holdings.csv'

    def test_round_trip_with_and_without_a_fund(self):
        rows = [Holding('Gold', 'gold', 5.0), fund(units=12.3456, monthly=250, day=5)]
        holdings.save(rows, self.path)
        self.assertEqual(holdings.load(self.path), rows)
        holdings.save(rows[:1], self.path)
        self.assertEqual(self.path.read_text(encoding='utf-8').splitlines()[0], 'name,kind,amount_nok,note')

    def test_empty_optional_cells_get_their_defaults(self):
        self.path.write_text('name,kind,amount_nok,note,isin,units,units_on,monthly_nok,monthly_day\n'
                             f'Fund,other,1,,{ISIN},2.5,2026-01-15,,\nGold,gold,5,,,,,,\n', encoding='utf-8')
        self.assertEqual(holdings.load(self.path), [fund(units=2.5, amount=1), Holding('Gold', 'gold', 5)])

    def test_new_units_need_a_new_date(self):
        old = [fund()]
        with self.assertRaisesRegex(ValueError, 'Units read off on'):
            holdings.check_readings(old, [fund(units=11)])
        for new in (fund(units=11, units_on='2026-02-15'), fund(monthly=5), Holding('New', 'gold', 1)):
            holdings.check_readings(old, [new])
        today = date.today().isoformat()
        holdings.check_readings([fund(units_on=today)], [fund(units=11, units_on=today)])

    def test_bad_fund_cells_are_named(self):
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        cases = [('isin must', dict(isin='../../x')), ('isin must', dict(isin='')), ('units is required', dict(units=0)),
                 ('units must', dict(units=-1)), ('units must', dict(units='x')), ('units must', dict(units=float('nan'))),
                 ('units_on must', dict(units_on='')), ('units_on must', dict(units_on='20260115')),
                 ('units_on must', dict(units_on=tomorrow)), ('monthly_nok must', dict(monthly_nok=-1)),
                 ('monthly_day must', dict(monthly_day=29)), ('monthly_day must', dict(monthly_day=0)),
                 ('monthly_day must', dict(monthly_day=1.5))]
        for message, change in cases:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                holdings.validate([Holding(**{**fund().__dict__, **change})])


if __name__ == '__main__':
    unittest.main()
