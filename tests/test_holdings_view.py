"""The HTML pieces of the My holdings page (PLAN item 10)."""

import unittest

from src.huginn_muninn import holdings_view as view
from src.huginn_muninn.holdings import Holding, clean_radar, matching_signals

CATEGORY = {'label': 'Middle East conflict'}


def asset(colour='red', usual=0.5, **events):
    figures = {'n': 19, 'rises': 5, 'share': 0.26, 'ci_low': 0.12, 'ci_high': 0.49}
    figures.update(events)
    baseline = {} if usual is None else {'share': usual}
    return {'colour': colour, 'relative': False, 'figures20': (figures, baseline)}


class HoldingsViewTest(unittest.TestCase):
    def test_signal_has_label_counts_interval_and_usual(self):
        html = view.signal(CATEGORY, asset())
        for part in ('Rose less often than usual', 'After similar events (Middle East conflict), higher 20 days later '
                     'in 5 of 19 cases: <b>26%</b> (95% CI 12%-49%). Usually <b>50%</b>.',
                     'left:12.00%;width:37.00%', 'class="hm-dot" style="left:26.00%"',
                     'class="hm-usual" style="left:50.00%"'):
            self.assertIn(part, html)

    def test_no_chart_or_percentage_below_eight_or_with_impossible_figures(self):
        for bad in (dict(n=7), dict(share=1.4), dict(ci_low=0.3), dict(ci_high=2), dict(share=None)):
            with self.subTest(bad=bad):
                html = view.signal(CATEGORY, asset('green', **bad))
                self.assertIn('Too few cases', html)
                self.assertNotIn('%', html)
                self.assertNotIn('hm-chart', html)
                self.assertNotIn('hm-green', html)
        self.assertIn('Too few cases', view.signal(CATEGORY, {'colour': 'red', 'figures20': None}))

    def test_missing_usual_share_draws_no_line(self):
        html = view.signal(CATEGORY, asset(usual=None))
        self.assertNotIn('hm-usual', html)
        self.assertNotIn('Usually', html)

    def test_text_from_files_is_escaped(self):
        bad = '<img src=x onerror=alert(1)>"&'
        html = (view.card_head(bad, 1) + view.note(bad) + view.signal({'label': bad}, asset())
                + view.table([Holding(bad, 'gold', 1, bad)], {'gold': 'Gold'}) + view.summary(1, None, bad))
        self.assertNotIn('<img', html)
        self.assertEqual(html.count('&lt;img'), 6)

    def test_summary_parts_add_up_and_have_words(self):
        rows = [(Holding('Oil', 'brent', 1000), [(CATEGORY, asset('red'))]),
                (Holding('Gold', 'gold', 400), [(CATEGORY, asset('green'))]),
                (Holding('Bank', 'banks', 99), [(CATEGORY, asset('grey'))]),
                (Holding('Cash', 'other', 1), [])]
        totals = view.colour_totals(rows)
        self.assertEqual(sum(totals.values()), 1500)
        html = view.summary(1500, totals, 'Radar from 1 May 2026')
        for part in ('NOK 1,500', 'Rose less often than usual', 'NOK 1,000 · 67%', 'NOK 400 · 27%',
                     'No figures', 'NOK 100 · 7%'):
            self.assertIn(part, html)
        self.assertNotIn('No clear difference', html)  # an empty part is left out

    def test_summary_without_money_or_radar_has_no_bar(self):
        self.assertNotIn('hm-bar', view.summary(0, view.colour_totals([]), 'x'))
        self.assertNotIn('hm-bar', view.summary(100, None, 'x'))
        self.assertIn('&lt;1%', view.summary(10 ** 6, {'red': 1, 'yellow': 999999, 'green': 0, 'none': 0}, 'x'))

    def test_cards_come_by_colour_then_amount(self):
        rows = [(Holding('Cash', 'other', 9), []), (Holding('Quiet', 'tech', 9), []),
                (Holding('Small red', 'brent', 1), [(CATEGORY, asset('red'))]),
                (Holding('Big red', 'brent', 2), [(CATEGORY, asset('red'))]),
                (Holding('Yellow', 'gold', 9), [(CATEGORY, asset('yellow'))])]
        self.assertEqual([row.name for row, _ in view.ordered(rows)],
                         ['Big red', 'Small red', 'Yellow', 'Quiet', 'Cash'])

    def test_too_few_in_one_category_does_not_hide_figures_from_another(self):
        # Review round 29: grey + green was counted as "No figures".
        def raw(colour, n):
            return {'asset_id': 'brent', 'colour': colour, 'line': 'L', 'horizons': {'20': {
                'events': {'n': n, 'rises': 5, 'share': 0.26, 'ci_low': 0.12, 'ci_high': 0.49}, 'baseline': {}}}}
        data = clean_radar({'date': '2026-12-22', 'categories': [
            {'label': 'A', 'events': [{'title': 'T'}], 'assets': [raw('grey', 7)]},
            {'label': 'B', 'events': [{'title': 'T'}], 'assets': [raw('green', 19)]},
            {'label': 'C', 'events': [{'title': 'T'}], 'assets': [raw('red', 3)]}]})[1]
        row = Holding('Oil', 'brent', 100)
        signals = matching_signals(row, data)
        self.assertEqual([a['colour'] for _, a in signals], ['green', 'grey', 'grey'])  # red with n=3 is not red
        self.assertEqual(view.colour_totals([(row, signals)])['green'], 100)

    def test_huge_number_in_radar_file_is_ignored(self):
        data = clean_radar({'date': '2026-12-22', 'categories': [{'label': 'A', 'events': [], 'assets': [
            {'asset_id': 'brent', 'colour': 'red', 'horizons': {'20': {'events': {'n': 10 ** 400}, 'baseline': {}}}}]}]})[1]
        self.assertEqual(data['categories'][0]['assets'][0]['colour'], 'grey')


if __name__ == '__main__':
    unittest.main()
