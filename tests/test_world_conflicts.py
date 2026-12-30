import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from scripts import daily_report, fetch_news
from src.huginn_muninn import plain, world_conflicts as w


def art(title, domain='bbc.co.uk', seen='20261230T080000Z', url='https://x/1'):
    return {'title': title, 'domain': domain, 'seendate': seen, 'url': url}


class RelevantTest(unittest.TestCase):
    """Most of these come from review round 45."""

    def check(self, titles, expected):
        for title in titles.strip().split('\n'):
            with self.subTest(title=title.strip()):
                self.assertEqual(w.relevant(title.strip()), expected)

    def test_armed_conflict_outside_the_middle_east(self):
        self.check("""US strike on Cuba in maps
            Markets shrug off U.S. strike on Cuba
            Satellite images show damage from US strikes on Cuba
            Russian attacks on Ukraine kill at least one, trap miners underground
            Russian strikes knock out Ukraine power as SpaceX limits Starlink
            Russia hits Ukraine's power grid, millions in the dark
            China seizes ship near Taiwan
            China begins live-fire military drills around Taiwan
            Explosions heard in Khartoum, Sudan
            Gunmen kill dozens in Nigeria village
            Sudan: RSF massacre leaves hundreds dead in El Fasher
            Thai and Cambodian troops clash on border
            Haiti gang massacre leaves 70 dead
            Suicide blast in Pakistan kills 30
            Car blast in Moscow kills Russian general
            Fighting erupts in eastern Congo as M23 advances
            Ukraine war: 10 killed in Kharkiv
            US forces capture Venezuela's Maduro""", True)

    def test_everything_else(self):
        self.check("""Israel strikes Lebanon
            Iran attack condemned by Russia
            Egypt condemns deadly raid in the West Bank
            Turkey condemns attack on Palestinians
            Netanyahu warns Turkey over strikes
            Cuba holds talks with US
            Earthquake strikes Japan, tsunami warning issued
            Typhoon strikes the Philippines, thousands evacuated
            Hurricane strikes Cuba, millions without power
            Powerful quake struck western China overnight
            Lightning strike kills 12 in India
            Wildfire strikes New Mexico town
            Bird flu strikes Turkey farms
            Explosion at chemical plant in China kills 20
            Gas explosion at coal mine in Colombia traps miners
            Oil rig explosion in Gulf of Mexico injures six
            Bomb cyclone to batter Japan
            Rail strike in Poland halts trains
            Junior doctors' strike in India enters second week
            Strikes cripple French and Polish airports
            Pilots strike over pay in Mexico
            Police raid Binance offices in India
            Mexican police seize tonnes of methamphetamine
            Trump attacks China over trade in new speech
            Opposition leader attacks Modi government in Indian parliament
            China seizes opportunity in AI race
            China strikes trade deal with Japan
            Japan shells out billions on chip subsidies
            China launches reusable rocket on maiden flight
            Heart attack drug approved in China
            India hits record inflation
            Man charged over Panama City shooting rampage bomb threat
            Turkiye says Russian-made S-400 missile systems have left the country
            Finland's president tells BBC how Putin apologised for downed Russian missile
            Knife attack in a small town""", False)


class ConflictsTest(unittest.TestCase):
    def test_most_reported_place_first_and_each_headline_once(self):
        got = w.conflicts([art('Russian attacks on Ukraine kill one', 'aljazeera.com'),
                           art('US strike on Cuba condemned'), art('US strike on Cuba condemned', 'c.com'),
                           art('Why US strike on Cuba is not its attack on Venezuela', 'cnbc.com')])
        self.assertEqual([(c.place, c.n, c.sites) for c in got], [('Cuba', 2, 2), ('Russia and Ukraine', 1, 1)])
        self.assertIn('strike on Cuba', got[0].title)

    def test_broken_items_are_skipped(self):
        self.assertEqual(w.conflicts([{}, {'title': None, 'url': 'x'}, {'title': 'US strike on Cuba'}]), [])


class BriefTest(unittest.TestCase):
    def section(self, elsewhere):
        text = '\n'.join(plain.in_short([], {}, [], elsewhere=elsewhere))
        return text.split('### Conflicts elsewhere')[1].split('###')[0]

    def test_news_only_with_the_warning_and_no_percentage(self):
        items = [w.Conflict(p, f'<b>{p}</b> 5%', 'https://x', i, 1) for i, p in enumerate('ABCDE', 1)]
        text = self.section(items)
        self.assertIn(plain.NO_HISTORY, text)
        self.assertIn('(1 headline)', text)
        self.assertIn('Also in the news: D, E', text)
        self.assertNotIn('<b>', text)
        self.assertNotIn('%', text)
        self.assertIn('No signal today', '\n'.join(plain.in_short([], {}, [], elsewhere=items)))

    def test_not_read_is_not_the_same_as_nothing(self):
        self.assertIn('could not be read', self.section(None))
        self.assertIn('no headlines', self.section([]))

    def test_only_todays_file_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'world.json'
            self.assertIsNone(daily_report.conflicts_elsewhere(date(2026, 12, 30), path))
            path.write_text(json.dumps({'fetched_at': '2026-12-30T10:00:00+00:00',
                                        'articles': [art('US strike on Cuba')]}), encoding='utf-8')
            self.assertEqual(len(daily_report.conflicts_elsewhere(date(2026, 12, 30), path)), 1)
            self.assertIsNone(daily_report.conflicts_elsewhere(date(2026, 12, 31), path))
            for bad in ('[1]', '{"fetched_at": "0001-01-01T00:00:00+05:00", "articles": []}',
                        '{"fetched_at": "2026-12-30T10:00:00+00:00", "articles": "abc"}',
                        '{"fetched_at": "2026-12-30T10:00:00+00:00", "articles": [{"seendate": 5}]}'):
                path.write_text(bad, encoding='utf-8')
                self.assertIsNone(daily_report.conflicts_elsewhere(date(2026, 12, 30), path), bad)


class FetchTest(unittest.TestCase):
    def test_world_json_written_from_feeds_without_tech_news(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(fetch_news, 'get', side_effect=OSError('x')), \
                mock.patch.object(fetch_news, 'fetch_ceo'):
            items = [art('US strike on Cuba'), art('Russian ransomware attack hits bank'), art('Israel strikes Gaza')]
            fetch_news.main(out=Path(tmp) / 'latest.json', fetch_feeds=lambda: (items, 3),
                            tech_out=Path(tmp) / 'tech.json')
            path = Path(tmp) / 'world.json'
            saved = path.read_text(encoding='utf-8')
            path.unlink()
            fetch_news.main(out=Path(tmp) / 'latest.json', tech_out=Path(tmp) / 'tech.json',
                            fetch_feeds=lambda: ([art('Bitcoin falls', 'decrypt.co')], 1))
            self.assertFalse(path.exists())  # only a crypto feed answered: not "nothing found"
            path.write_text(saved, encoding='utf-8')
            got = json.loads((Path(tmp) / 'world.json').read_text(encoding='utf-8'))
        self.assertEqual([a['title'] for a in got['articles']], ['US strike on Cuba'])


if __name__ == '__main__':
    unittest.main()
