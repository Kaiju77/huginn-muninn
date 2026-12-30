import unittest
from datetime import date, timedelta
from types import SimpleNamespace

from src.huginn_muninn import radar
from src.huginn_muninn.study import Close, Event, Summary, summarize


def summary(low, high, median=0.1, n=10):
    return Summary(n, 7, (low + high) / 2 if n >= 8 else None, low, high,
                   median, -0.2, 0.3, n < 8)


def asset(label, low, high, median=0.1, n=10, track=None):
    pair = (summary(low, high, median, n), summarize([-0.1, 0.1] * 1000))
    return radar.AssetHistory(label, {5: pair, 20: pair}, track)


def event(day, title, episode=None):
    return SimpleNamespace(date_public=day, title=title, source_url=f'https://x/{title}',
                           event_id=title, episode=episode or title,
                           to_event=lambda: Event(title, day, title))


class RadarTest(unittest.TestCase):
    def test_colour_edges(self):
        for low, high, expected in [(0.51, 0.9, '🟢'), (0.1, 0.49, '🔴'),
                                    (0.5, 0.9, '🟡'), (0.1, 0.5, '🟡'),
                                    (0.2, 0.8, '🟡')]:
            with self.subTest(low=low, high=high):
                a = asset('X', low, high)
                self.assertEqual(radar.colour(*a.figures[20])[0], expected)
        a = asset('X', None, None, n=7)
        self.assertEqual(radar.colour(*a.figures[20]), ('⚪', None))
        line = radar.asset_line(a)
        self.assertIn('too few cases (n=7)', line)
        self.assertNotIn('%', line)

    def test_the_uncertainty_of_the_usual_share_counts(self):
        # Newcombe (1998), method 10, example (a): 56/70 against 48/80 gives 0.0524 to 0.3339.
        def share(rises, n):
            return summarize([0.1] * rises + [-0.1] * (n - rises))
        low, high = radar.difference(share(56, 70), share(48, 80))
        self.assertAlmostEqual(low, 0.0524, 4)
        self.assertAlmostEqual(high, 0.3339, 4)
        # 5 of 20 is clear of the usual 50% itself, but not when that 50% comes from only 40 windows.
        events = share(5, 20)
        self.assertLess(events.ci_high, 0.5)
        self.assertEqual(radar.colour(events, share(20, 40))[0], '🟡')
        self.assertEqual(radar.colour(events, share(2000, 4000))[0], '🔴')
        # Swapping rises and falls swaps the colour.
        self.assertEqual(radar.colour(share(15, 20), share(2000, 4000))[0], '🟢')

    def test_baseline_too_few_cannot_colour(self):
        self.assertEqual(radar.colour(summary(0.6, 0.9), summarize([0.1] * 7)),
                         ('⚪', None))

    def test_order_uses_gap_then_absolute_median_then_yellow_worse_and_grey(self):
        worse = ('worse than the baseline', 13, False)
        assets = [asset('grey', None, None, n=7),
                  asset('worse', 0.8, 1.0, track=worse),
                  asset('yellow small', 0.4, 0.6),
                  asset('green small', 0.625, 0.9),
                  asset('red big', 0.1, 0.375, median=-0.3),
                  asset('green biggest gap', 0.75, 0.9),
                  asset('yellow big', 0.4, 0.8, median=-0.2)]
        ordered = sorted(assets, key=radar.asset_rank)
        self.assertEqual([a.label for a in ordered],
                         ['green biggest gap', 'red big', 'green small', 'yellow big',
                          'yellow small', 'worse', 'grey'])
        self.assertIn('worse than the baseline in the backtest (13 cases)',
                      radar.asset_line(assets[1]))
        cats = [radar.Category('yellow', [radar.Hit('Y', 'https://x/y')], [assets[2]]),
                radar.Category('strong', [radar.Hit('S', 'https://x/s')], [assets[5]])]
        text = '\n'.join(radar.render(cats))
        self.assertLess(text.index('**strong**'), text.index('**yellow**'))

    def test_table_labels_every_colour_and_keeps_both_horizons(self):
        hits = [radar.Hit('Known', 'https://x/k'), radar.Hit('Maybe', 'https://x/m', radar.PENDING)]
        assets = [asset('Red', 0.1, 0.375), asset('Yellow', 0.4, 0.6), asset('Grey', None, None, n=7)]
        text = '\n'.join(radar.render([radar.Category('War', hits, assets)]))
        self.assertIn('| Price rose | After similar events | In ordinary periods |', text)
        self.assertIn('🔴 Fell more often', text)
        self.assertIn('🟡 No clear difference', text)
        self.assertIn('⚪ Too few cases', text)
        self.assertIn('- 1 unconfirmed, listed under "Event screen" below', text)
        self.assertNotIn('Maybe', text)
        for a in assets:
            for days in (5, 20):
                row = next(line for line in text.splitlines() if f'**{a.label}** · {days} days' in line)
                if a.label == 'Grey':
                    self.assertIn('Too few cases (n=7)', row)
                    self.assertNotIn('%', row)
                else:
                    self.assertEqual(row.count('95% CI'), 2)
                    self.assertEqual(row.count('range'), 2)
                    self.assertIn('n=10', row)
                    self.assertIn('n=20', row)
                    self.assertIn('median +10.0%', row)

    def test_relative_table_escapes_labels_and_shows_test_source(self):
        a = asset('x', .75, .9)
        relative = radar.AssetHistory('<b>|{{x}}', a.figures, ('beat the baseline', 9, True), True)
        text = '\n'.join(radar.asset_lines([relative]))
        self.assertIn('Beat the US market (SPY)', text)
        self.assertIn('🟢 Beat SPY more often', text)
        self.assertIn('live, 9 cases', text)
        self.assertIn('&lt;b&gt;&#124;', text)
        self.assertNotIn('{{', text)

    def test_hit_cap_deduplication_and_escaping(self):
        hits = [radar.Hit('Hack <b> [x] {{y}}', 'javascript:alert(1)')]
        hits += [radar.Hit(f'Event {i}', f'https://x/{i}') for i in range(7)]
        hits += [radar.Hit('event 0', 'https://x/0')]
        lines = radar.hit_lines(hits)
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[-1], '- and 3 more')
        self.assertIn('&lt;b&gt;', lines[0])
        for unsafe in ('<b>', '{{', 'javascript:', '[x]'):
            self.assertNotIn(unsafe, lines[0])

    def test_recent_conflicts_pending_and_future(self):
        today = date(2026, 12, 19)
        catalog = [event(today + timedelta(days=d), str(d)) for d in (-8, -7, 0, 1)]
        candidates = [dict(title=str(d), source_url='https://n/' + str(d),
                           date_public=(today + timedelta(days=d)).isoformat(), status=status)
                      for d, status in [(-2, 'pending'), (-1, 'pending'), (0, 'approved'),
                                        (1, 'pending')]]
        hits = radar.conflict_hits(today, catalog, candidates)
        self.assertEqual([h.title for h in hits], ['-7', '0', '-1'])
        self.assertEqual(hits[-1].note, 'unconfirmed, needs your approval')

    def test_study_cuts_future_and_uses_first_per_episode(self):
        today = date(2026, 12, 19)
        start = today - timedelta(days=100)
        catalog = [event(start, 'first', 'ep'), event(start + timedelta(days=1), 'repeat', 'ep'),
                   event(today, 'today'), event(today + timedelta(days=1), 'future')]
        prices = [Close(start + timedelta(days=i), 100 + i) for i in range(130)]
        self.assertEqual([e.title for e in radar.past_events(today, catalog)], ['first'])
        figures = radar.study_figures(today, catalog, prices)
        self.assertEqual(figures[20][0].n, 1)
        self.assertEqual(figures, radar.study_figures(today, catalog, prices[:101]))

    def test_twenty_days_colours_five_days_does_not(self):
        strong = asset('Stock vs SPY', 0.6, 0.9)
        weak = asset('Stock vs SPY', 0.1, 0.4)
        history = radar.AssetHistory('Stock vs SPY',
                                     {20: strong.figures[20], 5: weak.figures[5]},
                                     relative=True)
        line = radar.asset_line(history)
        self.assertTrue(line.startswith('🟢 Stock vs SPY:'))
        self.assertIn('beat SPY', line)
        self.assertIn('5 days:', line)
        self.assertIn('95% CI', line)
        self.assertIn('range', line)

    def test_tech_switch_and_empty_day(self):
        self.assertIn('No new event today that the tool has history for.',
                      radar.render([]))
        hidden = '\n'.join(radar.render([], tech_count=3))
        self.assertIn('3 tech and security headlines; base rates are not '
                      'shown in this brief.', hidden)
        self.assertNotIn('base rates are not shown', '\n'.join(radar.render([], 3, True)))


