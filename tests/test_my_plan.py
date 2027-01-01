"""My plan (PLAN item 17), on made-up holdings, prices and returns."""

import json
import random
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.huginn_muninn import fund_prices, goal, my_plan, savings
from src.huginn_muninn.holdings import Holding

TODAY = date(2026, 6, 20)
FUND, BOND = 'NO0000000001', 'NO0000000002'


def nok(amount):
    return f'{round(amount)} kr'


def series(rates):
    month, rows = '1991-01', []
    for rate in rates:
        rows.append(savings.Month(month, rate, 0.001))
        month = savings.next_month(month)
    return tuple(rows)


def prices(start, end, price=lambda day: 100.0):
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    return [(day, price(day)) for day in days if day.weekday() < 5]


def fund(**changes):
    return Holding(**({'name': 'Fund', 'kind': 'spy', 'amount_nok': 1000, 'isin': FUND, 'units': 10.0,
                       'units_on': '2026-06-01', 'monthly_nok': 200, 'monthly_day': 15} | changes))


def inputs(**changes):
    return goal.DEFAULTS | {'age': 50, 'stop_age': 60, 'monthly': 1000, 'wanted': 10000, 'state_pension': {67: 5000},
                            'saved': 100000, 'workplace': 100000, 'until_age': 87} | changes


class ToDoTest(unittest.TestCase):
    def do(self, rows, today=TODAY, worths=None, problems=(), **changes):
        return my_plan.to_do(rows, worths or {}, dict.fromkeys(problems, 'x'), inputs(**changes), today)

    def test_nothing_to_do_and_what_comes_next(self):
        self.assertEqual(self.do([fund()]), (None, 'Next: December 2026, read off your units (andeler) again. '
                                                   'The last reading is then six months old.'))
        now, later = self.do([fund(kind='other', units_on='2026-11-01')], date(2026, 11, 20))
        self.assertIsNone(now)
        self.assertIn('early January 2027', later)
        # Once January has passed without a payout it is not asked for again.
        now, later = self.do([fund(kind='other', units_on='2026-11-01')], date(2027, 1, 20))
        self.assertIsNone(now)
        self.assertIn('May 2027', later)

    def test_each_reason_in_order(self):
        self.assertIn('Add your holdings', self.do([])[0])
        old = fund(units_on='2025-12-01')
        self.assertIn('over six months old', self.do([old], problems=[old])[0])
        row = fund()
        row = fund(kind='other')
        worth = fund_prices.Value(1000, 10, 100, TODAY, 0, date(2025, 12, 31))
        self.assertIn('fell sharply at year end', self.do([row], worths={row: worth})[0])
        self.assertIn('Look again tomorrow', self.do([row], problems=[row])[0])
        self.assertIn('what you want a month', self.do([row], wanted=0)[0])
        self.assertIn('state pension estimate', self.do([row], state_pension={})[0])


    def test_review_round_36(self):
        # A share fund that falls in the first days of January has had no payout.
        row = fund()
        worth = fund_prices.Value(1000, 10, 100, TODAY, 0, date(2026, 1, 5))
        self.assertIsNone(self.do([row], worths={row: worth})[0])
        late = fund_prices.Value(1000, 10, 100, TODAY - timedelta(days=11), 0)
        self.assertIn('newest price is old for Fund', self.do([row], worths={row: late})[0])
        self.assertIn('start month has come', self.do([row], new_job={'months': 0})[0])


