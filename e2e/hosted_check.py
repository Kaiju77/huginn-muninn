"""Headless browser check of the private hosted app (PLAN item 9).

Runs the real starter (`hosted/streamlit_app.py`) against a zip of this
checkout, with temporary holdings and radar files and a temporary cache.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from savings_check import write_sources  # noqa: E402
from holdings_check import ROOT, asset, free_port, holdings, wait_for_server  # noqa: E402

EDIT = ('To change holdings, edit private/holdings.csv in your private GitHub repo; '
        'the app restarts with them within a minute or two.')


OLD = 'newer daily runs have not reached this app yet.'


def zip_checkout(target):
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for folder in ('app', 'src', 'data'):
            for path in (ROOT / folder).rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts and 'private' not in path.parts:
                    archive.write(path, 'huginn-muninn-main/' + path.relative_to(ROOT).as_posix())


def check_page(page, url, radar_file, radar_data):
    page.goto(url)
    # My plan is the first choice: no click needed.
    expect(page.get_by_role('heading', name='My plan')).to_be_visible(timeout=90_000)
    expect(page.get_by_text('In short', exact=True)).to_be_visible(timeout=60_000)
    page.get_by_text('My holdings', exact=True).click()
    expect(page.get_by_role('heading', name='My holdings')).to_be_visible(timeout=90_000)
    expect(page.get_by_text(EDIT, exact=True)).to_be_visible()
    expect(page.get_by_role('button', name='Save holdings')).to_have_count(0)
    expect(page.locator('.hm-total')).to_have_text('NOK 1,400')
    expect(page.locator('.hm-key')).to_have_text(['Rose less often than usualNOK 1,000 · 71%',
                                                  'No figuresNOK 400 · 29%'])
    expect(page.locator('.hm-table')).to_contain_text('Oil fund')
    text = page.locator('body').inner_text().lower()
    for word in (' buy', ' sell', 'add money', 'git pull'):
        assert word not in text, word

    # The daily run is often late: yesterday's radar is no warning, two days old is.
    for days, warnings in ((1, 0), (2, 1)):
        day = date.today() - timedelta(days=days)
        radar_data['date'] = day.isoformat()
        radar_file.write_text(json.dumps(radar_data), encoding='utf-8')
        page.reload()
        page.get_by_text('My holdings', exact=True).click(timeout=90_000)
        expect(page.get_by_text(f'Radar from {day.day} {day:%B %Y}', exact=True)).to_be_visible(timeout=90_000)
        expect(page.get_by_text(OLD, exact=False)).to_have_count(warnings)
    # The other pages still work from the downloaded copy.
    page.get_by_text('Middle East conflicts', exact=True).click()
    expect(page.get_by_role('heading', name='What happened after Middle East conflicts?')).to_be_visible(timeout=60_000)


LOOK = """() => {
    const css = (name, key) => getComputedStyle(document.querySelector(name))[key];
    return {back: css('.stApp', 'backgroundColor'), track: css('.hm-track', 'backgroundColor'),
            muted: css('.hm-muted', 'color'),
            wide: [...document.querySelectorAll('.stMain, .stMain *')].filter(
                e => e.getBoundingClientRect().right > innerWidth + 1).length}}"""


def check_dark_phone(browser, url):
    page = browser.new_context(color_scheme='dark', viewport={'width': 390, 'height': 800}).new_page()
    page.goto(url)
    page.get_by_test_id('stExpandSidebarButton').click(timeout=90_000)
    page.get_by_text('My holdings', exact=True).click()
    page.get_by_test_id('stSidebarCollapseButton').click()
    expect(page.locator('.hm-table')).to_be_visible(timeout=90_000)
    dark = page.evaluate(LOOK)
    assert dark['back'] == 'rgb(17, 22, 30)' and dark['wide'] == 0, dark
    # Switching in the menu changes the page's own colours too, without a reload.
    page.get_by_test_id('stMainMenu').click()
    page.get_by_test_id('stMainMenuItem-theme-Light').click()
    page.wait_for_function("getComputedStyle(document.querySelector('.stApp')).backgroundColor === 'rgb(255, 255, 255)'")
    light = page.evaluate(LOOK)
    for part in ('track', 'muted'):
        assert light[part] != dark[part], (light, dark)


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        cache = path / 'tmp'
        cache.mkdir()
        source = path / 'public.zip'
        write_sources(path)
        shutil.copytree(ROOT / '.streamlit', path / '.streamlit')  # as in the private repo
        zip_checkout(source)
        holdings_file = path / 'holdings.csv'
        holdings.save([holdings.Holding('Oil fund', 'brent', 1000), holdings.Holding('Other fund', 'other', 400)],
                      holdings_file)
        radar_file = path / 'radar.json'
        radar_data = {'date': date.today().isoformat(), 'categories': [
            {'label': 'Conflict', 'category_id': 'mideast-conflict',
             'events': [{'title': 'A headline', 'link': '', 'note': ''}],
             'assets': [asset('brent', 'red', '🔴 Oil historical reasoning')]}]}
        radar_file.write_text(json.dumps(radar_data), encoding='utf-8')
        env = dict(os.environ, HM_SOURCE_ZIP=str(source), HM_SAVINGS_DIR=str(path), HM_SAVINGS_OFFLINE='1',
                   HM_GOAL_PATH=str(path / 'goal.json'), HM_HOLDINGS_PATH=str(holdings_file),
                   HM_RADAR_PATH=str(radar_file), TMP=str(cache), TEMP=str(cache), TMPDIR=str(cache))
        env.pop('HM_HOSTED', None)
        port = free_port()
        url = f'http://127.0.0.1:{port}'
        with (path / 'streamlit.log').open('w', encoding='utf-8') as log:
            process = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run',
                                        str(ROOT / 'hosted/streamlit_app.py'), '--server.headless=true',
                                        '--server.address=127.0.0.1', f'--server.port={port}',
                                        '--browser.gatherUsageStats=false'], cwd=path, env=env,
                                       stdout=log, stderr=subprocess.STDOUT)
            try:
                wait_for_server(process, url)
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(headless=True)
                    try:
                        check_page(browser.new_context().new_page(), url, radar_file, radar_data)
                        check_dark_phone(browser, url)
                    finally:
                        browser.close()
            except Exception:
                process.terminate()
                process.wait(timeout=10)
                print((path / 'streamlit.log').read_text(encoding='utf-8')[-3000:])
                raise
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        copies = [p for p in (cache / 'huginn-muninn-public').iterdir() if p.is_dir()]
        assert len(copies) == 1, copies
    print('Hosted app browser check passed.')


if __name__ == '__main__':
    main()
