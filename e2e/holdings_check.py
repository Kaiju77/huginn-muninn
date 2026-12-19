"""Headless browser check of the local holdings page, using temporary files."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.huginn_muninn import holdings  # noqa: E402


def free_port():
    with socket.socket() as server:
        server.bind(('127.0.0.1', 0))
        return server.getsockname()[1]


def wait_for_server(process, url):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f'Streamlit exited with code {process.returncode}')
        try:
            with urlopen(url + '/_stcore/health', timeout=1) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError):
            time.sleep(0.25)
    raise RuntimeError('Streamlit did not become ready')


def asset(kind, colour, line):
    return {'asset_id': kind, 'colour': colour, 'line': line}


def check_page(page, url, radar_file, radar_data, holdings_file, rows):
    page.goto(url)
    page.get_by_text('My holdings', exact=True).click(timeout=60_000)
    expect(page.get_by_role('heading', name='My holdings')).to_be_visible(timeout=60_000)
    expect(page.get_by_text('History after similar events, not advice. You decide.', exact=True)).to_be_visible()
    expect(page.get_by_text('NOK 2,100', exact=True)).to_be_visible()
    summary = 'NOK 1,000 (48%) in holdings with a 🔴 today, NOK 400 with 🟢, the rest no signal.'
    expect(page.get_by_text(summary, exact=True)).to_be_visible()
    for text in ('🔴 Oil fund — NOK 1,000', '🟢 Gold fund — NOK 400', '🟡 Energy fund — NOK 100',
                 '⚪ Bank fund — NOK 100', 'Technology fund — NOK 300', 'Other fund — NOK 200',
                 '🔴 Oil historical reasoning', '🟢 Oil historical reasoning',
                 'Nothing in today\'s news has history for this.',
                 'Not covered — the tool has no history for this kind of asset.'):
        expect(page.get_by_text(text, exact=True)).to_be_visible()
    for text, count in [('🔴 Conflict', 1), ('🟡 Conflict', 1), ('⚪ Conflict', 1), ('🟢 Tech shock', 2),
                        ('<img id="unsafe-headline" src="x">', 3)]:
        expect(page.get_by_text(text, exact=True)).to_have_count(count)
    assert page.locator('#unsafe-headline').count() == 0
    text = page.locator('body').inner_text()
    assert text.index('🔴 Conflict') < text.index('🟢 Tech shock')
    assert text.index('Oil fund — NOK 1,000') < text.index('Gold fund — NOK 400')
    expect(page.get_by_text('Radar from', exact=False)).to_have_count(0)
    page.get_by_role('button', name='Save holdings').click()
    expect(page.get_by_text('Holdings saved.', exact=True)).to_be_visible()
    assert holdings.load(holdings_file) == rows

    yesterday = date.today() - timedelta(days=1)
    radar_data['date'] = yesterday.isoformat()
    radar_file.write_text(json.dumps(radar_data), encoding='utf-8')
    page.reload()
    # Streamlit may retain the radio selection across reloads.
    page.get_by_text('My holdings', exact=True).first.click(timeout=60_000)
    expect(page.get_by_text(f'Radar from {yesterday}; run', exact=False)).to_be_visible(timeout=60_000)
    expect(page.get_by_text(summary, exact=True)).to_be_visible()


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        holdings_file = path / 'holdings.csv'
        radar_file = path / 'radar.json'
        rows = [holdings.Holding('Gold fund', 'gold', 400), holdings.Holding('Oil fund', 'brent', 1000),
                holdings.Holding('Energy fund', 'energy', 100), holdings.Holding('Bank fund', 'banks', 100),
                holdings.Holding('Technology fund', 'tech', 300), holdings.Holding('Other fund', 'other', 200)]
        holdings.save(rows, holdings_file)
        radar_data = {'date': date.today().isoformat(), 'categories': [
            {'label': 'Tech shock', 'events': [{'title': 'Technology headline', 'link': '', 'note': ''}],
             'assets': [asset('brent', 'green', '🟢 Oil historical reasoning'),
                        asset('gold', 'green', '🟢 Gold historical reasoning')]},
            {'label': 'Conflict', 'events': [{'title': '<img id="unsafe-headline" src="x">',
                                             'link': '', 'note': ''}],
             'assets': [asset('brent', 'red', '🔴 Oil historical reasoning'),
                        asset('energy', 'yellow', '🟡 Energy historical reasoning'),
                        asset('banks', 'grey', '⚪ Bank historical reasoning')]}]}
        radar_file.write_text(json.dumps(radar_data), encoding='utf-8')
        env = dict(os.environ, HM_HOLDINGS_PATH=str(holdings_file), HM_RADAR_PATH=str(radar_file))
        port = free_port()
        url = f'http://127.0.0.1:{port}'
        with (path / 'streamlit.log').open('w', encoding='utf-8') as log:
            process = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run',
                                        str(ROOT / 'app/streamlit_app.py'), '--server.headless=true',
                                        '--server.address=127.0.0.1', f'--server.port={port}',
                                        '--browser.gatherUsageStats=false'], cwd=ROOT, env=env,
                                       stdout=log, stderr=subprocess.STDOUT)
            try:
                wait_for_server(process, url)
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(headless=True)
                    try:
                        context = browser.new_context()
                        check_page(context.new_page(), url, radar_file, radar_data, holdings_file, rows)
                    finally:
                        browser.close()
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    print('Holdings browser check passed.')


if __name__ == '__main__':
    main()
