"""My goal page figures (PLAN items 13a and 13b), on made-up returns."""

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
    def test_pension_timing_and_bridge(self):
        for first in (62, 65, 67):
            bases = goal.pensions(65, 78, first, 3000, 144000)
            self.assertEqual(bases[0], (3000 if first <= 65 else 0, 1000))
            self.assertEqual(bases[2:12], [(3000, 1000)] * 10)
            self.assertEqual(bases[-1], (3000, 0))
        bases = goal.pensions(60, 78, 67, 2000, 180000)
        self.assertEqual(bases, [(0, 0)] * 2 + [(0, 1000)] * 5 + [(2000, 1000)] * 10 + [(2000, 0)])
        self.assertEqual(goal.level(list(map(sum, bases)), 12 * (2 * 2000 + 5 * 1000)), 2000)
        self.assertEqual(goal.pensions(70, 81, 67, 0, 120000), [(0, 1000)] * 10 + [(0, 0)])

    def test_lowest_years_first(self):
        bases = [(0, 0), (0, 1000), (3000, 0)]
        self.assertEqual(list(goal.breakdown(bases, 24000, 2000)),
                         [(0, 0, 1500, 500), (0, 1000, 500, 500), (3000, 0, 0, 0)])
        self.assertEqual(list(goal.breakdown(bases, 24000, 0))[0], (0, 0, 1500, 0))
        self.assertEqual(goal.level([0, 1000, 3000], 96000), 4000)

    def test_state_estimates(self):
        self.assertEqual(goal.pension({}, 60), (0, None))
        known = {62: 0, 67: 500}
        for age, source in [(60, 62), (62, 62), (63, 67), (68, 67)]:
            self.assertEqual(goal.pension(known, age), (known[source], source))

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
    def setUp(self):
        self.inputs = dict(goal.DEFAULTS, age=57, saved=50000, workplace=80000, monthly=1000,
                           employer=500, wanted=12000, state_pension={67: 9000}, share=60)

    def test_exact_needed_with_even_and_odd_start_counts(self):
        for rows in (UNEVEN, UNEVEN[:-1]):
            for change in (None, 0, 18, 35):
                job = None if change is None else dict(months=change, monthly=900, employer=800,
                                                       state_pension={62: 7000})
                result = goal.plan(rows, self.inputs, 60, job)
                self.assertGreater(result.needed_worst, result.needed_middle)
                for name in ('middle', 'worst'):
                    amount = getattr(result, 'needed_' + name)
                    def income(payment):
                        inputs = self.inputs if job else dict(self.inputs, monthly=payment)
                        new = dict(job, monthly=payment) if job else None
                        return getattr(goal.plan(rows, inputs, 60, new), name).income
                    self.assertAlmostEqual(income(amount), 12000)
                    self.assertLess(income(amount - 1), 12000)

    def test_change_month_and_identical_job(self):
        rows = series([0] * 36)
        inputs = dict(self.inputs, fee=0)
        for months in (0, 18, 35):
            job = dict(months=months, monthly=3000, employer=2000, state_pension={})
            result = goal.plan(rows, inputs, 60, job)
            self.assertEqual(result.middle.own, 50000 + months * 1000 + (36 - months) * 3000)
            self.assertEqual(result.middle.workplace, 80000 + months * 500 + (36 - months) * 2000)
            same = dict(job, monthly=1000, employer=500)
            old = goal.plan(UNEVEN, inputs, 60)
            new = goal.plan(UNEVEN, inputs, 60, same)
            for name in ('worst', 'middle', 'best'):
                self.assertAlmostEqual(getattr(old, name).income, getattr(new, name).income)
            self.assertEqual(new.state, 9000)

    def test_new_job_says_when_it_borrows_the_current_state_pension(self):
        inputs = dict(age=60, saved=0, workplace=0, monthly=1000, employer=0, wanted=0, until_age=77,
                      state_age=67, state_pension={67: 2000}, share=100, fee=0)
        job = dict(months=6, monthly=2000, employer=0, state_pension={})
        self.assertFalse(goal.plan(UNEVEN, inputs, 65).borrowed)
        self.assertTrue(goal.plan(UNEVEN, inputs, 65, job).borrowed)
        job['state_pension'] = {67: 2500}
        self.assertFalse(goal.plan(UNEVEN, inputs, 65, job).borrowed)

    def test_no_own_savings(self):
        inputs = dict(self.inputs, saved=0, monthly=0, state_age=62, age=64, wanted=8000)
        result = goal.plan(UNEVEN, inputs, 67)
        self.assertGreater(result.worst.income, 9000)
        self.assertEqual(result.needed_worst, 0)

    def test_last_months(self):
        given = dict(self.inputs, share=100, fee=0)
        for months in (12, 24, 35, 36):
            stop = 60
            result = goal.plan(series([0.01] * months), dict(given, age=stop - months / 12), stop)
            factor = 1.01 ** months
            self.assertAlmostEqual(result.middle.own, 50000 * factor + 1010 * (factor - 1) / .01)
        with self.assertRaisesRegex(ValueError, '1 to 20'):
            goal.plan(UNEVEN, dict(given, age=60 - 11 / 12), 60)
        self.assertEqual(goal.stop_range(61), (62, 81))
        self.assertEqual(goal.table_ages(61, 63), [62, 63, 65, 67])

    def test_years_outside_the_history_are_refused(self):
        for years in (0, 21, 11):
            with self.assertRaises(ValueError):
                goal.plan(UNEVEN, self.inputs, 57 + years)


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
        self.assertEqual(self.load(values), dict(goal.DEFAULTS, age=40, stop_age=58, monthly=3000,
                                                 wanted=25000, until_age=73, state_pension={67: 12000},
                                                 share=60, fee=0.5))
        self.path.write_text('\ufeff{"monthly": 500}', encoding='utf-8')
        self.assertEqual(goal.load(self.path)['monthly'], 500)

    def test_last_year_defaults_and_job(self):
        self.assertEqual(self.load({'age': 65})['stop_age'], 66)
        values = self.load({'age': 64, 'new_job': {'from': '2027-05'}})
        self.assertEqual(values['new_job']['months'], 11)
        self.assertTrue(values['new_job']['last_month'])

    def test_new_values(self):
        values = self.load({'age': 80, 'stop_age': 99, 'employer': 100, 'until_age': 71,
                            'state_age': 70, 'state_pension': {'62': 0, '65': None, '67': 600},
                            'new_job': {'from': '2027-02', 'monthly': 200, 'employer': 500,
                                        'state_pension': {'65': 300}}})
        self.assertEqual(values['until_age'], 100)
        self.assertEqual(values['state_pension'], {62: 0, 67: 600})
        self.assertEqual(values['new_job'], dict(months=8, monthly=200, employer=500, state_pension={65: 300}))
        self.assertEqual(values['employer'], 100)
        self.assertEqual(values['state_age'], 70)

    def test_wrong_types_nan_and_out_of_range_fall_back_one_by_one(self):
        for bad in ('"5"', 'true', 'null', '[1]', 'NaN', 'Infinity', '-1', '1e400', '1' + '0' * 400):
            for name in goal.DEFAULTS:
                other = 'wanted' if name != 'wanted' else 'monthly'
                values = self.load(f'{{"{name}": {bad}, "{other}": 700}}')
                self.assertEqual(values, dict(goal.DEFAULTS, **{other: 700}), (name, bad))
        for name, bad in (('age', 17), ('age', 40.5), ('stop_age', 18), ('stop_age', 100), ('stop_age', 60.5), ('payout_years', 4),
                          ('payout_years', 31), ('share', 85), ('share', 110), ('fee', 5.1)):
            self.assertEqual(self.load({name: bad}), goal.DEFAULTS, (name, bad))

    def test_age_on_adds_whole_years(self):
        for age_on, age in (('2024-06-15', 42), ('2024-06-16', 41), ('2026-01-01', 40),
                            ('2030-01-01', 40), ('soon', 40), (2024, 40)):
            self.assertEqual(self.load({'age': 40, 'age_on': age_on})['age'], age, age_on)
        self.assertEqual(self.load({'age': 80, 'age_on': '2000-01-01'})['age'], goal.DEFAULTS['age'])

    def test_a_chosen_stop_age_is_kept_when_the_history_cannot_carry_it(self):
        # It became 65 until 29 December 2026: three more years of work, without a word.
        self.assertEqual(self.load({'age': 40, 'age_on': '2016-01-01', 'stop_age': 52})['stop_age'], 52)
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
