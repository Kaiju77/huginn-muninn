"""Headless browser check of the local holdings page, using temporary files."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.huginn_muninn import fund_prices, holdings  # noqa: E402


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


@contextmanager
def serve(env, log_path, script='app/streamlit_app.py'):
    """A Streamlit server of the check's own; yields its address and stops it after."""
    port = free_port()
    url = f'http://127.0.0.1:{port}'
    with log_path.open('w', encoding='utf-8') as log:
        process = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run', str(ROOT / script),
                                    '--server.headless=true', '--server.address=127.0.0.1',
                                    f'--server.port={port}', '--browser.gatherUsageStats=false'],
                                   cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            wait_for_server(process, url)
            yield url
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def asset(kind, colour, line, rises=5, n=19, share=0.26, low=0.12, high=0.49, usual=0.5):
    events = {'n': n, 'rises': rises}
    if n >= 8:
        events.update(share=share, ci_low=low, ci_high=high)
    return {'asset_id': kind, 'colour': colour, 'line': line, 'label': kind,
            'horizons': {'20': {'events': events, 'baseline': {'n': 300, 'share': usual}}}}


RED_OIL = ('After similar past events (Conflict), it was higher 20 days later in 5 of 19 cases (26%, 95% CI 12%-49%), '
           'against 50% in ordinary 20-day periods. That is less often than usual.')
MISSING = ("Today's news (Conflict) concerns this kind of asset, but its prices were missing when the "
           'radar was made, so there are no figures today.')


def check_page(page, url, radar_file, radar_data, holdings_file, rows):
    page.goto(url)
    page.get_by_text('My holdings', exact=True).click(timeout=60_000)
    expect(page.get_by_role('heading', name='My holdings')).to_be_visible(timeout=60_000)
    expect(page.get_by_text('History after similar events, not advice. You decide.', exact=True)).to_be_visible(timeout=60_000)
    expect(page.locator('.hm-total')).to_have_text('NOK 2,200')
    expect(page.locator('.hm-key')).to_have_text([
        'Rose less often than usualNOK 1,000 · 45%', 'No clear differenceNOK 100 · 5%',
        'Rose more often than usualNOK 400 · 18%', 'No figuresNOK 700 · 32%'])
    # Red first, uncovered last, larger amounts first within a colour.
    expect(page.locator('.hm-head')).to_have_text([
        'Oil fundNOK 1,000', 'Energy fundNOK 100', 'Gold fundNOK 400', 'Bank fundNOK 100',
        'Technology fundNOK 300', 'S&P fundNOK 100', 'Other fundNOK 200'])
    expect(page.locator('.hm-chart')).to_have_count(4)  # oil twice, energy, gold; none for n = 7
    for text in ('Too few similar past events (Conflict) to compare (7 so far).',
                 "Nothing in today's news has history for this.",
                 'Not covered: the tool has no history for this kind of asset.'):
        expect(page.get_by_text(text, exact=True).first).to_be_visible()
    expect(page.get_by_text(MISSING, exact=True)).to_have_count(2)  # gold and the S&P fund
    # The headline list appears once, folded away, and stays literal text.
    page.get_by_text('Events in the news (2)', exact=True).click()
    expect(page.get_by_text('<img id="unsafe-headline" src="x">', exact=True)).to_be_visible()
    assert page.locator('#unsafe-headline').count() == 0
    # The full sentence and figures sit behind Details.
    expect(page.get_by_text(RED_OIL, exact=True)).not_to_be_visible()
    page.get_by_text('Details', exact=True).first.click()
    expect(page.get_by_text(RED_OIL, exact=True)).to_be_visible()
    expect(page.get_by_text('🔴 Oil historical reasoning', exact=True)).to_be_visible()
    text = page.locator('body').inner_text()
    for word in (' buy', ' sell', 'add money'):
        assert word not in text.lower(), word
    expect(page.get_by_test_id('stAlert')).to_have_count(0)
    page.get_by_role('button', name='Save holdings').click()
    expect(page.get_by_text('Holdings saved.', exact=True)).to_be_visible()
    assert holdings.load(holdings_file) == rows

    old = date.today() - timedelta(days=2)
    radar_data['date'] = old.isoformat()
    radar_file.write_text(json.dumps(radar_data), encoding='utf-8')
    page.reload()
    # Streamlit may retain the radio selection across reloads.
    page.get_by_text('My holdings', exact=True).first.click(timeout=60_000)
    expect(page.get_by_text(f'Radar from {old}; run', exact=False)).to_be_visible(timeout=60_000)


FUND = 'NO0000000001'
PLAIN = 'NO0000000002'


def check_funds(page, url, holdings_file):
    """A fund follows its price; one without a price keeps the amount read off."""
    read = date.today() - timedelta(days=40)
    rows = [holdings.Holding('Fund with price', 'other', 1000, '', FUND, 10, read.isoformat(), 300, 28),
            holdings.Holding('Fund without price', 'other', 500, '', PLAIN, 5, read.isoformat())]
    holdings.save(rows, holdings_file)
    page.goto(url)
    page.get_by_text('My holdings', exact=True).first.click(timeout=60_000)
    # 10 units, then 300 kr (or twice 300 kr) at 100 kr, all worth 120 kr today.
    paid = sum(300 for _ in fund_prices.payments(rows[0], date.today()))
    assert paid in (300, 600)
    expect(page.locator('.hm-head').filter(has_text='Fund with price')).to_have_text(
        f'Fund with priceNOK {(10 + paid / 100) * 120:,.0f}', timeout=60_000)
    expect(page.locator('.hm-head').filter(has_text='Fund without price')).to_have_text('Fund without priceNOK 500')
    expect(page.get_by_text(f'Counts {paid} kr in monthly payments since', exact=False)).to_be_visible()
    expect(page.get_by_text('Not updated: No price could be fetched. This is the amount last typed in.',
                            exact=False)).to_be_visible()
    expect(page.get_by_text('1 of 2 fund values could not be updated', exact=False)).to_be_visible()
    page.get_by_role('button', name='Save holdings').click()
    expect(page.get_by_text('Holdings saved.', exact=True)).to_be_visible()
    assert holdings.load(holdings_file) == rows  # the amount read off is kept, not the updated one
    page.get_by_text('My goal', exact=True).first.click()
    expect(page.get_by_text('Some fund prices could not be fetched', exact=False)).to_be_visible(timeout=60_000)


def write_prices(folder):
    folder.mkdir()
    days = [date.today() - timedelta(days=n) for n in range(60, 0, -1)]
    history = {day.isoformat(): 100 for day in days}
    history[date.today().isoformat()] = 120
    (folder / f'{FUND}.json').write_text(json.dumps(
        {'funds': [{'isin': FUND, 'navHistory': history}]}), encoding='utf-8')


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
        env = dict(os.environ, HM_HOLDINGS_PATH=str(holdings_file), HM_RADAR_PATH=str(radar_file),
                   HM_FUND_PRICES_DIR=str(path / 'fund-prices'), HM_FUND_PRICES_OFFLINE='1')
        write_prices(path / 'fund-prices')
        with serve(env, path / 'streamlit.log') as url:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                try:
                    context = browser.new_context()
                    check_page(context.new_page(), url, radar_file, radar_data, holdings_file, rows)
                    check_funds(context.new_page(), url, holdings_file)
                finally:
                    browser.close()
    print('Holdings browser check passed.')


if __name__ == '__main__':
    main()
