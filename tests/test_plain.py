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
        self.assertIn('## One weak signal today', out)
        self.assertIn('The dollar against the krone** rose more often than usual in the week', out)
        self.assertIn('worth more in kroner', out)
        self.assertIn('no reason to change long-term savings', out)
        self.assertNotIn('CI', out)
        self.assertIsNone(re.search(r'(?<![\d.])\d+%', out))  # no bare probability

    def test_a_signal_says_how_small_and_unsure_it_is(self):
        out = text([named('usd_nok', 0.4, 0.9, median=0.006)], {('usd_nok', 5): (plain.BEAT, 15, False)})
        self.assertIn('typical change was +0.6%, and it did not go that way every time', out)

    def test_colour_without_a_passed_test_is_not_a_signal(self):
        out = text([named('henry_hub', 0.1, 0.3)], {('henry_hub', 20): ('no better than the baseline', 11, False)})
        self.assertIn('## No signal today', out)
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
        self.assertIn('## One weak signal today', out)
        self.assertIn('live record', out)
        self.assertNotIn('test on past events', out)
        self.assertIn('a wider list of events did not confirm it', out)
        self.assertIn('After a month there is no clear difference', out)

    def test_unconfirmed_warning_follows_the_signal_not_other_news(self):
        war = radar.Category('War', [radar.Hit('W', '', radar.PENDING)], [named('usd_nok', 0.4, 0.9)], CAT)
        ceo = radar.Category('CEO exits', [radar.Hit('C', '')],
                             [radar.AssetHistory('Stocks vs SPY', asset('x', 0.75, 0.9).figures, None, True, 'vs-spy')],
                             'ceo-exit')
        tracks = {CAT: {('usd_nok', 5): (plain.BEAT, 15, False)}, 'ceo-exit': {('vs-spy', 20): (plain.FAILED[0], 12, False)}}
        out = '\n'.join(plain.in_short([war, ceo], tracks, []))
        self.assertIn('not confirmed yet.', out.split('### What happened')[0])
        self.assertIn('did better than the US market more often than usual', out)
        self.assertIn('Middle East conflict news', out)

    def test_too_few_cases_are_never_a_signal(self):
        out = text([named('usd_nok', None, None, n=7)], {('usd_nok', 5): (plain.BEAT, 15, False)})
        self.assertIn('We cannot say today', out)

    def test_unconfirmed_events_say_so_and_are_escaped(self):
        hits = [radar.Hit(f'<b>{i}</b>', 'https://x', radar.PENDING) for i in range(5)]
        out = text([named('usd_nok', 0.4, 0.9)], {('usd_nok', 5): (plain.BEAT, 15, False)}, hits)
        self.assertIn('not confirmed yet', out.split('### What happened')[0])
        self.assertIn('- and 2 more', out)
        self.assertNotIn('<b>', out)

    def test_quiet_day_failed_radar_and_big_moves(self):
        m = SimpleNamespace(label='Gas', on=date(2026, 12, 22), change_1d=-0.097, rank_1d=0.96)
        out = '\n'.join(plain.in_short([], {}, [('henry_hub', m)]))
        self.assertIn('no new reports that we could compare', out)
        self.assertIn('**-9.7% · 22 December 2026** · US natural gas fell', out)
        out = '\n'.join(plain.in_short(None, {}, []))
        self.assertIn('not available today', out)
        self.assertIn('Prices are not available today', out)
        out = '\n'.join(plain.in_short([], {}, [], news_missing=True))
        self.assertIn('could not be read', out)
        self.assertNotIn('no new reports', out)
        self.assertTrue(out.startswith('## We cannot say today'))

    def test_summary_order_and_largest_notable_move_first(self):
        def move(change, rank):
            return SimpleNamespace(label='Oil', on=date(2026, 12, 22), change_1d=change, rank_1d=rank)

        out = text([named('usd_nok', 0.4, 0.9)], {('usd_nok', 5): (plain.BEAT, 15, False)},
                   moves=[('brent', move(.03, .99)), ('wti', move(-.08, .95)), ('gold', move(.09, .94))])
        order = ['## One weak signal', 'The dollar', '### What happened', '### Notable price moves',
                 '-8.0%', '+3.0%', '### How to use this', '### Limits of this brief']
        self.assertEqual(sorted(order, key=out.index), order)
        self.assertNotIn('9.0%', out)
        self.assertNotRegex(out, r'(?i)\b(baseline|backtest|CI|median|scorecard|n)\b')
        self.assertIn('Not a forecast or advice to buy or sell', out)

    def test_missing_comparison_still_explains_use_and_scope(self):
        out = '\n'.join(plain.in_short(None, {}, [], news_missing=True))
        self.assertTrue(out.startswith('## We cannot say today'))
        for phrase in ['could not be read', 'not available today', 'How to use this', 'Conflicts elsewhere']:
            self.assertIn(phrase, out)


if __name__ == '__main__':
    unittest.main()
