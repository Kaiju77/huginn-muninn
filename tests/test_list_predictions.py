import csv
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from scripts import prediction_log as log
from src.huginn_muninn import predictions as pr
from src.huginn_muninn.catalog import COLUMNS


class ListPredictions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.today = date(2026, 1, 1)
        for asset in ('spy', 'brent', 'btc'):
            (self.root / f'{asset}.csv').write_text('date,value\n' + ''.join(
                f'{self.today - timedelta(days=i)},100\n' for i in range(40, -2, -1)))
        self.catalog('mideast-conflict', [])

    def catalog(self, name, events):
        with (self.root / f'{name}.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(COLUMNS)
            for event, age, episode in events:
                category = name.removesuffix('-defillama')
                writer.writerow([event, self.today - timedelta(days=age), event, category,
                                 'crypto-hack', episode, 'https://example.org', 'no', ''])

    def daily(self, offset=0):
        day = self.today + timedelta(days=offset)
        return log.run(day, self.root / 'log.csv', self.root / 'report.md', self.root,
                       self.root / 'mideast-conflict.csv', now=day)

    def test_old_csv_only_gains_category(self):
        self.catalog('mideast-conflict', [('event', 0, 'one')])
        rows, _ = self.daily()
        self.assertTrue(rows)
        old = ''.join(line.rsplit(',', 1)[0] + '\n' for line in pr.to_csv(rows).splitlines())
        (self.root / 'log.csv').write_text(old)
        self.assertEqual(self.daily()[0], rows)
        self.assertEqual((self.root / 'log.csv').read_text(), pr.to_csv(rows))

    def test_episode_once_and_tech_private(self):
        self.catalog(log.UCDP, [('ucdp-a', 0, 'one'), ('ucdp-b', 0, 'one')])
        self.catalog('tech-shock', [])
        self.catalog('tech-shock-defillama', [('dl-old', 35, 'old'), ('dl-late', 25, 'late'), ('dl-new', 0, 'new')])
        rows, report = self.daily()
        self.assertEqual(self.daily(1)[0], rows)
        self.assertEqual(sorted((r.event_id, r.asset_id, r.horizon) for r in rows),
                         sorted((event, asset, h) for event, assets in
                          [('dl-new', ('btc', 'spy')), ('ucdp-a', ('brent', 'spy'))]
                          for asset in assets for h in pr.HORIZONS))
        self.assertNotIn('dl-', report)
        self.assertIn('ucdp-a', report)
        self.assertEqual({r.category for r in rows}, {log.UCDP, 'tech-shock'})

    def test_backfill_never_writes_the_live_log(self):
        self.catalog('mideast-conflict', [('event', 0, 'one')])
        with self.assertRaises(log.BackfillRefused):
            log.run(self.today - timedelta(days=1), log.LOG, self.root / 'report.md', self.root,
                    self.root / 'mideast-conflict.csv', allow_backfill=True, now=self.today)
        with self.assertRaises(log.BackfillRefused):
            log.run(self.today - timedelta(days=1), self.root / 'log.csv', log.REPORT, self.root,
                    self.root / 'mideast-conflict.csv', allow_backfill=True, now=self.today)
