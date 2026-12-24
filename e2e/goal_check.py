"""Headless check of the My goal page, using only made-up data and files."""

import json
import os
import re
import tempfile
from datetime import date
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from holdings_check import holdings, serve
from savings_check import STANDING, write_sources


GOAL = {'age': 45, 'age_on': date.today().isoformat(), 'stop_age': 60, 'monthly': 5000,
        'wanted': 30000, 'other_pensions': 10000}
INFO = 'Enter an amount already saved or a monthly payment to see what it could pay.'
FITS = '''() => {
    const root = document.documentElement;
    const main = document.querySelector('[data-testid="stMain"]');
    return root.scrollWidth <= root.clientWidth + 1 && main.scrollWidth <= main.clientWidth + 1
        && [...document.querySelectorAll('.savings-table')].every(
            t => t.getBoundingClientRect().right <= innerWidth + 1);
}'''


def heading(page, name):
    return page.get_by_role('heading', name=name, exact=True)


def field(page, name):
    return page.get_by_role('spinbutton', name=name)


def enter(page, name, value):
    field(page, name).fill(str(value))
    field(page, name).press('Enter')


def ages(page):
    return page.locator('.goal-ages tbody th')


def open_page(page, url):
    page.goto(url)
    page.get_by_text('My goal', exact=True).click(timeout=60_000)
    expect(heading(page, 'My goal')).to_be_visible(timeout=60_000)
    expect(page.get_by_text(STANDING, exact=True)).to_be_visible(timeout=60_000)


def check_text(page, directory):
    text = page.locator('body').inner_text()
    assert not re.search(r'\b(buy|sell|recommend\w*|will reach)\b', text, re.I)
    assert str(directory) not in text and 'goal.json' not in text
    expect(page.get_by_test_id('stException')).to_have_count(0)


def check_empty(page, url, directory):
    """No goal.json and no holdings: defaults, an info line and no amounts."""
    open_page(page, url)
    for name, value in (('Age now', '45'), ('Age to stop working', '65'), ('Already saved (kr)', '0'),
                        ('Saved per month (kr)', '0'), ('Wanted per month after you stop (kr)', '0'),
                        ('Other pensions per month (kr)', '0')):
        expect(field(page, name)).to_have_value(value)
    expect(page.get_by_text(INFO, exact=True)).to_be_visible()
    expect(page.locator('.savings-amount')).to_have_count(0)
    expect(page.locator('.goal-ages')).to_have_count(0)
    expect(heading(page, 'The gap')).to_have_count(0)
    expect(heading(page, 'Where global shares are now')).to_be_visible()
    # A goal alone still shows what it would take.
    enter(page, 'Wanted per month after you stop (kr)', 20000)
    expect(heading(page, 'The gap')).to_be_visible()
    expect(page.get_by_text(re.compile(r'takes 2\s400\s000\s?kr in savings'))).to_be_visible()
    expect(page.get_by_text(re.compile(r'saved a month, even the worst start would have'))).to_be_visible()
    expect(page.locator('.goal-ages thead th')).to_have_text(['Stop at', 'Monthly saving needed'])
    expect(page.get_by_text('Every row counts', exact=False)).to_have_count(0)
    expect(page.get_by_text('With what you save now', exact=False)).to_have_count(0)
    check_text(page, directory)