if __name__ == '__main__':
    unittest.main()


class RadarDataTest(unittest.TestCase):
    def test_data_matches_markdown_and_holds_no_prices(self):
        import json
        green = radar.AssetHistory('Brent', asset('B', 0.75, 0.9).figures, None, asset_id='brent')
        grey = radar.AssetHistory('Gold', asset('G', None, None, n=7).figures, None, asset_id='gold')
        cats = [radar.Category('Middle East conflict',
                               [radar.Hit('<b>War</b>', 'https://x/w'), radar.Hit('<b>War</b>', 'https://x/w')],
                               [grey, green]),
                radar.Category('Empty', [], [green])]
        data = radar.to_data(date(2026, 12, 19), cats)
        self.assertEqual(data['date'], '2026-12-19')
        self.assertEqual(data['categories'][0]['category_id'], '')
        self.assertEqual([c['label'] for c in data['categories']], ['Middle East conflict'])
        cat = data['categories'][0]
        self.assertEqual(len(cat['events']), 1)
        self.assertEqual([a['asset_id'] for a in cat['assets']], ['brent', 'gold'])
        self.assertEqual([a['colour'] for a in cat['assets']], ['green', 'grey'])
        markdown = radar.render(cats)
        for a, original in zip(cat['assets'], [green, grey]):
            self.assertEqual(a['line'], radar.asset_line(original))
            self.assertIn(f'**{a["label"]}** · 20 days', '\n'.join(markdown))
        self.assertTrue(cat['assets'][0]['line'].startswith('🟢 Brent: after 20 days rose in 7 of 10'))
        self.assertNotIn('share', cat['assets'][1]['horizons']['20']['events'])
        self.assertNotIn('median', cat['assets'][1]['horizons']['20']['events'])
        text = json.dumps(data, allow_nan=False)
        self.assertNotIn('close', text)

    def test_data_links_are_cleaned(self):
        # Review round 25: radar.json carried a javascript: link from a candidate row.
        green = radar.AssetHistory('Brent', asset('B', 0.75, 0.9).figures, None, asset_id='brent')
        cats = [radar.Category('C', [radar.Hit('<b>x</b>', 'javascript:alert(1)')], [green])]
        event = radar.to_data(date(2026, 12, 19), cats)['categories'][0]['events'][0]
        self.assertEqual(event['link'], '')
        self.assertEqual(event['title'], '<b>x</b>')  # raw text; the page must escape it

    def test_legend_says_grey_means_cannot_compare(self):
        self.assertIn('⚪ too few cases to compare', radar.LEGEND)
