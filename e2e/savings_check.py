"""Headless savings page check using only made-up monthly sources."""

import calendar
import csv
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from holdings_check import free_port, wait_for_server


ROOT = Path(__file__).resolve().parent.parent
STANDING = 'History since 1991, not a forecast. The future can be worse than the worst case here.'


def write_sources(directory):
    months = [(y, m) for y in range(1991, 2026) for m in range(1, 13)]
    lines = ['Made-up data', ',Mkt-RF,SMB,HML,RF']
    for i, (year, month) in enumerate(months):
        market = -15 if i % 40 == 12 else 1.5
        lines.append(f'{year}{month:02d},{market},0,0,0.2')
    with zipfile.ZipFile(directory / 'developed_factors.zip', 'w') as archive:
        archive.writestr('fixture.csv', '\n'.join(lines))
    with (directory / 'policy_rate.csv').open('w', newline='') as file:
        writer = csv.writer(file, delimiter=';')
        writer.writerow(['TIME_PERIOD', 'OBS_VALUE'])
        writer.writerows((f'{y}-{m:02d}', 3) for y, m in months)
    with (directory / 'cpi_08981.csv').open('w', newline='') as file:
        writer = csv.writer(file, quoting=csv.QUOTE_ALL)
        writer.writerow(['Maaned'] + [f'KpiIndMnd {y}' for y in range(1990, 2026)])
        writer.writerows([f'{m:02d}'] + [50] * 36 for m in range(1, 13))
    recent = [(y, m) for y, m in months if y >= 2000]
    with (directory / 'cpi_14700.csv').open('w', newline='') as file:
        writer = csv.writer(file, quoting=csv.QUOTE_ALL)
        writer.writerow(['VareTjenesteGrp'] + [f'KpiIndMnd {y}M{m:02d}' for y, m in recent])
        writer.writerow(['00'] + [100] * len(recent))
    with (directory / 'usd_nok.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['date', 'value'])
        writer.writerows((f'{y}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}', 10)
                         for y, m in [(1990, 12)] + months)


def check_page(page, url, change_inputs=False):
    page.goto(url)
    page.get_by_text('Long-term savings', exact=True).click(timeout=60_000)
    expect(page.get_by_role('heading', name='Long-term savings')).to_be_visible(timeout=60_000)
    expect(page.get_by_text(STANDING, exact=True)).to_be_visible(timeout=60_000)
    expect(page.locator('.savings-amount')).to_have_count(3)
    figures = [int(re.sub(r'\D', '', text)) for text in page.locator('.savings-amount').all_inner_texts()]
    assert figures[0] < figures[1] < figures[2], figures  # worst, middle, best
    row = page.locator('.savings-table tbody tr').nth(1).locator('td').all_inner_texts()[:3]  # 80% shares
    assert [int(re.sub(r'\D', '', text)) for text in row] == figures, (row, figures)
    expect(page.locator('.savings-table tbody tr')).to_have_count(5)
    expect(page.get_by_text('0% (safe interest only)', exact=True)).to_be_visible()
    expect(page.get_by_text('Too few separate periods for a probability.', exact=True)).to_be_visible()
    expect(page.get_by_text('History holds 3 separate 10-year periods;', exact=False)).to_be_visible()
    expect(page.get_by_text('95% confidence interval', exact=False)).to_have_count(0)
    expect(page.get_by_test_id('stVegaLiteChart')).to_be_visible()
    if change_inputs:
        original = page.locator('.savings-amount').first.inner_text()
        monthly = page.get_by_role('spinbutton', name='Amount per month (kr)')
        monthly.fill('2000')
        monthly.press('Tab')
        expect(page.get_by_text(re.compile(r'You would have paid in 240\s000 kr'))).to_be_visible()
        expect(page.locator('.savings-amount').first).not_to_have_text(original)
        monthly.fill('10000000')
        monthly.press('Tab')
        expect(page.get_by_text(re.compile(r'You would have paid in 1\s200\s000\s000 kr'))).to_be_visible()
        expect(page.get_by_test_id('stException')).to_have_count(0)
        monthly.fill('0')
        monthly.press('Tab')
        expect(page.get_by_text('Enter an amount already saved or a monthly payment to see your plan.')).to_be_visible()
        expect(page.locator('.savings-amount')).to_have_count(0)
        monthly.fill('1000')
        monthly.press('Tab')
        expect(page.get_by_text(STANDING, exact=True)).to_be_visible()
    assert not re.search(r'\b(buy|sell|recommend(?:ed|ation|s)?)\b', page.locator('body').inner_text(), re.I)
    expect(page.get_by_test_id('stException')).to_have_count(0)
    page.wait_for_function('''() => {
        const root = document.documentElement;
        const main = document.querySelector('[data-testid="stMain"]');
        return root.scrollWidth <= root.clientWidth + 1 && main.scrollWidth <= main.clientWidth + 1;
    }''')


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        write_sources(path)
        env = dict(os.environ, HM_SAVINGS_DIR=str(path), HM_SAVINGS_OFFLINE='1', HM_HOSTED='0')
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
                        with browser.new_context(viewport={'width': 1200, 'height': 900}) as context:
                            check_page(context.new_page(), url, change_inputs=True)
                        with browser.new_context(viewport={'width': 390, 'height': 844}, color_scheme='dark',
                                                 is_mobile=True, has_touch=True) as context:
                            page = context.new_page()
                            page.goto(url)
                            page.get_by_test_id('stExpandSidebarButton').click(timeout=60_000)
                            page.get_by_text('Long-term savings', exact=True).click(timeout=60_000)
                            # Close the sidebar overlay before measuring the phone layout.
                            page.get_by_test_id('stSidebarCollapseButton').click(timeout=60_000)
                            expect(page.get_by_text(STANDING, exact=True)).to_be_visible(timeout=60_000)
                            expect(page.locator('.savings-table tbody tr')).to_have_count(5)
                            page.wait_for_function('''() => {
                                const main = document.querySelector('[data-testid="stMain"]');
                                const root = document.documentElement;
                                return root.scrollWidth <= root.clientWidth + 1 && main.scrollWidth <= main.clientWidth + 1;
                            }''')
                            page.wait_for_function(r'''() => {
                                const background = getComputedStyle(document.querySelector('.stApp')).backgroundColor;
                                const rgb = background.match(/\d+/g).map(Number);
                                return rgb.slice(0, 3).every(value => value < 128);
                            }''')
                    finally:
                        browser.close()
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    print('Savings browser check passed.')


if __name__ == '__main__':
    main()
