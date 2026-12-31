"""Tax on pensions and savings (PLAN item 17), against published worked examples."""

import unittest

from src.huginn_muninn import goal, my_plan, savings, tax

# 2026, with the credit as it stood when smartepenger.no worked its examples (page of 21 May 2026).
SPRING_2026 = tax.Rates(2026, 114540, 75400,
                        ((226100, 0.017), (318300, 0.040), (725050, 0.137), (980100, 0.168), (1467200, 0.178)),
                        37600, ((284950, 0.167), (436050, 0.060)))


def series(rates):
    month, rows = '1991-01', []
    for rate in rates:
        rows.append(savings.Month(month, rate, 0.001))
        month = savings.next_month(month)
    return tuple(rows)


def nok(amount):
    return f'{round(amount)} kr'


class YearlyTest(unittest.TestCase):
    def test_ask_deposits_come_out_first(self):
        self.assertEqual(tax.ask_withdrawal(100, 100), (0, 0))
        self.assertEqual(tax.ask_withdrawal(100, 0), (100, 0))
        # Of 151 paid in, 51 remains after year one and buys 50 the next year.
        paid, gains = 151, []
        for _ in range(3):
            gain, paid = tax.ask_withdrawal(100, paid)
            gains.append(gain)
        self.assertEqual(gains, [0, 50, 100])
        self.assertEqual(sum(gains), 300 - (151 - 1))
        self.assertAlmostEqual(tax.ask_withdrawal(0, 102)[1], 100)

    def test_published_examples(self):
        for pension, before, credit, after in ((250000, 26369, 37600, 0), (300000, 40769, 35087, 5682),
                                               (350000, 55898, 26737, 29161), (500000, 102548, 8529, 94019)):
            self.assertAlmostEqual(tax.yearly(pension, old_age=False, rates=SPRING_2026), before, delta=1)
            self.assertAlmostEqual(tax.credit(pension, SPRING_2026), credit, delta=1)
            self.assertAlmostEqual(tax.yearly(pension, rates=SPRING_2026), after, delta=1)

    def test_highest_marginal_rates_in_the_ministrys_table(self):
        self.assertAlmostEqual(tax.yearly(2_000_001) - tax.yearly(2_000_000), 0.450, places=3)
        # Between the two credit steps: 22 + 4 + 5.1 + 19.1 = 50.2%.
        self.assertAlmostEqual(tax.yearly(400_001) - tax.yearly(400_000), 0.502, places=3)

    def test_never_negative_and_rising(self):
        taxes = [tax.yearly(amount) for amount in range(0, 1_600_000, 5000)]
        self.assertEqual(taxes[0], 0)
        self.assertTrue(all(a <= b for a, b in zip(taxes, taxes[1:])))

    def test_only_the_gain_is_taxed(self):
        base = tax.yearly(400_000)
        self.assertAlmostEqual(tax.yearly(400_000, share_gain=10_000) - base, 3784)
        self.assertAlmostEqual(tax.yearly(400_000, other_gain=10_000) - base, 2200)
        self.assertEqual(tax.gain_share(0, 0, [], 10), 0)
        self.assertEqual(tax.gain_share(100, 1000, [], 0), 0)  # a loss is not a negative gain
        self.assertAlmostEqual(tax.gain_share(2000, 1000, [0] * 12, 0), 1 - 1000 / 1.02 / 2000)
        self.assertAlmostEqual(tax.gain_share(2400, 0, [100] * 12, 0), 0.5, delta=0.01)


