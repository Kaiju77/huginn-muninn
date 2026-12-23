"""My goal page figures (PLAN item 12), on made-up returns."""

import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from src.huginn_muninn import goal, savings


def series(returns, safe=0.0):
    month, rows = '1991-01', []
    for rate in returns:
        rows.append(savings.Month(month, rate, safe))
        month = savings.next_month(month)
    return tuple(rows)


# Uneven made-up returns over ten years, so starts differ.
UNEVEN = series([-0.12 if i % 29 == 7 else 0.011 + (i % 5) * 0.002 for i in range(120)])


class PaymentTest(unittest.TestCase):
    def test_hand_worked_payments(self):
        self.assertEqual(goal.monthly_payment(1_200_000, 10), 10_000)
        self.assertEqual(goal.pot_needed(30_000, 20_000, 10), 1_200_000)
        self.assertEqual(goal.pot_needed(20_000, 30_000, 10), 0)

    def test_round_up_to_100_without_float_noise(self):
        for amount, shown in ((0, 0), (1e-9, 0), (0.5, 100), (100, 100), (100.0000000001, 100),
                              (101, 200), (1234567.000000002, 1234600)):
            self.assertEqual(goal.round_up(amount), shown, amount)

    def test_table_ages(self):
        self.assertEqual(goal.table_ages(45, 65), [62, 65])
        self.assertEqual(goal.table_ages(47, 60), [60, 62, 65, 67])
        self.assertEqual(goal.table_ages(62, 70), [65, 67, 70])
        self.assertEqual(goal.table_ages(25, 40), [40])


class NeededTest(unittest.TestCase):
    def check(self, rows, saved, target, share=1.0, fee=0.003):
        needed = goal.needed(rows, saved, target, 3, share, fee)
        for amount, name in zip(needed, ('middle', 'worst')):
            def final(monthly):
                return getattr(savings.plan(rows, saved, monthly, 3, share, fee), name).final
            self.assertGreater(amount, 1)
            self.assertAlmostEqual(final(amount), target, delta=1e-4)
            self.assertLess(final(amount - 1), target - 1)
        self.assertGreaterEqual(needed.worst, needed.middle)
        return needed

    def test_put_back_into_the_plan_gives_the_target(self):
        # 85 starts and 84 starts: the lower median with an odd and an even count.
        for rows in (UNEVEN, UNEVEN[:-1]):
            needed = self.check(rows, 50_000, 900_000)
            self.assertGreater(needed.worst, needed.middle)

    def test_mixed_shares(self):
        self.check(UNEVEN, 0, 500_000, share=0.6)

    def test_target_already_met_is_zero(self):
        self.assertEqual(goal.needed(UNEVEN, 10_000_000, 1000, 3, 1.0, 0.003), (0, 0))
        self.assertEqual(goal.needed(UNEVEN, 0, 0, 3, 1.0, 0.003), (0, 0))

    def test_constant_returns_match_the_annuity_formula(self):
        rows = series([0.01] * 60)
        growth = 1.01 ** 36
        expected = (100_000 - 10_000 * growth) / (1.01 * (growth - 1) / 0.01)
        needed = goal.needed(rows, 10_000, 100_000, 3, 1.0, 0.0)
        self.assertAlmostEqual(needed.middle, expected, places=6)
        self.assertAlmostEqual(needed.worst, expected, places=6)

    def test_years_outside_the_history_are_refused(self):
        for years in (2, 21, 3.0, 11):
            with self.assertRaises(ValueError):
                goal.needed(UNEVEN, 0, 1000, years, 1.0, 0.0)


