"""Headless check of the My plan page, using only made-up data and files."""

import json
import os
import re
import tempfile
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from holdings_check import asset, holdings, serve
from savings_check import STANDING, write_sources

FUND, BOND = 'NO0000000001', 'NO0000000002'
TODAY = date.today()
RULE = 'Wait a week <b>first</b>'
GOAL = {'age': 50, 'age_on': TODAY.isoformat(), 'stop_age': 65, 'monthly': 1000, 'employer': 500, 'wanted': 12000,
        'until_age': 87, 'state_pension': {'67': 9000}, 'fall_rule': RULE,
        'new_job': {'monthly': 4000, 'employer': 2000}}
FITS = '''() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1
    && [...document.querySelectorAll('.stMain, .stMain *')].every(e => e.getBoundingClientRect().right <= innerWidth + 1)'''


def number(text):
    return int(re.sub(r'[^\d-]', '', text.replace('−', '-')))


def write_prices(folder, payout=False):
    """A share fund that rises slowly, and a bond fund that may fall at the last year end."""
    folder.mkdir(exist_ok=True)
    days = [TODAY - timedelta(days=i) for i in range(400, 0, -1)]
    year_end = date(TODAY.year - 1, 12, 31)
    for isin in (FUND, BOND):
        history = {day.isoformat(): 100 + (i / 20 if isin == FUND else -7 if payout and day >= year_end else 0)
                   for i, day in enumerate(days) if day.weekday() < 5}
        (folder / f'{isin}.json').write_text(json.dumps({'funds': [{'isin': isin, 'navHistory': history}]}), encoding='utf-8')


def card(page, title):
    return page.locator('.hm-plan').filter(has=page.get_by_role('heading', name=title, exact=True))


def ways(page, wanted):
    """The own saving each way takes, once the card shows this goal."""
    name = re.compile(rf'^What {wanted // 1000}\s000 kr a month would take')
    expect(page.get_by_role('heading', name=name)).to_be_visible()
    shown = page.locator('.hm-plan').filter(has=page.get_by_role('heading', name=name))
    return [number(text) for text in shown.locator('.hm-line span:last-child').all_inner_texts()]


def more(page, title):
    """Open a section under Show more and return it."""
    section = page.get_by_test_id('stExpander').filter(has=page.get_by_text(title, exact=True))
    if section.locator('details[open]').count() == 0:
        section.locator('summary').click()
    expect(section.locator('.hm-inner').first).to_be_visible()
    return section


