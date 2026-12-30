import re
import unittest
from datetime import date
from types import SimpleNamespace

from src.huginn_muninn import plain, radar
from tests.test_radar import asset

CAT = 'mideast-conflict'


def named(asset_id, low, high, **kw):
    a = asset(asset_id, low, high, **kw)
    return radar.AssetHistory(a.label, a.figures, a.track, asset_id=asset_id)


def text(assets, track, hits=None, moves=(), second=None):
    hits = [radar.Hit('Strike', 'https://x/s')] if hits is None else hits
    return '\n'.join(plain.in_short([radar.Category('War', hits, assets, CAT)], {CAT: track}, moves, {CAT: second}))


class PlainTest(unittest.TestCase):
    def test_tested_signal_is_named_with_its_meaning_and_no_share(self):
        out = text([named('usd_nok', 0.4, 0.9)], {('usd_nok', 5): (plain.BEAT, 15, False)})
        self.assertIn('**One weak signal today.**', out)
        self.assertIn('The dollar against the krone** has risen more often than usual in the week', out)
        self.assertIn('worth more in kroner', out)
        self.assertIn('no reason to change long-term savings', out)
        self.assertNotIn('CI', out)
        self.assertIsNone(re.search(r'(?<![\d.])\d+%', out))  # no bare probability

    def test_colour_without_a_passed_test_is_not_a_signal(self):
        out = text([named('henry_hub', 0.1, 0.3)], {('henry_hub', 20): ('no better than the baseline', 11, False)})
        self.assertIn('**No signal today.**', out)
        self.assertIn('did not pass our test', out)

    def test_missing_scorecard_never_gives_a_verdict(self):
        out = text([named('henry_hub', 0.1, 0.3)], None)
        self.assertIn('We cannot say today', out)
        self.assertNotIn('did not pass', out)
        out = text([named('henry_hub', 0.1, 0.3)], {})  # one cell missing
        self.assertIn('no test result for it today', out)
        out = text([named('henry_hub', 0.1, 0.3)], {('henry_hub', 20): ('too few', 5, False)})
        self.assertIn('too few cases to test', out)
        self.assertIn('We cannot say today', text([], {}))  # no prices to compare with

    def test_wider_list_live_record_and_one_entry_per_asset(self):
        usd = named('usd_nok', 0.4, 0.9)
        track = {('usd_nok', 5): (plain.BEAT, 15, True), ('usd_nok', 20): (plain.BEAT, 15, False)}
        out = text([usd], track, second={('usd_nok', 5): (plain.FAILED[0], 57, False)})
        self.assertIn('**One weak signal today.**', out)
        self.assertIn('live record', out)
        self.assertNotIn('past events.', out)
        self.assertIn('did not pass on a second, wider list', out)
        self.assertIn('After a month there is no clear difference', out)

    def test_unconfirmed_warning_follows_the_signal_not_other_news(self):
        war = radar.Category('War', [radar.Hit('W', '', radar.PENDING)], [named('usd_nok', 0.4, 0.9)], CAT)
        ceo = radar.Category('CEO exits', [radar.Hit('C', '')],
                             [radar.AssetHistory('Stocks vs SPY', asset('x', 0.75, 0.9).figures, None, True, 'vs-spy')],
                             'ceo-exit')
        tracks = {CAT: {('usd_nok', 5): (plain.BEAT, 15, False)}, 'ceo-exit': {('vs-spy', 20): (plain.FAILED[0], 12, False)}}
        out = '\n'.join(plain.in_short([war, ceo], tracks, []))
        self.assertIn('not confirmed yet.', out.split('**What happened**')[0])
        self.assertIn('done better than the US market more often than usual', out)
        self.assertIn('conflict news from the Middle East', out)

    def test_too_few_cases_are_never_a_signal(self):
        out = text([named('usd_nok', None, None, n=7)], {('usd_nok', 5): (plain.BEAT, 15, False)})
        self.assertIn('We cannot say today', out)

    def test_unconfirmed_events_say_so_and_are_escaped(self):
        hits = [radar.Hit(f'<b>{i}</b>', 'https://x', radar.PENDING) for i in range(5)]
        out = text([named('usd_nok', 0.4, 0.9)], {('usd_nok', 5): (plain.BEAT, 15, False)}, hits)
        self.assertIn('not confirmed yet', out.split('**What happened**')[0])
        self.assertIn('- and 2 more', out)
        self.assertNotIn('<b>', out)

    def test_quiet_day_failed_radar_and_big_moves(self):
        m = SimpleNamespace(label='Gas', on=date(2026, 12, 22), change_1d=-0.097, rank_1d=0.96)
        out = '\n'.join(plain.in_short([], {}, [('henry_hub', m)]))
        self.assertIn('Nothing new that we have history for', out)
        self.assertIn('**US natural gas** fell 9.7% on 22 December', out)
        out = '\n'.join(plain.in_short(None, {}, []))
        self.assertIn('not available today', out)
        self.assertIn('Prices are not available today', out)
        out = '\n'.join(plain.in_short([], {}, [], news_missing=True))
        self.assertIn('could not be read', out)
        self.assertNotIn('Nothing new', out)


if __name__ == '__main__':
    unittest.main()
