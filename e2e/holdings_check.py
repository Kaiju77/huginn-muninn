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


def asset(kind, colour, line, rises=5, n=19, share=0.26, low=0.12, high=0.49, usual=0.5):
    events = {'n': n, 'rises': rises}
    if n >= 8:
        events.update(share=share, ci_low=low, ci_high=high)
    return {'asset_id': kind, 'colour': colour, 'line': line, 'label': kind,
            'horizons': {'20': {'events': events, 'baseline': {'n': 300, 'share': usual}}}}


RED_OIL = ('After similar past events (Conflict), it was higher 20 days later in 5 of 19 cases (26%, 95% CI 12%-49%), '
           'against 50% in ordinary 20-day periods. That is less often than usual.')
GREEN_OIL = ('After similar past events (Tech shock), it was higher 20 days later in 15 of 19 cases (79%, 95% CI '
             '57%-91%), against 50% in ordinary 20-day periods. That is more often than usual.')
MISSING = ("Today's news (Conflict) concerns this kind of asset, but its prices were missing when the "
           'radar was made, so there are no figures today.')


def check_page(page, url, radar_file, radar_data, holdings_file, rows):
    page.goto(url)
    page.get_by_text('My holdings', exact=True).click(timeout=60_000)
    expect(page.get_by_role('heading', name='My holdings')).to_be_visible(timeout=60_000)
    expect(page.get_by_text('History after similar events, not advice. You decide.', exact=True)).to_be_visible()
    expect(page.get_by_text('NOK 2,200', exact=True)).to_be_visible()
    summary = 'NOK 1,000 (45%) in holdings with a 🔴 today, NOK 400 with 🟢, the rest no signal.'
    expect(page.get_by_text(summary, exact=True)).to_be_visible()
    for text in ('🔴 Oil fund · NOK 1,000', '🟢 Gold fund · NOK 400', '🟡 Energy fund · NOK 100',
                 '⚪ Bank fund · NOK 100', 'Technology fund · NOK 300', 'Other fund · NOK 200',
                 'S&P fund · NOK 100', RED_OIL,
                 'Too few similar past events (Conflict) to compare (7 so far).',
                 "Nothing in today's news has history for this.",
                 'Not covered: the tool has no history for this kind of asset.'):
        expect(page.get_by_text(text, exact=True)).to_be_visible()
    expect(page.get_by_text(MISSING, exact=True)).to_have_count(2)  # gold and the S&P fund
    expect(page.get_by_text(GREEN_OIL, exact=True)).to_have_count(2)  # oil and gold
    # The headline list appears once, folded away, and stays literal text.
    page.get_by_text("Today's events", exact=True).click()
    expect(page.get_by_text('<img id="unsafe-headline" src="x">', exact=True)).to_have_count(1)
    assert page.locator('#unsafe-headline').count() == 0
    # Full figures sit behind Details.
    expect(page.get_by_text('🔴 Oil historical reasoning', exact=True)).not_to_be_visible()
    text = page.locator('body').inner_text()
    assert text.index(RED_OIL) < text.index(GREEN_OIL)
    assert text.index('Oil fund · NOK 1,000') < text.index('Gold fund · NOK 400')
    for word in (' buy', ' sell', 'add money'):
        assert word not in text.lower(), word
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
                holdings.Holding('Technology fund', 'tech', 300), holdings.Holding('Other fund', 'other', 200),
                holdings.Holding('S&P fund', 'spy', 100)]
        holdings.save(rows, holdings_file)
        green = dict(rises=15, share=0.79, low=0.57, high=0.91)
        radar_data = {'date': date.today().isoformat(), 'categories': [
            {'label': 'Tech shock', 'category_id': '',
             'events': [{'title': 'Technology headline', 'link': '', 'note': ''}],
             'assets': [asset('brent', 'green', '🟢 Oil historical reasoning', **green),
                        asset('gold', 'green', '🟢 Gold historical reasoning', **green)]},
            {'label': 'Conflict', 'category_id': 'mideast-conflict',
             'events': [{'title': '<img id="unsafe-headline" src="x">', 'link': '', 'note': ''}],
             'assets': [asset('brent', 'red', '🔴 Oil historical reasoning'),
                        asset('energy', 'yellow', '🟡 Energy historical reasoning',
                              rises=9, share=0.47, low=0.27, high=0.68),
                        asset('banks', 'grey', '⚪ Bank historical reasoning', n=7)]}]}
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
