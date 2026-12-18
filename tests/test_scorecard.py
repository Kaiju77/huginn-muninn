import json
import random
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from scripts import scorecard as cli
from src.huginn_muninn import calibration, predictions, scorecard
from src.huginn_muninn.catalog import CatalogEvent, COLUMNS
from src.huginn_muninn.study import Close

HAND = 'mideast-conflict'
DAY = date(2020, 1, 1)


def series(outcomes):
    # News comes one day after each pair of baseline windows closes.
    events, closes = [], []
    for i, up in enumerate(outcomes):
        day = DAY + timedelta(days=i * 10)
        events.append(CatalogEvent(str(i), day + timedelta(days=1), '', HAND, '', str(i), '', False, ''))
        for j in range(10):
            closes.append(Close(day + timedelta(days=j), (101 if up else 99) if j in (5, 6) else 100))
    closes.append(Close(DAY + timedelta(days=len(closes)), 100))
    return events, closes


class Scorecard(unittest.TestCase):
    def test_ceo_joins_only_the_backtest_family(self):
        events, closes = series([True] * 16)
        args = ({HAND: events}, {'spy': closes})
        original, = scorecard.build(*args, horizons=[5])
        self.assertEqual(original['confidence'], .95)
        preds = [calibration.Prediction(str(i), 20, 8 + i, 1., .5, True, .1) for i in range(8)]
        preds.append(preds[-1]._replace(event_id='unpaired', p_baseline=None))
        cells = scorecard.build(*args, horizons=[5], ceo=preds)
        regular, ceo = cells
        self.assertEqual((regular['confidence'], ceo['confidence']), (.975, .975))
        self.assertEqual((ceo['category'], ceo['event_list'], ceo['asset_id'], ceo['horizon']),
                         ('ceo-exit', 'ceo-exit', 'vs-spy', 20))
        self.assertEqual((ceo['n'], ceo['status']), (8, 'beat the baseline'))
        self.assertEqual((ceo['live_n'], ceo['live_paired_n'], ceo['live_status']), (0, 0, 'too few'))
        self.assertEqual(json.loads(json.dumps(cells, allow_nan=False)), cells)
        self.assertIn('## ceo-exit', scorecard.markdown(cells))

    def test_strict_interval_and_episode_count(self):
        events, closes = series([True] * 16)
        events.append(events[-1]._replace(event_id='followup'))
        cells = scorecard.build({HAND: events, scorecard.UCDP: events}, {'spy': closes}, horizons=[5])
        self.assertEqual(len(cells), 2)
        for c in cells:
            self.assertEqual(c['confidence'], 0.975)
            self.assertEqual((c['n'], c['hits'], c['baseline_hits']), (8, 8, 8))
            self.assertEqual((c['diff'], c['low'], c['high']), (-0.25,) * 3)
            self.assertEqual(c['status'], 'beat the baseline')
        short = scorecard.build({HAND: events[:15]}, {'spy': closes}, horizons=[5])
        self.assertEqual(short[0]['status'], 'too few')

    def test_random_series_and_boundary(self):
        rng = random.Random(42)
        events, closes = series([rng.random() < .5 for _ in range(32)])
        cell, = scorecard.build({HAND: events}, {'brent': closes}, horizons=[5])
        self.assertNotEqual(cell['status'], 'beat the baseline')
        self.assertEqual(scorecard.status(8, (.1, 0, .2)), 'no better than the baseline')
        self.assertEqual(scorecard.status(8, (.1, .01, .2)), 'worse than the baseline')

    def test_future_close_cannot_change_forecast(self):
        events, closes = series([True] * 16)
        before = calibration.walk_forward(events, closes, 5)
        closes[-5] = closes[-5]._replace(value=50)
        after = calibration.walk_forward(events, closes, 5)
        self.assertEqual(before[:-1], after[:-1])
        self.assertNotEqual(before[-1].rose, after[-1].rose)
        self.assertEqual(before[-1][:5], after[-1][:5])

    def test_live_only_paired_predictions_count_for_status(self):
        rows = [predictions.Row(DAY, str(i), 'spy', 5, 'after_news', 8, 8, 1.,
                                .6, 1., .1, .1, .1, .5, 10, 5, DAY, 100, predictions.SCORED,
                                rose=False, change=-.1) for i in range(8)]
        rows.append(rows[0]._replace(event_id='extra', p_rose=None))
        rows.append(rows[0]._replace(category=scorecard.UCDP))
        cell, = scorecard.build({HAND: []}, {'spy': []}, rows, horizons=[5])
        self.assertEqual((cell['live_n'], cell['live_paired_n']), (9, 8))
        self.assertEqual(cell['live_diff'], .75)
        self.assertEqual(cell['live_status'], 'worse than the baseline')

    def test_files_and_market_price_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'data' / 'events'
            folder.mkdir(parents=True)
            for name in (HAND, scorecard.UCDP, 'tech-shock'):
                (folder / f'{name}.csv').write_text(','.join(COLUMNS) + '\n')
            stocks = root / 'data' / 'prices' / 'stocks'
            stocks.mkdir(parents=True)
            (folder / 'ceo-exit.csv').write_text(
                ','.join(COLUMNS) + ',ticker,reason\n'
                'ce-a,2019-01-01,Exit,ceo-exit,Tech,ep-a,https://example.com,yes,,AAA,fired\n')
            self.assertIsNone(cli.ceo_predictions(root / 'data', DAY))
            (stocks / 'SPY.csv').write_text('date,value\n2019-01-01,1\n2019-01-02,2\n')
            cells = cli.run(DAY, root)
            self.assertEqual(cells, json.loads((root / 'data/scorecard.json').read_text()))
            self.assertEqual(len(cells), 9)
            self.assertEqual(len({(c['event_list'], c['horizon']) for c in cells}), 9)
            self.assertEqual((root / 'reports/scorecard.md').read_text(encoding='utf-8').count('## '), 2)
            (stocks / 'AAA.csv').write_text('date,value\n2019-01-01,1\n2019-01-02,2\n')
            cells = cli.run(DAY, root)
            self.assertEqual(cells, json.loads((root / 'data/scorecard.json').read_text()))
            self.assertEqual((cells[-1]['asset_id'], cells[-1]['status']), ('vs-spy', 'too few'))
