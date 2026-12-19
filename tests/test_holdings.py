import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.huginn_muninn import holdings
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
        self.assertEqual(holdings.signal_totals(matched), (100, 50))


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
        self.assertEqual(cat['assets'], [{'asset_id': 'gold', 'colour': 'green', 'line': ''}])
        for bad in ([], {'categories': []}, {'date': None}):
            with self.assertRaises((ValueError, KeyError, TypeError)):
                h.clean_radar(bad)