def open_page(page, url):
    page.goto(url)
    page.get_by_text('My plan', exact=True).click(timeout=60_000)
    expect(page.get_by_text(STANDING, exact=True)).to_be_visible(timeout=60_000)
    expect(page.get_by_test_id('stException')).to_have_count(0)


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        write_sources(path)
        write_prices(path / 'funds')
        goal_file, holdings_file, radar_file = (path / name for name in ('goal.json', 'holdings.csv', 'radar.json'))
        radar_file.write_text(json.dumps({'date': TODAY.isoformat(), 'categories': [
            {'label': 'Conflict', 'category_id': 'mideast-conflict', 'events': [{'title': 'A headline', 'link': '', 'note': ''}],
             'assets': [asset('spy', 'yellow', 'Shares')]}]}), encoding='utf-8')
        env = dict(os.environ, HM_SAVINGS_DIR=str(path), HM_SAVINGS_OFFLINE='1', HM_HOSTED='0',
                   HM_HOLDINGS_PATH=str(holdings_file), HM_GOAL_PATH=str(goal_file), HM_RADAR_PATH=str(radar_file),
                   HM_FUND_PRICES_DIR=str(path / 'funds'), HM_FUND_PRICES_OFFLINE='1')

        def fill(read=TODAY - timedelta(days=5), **changes):
            goal_file.write_text(json.dumps(GOAL | changes), encoding='utf-8')
            holdings.save([
                holdings.Holding('Share fund', 'spy', 1, '', FUND, 500, read.isoformat(), 1000, 10),
                holdings.Holding('Pension: Bond fund', 'other', 1, '', BOND, 900, read.isoformat())], holdings_file)

        with serve(env, path / 'streamlit.log') as url, sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                with browser.new_context(viewport={'width': 1200, 'height': 900}) as context:
                    page = context.new_page()
                    open_page(page, url)  # nothing filled in
                    expect(card(page, 'This month')).to_contain_text('Add your holdings')
                    expect(card(page, 'In short')).to_contain_text('no goal to compare with')
                    expect(card(page, 'If the market falls')).to_contain_text('not written a rule')

                    expect(page.get_by_role('slider')).to_have_count(0)

                    fill()
                    open_page(page, url)
                    expect(page.locator('.hm-plan h2')).to_have_text([
                        'In short', 'This month', 'What would help most?', re.compile(r'^What 12\s000 kr a month would take'), 'If the market falls'])
                    expect(card(page, 'This month')).to_contain_text('Nothing you need to do.')
                    expect(card(page, 'In short')).to_contain_text('until you are 87')
                    expect(more(page, 'If the money only had to last until 77')).to_contain_text('over fewer years')
                    expect(more(page, 'What do the numbers mean?')).to_contain_text('periods of 15 years since 1991')
                    growth = more(page, 'Does this count that my money grows?')
                    expect(growth).to_contain_text('15-year period')
                    put_in, worst, typical, best = [number(text) for text in
                                                    growth.locator('.hm-line span:last-child').all_inner_texts()]
                    assert put_in > 180000 and worst <= typical <= best, (put_in, worst, typical, best)
                    if os.environ.get('HM_SHOT'):
                        growth.screenshot(path=os.environ['HM_SHOT'])
                    expect(card(page, 'If the market falls')).to_contain_text(RULE)  # as text, not as markup
                    expect(more(page, 'News in the world')).to_contain_text('5 of 19 cases')
                    helps = [number(text) for text in
                             card(page, 'What would help most?').locator('.hm-line span:last-child').all_inner_texts()]
                    assert len(helps) in (4, 5) and helps == sorted(helps, reverse=True) and helps[0] > 0, helps
                    said = re.search(r'Saving about (.+?) kr more', card(page, 'In short').inner_text())
                    takes = ways(page, 12000)
                    assert len(takes) == 3 and (takes[0] == 1000 + number(said.group(1)) if said else takes[0] <= 1000), (takes, said)
                    hand = re.search(r'After tax, at least about (.+?) kr', card(page, 'In short').inner_text())
                    before_tax = number(card(page, 'In short').locator('.hm-sum').inner_text())
                    assert before_tax * 0.55 < number(hand.group(1)) < before_tax, (hand, before_tax)
                    slider = page.get_by_role('slider')
                    slider.focus()
                    for _ in range(5):
                        slider.press('ArrowRight')
                    higher = ways(page, 17000)
                    assert higher[0] > takes[0] and all(a <= b for a, b in zip(takes, higher)), (takes, higher)
                    expect(card(page, 'In short')).to_contain_text(re.compile(r'goal you chose is 12\s000'))
                    since = more(page, 'What changed since last month').locator('.hm-inner')
                    expect(since).to_have_count(2)
                    plan, money = ([number(text) for text in part.locator('.hm-line span:last-child').all_inner_texts()]
                                   for part in since.all())
                    # The plan a month ago plus what moved it is the plan now, the same as In short says.
                    assert plan[1] == before_tax and (plan[0] == plan[1] or plan[0] + sum(plan[2:]) == plan[1]), (plan, before_tax)
                    total, paid, market = money
                    assert total == paid + market and paid in (1000, 2000) and market > 0, (total, paid, market)

                    for wanted, label in ((9500, 'On track, provisional'), (900000, 'Not yet, provisional')):
                        fill(wanted=wanted)
                        open_page(page, url)
                        expect(card(page, 'In short').locator('.hm-pill')).to_have_text(label)

                    expect(card(page, 'In short')).to_contain_text('today as paid in, with no gain yet')
                    # A pension estimate for a later stop makes the status itself provisional.
                    fill(wanted=9500, stop_age=62)
                    open_page(page, url)
                    status = card(page, 'In short').locator('.hm-status')
                    expect(status.locator('.hm-pill')).to_have_text(re.compile('provisional$'))
                    expect(status).to_contain_text('for working until 67, not 62')
                    assert page.evaluate(FITS)
                    for stop in (51, 52, 53):
                        fill(stop_age=stop)
                        open_page(page, url)
                        expect(card(page, 'In short')).to_contain_text(f'stop working at {stop}')
                        expect(card(page, 'In short').locator('.hm-sum')).to_contain_text('kr a month')
                        expect(page.get_by_text('The range only covers', exact=False)).to_have_count(int(stop < 53))
                    fill(stop_age=50, paid_in=1000)
                    open_page(page, url)
                    expect(page.get_by_text('You chose to stop working at 50, and that choice is kept.')).to_be_visible()
                    expect(card(page, 'In short')).to_have_count(0)
                    fill(paid_in=1000)
                    open_page(page, url)
                    expect(card(page, 'In short')).to_contain_text(re.compile(r'counts 1\s000 kr as paid in'))

                    # A year-end payout that the units do not hold yet.
                    if date(TODAY.year, 1, 5) <= TODAY <= date(TODAY.year, 6, 15):
                        write_prices(path / 'funds', payout=True)
                        fill(read=date(TODAY.year - 1, 12, 20))
                        open_page(page, url)
                        expect(card(page, 'This month')).to_contain_text('Read off your units (andeler) again: Pension: Bond fund')
                    # Old news is not shown as today's.
                    radar = json.loads(radar_file.read_text(encoding='utf-8'))
                    radar_file.write_text(json.dumps(radar | {'date': (TODAY - timedelta(days=5)).isoformat()}), encoding='utf-8')
                    write_prices(path / 'funds')
                    open_page(page, url)
                    expect(more(page, 'News in the world')).to_contain_text('The newest radar is from')
                    expect(more(page, 'News in the world')).not_to_contain_text('5 of 19')
                    fill(read=TODAY - timedelta(days=200))
                    open_page(page, url)
                    expect(card(page, 'This month')).to_contain_text('over six months old')

                    amounts = []
                    for settings in ({}, {'ask': {'holdings': ['Share fund', 'Unknown', 'Pension: Bond fund']}}):
                        fill(monthly=25000, **settings)
                        open_page(page, url)
                        summary = card(page, 'In short')
                        after = re.search(r'After tax, at least about (.+?) kr', summary.inner_text())
                        amounts.append((number(summary.locator('.hm-sum').inner_text()), number(after.group(1))))
                    assert amounts[0][0] == amounts[1][0] and amounts[0][1] != amounts[1][1], amounts
                    for name in ('Unknown', 'Pension: Bond fund'):
                        expect(page.get_by_text(f'Left out of ASK: {name}', exact=False)).to_be_visible()

                fill()
                with browser.new_context(viewport={'width': 360, 'height': 800}, color_scheme='dark', is_mobile=True,
                                         has_touch=True) as context:
                    page = context.new_page()
                    page.goto(url)
                    page.get_by_test_id('stExpandSidebarButton').click(timeout=60_000)
                    page.get_by_text('My plan', exact=True).click(timeout=60_000)
                    page.get_by_test_id('stSidebarCollapseButton').click(timeout=60_000)
                    expect(page.get_by_text(STANDING, exact=True)).to_be_visible(timeout=60_000)
                    for title in ('If the money only had to last until 77', 'What do the numbers mean?',
                                  'What changed since last month', 'News in the world'):
                        more(page, title)
                    page.wait_for_function(FITS)
                    fill(ask={'holdings': ['Share fund'], 'paid_in': 35000})
                    page.reload()
                    page.get_by_test_id('stExpandSidebarButton').click(timeout=60_000)
                    page.get_by_text('My plan', exact=True).click(timeout=60_000)
                    page.get_by_test_id('stSidebarCollapseButton').click(timeout=60_000)
                    expect(card(page, 'In short')).to_contain_text('same percentage from each account', timeout=60_000)
                    expect(more(page, 'What do the numbers mean?')).to_contain_text('shielding deduction')
                    page.wait_for_function(FITS)
            finally:
                browser.close()
    print('My plan browser check passed.')


if __name__ == '__main__':
    main()