def check_filled(page, url, directory):
    open_page(page, url)
    for name, value in (('Age now', '45'), ('Age to stop working', '60'), ('Already saved (kr)', '200000'),
                        ('Saved per month (kr)', '5000'), ('Wanted per month after you stop (kr)', '30000'),
                        ('Other pensions per month (kr)', '10000')):
        expect(field(page, name)).to_have_value(value)
    address = page.url
    expect(page.locator('.savings-amount')).to_have_count(3)
    figures = [int(re.sub(r'\D', '', t)) for t in page.locator('.savings-amount').all_inner_texts()]
    assert figures[0] < figures[1] < figures[2], figures
    for name in ('If you stop at 60', 'The gap', 'Stopping earlier or later',
                 'The last years before you stop', 'Where global shares are now', 'Not covered'):
        expect(heading(page, name)).to_be_visible()
    expect(ages(page)).to_have_text(['60 (chosen)', '62', '65'])
    expect(page.locator('.goal-ages thead th')).to_have_text(
        ['Stop at', 'Worst start', 'Middle start', 'Monthly saving needed'])
    for text in ('With what you save now, ', 'and then you need to save more than the table says', 'History holds 2 separate 15-year periods;',
                 'global shares were', 'They have had no fall of 20% or more since 1991.',
                 "deepest fall since 1991 was"):
        expect(page.get_by_text(text, exact=False)).to_be_visible()

    first = page.locator('.savings-amount').first
    before = first.inner_text()
    enter(page, 'Saved per month (kr)', 9000)
    expect(first).not_to_have_text(before)
    enter(page, 'Wanted per month after you stop (kr)', 0)
    expect(heading(page, 'The gap')).to_have_count(0)
    expect(page.locator('.goal-ages thead th')).to_have_text(['Stop at', 'Worst start', 'Middle start'])
    enter(page, 'Wanted per month after you stop (kr)', 8000)
    expect(page.get_by_text('already cover', exact=False)).to_be_visible()

    # A cleared field goes back to a real value, never silently to the lowest allowed.
    enter(page, 'Yearly fee on shares (%)', '')
    expect(field(page, 'Yearly fee on shares (%)')).to_have_value(re.compile(r'^0[.,]30?$'))
    enter(page, 'Age now', '')
    expect(field(page, 'Age now')).to_have_value('45')
    expect(page.get_by_text(re.compile(r'Savings at 60: \d[\d\u00a0]*\u00a0kr')).first).to_be_visible()

    # The stop age stays 3 to 20 years ahead when the age changes.
    enter(page, 'Age now', 50)
    expect(ages(page)).to_have_text(['60 (chosen)', '62', '65', '67'])
    enter(page, 'Age now', 60)
    expect(field(page, 'Age to stop working')).to_have_value('63')
    expect(heading(page, 'If you stop at 63')).to_be_visible()
    enter(page, 'Age to stop working', 66)
    expect(heading(page, 'If you stop at 66')).to_be_visible()
    expect(ages(page)).to_have_text(['65', '66 (chosen)', '67'])

    # Typed numbers survive a look at another view, and go nowhere else.
    page.get_by_text('Long-term savings', exact=True).click()
    expect(heading(page, 'Long-term savings')).to_be_visible()
    page.get_by_text('My goal', exact=True).click()
    expect(field(page, 'Saved per month (kr)')).to_have_value('9000', timeout=60_000)
    expect(field(page, 'Age now')).to_have_value('60')
    expect(field(page, 'Age to stop working')).to_have_value('66')
    assert page.url == address and '9000' not in page.url, page.url
    expect(page.get_by_text('Session State API', exact=False)).to_have_count(0)
    check_text(page, directory)


def check_dark_phone(browser, url):
    with browser.new_context(viewport={'width': 390, 'height': 844}, color_scheme='dark',
                             is_mobile=True, has_touch=True) as context:
        page = context.new_page()
        page.goto(url)
        page.get_by_test_id('stExpandSidebarButton').click(timeout=60_000)
        page.get_by_text('My goal', exact=True).click(timeout=60_000)
        page.get_by_test_id('stSidebarCollapseButton').click(timeout=60_000)
        expect(page.get_by_text(STANDING, exact=True)).to_be_visible(timeout=60_000)
        expect(page.locator('.goal-ages tbody tr')).to_have_count(3)
        page.wait_for_function(FITS)
        page.wait_for_function(r'''() => getComputedStyle(document.querySelector('.stApp'))
            .backgroundColor.match(/\d+/g).slice(0, 3).every(value => Number(value) < 128)''')
        if os.environ.get('HM_SHOTS'):
            page.set_viewport_size({'width': 390, 'height': 4200})
            page.wait_for_timeout(1500)
            page.screenshot(path=str(Path(os.environ['HM_SHOTS']) / 'goal-phone.png'))


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        write_sources(path)
        holdings_file = path / 'holdings.csv'
        goal_file = path / 'goal.json'
        env = dict(os.environ, HM_SAVINGS_DIR=str(path), HM_SAVINGS_OFFLINE='1', HM_HOSTED='0',
                   HM_HOLDINGS_PATH=str(holdings_file), HM_GOAL_PATH=str(goal_file))
        with serve(env, path / 'streamlit.log') as url, sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                with browser.new_context() as context:
                    check_empty(context.new_page(), url, path)
                # A broken file falls back to the defaults.
                goal_file.write_text('{', encoding='utf-8')
                holdings_file.write_text('wrong', encoding='utf-8')
                with browser.new_context() as context:
                    page = context.new_page()
                    open_page(page, url)
                    expect(field(page, 'Age now')).to_have_value('45')
                    expect(field(page, 'Already saved (kr)')).to_have_value('0')
                    check_text(page, path)
                goal_file.write_text(json.dumps(GOAL), encoding='utf-8')
                holdings.save([holdings.Holding('Made-up fund', 'spy', 150000),
                               holdings.Holding('Made-up account', 'other', 50000)], holdings_file)
                written = goal_file.read_bytes(), holdings_file.read_bytes()
                with browser.new_context(viewport={'width': 1200, 'height': 900}) as context:
                    check_filled(context.new_page(), url, path)
                assert (goal_file.read_bytes(), holdings_file.read_bytes()) == written
                check_dark_phone(browser, url)
            finally:
                browser.close()
    print('My goal browser check passed.')


if __name__ == '__main__':
    main()
