#!/usr/bin/env python3
"""Assemble the public GitHub Pages site from the generated reports.

    python scripts/build_site.py [--out site]

Only the front page and these reports are published. Everything else in the repo stays out of
the site, even though the repo itself is public.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / 'reports'
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_run  # noqa: E402
from src.huginn_muninn import front_page  # noqa: E402

# (source report, page file, menu label)
PAGES = (
    ('latest.md', 'brief.md', 'Daily brief'),
    ('calibration.md', 'calibration.md', 'Backtest'),
    ('prediction-log.md', 'prediction-log.md', 'Live log'),
    ('catalog-comparison.md', 'catalog-comparison.md', 'Two event lists'),
    ('ceo-exit.md', 'ceo-exit.md', 'CEO exits'),
)
MENU = tuple((page[:-3] + '.html', label) for _, page, label in PAGES)


def no_liquid(body):
    """The report as literal text for Liquid: nothing in it is run as a tag."""
    body = re.sub(r'\{%-?\s*endraw\s*-?%\}', '', body)
    return '{% raw %}\n' + body + '\n{% endraw %}'


def scorecard(path):
    """The backtest cells, or none when the file is missing or damaged."""
    needed = ('event_list', 'asset_id', 'horizon', 'n', 'diff', 'low', 'high', 'status')
    try:
        cells = json.loads(Path(path).read_text(encoding='utf-8'))
        return [cell for cell in cells if all(cell[key] is not None for key in needed)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def facts(root=ROOT):
    """Counts for the front page, read from the repo at build time."""
    root = Path(root)
    tests = sum(len(re.findall(r'^\s+def test_', path.read_text(encoding='utf-8'), re.M))
                for path in (root / 'tests').glob('test_*.py'))
    review = root / 'REVIEW.md'
    rounds = front_page.review_rounds(review.read_text(encoding='utf-8')) if review.exists() else 0
    briefs = len(list((root / 'reports').glob('20[0-9][0-9]-*.md')))
    return [(tests, 'automated tests, run before every publish'), (rounds, 'review rounds, all logged'),
            (briefs, 'dated briefs in the archive')]


def build(out, reports=REPORTS, scores=ROOT / 'data' / 'scorecard.json', root=ROOT):
    out = Path(out)
    banner = front_page.partial(check_run.load_status(root))
    (out / '_layouts').mkdir(parents=True, exist_ok=True)
    (out / '_config.yml').write_text('title: Huginn & Muninn\n', encoding='utf-8')
    (out / 'style.css').write_text(front_page.CSS, encoding='utf-8')
    (out / 'index.html').write_text(front_page.index(scorecard(scores), MENU, facts(), banner), encoding='utf-8')
    written = ['index.html']
    for src, page, label in PAGES:
        href = page[:-3] + '.html'
        path = Path(reports) / src
        body = path.read_text(encoding='utf-8') if path.exists() else '# Not generated yet\n'
        # One layout per page, so the menu can mark the page without template logic.
        classes = 'wrap report brief' if page == 'brief.md' else 'wrap report'
        (out / '_layouts' / href).write_text(front_page.shell(
            f'{label} | Huginn &amp; Muninn', 'Historical base rates, with their uncertainty. Not advice.',
            ('' if check_run.LABEL in body else banner)  # the brief carries its own label
            + f'<main class="{classes}">{{{{ content }}}}</main>', MENU, href), encoding='utf-8')
        (out / page).write_text(f'---\nlayout: {page[:-3]}\n---\n\n{no_liquid(body.rstrip())}\n', encoding='utf-8')
        written.append(page)
    return written


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--out', default=str(ROOT / 'site'))
    a = p.parse_args(argv)
    print('\n'.join(build(a.out)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
