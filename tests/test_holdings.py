import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.huginn_muninn import holdings, holdings_view
from src.huginn_muninn.assets import BY_ID


class HoldingsTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'private' / 'holdings.csv'

    def test_round_trip_and_missing_file(self):
        self.assertEqual(holdings.load(self.path), [])
        rows = [holdings.Holding('Fond, Å', 'energy', 1234.50, 'Note\nsecond line'),
                holdings.Holding('Other', 'other', 0)]
        holdings.save(rows, self.path)
        self.assertEqual(holdings.load(self.path), rows)
        self.assertEqual(set(holdings.KINDS), set(BY_ID) | {'other'})
        holdings.save([], self.path)
        self.assertEqual(holdings.load(self.path), [])

    def test_environment_paths(self):
        radar_path = self.path.with_name('radar.json')
        with patch.dict(os.environ, HM_HOLDINGS_PATH=str(self.path), HM_RADAR_PATH=str(radar_path)):
            rows = [holdings.Holding('Gold', 'gold', 20)]
            holdings.save(rows)
            self.assertEqual(holdings.load(), rows)
            self.assertEqual(holdings.radar_path(), radar_path)

    def test_invalid_rows_reported_and_existing_file_preserved(self):
        holdings.save([holdings.Holding('Gold', 'gold', 10)], self.path)
        original = self.path.read_bytes()
        invalid = [holdings.Holding(' ', 'unknown', -1),
                   holdings.Holding('Test', 'gold', float('nan')),
                   holdings.Holding('Test', 'gold', float('inf')),
                   holdings.Holding('Test', 'gold', 'not numeric')]
        with self.assertRaises(ValueError) as error:
            holdings.save(invalid, self.path)
        message = str(error.exception)
        self.assertIn('Row 1: name is required, unknown kind', message)
        for row in range(1, 5):
            self.assertIn(f'Row {row}:', message)
        self.assertEqual(self.path.read_bytes(), original)

    def test_bad_csv_reports_rows_and_schema(self):
        self.path.parent.mkdir()
        self.path.write_text('name,kind,amount_nok,note\n'
                             'Good,brent,100,\nBad,unknown,-10,\n'
                             'Missing,gold,2\n,spy,NaN,\n', encoding='utf-8')
        with self.assertRaises(ValueError) as error:
            holdings.load(self.path)
        for message in ('Row 2: unknown kind', 'Row 3: expected four columns',
                        'Row 4: name is required'):
            self.assertIn(message, str(error.exception))
        self.path.write_text('name,amount\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'must have columns'):
            holdings.load(self.path)

    def test_private_directory_is_ignored(self):
        root = Path(__file__).resolve().parent.parent
        result = subprocess.run(['git', '-c', f'safe.directory={root.as_posix()}',
                                 'check-ignore', 'data/private/holdings.csv'],
                                cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'data/private/holdings.csv')

    def test_conflicting_signals_count_each_holding_once(self):
        categories = [{'events': [{'title': 'Event'}], 'assets': [
            {'asset_id': 'brent', 'colour': 'green'}, {'asset_id': 'gold', 'colour': 'green'}]},
            {'events': [{'title': 'Another event'}], 'assets': [
                {'asset_id': 'brent', 'colour': 'red'}, {'asset_id': 'energy', 'colour': 'yellow'}]},
            {'events': [], 'assets': [{'asset_id': 'tech', 'colour': 'red'}]}]
        rows = [holdings.Holding('Oil', 'brent', 100), holdings.Holding('Gold', 'gold', 50),
                holdings.Holding('Energy', 'energy', 25), holdings.Holding('Other', 'other', 10),
                holdings.Holding('Tech', 'tech', 20)]
        matched = [(row, holdings.matching_signals(row, {'categories': categories})) for row in rows]
        self.assertEqual([asset['colour'] for _, asset in matched[0][1]], ['red', 'green'])
        self.assertEqual(matched[-1][1], [])
        self.assertEqual(holdings_view.colour_totals(matched), {'red': 100, 'yellow': 25, 'green': 50, 'none': 30})


if __name__ == '__main__':
    unittest.main()


class ReviewRound26Test(unittest.TestCase):
    def test_huge_amounts_are_refused(self):
        from src.huginn_muninn import holdings as h
        with self.assertRaises(ValueError):
            h.validate([h.Holding('A', 'gold', 1e308)])
        self.assertEqual(h.validate([h.Holding('A', 'gold', 1e12)])[0].amount_nok, 1e12)

    def test_malformed_radar_parts_are_dropped_not_crashing(self):
        from src.huginn_muninn import holdings as h
        day, data = h.clean_radar({'date': '2026-12-19', 'categories': [
            'junk', {'label': 'C', 'events': ['str', {'note': 'no title'}, {'title': 'T'}],
                     'assets': [{'asset_id': 'gold', 'colour': 'green'}, {'colour': 'purple'}, 5]}]})
        self.assertEqual(day.isoformat(), '2026-12-19')
        cat = data['categories'][0]
        self.assertEqual(cat['events'], [{'title': 'T', 'note': ''}])
        self.assertEqual(cat['assets'], [{'asset_id': 'gold', 'colour': 'grey', 'line': '', 'label': '',
                                         'relative': False, 'figures20': None}])
        for bad in ([], {'categories': []}, {'date': None}):
            with self.assertRaises((ValueError, KeyError, TypeError)):
                h.clean_radar(bad)


class PlainCardTest(unittest.TestCase):
    def data(self, assets, category_id='mideast-conflict', label='Middle East conflict'):
        from src.huginn_muninn import holdings as h
        return h.clean_radar({'date': '2026-12-19', 'categories': [
            {'label': label, 'category_id': category_id,
             'events': [{'title': 'T'}], 'assets': assets}]})[1]

    def asset(self, kind, colour, n=19, **events):
        ev = {'n': n, 'rises': 5, 'share': 0.26, 'ci_low': 0.12, 'ci_high': 0.49} if n >= 8 else {'n': n, 'rises': 3}
        ev.update(events)
        return {'asset_id': kind, 'colour': colour, 'line': 'L',
                'horizons': {'20': {'events': ev, 'baseline': {'n': 300, 'share': 0.5}}}}

    def test_plain_reason_states_n_ci_and_usual(self):
        from src.huginn_muninn import holdings as h
        data = self.data([self.asset('henry_hub', 'red')])
        cat = data['categories'][0]
        self.assertEqual(h.plain_reason(cat, cat['assets'][0]),
                         'After similar past events (Middle East conflict), it was higher 20 days later in 5 of 19 '
                         'cases (26%, 95% CI 12%-49%), against 50% in ordinary 20-day periods. '
                         'That is less often than usual.')

    def test_too_few_shows_no_percentage(self):
        from src.huginn_muninn import holdings as h
        cat = self.data([self.asset('gold', 'grey', n=7)])['categories'][0]
        text = h.plain_reason(cat, cat['assets'][0])
        self.assertEqual(text, 'Too few similar past events (Middle East conflict) to compare (7 so far).')
        self.assertNotIn('%', text)

    def test_broken_figures_fall_back_to_too_few(self):
        from src.huginn_muninn import holdings as h
        bad = self.asset('gold', 'green', share=float('nan'))
        cat = self.data([bad])['categories'][0]
        self.assertTrue(h.plain_reason(cat, cat['assets'][0]).startswith('Too few'))

    def test_missing_prices_named_but_not_for_ceo_exits(self):
        from src.huginn_muninn import holdings as h
        data = self.data([self.asset('brent', 'yellow')])
        self.assertEqual(h.missing_prices(h.Holding('S', 'spy', 1), data), ['Middle East conflict'])
        self.assertEqual(h.missing_prices(h.Holding('B', 'brent', 1), data), [])
        self.assertEqual(h.missing_prices(h.Holding('T', 'tech', 1), data), [])
        ceo = self.data([self.asset('vs-spy', 'yellow')], 'ceo-exit', 'CEO exits')
        self.assertEqual(h.missing_prices(h.Holding('S', 'spy', 1), ceo), [])

    def test_edited_file_with_small_n_shows_no_percentage(self):
        # Review round 27: a hand-edited radar.json with n=3 and a share printed a percentage.
        from src.huginn_muninn import holdings as h
        cat = self.data([self.asset('gold', 'green', n=19, rises=2)])['categories'][0]
        cat['assets'][0]['figures20'][0]['n'] = 3
        text = h.plain_reason(cat, cat['assets'][0])
        self.assertTrue(text.startswith('Too few'))
        self.assertNotIn('%', text)
