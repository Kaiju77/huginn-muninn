import math
import unittest

from src.huginn_muninn import savings


def series(returns, safe=0):
    month = '1991-01'
    rows = []
    for rate in returns:
        rows.append(savings.Month(month, rate, safe))
        month = savings.next_month(month)
    return tuple(rows)


class SavingsTests(unittest.TestCase):
    def test_real_nok_and_common_last_month(self):
        result = savings.build_series({'1991-01': 10, '1991-02': 5},
                                      {'1991-01': 12},
                                      {'1990-12': 10, '1991-01': 11},
                                      {'1990-12': 100, '1991-01': 110})
        self.assertEqual(len(result), 1)
        # (1.10 * 11/10) / 1.10 - 1 = 0.10; (1.01 / 1.10) - 1.
        self.assertAlmostEqual(result[0].shares_real, .1)
        self.assertAlmostEqual(result[0].safe_real, 1.01 / 1.1 - 1)

    def test_gap_and_missing_prior_month(self):
        shares = {'1991-01': 1, '1991-03': 1}
        rates = {'1991-01': 1, '1991-02': 1, '1991-03': 1}
        levels = {'1990-12': 1, **rates}
        with self.assertRaisesRegex(ValueError, '1991-02'):
            savings.build_series(shares, rates, levels, levels)
        with self.assertRaisesRegex(ValueError, '1990-12'):
            savings.build_series(shares, rates, rates, levels)

    def test_hand_worked_start_of_month_and_rebalance(self):
        data = series([.2, -.2] + [0] * 34)
        plan = savings.plan(data, 100, 10, 3, .5, 0)
        # 110 * 1.1 = 121; 131 * .9 = 117.9; then 34 payments of 10.
        self.assertAlmostEqual(plan.middle.final, 457.9)
        self.assertEqual(plan.paid_in, 460)
        self.assertAlmostEqual(plan.path[1].middle, 121)
        self.assertAlmostEqual(plan.path[2].middle, 117.9)

    def test_constant_return_annuity_due_and_fee(self):
        data = series([.01] * 36)
        for fee in (0, .03):
            rate = 1.01 * (1 - fee) ** (1 / 12) - 1
            expected = 200 * (1 + rate) ** 36 + 50 * (1 + rate) * ((1 + rate) ** 36 - 1) / rate
            plan = savings.plan(data, 200, 50, 3, 1, fee)
            self.assertAlmostEqual(plan.best.final, expected)
        safe = savings.plan(series([.5] * 36, .01), 200, 0, 3, 0, .05)
        self.assertAlmostEqual(safe.best.final, 200 * 1.01 ** 36)

    def test_complete_starts_and_lower_median_path(self):
        data = series([.1, -.2] + [0] * 35)
        result = savings.plan(data, 100, 0, 3, 1, 0)
        self.assertEqual((result.starts, result.separate), (2, 1))
        self.assertEqual(result.worst.start, '1991-02')
        self.assertEqual(result.middle, result.worst)
        self.assertEqual(result.best.start, '1991-01')
        self.assertEqual(result.best.end, '1993-12')
        end = result.path[-1]
        self.assertEqual((end.worst, end.middle, end.best),
                         (result.worst.final, result.middle.final, result.best.final))
        self.assertIsNone(result.evidence)
        with self.assertRaises(ValueError):
            savings.plan(data[:35], 100, 0, 3, 1, 0)

    def test_separate_periods_count_back_from_end(self):
        seven = savings.plan(series([.01] * (36 * 8 - 1)), 100, 0, 3, 1, 0)
        self.assertEqual(seven.separate, 7)
        self.assertIsNone(seven.evidence)
        # The first month is excluded from eight separate periods counted back.
        eight = savings.plan(series([-.99] + [.01] * (36 * 8)), 100, 0, 3, 1, 0)
        self.assertEqual(eight.separate, 8)
        self.assertEqual((eight.evidence.k, eight.evidence.n, eight.evidence.share), (8, 8, 1))
        self.assertAlmostEqual(eight.evidence.ci_high, 1)
        self.assertLess(eight.evidence.ci_low, 1)

    def test_deepest_fall_and_recovery(self):
        # 100 -> 125 -> 62.5 -> 93.75 -> 125.
        recovered = savings.deepest_fall(series([.25, -.5, .5, 1/3]), 1, 0)
        self.assertAlmostEqual(recovered.depth, .5)
        self.assertEqual((recovered.peak, recovered.low, recovered.recovery, recovered.months),
                         ('1991-01', '1991-02', '1991-04', 3))
        fall = savings.deepest_fall(series([-.5, .1]), 1, 0)
        self.assertEqual((fall.depth, fall.peak, fall.low, fall.recovery, fall.months),
                         (.5, '1990-12', '1991-01', None, None))
        self.assertEqual(savings.deepest_fall(series([.1, 0]), 1, 0).depth, 0)

    def test_compare_and_validation(self):
        data = series([.01] * 36)
        rows = savings.compare(data, 100, 0, 3, 0)
        self.assertEqual([row.share for row in rows], [1, .8, .6, .4, 0])
        self.assertEqual(rows[-1].middle.final, 100)
        for args in ((0, 0, 3, 1, 0), (-1, 10, 3, 1, 0), (math.inf, 0, 3, 1, 0),
                     (0, math.nan, 3, 1, 0), (1, 0, 2, 1, 0), (1, 0, 3.5, 1, 0),
                     (1, 0, 21, 1, 0), (1, 0, 3, 1.1, 0), (1, 0, 3, 1, .051)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                savings.plan(data, *args)
