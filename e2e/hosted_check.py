"""Headless browser check of the private hosted app (PLAN item 9).

Runs the real starter (`hosted/streamlit_app.py`) against a zip of this
checkout, with temporary holdings and radar files and a temporary cache.
"""

import json
import os
import subprocess
import sys
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from holdings_check import ROOT, asset, free_port, holdings, wait_for_server  # noqa: E402

EDIT = ('To change holdings, edit private/holdings.csv in your private GitHub repo; '
        'the app restarts with them within a minute or two.')


def zip_checkout(target):
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for folder in ('app', 'src', 'data'):
            for path in (ROOT / folder).rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts and 'private' not in path.parts:
                    archive.write(path, 'huginn-muninn-main/' + path.relative_to(ROOT).as_posix())


def check_page(page, url, radar_file, radar_data):
    page.goto(url)
    # My holdings is the first choice: no click needed.
    expect(page.get_by_role('heading', name='My holdings')).to_be_visible(timeout=90_000)
    expect(page.get_by_text(EDIT, exact=True)).to_be_visible()
    expect(page.get_by_role('button', name='Save holdings')).to_have_count(0)
    expect(page.get_by_text('NOK 1,400', exact=True)).to_be_visible()
    expect(page.get_by_text('NOK 1,000 (71%) in holdings with a 🔴 today, NOK 0 with 🟢, the rest no signal.',
                            exact=True)).to_be_visible()
    expect(page.get_by_text('🔴 Oil fund · NOK 1,000', exact=True)).to_be_visible()
    expect(page.get_by_text('Radar from', exact=False)).to_have_count(0)
    text = page.locator('body').inner_text().lower()
    for word in (' buy', ' sell', 'add money', 'git pull'):
        assert word not in text, word

    yesterday = date.today() - timedelta(days=1)
    radar_data['date'] = yesterday.isoformat()
    radar_file.write_text(json.dumps(radar_data), encoding='utf-8')
    page.reload()
    expect(page.get_by_text(f"Radar from {yesterday}; today's daily run has not reached this app yet.",
                            exact=True)).to_be_visible(timeout=90_000)
    # The other pages still work from the downloaded copy.
    page.get_by_text('Middle East conflicts', exact=True).click()
    expect(page.get_by_role('heading', name='What happened after Middle East conflicts?')).to_be_visible(timeout=60_000)


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        cache = path / 'tmp'
        cache.mkdir()
        source = path / 'public.zip'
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
        env = dict(os.environ, HM_SOURCE_ZIP=str(source), HM_HOLDINGS_PATH=str(holdings_file),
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