class InHandTest(unittest.TestCase):
    rates = series([0.004] * 300)

    def inputs(self, **changes):
        return goal.DEFAULTS | {'age': 55, 'stop_age': 67, 'monthly': 2000, 'employer': 1000, 'wanted': 25000,
                                'state_pension': {67: 20000}, 'saved': 100000, 'workplace': 300000, 'until_age': 87} | changes

    def test_ask_and_ordinary_withdrawals(self):
        # Three years at 200,000 from each account. ASK deposits at the stop are 302,000.
        base = self.inputs(age=66, until_age=70, saved=1200000, paid_in=0, share=60,
                           monthly=0, employer=0, workplace=0, state_pension={}, fee=0)
        rates = series([0] * 12)
        plain = goal.plan(rates, base, 67)
        for share, ordinary_shares in ((60, 40000), (30, 0), (100, 200000)):
            given = base | {'share': share, 'ask': {'saved': 600000, 'fraction': .5, 'paid_in': 302000 * 1.02}}
            flat = tuple(savings.Month(row.month, 0, 0) for row in rates)
            plan = goal.plan(flat, given, 67)
            self.assertEqual(plan.middle.income, 400000 / 12)
            hand = my_plan.in_hand(plan, given, 67, 70)
            # The final year has no deposits left. All ASK gains count as shares.
            due = .22 * ((200000 + ordinary_shares) * 1.72 + 200000 - ordinary_shares - tax.RATES.personal)
            self.assertAlmostEqual(hand.least, (400000 - due) / 12)
            self.assertAlmostEqual(hand.tax, due / 12)
        empty = base | {'ask': {'saved': 0, 'fraction': 0}}
        self.assertEqual(my_plan.in_hand(plain, base, 67, 70),
                         my_plan.in_hand(goal.plan(rates, empty, 67), empty, 67, 70))

    def test_ask_deposits_cover_first_year_before_tax(self):
        rates = series([0] * 12)
        given = self.inputs(age=66, saved=400000, monthly=0, workplace=0, employer=0,
                            state_pension={}, fee=0, ask={'saved': 400000, 'fraction': 1, 'paid_in': 408000})
        plan = goal.plan(rates, given, 67)
        self.assertAlmostEqual(my_plan.in_hand(plan, given, 67, 68, 400000 / 12).tax, 0)
        given['ask']['paid_in'] = 0
        self.assertAlmostEqual(my_plan.in_hand(plan, given, 67, 68, 400000 / 12).tax,
                               tax.yearly(0, 400000, old_age=False) / 12)

    def test_a_pension_alone_is_the_tax_on_it(self):
        given = self.inputs(saved=0, monthly=0, workplace=0, employer=0)
        plan = goal.plan(self.rates, given, 67)
        self.assertAlmostEqual(my_plan.in_hand(plan, given, 67, 87).least, 20000 - tax.yearly(240000) / 12)

    def test_after_tax_is_less_and_rises_with_saving(self):
        amounts = []
        for monthly in (0, 2000, 6000):
            given = self.inputs(monthly=monthly)
            plan = goal.plan(self.rates, given, 67)
            amounts.append(my_plan.in_hand(plan, given, 67, 87).least)
            self.assertLessEqual(amounts[-1], plan.middle.income + 0.01)
        self.assertEqual(amounts, sorted(amounts))

    def test_no_pension_credit_before_the_state_pension(self):
        given = self.inputs(age=50, stop_age=62, saved=0, monthly=0, workplace=4_000_000)
        plan = goal.plan(self.rates, given, 62)
        work = 12 * goal.pensions(62, 87, 67, plan.state, plan.middle.workplace)[0][1]
        low = my_plan.in_hand(plan, given, 62, 63).least
        self.assertAlmostEqual(low, (work - tax.yearly(work, old_age=False)) / 12)

    def test_the_goal_and_the_cards(self):
        given = self.inputs()
        found = my_plan.ways(self.rates, given, 35000, 67)
        hand = my_plan.goal_in_hand(self.rates, given, 35000, found[0].typical, 67)
        self.assertTrue(25000 < hand.least < 35000, hand)
        self.assertIsNone(my_plan.goal_in_hand(self.rates, given, 15000, 0, 67))
        track = my_plan.tracks(self.rates, given, 67)[0]
        self.assertIn('is left in your hand', my_plan.ways_card(found, given, 35000, track, nok, hand))
        self.assertIn('pensions alone', my_plan.ways_card(found, given, 15000, track, nok, None))
        rich = given | {'state_pension': {67: 35000}}
        self.assertIn('After tax, at least about', my_plan.summary_card(my_plan.tracks(self.rates, rich, 67)[0], rich, 67, nok))
        self.assertTrue(all(lever.hand for lever in my_plan.levers(self.rates, given, 67)))


    def test_review_round_40(self):
        def text(rates=self.rates, stop=67, **changes):
            given = self.inputs(stop_age=stop, **changes)
            return my_plan.summary_card(my_plan.tracks(rates, given, stop)[0], given, stop, nok)
        # Tax in the years with a workplace pension is not called "no tax" because later years have none.
        big = text(monthly=0, saved=0, workplace=500000, employer=2000, state_pension={67: 25000})
        self.assertIn('in the years when tax comes off', big)
        self.assertNotIn('Almost no tax', big)
        # Only a gain on own savings, or nothing at all: no words about pensions.
        self.assertIn('Almost no tax', text(state_pension={}, workplace=0, employer=0, saved=500000, monthly=0))
        self.assertIn('Almost no tax', text(state_pension={}, workplace=0, employer=0, saved=0, monthly=0))
        # More saving never leaves less, also when another period becomes the typical one.
        varied = series([0.02] * 60 + [-0.01] * 40 + [0.015] * 50 + [-0.004] * 60 + [0.008] * 90)
        for stop, work in ((62, 3000000), (62, 800000), (67, 800000)):
            left = []
            for monthly in range(0, 9000, 600):
                given = self.inputs(stop_age=stop, monthly=monthly, saved=0, workplace=work, state_pension={67: 25000})
                left.append(my_plan.in_hand(goal.plan(varied, given, stop), given, stop, 87).least)
            self.assertTrue(all(a <= b + 1 for a, b in zip(left, left[1:])), (stop, work, left))
        # The amount after tax stands with the typical amount, not the worst one.
        given = self.inputs()
        found = my_plan.tracks(self.rates, given, 67)
        body = my_plan.shorter_body(found[1], given, 67, nok, found[0])
        self.assertLess(body.index('fter tax') if 'fter tax' in body else body.index('no tax'), body.index('worst period'))


if __name__ == '__main__':
    unittest.main()