class FallsTest(unittest.TestCase):
    def test_no_fall_of_20_percent(self):
        below, found = goal.falls(series([0.1, -0.1, 0.2]))
        self.assertEqual((below, found), (0, ()))

    def test_one_fall_of_exactly_20_percent(self):
        below, found = goal.falls(series([-0.2, 0.25]))
        self.assertEqual(below, 0)
        self.assertEqual(found, (savings.Fall(found[0].depth, '1990-12', '1991-01', '1991-02', 2),))
        self.assertAlmostEqual(found[0].depth, 0.2)

    def test_two_falls(self):
        # A second dip before the first top is reached again is the same fall.
        below, found = goal.falls(series([-0.5, 0.5, -0.2, 1.0, -0.25, 0.5]))
        self.assertEqual(below, 0)
        self.assertEqual([(f.depth, f.peak, f.low, f.recovery, f.months) for f in found],
                         [(0.5, '1990-12', '1991-01', '1991-04', 4),
                          (0.25, '1991-04', '1991-05', '1991-06', 2)])

    def test_one_still_open(self):
        below, found = goal.falls(series([0.5, -0.25, -0.2, 0.1]))
        self.assertAlmostEqual(below, 1 - 0.75 * 0.8 * 1.1)
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0].depth, 0.4)
        self.assertEqual((found[0].peak, found[0].low, found[0].recovery, found[0].months),
                         ('1991-01', '1991-03', None, None))


class StartingValuesTest(unittest.TestCase):
    TODAY = date(2026, 6, 15)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'goal.json'

    def load(self, content):
        self.path.write_text(content if isinstance(content, str) else json.dumps(content), encoding='utf-8')
        return goal.load(self.path, self.TODAY)

    def test_missing_or_broken_file_gives_the_defaults(self):
        self.assertEqual(goal.load(self.path, self.TODAY), goal.DEFAULTS)
        self.assertEqual(goal.load(self.path.parent, self.TODAY), goal.DEFAULTS)  # a folder
        for content in ('', '{', '[1]', '"text"', '[' * 5000):
            self.assertEqual(self.load(content), goal.DEFAULTS, content[:10])
        self.path.write_bytes(b'\xff\xfe\x00')
        self.assertEqual(goal.load(self.path, self.TODAY), goal.DEFAULTS)

    def test_good_values(self):
        values = {'age': 40, 'stop_age': 58, 'monthly': 3000, 'wanted': 25000, 'other_pensions': 12000,
                  'payout_years': 15, 'share': 60, 'fee': 0.5}
        self.assertEqual(self.load(values), values)
        self.path.write_text('\ufeff{"monthly": 500}', encoding='utf-8')
        self.assertEqual(goal.load(self.path)['monthly'], 500)

    def test_wrong_types_nan_and_out_of_range_fall_back_one_by_one(self):
        for bad in ('"5"', 'true', 'null', '[1]', 'NaN', 'Infinity', '-1', '1e400', '1' + '0' * 400):
            for name in goal.DEFAULTS:
                other = 'wanted' if name != 'wanted' else 'monthly'
                values = self.load(f'{{"{name}": {bad}, "{other}": 700}}')
                self.assertEqual(values, dict(goal.DEFAULTS, **{other: 700}), (name, bad))
        for name, bad in (('age', 17), ('age', 40.5), ('stop_age', 47), ('stop_age', 66), ('payout_years', 4),
                          ('payout_years', 31), ('share', 85), ('share', 110), ('fee', 5.1)):
            self.assertEqual(self.load({name: bad}), goal.DEFAULTS, (name, bad))

    def test_age_on_adds_whole_years(self):
        for age_on, age in (('2024-06-15', 42), ('2024-06-16', 41), ('2026-01-01', 40),
                            ('2030-01-01', 40), ('soon', 40), (2024, 40)):
            self.assertEqual(self.load({'age': 40, 'age_on': age_on})['age'], age, age_on)
        self.assertEqual(self.load({'age': 80, 'age_on': '2000-01-01'})['age'], goal.DEFAULTS['age'])

    def test_stop_age_is_judged_against_the_age_now(self):
        self.assertEqual(self.load({'age': 40, 'age_on': '2016-01-01', 'stop_age': 52})['stop_age'], 65)
        self.assertEqual(self.load({'age': 40, 'age_on': '2016-01-01', 'stop_age': 53})['stop_age'], 53)

    def test_path_is_next_to_the_holdings_file_unless_set(self):
        folder = self.path.parent
        with patch.dict(os.environ, {'HM_HOLDINGS_PATH': str(folder / 'holdings.csv')}):
            os.environ.pop('HM_GOAL_PATH', None)
            self.assertEqual(goal.goal_path(), self.path)
            os.environ['HM_GOAL_PATH'] = str(folder / 'other.json')
            self.assertEqual(goal.goal_path(), folder / 'other.json')


if __name__ == '__main__':
    unittest.main()