class ChangeTest(unittest.TestCase):
    def month(self, row, history, today=TODAY):
        worth = fund_prices.value(row, history, today)
        return my_plan.change([row], {row: worth}, {row.isin: history}, today), worth

    def test_payments_and_market_make_up_the_change(self):
        history = prices(date(2026, 1, 1), date(2026, 6, 19), lambda day: 110.0 if day >= date(2026, 6, 18) else 100.0)
        found, worth = self.month(fund(), history)
        self.assertEqual(found.since, date(2026, 5, 19))
        self.assertEqual(found.paid, 200)  # 15 June; 15 May came before the month began
        self.assertAlmostEqual(found.before, 1000)
        self.assertAlmostEqual(worth.amount, 12 * 110)
        self.assertAlmostEqual(found.market, 120)

    def test_a_payment_already_in_the_units_read_is_still_counted(self):
        history = prices(date(2026, 1, 1), date(2026, 6, 19))
        found, _ = self.month(fund(units_on='2026-06-18'), history)
        self.assertEqual((found.paid, round(found.before), round(found.market)), (200, 800, 0))

    def test_a_weekend_payment_is_bought_at_the_next_price(self):
        history = prices(date(2026, 1, 1), date(2026, 6, 19))
        self.assertEqual(self.month(fund(monthly_day=14), history)[0].paid, 200)  # a Sunday
        # The month starts on Friday 15 May; a payment on Saturday 16 is bought on Monday 18, inside it.
        short = [point for point in history if point[0] <= date(2026, 6, 15)]
        self.assertEqual(self.month(fund(monthly_day=16), short)[0].paid, 200)

    def test_year_end_payouts_jumps_and_short_histories_are_left_out(self):
        def fall(day):
            return 93.0 if day >= date(2026, 12, 31) else 100.0
        row = fund(units_on='2027-01-08', kind='other')
        found, _ = self.month(row, prices(date(2026, 6, 1), date(2027, 1, 15), fall), date(2027, 1, 16))
        self.assertIsNone(found)
        self.assertIsNone(self.month(fund(), prices(date(2026, 6, 1), date(2026, 6, 19)))[0])
        other = Holding('House', 'other', 5)
        history = prices(date(2026, 1, 1), date(2026, 6, 19))
        row = fund()
        both = my_plan.change([row, other], {row: fund_prices.value(row, history, TODAY)}, {FUND: history}, TODAY)
        self.assertEqual(both.left_out, ('House',))

    def test_a_fund_with_old_prices_is_not_last_month(self):
        history = prices(date(2026, 1, 1), date(2026, 3, 2))
        self.assertIsNone(self.month(fund(units_on='2026-02-01'), history)[0])

    def test_an_ordinary_january_fall_of_a_share_fund_counts(self):
        history = prices(date(2026, 6, 1), date(2027, 1, 15), lambda day: 97.0 if day >= date(2027, 1, 5) else 100.0)
        found, _ = self.month(fund(units_on='2026-12-01', monthly_nok=0), history, date(2027, 1, 16))
        self.assertAlmostEqual(found.market, -30)

    def test_splits_and_payouts_are_not_falls(self):
        split = [(date(2026, 3, day), price) for day, price in ((2, 200.0), (3, 100.0), (4, 90.0))]
        self.assertAlmostEqual(my_plan.below_top([fund()], {FUND: split})[1], 0.1)
        payout = [(date(2025, 12, 30), 100.0), (date(2025, 12, 31), 93.0), (date(2026, 1, 2), 93.0)]
        self.assertAlmostEqual(my_plan.below_top([fund(kind='other')], {FUND: payout})[1], 0)

    def test_the_lines_shown_add_up(self):
        found = my_plan.Change(TODAY, 1000.4, 1300.9, 200.0, ())
        text = my_plan.change_body(1301, found, nok, str)
        for amount in ('+301 kr', '+200 kr', '+101 kr'):
            self.assertIn(amount, text)

    def test_below_top_uses_the_largest_fund(self):
        rows = [fund(), fund(name='Small', isin=BOND, amount_nok=1)]
        history = {FUND: [(TODAY, 100.0), (TODAY, 200.0), (TODAY, 150.0)], BOND: [(TODAY, 1.0)]}
        self.assertEqual(my_plan.below_top(rows, history), ('Fund', 0.25))
        self.assertIsNone(my_plan.below_top([Holding('House', 'other', 5)], {}))


