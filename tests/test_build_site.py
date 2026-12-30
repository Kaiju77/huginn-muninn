import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from scripts.build_site import MENU, PAGES, build, facts, scorecard
from src.huginn_muninn import front_page


def cell(diff=0.01, low=-0.05, high=0.06, status='no better than the baseline', event_list='mideast-conflict',
         asset='brent', horizon=5, n=15):
    return {'event_list': event_list, 'asset_id': asset, 'horizon': horizon, 'n': n, 'diff': diff,
            'low': low, 'high': high, 'status': status}


WIN = cell(-0.11, -0.17, -0.02, 'beat the baseline', asset='usd_nok')


class Balance(HTMLParser):
    """Collects unclosed or wrongly nested tags."""
    VOID = {'meta', 'link', 'br', 'hr'}

    def __init__(self):
        super().__init__()
        self.open, self.wrong = [], []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if not self.open or self.open.pop() != tag:
            self.wrong.append(tag)


class BuildSiteTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.reports, self.out, self.scores = self.root / 'r', self.root / 's', self.root / 'scorecard.json'
        self.reports.mkdir()

    def test_only_listed_reports_are_published(self):
        (self.reports / 'latest.md').write_text('# Daily market brief\n{% endraw %}{{ site }}', encoding='utf-8')
        (self.reports / 'secret.md').write_text('private', encoding='utf-8')
        build(self.out, self.reports, self.scores)
        files = sorted(path.relative_to(self.out).as_posix() for path in self.out.rglob('*') if path.is_file())
        self.assertEqual(files, sorted(['_config.yml', 'index.html', 'style.css'] + [page for _, page, _ in PAGES]
                                       + [f'_layouts/{href}' for href, _ in MENU]))
        brief = (self.out / 'brief.md').read_text(encoding='utf-8')
        self.assertTrue(brief.startswith('---\nlayout: brief\n---\n\n{% raw %}\n# Daily market brief\n{{ site }}'))
        self.assertEqual(brief.count('endraw'), 1)
        layout = (self.out / '_layouts/brief.html').read_text(encoding='utf-8')
        self.assertIn('<a href="brief.html" aria-current="page">Daily brief</a>', layout)
        self.assertIn('<main class="wrap report brief">', layout)
        other = (self.out / '_layouts/calibration.html').read_text(encoding='utf-8')
        self.assertIn('<main class="wrap report">', other)
        self.assertEqual(layout.count('{{ content }}'), 1)
        self.assertIn('Not a forecast or advice', layout)
        self.assertIn('Not generated yet', (self.out / 'calibration.md').read_text(encoding='utf-8'))

    def test_pages_are_well_formed_and_have_no_liquid(self):
        self.scores.write_text(json.dumps([WIN, cell()]), encoding='utf-8')
        build(self.out, self.reports, self.scores)
        for path in [self.out / 'index.html', *(self.out / '_layouts').iterdir()]:
            check = Balance()
            text = path.read_text(encoding='utf-8')
            check.feed(text)
            self.assertEqual((check.open, check.wrong), ([], []), path.name)
            self.assertNotIn('{%', text)
        self.assertNotIn('{{', (self.out / 'index.html').read_text(encoding='utf-8'))

    def test_links_into_the_repo_exist(self):
        root = Path(__file__).resolve().parent.parent
        html = front_page.index([WIN], MENU, [])
        paths = re.findall(re.escape(front_page.REPO) + r'/blob/main/([^"]+)', html)
        self.assertGreaterEqual(len(paths), 5)
        for path in paths:
            self.assertTrue((root / path).is_file(), path)
        hrefs = {href for href in re.findall(r'href="([^":]+)"', html) if href not in ('./', 'style.css')}
        self.assertEqual(hrefs, {href for href, _ in MENU})

    def test_damaged_scorecard_still_gives_a_page(self):
        for text in (None, '', '{', '{}', '[1]', '[{"status": "x"}]', 'null'):
            if text is not None:
                self.scores.write_text(text, encoding='utf-8')
            self.assertEqual(scorecard(self.scores), [])
        page = front_page.index([], MENU, facts())
        self.assertIn('<h1>Market signals, tested honestly</h1>', page)
        self.assertNotIn('<figure>', page)


class FrontPageTest(unittest.TestCase):
    def test_headline_counts_only_judged_signals(self):
        page = front_page.index([WIN, cell(), cell(status='too few')], MENU, [])
        self.assertIn('<h1>2 market signals tested. One beat the usual pattern.</h1>', page)
        self.assertIn('None beat', front_page.headline([cell()]))
        self.assertIn('12 beat', front_page.headline([WIN] * 12))
        self.assertEqual(page.count('stroke-linecap="round"'), 2)

    def test_a_list_without_a_report_on_the_site_is_not_named(self):
        page = front_page.index([dict(WIN, event_list='tech-shock', asset_id='btc'), cell()], MENU, [])
        self.assertNotIn('Bitcoin', page)
        self.assertNotIn('In red:', page)
        self.assertIn('whose reports are not on this site yet', page)
        self.assertNotIn('whose reports are not', front_page.index([WIN], MENU, []))

    def test_a_win_the_rule_based_list_does_not_share_is_said_beside_it(self):
        twin = cell(event_list='mideast-conflict-ucdp', asset='usd_nok', n=57)
        page = front_page.index([WIN, twin], MENU, [])
        self.assertIn('list built by a fixed rule (57 cases) is no better', page)
        self.assertNotIn('this win may not last', front_page.index([WIN, cell()], MENU, []))
        self.assertNotIn('this win may not last', front_page.index([WIN, dict(twin, status=front_page.BEAT)], MENU, []))

    def test_the_winner_is_drawn_above_the_line(self):
        svg = front_page.chart([WIN, cell()])
        zero = float(re.search(r'x1="0" x2="100" y1="([\d.]+)"', svg)[1])
        best = re.search(r'<g stroke="var\(--mark\)">.*?</g>', svg)[0]
        self.assertTrue(all(float(y) < zero for y in re.findall(r'y[12]="([\d.]+)"', best)))

    def test_facts_come_from_the_repo(self):
        tests, rounds, briefs = (number for number, _ in facts())
        self.assertGreater(tests, 700)
        self.assertGreaterEqual(rounds, 33)
        self.assertGreater(briefs, 30)


if __name__ == '__main__':
    unittest.main()