class TrackTest(unittest.TestCase):
    rates = series([0.004, -0.003, 0.006] * 80)

    def test_ask_file_and_matching(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'goal.json'
            for bad in (True, 12, [], 'Fund', {}, {'holdings': 'Fund'}, {'holdings': [[], None]}):
                path.write_text(json.dumps({'ask': bad}))
                self.assertNotIn('ask', goal.load(path))
            names = ['Fund', 'Fund', 'fund', 'Pension: X', None]
            path.write_text(json.dumps({'ask': {'holdings': names, 'paid_in': True}}))
            rows = [fund(amount_nok=25000, monthly_nok=0), fund(name='Other', monthly_nok=0, amount_nok=75000),
                    fund(name='Pension: X')]
            given = my_plan.accounts(inputs(ask=goal.load(path)['ask']), rows)
            self.assertEqual(given['ask']['missing'], ['fund', 'Pension: X'])
            self.assertEqual(given['ask']['saved'], 25000)
            self.assertEqual(given['ask']['fraction'], .25)
            self.assertNotIn('paid_in', given['ask'])
            self.assertIn('25000 kr as paid in', my_plan.gain_text(given, nok))

    def test_ask_text_asks_only_for_what_is_missing(self):
        def text(**changes):
            return my_plan.gain_text(inputs(saved=100, **changes), nok)
        full = {'saved': 60, 'fraction': 1, 'paid_in': 50}
        self.assertNotIn('goal.json', text(ask=full, paid_in=30))
        self.assertIn('other savings we count 30 kr', text(ask=full, paid_in=30))
        self.assertIn('goal.json', text(ask=full))
        self.assertNotIn('other savings', text(ask=full | {'saved': 100}))
        self.assertNotIn('goal.json', text(ask=full | {'saved': 100}))
        # Only names that are not in the list: the same text as without an ASK.
        self.assertEqual(text(ask={'saved': 0, 'fraction': 0}), text())

    def test_ask_follows_changed_payments(self):
        rows = [fund(amount_nok=25000, monthly_nok=600), fund(name='Other', amount_nok=75000, monthly_nok=400)]
        job = {'months': 6, 'monthly': 5000, 'employer': 500, 'state_pension': {}}
        base = inputs(age=59, fee=0, new_job=job, wanted=0)
        given = my_plan.accounts(base | {'ask': {'holdings': ['Fund'], 'paid_in': 5000}}, rows)
        rates = series([0] * 24)
        plan = goal.plan(rates, given, 60, job)
        self.assertAlmostEqual(plan.middle.ask, 25000 + 6 * 600 + 6 * 3000)
        self.assertEqual(plan.middle.income, goal.plan(rates, base, 60, job).middle.income)
        levers = my_plan.levers(rates, given, 60)
        self.assertEqual(len(levers), 4)
        for lever in levers:
            self.assertIsNotNone(lever.hand)
        new = next(lever for lever in levers if 'new job' in lever.label)
        self.assertEqual(new.hand, my_plan.in_hand(plan, given, 60, 87, job=job))
        changed = given | {'monthly': 3000}
        plan = goal.plan(rates, changed, 60)
        self.assertAlmostEqual(plan.middle.ask, 25000 + 12 * 1800)
        self.assertEqual(my_plan.goal_in_hand(rates, given, 9000, 3000, 60),
                         my_plan.in_hand(plan, changed, 60, 87, 9000))
        long, short = my_plan.tracks(rates, given, 60)
        self.assertEqual(short.plan.middle.ask, long.plan.middle.ask)
        self.assertIn('77', my_plan.shorter_body(short, given, 60, nok, long))

    def test_colours_follow_worst_and_middle(self):
        varied = series([0.02] * 60 + [-0.005] * 60 + [0.01] * 120)
        plan = goal.plan(varied, inputs(), 60)
        worst, middle = int(plan.worst.income), int(plan.middle.income)  # whole kroner, not as shown
        self.assertLess(worst, middle)
        for wanted, colour in ((worst, 'green'), (worst + 2, 'yellow'), (middle, 'yellow'), (middle + 2, 'red'), (0, None)):
            self.assertEqual(my_plan.tracks(varied, inputs(wanted=wanted), 60)[0].colour, colour, wanted)

    def test_the_shorter_payout_is_shown_only_when_it_is_shorter(self):
        self.assertEqual([t.until for t in my_plan.tracks(self.rates, inputs(), 60)], [87, 77])
        self.assertEqual([t.until for t in my_plan.tracks(self.rates, inputs(until_age=77), 60)], [77])
        self.assertEqual([t.until for t in my_plan.tracks(self.rates, inputs(until_age=75), 60)], [75])

    def test_levers_are_the_goal_page_figures_sorted(self):
        given = inputs(wanted=0, new_job={'monthly': 5000, 'employer': 2000, 'months': 12})
        found = my_plan.levers(self.rates, given, 60)
        self.assertEqual([lever.extra for lever in found], sorted((lever.extra for lever in found), reverse=True))
        self.assertEqual(len(found), 4)
        now = goal.plan(self.rates, given, 60).middle.income
        extra = goal.plan(self.rates, given | {'monthly': 1500}, 60).middle.income - now
        self.assertIn(extra, [lever.extra for lever in found])
        self.assertTrue(any(lever.label == 'A new job in 12 months: you save 5\u00a0000 kr, your employer pays 2\u00a0000 kr'
                            for lever in found), found)
        self.assertEqual(len(my_plan.levers(self.rates, inputs(wanted=0, new_job={}), 60)), 3)

    def test_the_extra_adds_up_with_the_totals_shown(self):
        track = my_plan.tracks(self.rates, inputs(), 60)[0]
        now = my_plan.hundreds(track.plan.middle.income)
        lever = my_plan.Lever('x', now + 349 - track.plan.middle.income)
        text = my_plan.levers_card([lever], track, inputs(), nok)
        self.assertIn(f'<span>{now + 300} kr</span>', text)
        self.assertIn('+300 kr a month', text)

    def test_last_working_year(self):
        given = inputs(age=59, new_job={'months': 6, 'monthly': 5000})
        labels = [lever.label for lever in my_plan.levers(self.rates, given, 60)]
        self.assertIn('Work one more year', labels)
        self.assertTrue(any('new job in 6 months' in label for label in labels))
        last = given | {'new_job': {'months': 11, 'last_month': True, 'monthly': 5000}}
        self.assertTrue(any('new job in 11 months' in lever.label for lever in my_plan.levers(self.rates, last, 60)))
        track = my_plan.tracks(self.rates, given, 60)[0]
        self.assertIn('uncertainty', my_plan.meaning_body(track, given, 60, 229, 20, nok))

    def test_growth_is_explained_with_the_plans_own_amounts(self):
        def text(rates=self.rates, separate=2, **changes):
            given = inputs(**changes)
            return my_plan.growth_body(my_plan.tracks(rates, given, 60)[0], given, 60, separate, nok)
        flat = text(series([0] * 130), fee=0)  # without growth, what went in is what comes out
        self.assertEqual(flat.count('<span>220000 kr</span>'), 4)
        grown = text(series([0.01] * 130), fee=0)
        pot = 100000 * 1.01 ** 120 + 1000 * sum(1.01 ** i for i in range(1, 121))
        self.assertEqual(grown.count(f'<span>{my_plan.hundreds(pot)} kr</span>'), 3)
        self.assertIn('<span>220000 kr</span>', grown)
        self.assertIn('2 10-year periods have passed', grown)
        self.assertIn('1 10-year period has passed', text(separate=1))
        self.assertNotIn('Your plan is set', grown)
        self.assertIn('60% shares; the rest', text(share=60))
        self.assertIn('0% shares, so it uses', text(share=0))
        self.assertNotIn('a month for', text(monthly=0))
        self.assertNotIn('Savings today plus', text(monthly=0, saved=0))

    def test_one_more_year_needs_the_history(self):
        labels = [lever.label for lever in my_plan.levers(self.rates[:120], inputs(new_job={}), 60)]
        self.assertNotIn('Work one more year', labels)

    def test_cards_say_what_is_short_and_escape(self):
        given = inputs(wanted=50000)
        found = my_plan.tracks(self.rates, given, 60)
        text = my_plan.summary_card(found[0], given, 60, nok)
        self.assertIn('Not yet', text)
        self.assertIn('a month is missing', text)
        self.assertIn('You have 10 years', text)
        self.assertIn('Neither reaches', my_plan.shorter_body(found[1], given, 60, nok, found[0]))
        self.assertIn('&lt;b&gt;', my_plan.fall_card(('<b>', 0.3), '<i>', ''))
        self.assertNotIn('<i>', my_plan.fall_card(None, '<i>', ''))

    def test_the_saving_said_to_close_the_gap_does(self):
        varied = series([0.02] * 60 + [-0.005] * 60 + [0.01] * 120)
        given = inputs(wanted=12000)
        track = my_plan.tracks(varied, given, 60)[0]
        self.assertEqual(track.colour, 'red')
        more = goal.round_up(track.plan.needed_middle) - given['monthly']
        self.assertIn(f'Saving about {more} kr', my_plan.summary_card(track, given, 60, nok))
        after = my_plan.tracks(varied, given | {'monthly': given['monthly'] + more}, 60)[0]
        self.assertEqual(after.colour, 'yellow')
        found = my_plan.levers(varied, given, 60)
        self.assertEqual(len(found), 4)
        lever, = [lever for lever in found if lever.label == f'Save {my_plan._spaced(more)} kr more a month']
        self.assertIn('Reaches your goal', my_plan.levers_card([lever], track, given, nok))

    def test_the_goals_on_the_slider(self):
        choices = my_plan.goal_choices(12000)
        self.assertEqual((choices[0], choices[-1], len(choices)), (2000, 42000, 41))
        for wanted in (1, 999, 1000, 1001, 5250, 30000):
            choices = my_plan.goal_choices(wanted)
            self.assertIn(wanted, choices)
            self.assertGreater(choices[0], 0)

    def test_each_way_reaches_the_goal(self):
        varied = series([0.02] * 60 + [-0.005] * 60 + [0.01] * 130)
        job = {'monthly': 3000, 'employer': 2000, 'months': 6}
        given = inputs(wanted=12000, new_job=job)
        before = None
        for wanted in (12000, 17000, 22000):
            found = my_plan.ways(varied, given, wanted, 60)
            self.assertEqual(len(found), 3)
            for way, stop in zip(found[:2], (60, 61)):  # the saving shown is enough, and 200 kr less is not
                for saving, start in ((way.typical, 'middle'), (way.worst, 'worst')):
                    def income(amount):
                        return getattr(goal.plan(varied, given | {'monthly': amount}, stop), start).income
                    self.assertGreaterEqual(income(saving), wanted - 0.01)
                    self.assertLess(income(saving - 200), wanted)
            new = job | {'state_pension': {}}
            self.assertGreaterEqual(goal.plan(varied, given, 60, new | {'monthly': found[2].typical}).middle.income, wanted - 0.01)
            self.assertLess(goal.plan(varied, given, 60, new | {'monthly': found[2].typical - 200}).middle.income, wanted)
            self.assertTrue(all(way.worst >= way.typical for way in found))
            if before:
                self.assertTrue(all(a.typical < b.typical for a, b in zip(before, found)))
            before = found
        # The goal now takes what "In short" says.
        track = my_plan.tracks(varied, given, 60)[0]
        more = my_plan.ways(varied, given, 12000, 60)[0].typical - given['monthly']
        self.assertIn(f'Saving about {more} kr', my_plan.summary_card(track, given, 60, nok))

    def test_the_card_for_a_goal(self):
        def text(wanted, stop=60, **changes):
            given = inputs(stop_age=stop, **changes)
            return my_plan.ways_card(my_plan.ways(self.rates, given, wanted, stop), given, wanted,
                                     my_plan.tracks(self.rates, given, stop)[0], nok)
        enough = text(9000, monthly=50000)
        self.assertIn('less than now', enough)
        self.assertNotIn('<span>50000 kr a month</span>', enough)  # what it takes, not what is saved now
        self.assertIn('enough in the worst period since 1991 too', enough)
        self.assertNotIn('more than now', enough)
        self.assertIn('more than now', text(50000))
        self.assertIn('(your goal now)', text(10000))
        self.assertNotIn('(your goal now)', text(11000))
        # Review round 38: a state pension for working longer than planned is a best case.
        self.assertIn('Stopping at 60 normally gives less', text(50000))
        self.assertNotIn('normally gives less', text(50000, 67, age=55))

    def test_review_round_39(self):
        varied = series([0.02] * 60 + [-0.005] * 60 + [0.01] * 120)
        given = inputs(monthly=50000, new_job={'monthly': 3000, 'employer': 2000})
        # A lower goal shows the lower saving it takes, for every way.
        way = my_plan.ways(varied, given, 9000, 60)[0]
        self.assertLess(way.worst, 50000)
        self.assertGreaterEqual(goal.plan(varied, given | {'monthly': way.typical}, 60).middle.income, 9000 - 0.01)
        # Nothing needed in any period: no word about periods where it was too little.
        found = my_plan.ways(varied, given, 100, 60)
        self.assertEqual({(way.typical, way.worst) for way in found}, {(0, 0)})
        track = my_plan.tracks(varied, given, 60)[0]
        self.assertNotIn('too little', my_plan.ways_card(found, given, 100, track, nok))
        self.assertIn('too little', my_plan.ways_card(my_plan.ways(varied, given, 20000, 60), given, 20000, track, nok))
        # The new job also counts a state pension for working longer than planned.
        job = my_plan.ways(varied, given, 20000, 60)[-1]
        self.assertIn('A higher salary normally gives more', job.note)
        self.assertIn('Stopping at 60 normally gives less', job.note)

    def test_a_goal_is_not_reached_by_rounding(self):  # outside review, fault 8
        self.assertFalse(my_plan.reaches(29951, 30000))
        self.assertTrue(my_plan.reaches(29999.9999, 30000))
        # What is missing agrees with the amounts shown (review round 47).
        self.assertEqual(my_plan.missing(29951, 30000, nok), 'less than 100 kr')
        self.assertEqual(my_plan.missing(29940, 30000, nok), 'about 100 kr')
        self.assertEqual(my_plan.missing(28040, 30000, nok), 'about 2000 kr')
        varied = series([0.02] * 60 + [-0.005] * 60 + [0.01] * 120)
        plan = goal.plan(varied, inputs(), 60)
        for outcome, colour in ((plan.middle, 'red'), (plan.worst, 'yellow')):
            wanted = int(outcome.income) + 2  # the same as the income when rounded to 100 kr, or nearly
            given = inputs(wanted=wanted)
            found = my_plan.tracks(varied, given, 60)
            self.assertEqual(found[0].colour, colour)
            self.assertIn('less than 100 kr', my_plan.summary_card(found[0], given, 60, nok))
            way = my_plan.ways(varied, given, wanted, 60)[0]
            enough = goal.plan(varied, given | {'monthly': way.typical if colour == 'red' else way.worst}, 60)
            self.assertTrue(my_plan.reaches((enough.middle if colour == 'red' else enough.worst).income, wanted))
        given = inputs(wanted=30000)
        track = my_plan.tracks(varied, given, 60)[0]
        now = track.plan.middle.income
        text = my_plan.levers_card([my_plan.Lever('x', my_plan.hundreds(now) + 1 - now if my_plan.hundreds(now) >= now else 0.6)],
                                   track, given, nok)
        self.assertIn('Less than 100 kr more a month', text)
        self.assertNotIn('+0', text)
        for total, said in ((29951, 'Less than 100 kr short'), (30000, 'Reaches your goal'), (29900, None)):
            text = my_plan.levers_card([my_plan.Lever('x', total - now)], track, given, nok)
            for words in ('Less than 100 kr short', 'Reaches your goal'):
                self.assertEqual(words in text, words == said, total)

    def test_the_summary_for_each_colour(self):
        varied = series([0.02] * 60 + [-0.005] * 60 + [0.01] * 120)
        for wanted, said in ((1000, 'even in the worst period'), (0, 'no goal to compare with')):
            given = inputs(wanted=wanted)
            self.assertIn(said, my_plan.summary_card(my_plan.tracks(varied, given, 60)[0], given, 60, nok))
        plan = goal.plan(varied, inputs(), 60)
        given = inputs(wanted=int(plan.middle.income))
        self.assertIn('too little', my_plan.summary_card(my_plan.tracks(varied, given, 60)[0], given, 60, nok))

    def test_where_the_income_comes_from(self):
        given = inputs(age=55, stop_age=67)
        text = my_plan.summary_card(my_plan.tracks(self.rates, given, 67)[0], given, 67, nok)
        self.assertIn('Of this, 5000 kr is your state pension', text)
        given = inputs()  # stops before the state pension starts
        self.assertNotIn('Of this', my_plan.summary_card(my_plan.tracks(self.rates, given, 60)[0], given, 60, nok))

    def test_review_round_37(self):
        # A goal that is not a whole hundred: the advice still clears red, and is never "0 kr more".
        varied = series([0.02] * 60 + [-0.005] * 60 + [0.01] * 120)
        for wanted in range(9000, 13000, 37):
            given = inputs(wanted=wanted)
            track = my_plan.tracks(varied, given, 60)[0]
            text = my_plan.summary_card(track, given, 60, nok)
            if track.colour != 'red':
                self.assertNotIn('is missing', text)
                continue
            more = goal.round_up(track.plan.needed_middle) - given['monthly']
            self.assertGreater(more, 0, wanted)
            after = my_plan.tracks(varied, given | {'monthly': given['monthly'] + more}, 60)[0]
            self.assertNotEqual(after.colour, 'red', wanted)
        given = inputs(state_pension={})
        self.assertIn('No state pension is counted', my_plan.summary_card(my_plan.tracks(varied, given, 60)[0], given, 60, nok))
        given = inputs(age=55, stop_age=62, until_age=71, workplace=0, employer=0)
        self.assertNotIn('workplace pension until', my_plan.after_text(my_plan.tracks(varied, given, 62)[0], given, 62, nok))
        given = inputs(stop_age=65, saved=50000, workplace=0, state_pension={67: 20000})
        found = my_plan.tracks(varied, given, 65)
        self.assertIn('would not give more', my_plan.shorter_body(found[1], given, 65, nok, found[0]))

    def test_what_is_left_afterwards(self):
        def text(stop, **changes):
            given = inputs(age=55, stop_age=stop, **changes)
            return my_plan.after_text(my_plan.tracks(self.rates, given, stop)[-1], given, stop, nok)
        early = text(62, until_age=71, state_age=75)
        self.assertIn('used up at 71', early)
        self.assertIn('a month from 75, and your workplace pension until 77', early)
        self.assertIn('and your workplace pension until 80', text(70, until_age=77))
        self.assertNotIn('and your workplace', text(62, until_age=87))

    def test_a_job_cut_to_the_last_month_is_not_shown(self):
        found = my_plan.levers(self.rates, inputs(wanted=0, new_job={'monthly': 5000, 'months': 119}), 60)
        self.assertEqual(len(found), 3)

    def test_fall_sentences(self):
        fall = savings.Fall(0.58, '2000-08', '2003-01', '2014-06', 166)
        self.assertIn('twice', my_plan.fall_history((0, (fall, fall))))
        self.assertIn('58% and took 14 years', my_plan.fall_history((0, (fall,))))
        self.assertIn('no fall', my_plan.fall_history((0, ())))
        self.assertIn('Now your rule counts', my_plan.fall_card(('Fund', 0.2), 'Wait', ''))
        self.assertNotIn('Now your rule', my_plan.fall_card(('Fund', 0.5), None, ''))
        self.assertNotIn('Now your rule', my_plan.fall_card(('Fund', 0.199), 'Wait', ''))


class MonthAgoTest(unittest.TestCase):
    rates = series([0.004, -0.003, 0.006] * 80)
    history = {FUND: prices(date(2026, 1, 1), date(2026, 6, 19), lambda day: 110.0 if day >= date(2026, 6, 18) else 100.0),
               BOND: prices(date(2026, 1, 1), date(2026, 6, 19), lambda day: 90.0 if day >= date(2026, 6, 18) else 100.0)}
    rows = [fund(units=5000.0, monthly_nok=20000),
            fund(name='Pension: Fund', isin=BOND, units=3000.0, monthly_nok=0)]

    def month(self, rows=None, age_then=50, **changes):
        rows = rows or self.rows
        worths = {row: fund_prices.value(row, self.history[row.isin], TODAY) for row in rows if row.isin}
        pots = {'saved': sum(worths[row].amount for row in rows if row.isin == FUND),
                'workplace': sum(worths[row].amount for row in rows if row.isin == BOND)}
        given = inputs(**(pots | changes))
        return my_plan.month_ago(self.rates, given, 60, age_then, rows, worths, self.history, TODAY), given

    def test_a_month_ago_is_the_plan_with_the_savings_of_then(self):
        found, given = self.month()
        income = lambda **pots: goal.plan(self.rates, given | pots, 60).middle.income
        then = income(saved=500000, workplace=300000)
        paid = income(saved=520000, workplace=300000)
        now = income(saved=5200 * 110, workplace=3000 * 90)
        self.assertEqual(found.since, date(2026, 5, 19))
        self.assertAlmostEqual(found.before.plan.middle.income, then)
        self.assertAlmostEqual(found.now.plan.middle.income, now)
        self.assertAlmostEqual(found.paid, paid - then)
        self.assertAlmostEqual(found.market, now - paid)
        self.assertEqual(found.older, 0)

    def test_month_ago_rewinds_the_ask_too(self):
        found, given = self.month(ask={'holdings': ['Fund'], 'saved': 572000, 'fraction': 1})
        self.assertAlmostEqual(found.before.plan.middle.ask, found.before.plan.middle.own)
        self.assertAlmostEqual(found.now.plan.middle.ask, found.now.plan.middle.own)
        self.assertEqual(found.older, 0)
        self.assertEqual(found.market, self.month()[0].market)

    def test_birthday_with_one_year_left(self):
        found, given = self.month(age_then=58, age=59)
        self.assertEqual(found.now.plan, goal.plan(self.rates, given, 60))
        self.assertAlmostEqual(found.before.plan.middle.income + found.older + found.paid + found.market,
                               found.now.plan.middle.income)

    def test_a_year_older_is_told_apart(self):
        found, given = self.month(age_then=49)
        self.assertLess(found.older, 0)
        self.assertAlmostEqual(found.paid, self.month()[0].paid)
        self.assertAlmostEqual(found.before.plan.middle.income + found.older + found.paid + found.market,
                               found.now.plan.middle.income)
        self.assertIn('one year less until you stop', my_plan.month_body(found, nok, str))
        self.assertNotIn('one year less', my_plan.month_body(self.month()[0], nok, str))

    def test_the_lines_shown_add_up(self):
        def track(income, colour='red'):
            outcome = goal.Outcome(income, 0, 0, '', '')
            return my_plan.Track(87, goal.Plan(outcome, outcome, outcome, 0, 0, 0, None, False, (outcome,)), colour)
        for before, paid, market, older in ((10040, 60, 70, 0), (10049, 149, -20, 0), (10000, 160, 340, -890)):
            found = my_plan.Month(TODAY, track(before), track(before + paid + market + older), paid, market, older, ())
            shown = [int(text.split(' kr')[0]) for text in
                     my_plan.month_body(found, nok, str).replace('</span></div>', '').split('</span><span>')[1:]]
            self.assertEqual(shown[0] + sum(shown[2:]), shown[1], shown)
        same = my_plan.month_body(my_plan.Month(TODAY, track(10010), track(10040), 60, -30, 0, ('<b>',)), nok, str)
        self.assertIn('about the same', same)
        self.assertNotIn('Why it changed', same)
        self.assertIn('&lt;b&gt;', same)
        moved = my_plan.month_body(my_plan.Month(TODAY, track(9000), track(10000, 'yellow'), 0, 1000, 0, ()), nok, str)
        self.assertIn('was &quot;Not yet&quot; and is now &quot;Nearly there&quot;', moved)

    def test_a_part_never_changes_sign(self):  # review round 46
        self.assertEqual(my_plan.shares_of(-100, [63.9, -39.5, -38.8]), [100, -100, -100])
        self.assertEqual(my_plan.shares_of(100, [34, 33, -52]), [100, 0, 0])
        dice = random.Random(1)
        for _ in range(5000):
            before = dice.uniform(5000, 30000)
            parts = [dice.choice((0, dice.uniform(-400, 400))) for _ in range(3)]
            total = my_plan.hundreds(before + sum(parts)) - my_plan.hundreds(before)
            shown = my_plan.shares_of(total, parts)
            self.assertEqual(sum(shown), total, parts)
            for part, seen in zip(parts, shown):
                self.assertTrue(part * seen >= 0 and abs(part - seen) < 100, (parts, shown))

    def test_what_cannot_be_compared(self):
        self.assertIsNone(self.month([Holding('House', 'other', 5)])[0])
        found, given = self.month([self.rows[0], Holding('House', 'other', 5000)], saved=577000)
        self.assertEqual(found.left_out, ('House',))
        self.assertAlmostEqual(found.before.plan.middle.income,
                               goal.plan(self.rates, given | {'saved': 505000}, 60).middle.income)


class RuleTest(unittest.TestCase):
    def test_the_rule_is_read_and_bad_ones_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'goal.json'
            for value, kept in (('  Wait  ', 'Wait'), ('x' * 300, 'x' * 200), ('', None), (5, None)):
                path.write_text(json.dumps({'fall_rule': value}), encoding='utf-8')
                self.assertEqual(goal.load(path).get('fall_rule'), kept)


if __name__ == '__main__':
    unittest.main()
