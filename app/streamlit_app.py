"""Results page: historical base rates after Middle East conflicts.

    pip install -r requirements-app.txt
    streamlit run app/streamlit_app.py
"""

import json
import os
import re
import sys
from html import escape
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn import ceo_exit, fund_prices, goal, holdings, holdings_view as view, my_plan, report, savings, savings_data  # noqa: E402
from src.huginn_muninn.assets import ALL_ASSETS  # noqa: E402
from src.huginn_muninn.mdsafe import md  # noqa: E402
from src.huginn_muninn.catalog import first_per_episode, load_catalog  # noqa: E402
from src.huginn_muninn.prices import load_closes  # noqa: E402
from src.huginn_muninn.study import AFTER_NEWS, BEFORE_NEWS, DEFAULT_HORIZONS  # noqa: E402

EVENTS = ROOT / 'data' / 'events' / 'mideast-conflict.csv'
HOSTED = os.environ.get('HM_HOSTED') == '1'  # the private hosted app (PLAN item 9)
HOSTED_EDIT = ('To change holdings, edit `private/holdings.csv` in your private GitHub repo; '
               'the app restarts with them within a minute or two.')


KIND_LABELS = {asset.asset_id: asset.label for asset in ALL_ASSETS}
KIND_LABELS.update(brent='Oil (Brent)', wti='Oil (WTI)', energy='Energy shares',
                   defence='Defence shares', tech='Technology shares',
                   cyber='Cybersecurity shares', banks='Bank shares', other='Other')
LABEL_KINDS = {label: kind for kind, label in KIND_LABELS.items()}


def safe(text):
    """Untrusted text (holding names, headlines) as literal Streamlit Markdown."""
    out = md(text)
    for c in '$*_~':
        out = out.replace(c, '\\' + c)
    return out


def stale_text(start):
    if HOSTED:
        return f"{start} newer daily runs have not reached this app yet."
    return f"{start} run `git pull` to get newer daily runs."


def day_text(day):
    return f'{day.day} {day:%B %Y}'


def fund_values(rows):
    """The holdings with fund values at the latest price; see `fund_prices.update`."""
    if not any(row.isin for row in rows):
        return rows, {}, {}
    with st.spinner('Getting fund prices'):
        return fund_prices.update(rows)


def fund_note(row, worth, problem):
    """How a fund's amount came about, for its card."""
    if problem:
        return f'Not updated: {problem} This is the amount last typed in.'
    text = f'{worth.units:,.4f} units at {worth.price:,.2f} kr, the price from {day_text(worth.price_date)}.'
    if (date.today() - worth.price_date).days > fund_prices.OLD_DAYS:
        text += ' That price is old, so the value may be off.'
    if worth.paid:
        text += (f' Counts {worth.paid:,.0f} kr in monthly payments since '
                 f'{day_text(date.fromisoformat(row.units_on))}, assumed, not checked with your account.')
    if worth.payout:
        text += (f' The price fell sharply on {day_text(worth.payout)}. Bond funds often pay out new units then, '
                 'which are not counted here, so read off your units again.')
    return text


def holdings_editor(frame):
    """The editable table and Save button (local use only)."""
    if st.session_state.pop('holdings_saved', False):
        st.success('Holdings saved.')
    with st.form('holdings_form'):
        edited = st.data_editor(
            frame, hide_index=True, num_rows='dynamic', width='stretch',
            column_config={
                'name': st.column_config.TextColumn('Name', required=True),
                'kind': st.column_config.SelectboxColumn('Kind', options=list(LABEL_KINDS), required=True),
                'amount_nok': st.column_config.NumberColumn('Amount (NOK)', min_value=0, required=True),
                'note': st.column_config.TextColumn('Note'),
                'isin': st.column_config.TextColumn('Fund ISIN', help='Only for funds that should follow their daily price.'),
                'units': st.column_config.NumberColumn('Units', min_value=0, format='%.4f'),
                'units_on': st.column_config.TextColumn('Units read off on', help='Like 2026-12-31. Change it whenever you change the units.'),
                'monthly_nok': st.column_config.NumberColumn('Monthly payment (NOK)', min_value=0),
                'monthly_day': st.column_config.NumberColumn('Payment day', min_value=1, max_value=28, step=1),
            },
        )
        submitted = st.form_submit_button('Save holdings')
    return edited, submitted


def edit_holdings(rows, updated=None):
    """The list itself: read-only in the hosted app, an editor on Kai's PC."""
    st.subheader('Your list')
    if HOSTED:
        if rows:
            st.html(view.table(updated or rows, KIND_LABELS))
        st.caption(HOSTED_EDIT)
        return
    columns = holdings.FIELDS + holdings.FUND_FIELDS
    frame = pd.DataFrame([(row.name, KIND_LABELS[row.kind], row.amount_nok, row.note,
                           *([getattr(row, field) for field in holdings.FUND_FIELDS] if row.isin
                             else ('', None, '', None, None)))
                          for row in rows], columns=columns)
    edited, submitted = holdings_editor(frame.astype(
        {field: 'float64' for field in ('amount_nok', 'units', 'monthly_nok', 'monthly_day')}))
    if submitted:
        updated = [holdings.Holding(row.name, LABEL_KINDS.get(row.kind), row.amount_nok,
                                    '' if pd.isna(row.note) else row.note,
                                    *('' if pd.isna(cell) else cell
                                      for cell in (getattr(row, field) for field in holdings.FUND_FIELDS)))
                   for row in edited.itertuples(index=False)]
        try:
            updated = holdings.validate(updated)
            holdings.check_readings(rows, updated)
            holdings.save(updated)
        except (OSError, ValueError) as error:
            st.error(f'Holdings could not be saved.\n\n{error}')
        else:
            st.session_state['holdings_saved'] = True
            st.rerun()


def show_card(row, signals, radar_data, fund=''):
    with st.container(border=True):
        head = view.card_head(row.name, row.amount_nok) + (view.note(fund) if fund else '')
        missing = holdings.missing_prices(row, radar_data) if radar_data else []
        if row.kind == 'other':
            head += view.note('Not covered: the tool has no history for this kind of asset.')
        elif not radar_data:
            head += view.note('Radar data unavailable.')
        elif missing:
            head += view.note(f"Today's news ({', '.join(missing)}) concerns this kind of asset, but its "
                              'prices were missing when the radar was made, so there are no figures today.')
        elif not signals:
            head += view.note("Nothing in today's news has history for this.")
        st.html(head + ''.join(view.signal(category, asset) for category, asset in signals))
        if signals:
            with st.expander('Details'):
                for category, asset in signals:
                    st.markdown(safe(holdings.plain_reason(category, asset)))
                    st.markdown(asset['line'])


def show_holdings():
    st.html(view.style())
    st.title('My holdings')
    try:
        rows = holdings.load()
    except (OSError, ValueError) as error:
        st.error(f'Holdings file could not be loaded. Correct the file and reload.\n\n{error}')
        return
    if not rows:
        st.info('No holdings yet.' if holdings.holdings_path().exists() else 'No holdings file found yet.')
        edit_holdings(rows)
        return
    entered = rows
    rows, worths, problems = fund_values(entered)

    radar_date = radar_data = None
    try:
        with holdings.radar_path().open(encoding='utf-8') as file:
            radar_date, radar_data = holdings.clean_radar(json.load(file))
        matched = [(row, holdings.matching_signals(row, radar_data)) for row in rows]
    except (OSError, ValueError, KeyError, TypeError):
        radar_data = None
        matched = [(row, []) for row in rows]

    total = sum(row.amount_nok for row in rows)
    # The daily run is often hours late, so yesterday's radar is normal: only its date is shown.
    date_text = f'Radar from {radar_date.day} {radar_date:%B %Y}' if radar_data else 'No radar today'
    st.html(view.summary(total, view.colour_totals(matched) if radar_data else None, date_text))
    if problems:
        funds = [row for row in rows if row.isin]
        st.warning(f'{sum(row in problems for row in funds)} of {len(funds)} fund values could not be updated; '
                   'the amounts last typed in are used.')
    if not radar_data:
        st.warning(stale_text('Radar data unavailable.'))
    elif radar_date < date.today() - timedelta(days=1):
        st.warning(stale_text(f'Radar from {radar_date};'))

    if radar_data:
        active = [c for c in radar_data['categories'] if c['events']]
        if active:
            with st.expander(f"Events in the news ({sum(len(c['events']) for c in active)})"):
                for category in active:
                    st.markdown(f"**{safe(category['label'])}**")
                    for event in category['events']:
                        note = f" ({event['note']})" if event.get('note') else ''
                        st.markdown('- ' + safe(event['title'] + note))

    st.subheader('Each holding')
    if any(signals for _, signals in matched):
        st.caption('Dot: how often it was higher 20 days after similar events. Band: 95% confidence '
                   'interval. Line: how often in ordinary 20-day periods, which is uncertain too, so a band '
                   'just beside the line can still be no clear difference.')
    cards = view.ordered(matched)
    for start in range(0, len(cards), 2):  # row by row, so the order holds on a phone
        for column, (row, signals) in zip(st.columns(2), cards[start:start + 2]):
            with column:
                show_card(row, signals, radar_data,
                          fund_note(row, worths.get(row), problems.get(row)) if row.isin else '')
    edit_holdings(entered, rows)
    st.caption('History after similar events, not advice. You decide.')


def savings_nok(amount):
    return view.nok(round(amount)).removeprefix('NOK ').replace(',', '\u00a0') + ' kr'


def savings_month(month):
    return date.fromisoformat(month + '-01').strftime('%B %Y')


def savings_length(months):
    years, rest = divmod(months, 12)
    parts = [f'{n} {word}' + ('' if n == 1 else 's') for n, word in ((years, 'year'), (rest, 'month')) if n]
    return ' and '.join(parts)


STANDING = 'History since 1991, not a forecast. The future can be worse than the worst case here.'


def sources(loaded):
    return (f'Data through {savings_month(loaded.last)}. Sources: Kenneth R. French data library, '
            'Norges Bank, Statistics Norway.')


class SavingsUnavailable(Exception):
    pass


@st.cache_data(ttl=3600)
def load_savings():
    loaded = savings_data.load()
    if loaded.series is None:
        raise SavingsUnavailable(loaded)
    return loaded


def savings_chart(result):
    points = [{'Years': point.month / 12, 'Paid in': point.paid_in,
               'Worst': point.worst, 'Middle': point.middle, 'Best': point.best,
               'Band': 'Worst to best'} for point in result.path]
    colour = {'field': 'Series', 'type': 'nominal', 'title': None,
              'scale': {'domain': ['Paid in', 'Middle', 'Worst to best'],
                        'range': ['#8b95a5', '#3f85e0', '#9575cd']},
              'legend': {'orient': 'top', 'direction': 'horizontal', 'symbolOpacity': 1}}
    y_axis = {'type': 'quantitative', 'title': "Today's kroner", 'scale': {'zero': True},
              'axis': {'format': '~s', 'title': None}}
    tooltip = [{'field': 'Years', 'type': 'quantitative', 'format': '.2f'}] + [
        {'field': label, 'type': 'quantitative', 'format': ',.0f'}
        for label in ('Paid in', 'Worst', 'Middle', 'Best')]
    spec = {'data': {'values': points}, 'height': 340,
            'encoding': {'x': {'field': 'Years', 'type': 'quantitative', 'title': 'Years',
                               'axis': {'format': 'd', 'tickMinStep': 1}},
                         'tooltip': tooltip},
            'layer': [
                {'transform': [{'calculate': 'datum.Band', 'as': 'Series'}],
                 'mark': {'type': 'area', 'opacity': 0.25},
                 'encoding': {'y': dict(y_axis, field='Worst'), 'y2': {'field': 'Best'}, 'color': colour}},
                {'transform': [{'calculate': '"Middle"', 'as': 'Series'}],
                 'mark': {'type': 'line', 'strokeWidth': 2},
                 'encoding': {'y': dict(y_axis, field='Middle'), 'color': colour}},
                {'transform': [{'calculate': '"Paid in"', 'as': 'Series'}],
                 'mark': {'type': 'line', 'strokeDash': [5, 4], 'strokeWidth': 2},
                 'encoding': {'y': dict(y_axis, field='Paid in'), 'color': colour}}]}
    st.caption("Value in today's kroner, year by year")
    st.vega_lite_chart(spec=spec, theme='streamlit', width='stretch')


def kroner(amount):
    """An amount in a table cell; the unit is left out on a phone."""
    return f'{escape(savings_nok(amount).removesuffix(" kr"))}<span class="unit"> kr</span>'


def savings_table(headers, body, name=''):
    """A table of amounts that stays side by side on a phone."""
    st.html('''<style>
.savings-scroll{overflow-x:auto}
.savings-table{font-variant-numeric:tabular-nums}
.savings-table tbody th{font-size:inherit;color:inherit}
.savings-table td,.savings-table th{padding:.5rem .25rem;white-space:normal!important;text-align:left!important}
@media(max-width:600px){
.savings-table{font-size:.8rem}
.savings-table td,.savings-table th{padding:.5rem .1rem;overflow-wrap:normal}
.savings-table .unit{display:none}
}
</style>''' + f'<div class="savings-scroll"><table class="hm-table savings-table {name}"><thead><tr>'
            + ''.join(f'<th scope="col">{header}</th>' for header in headers) + '</tr></thead><tbody>' + body
            + '</tbody></table></div>')


def start_cards(cards):
    """Worst, middle and best start side by side: an amount and the lines under it."""
    for column, label, (amount, *lines) in zip(st.columns(3), ('Worst start', 'Middle start', 'Best start'),
                                               cards):
        with column.container(border=True):
            st.markdown(f'**{label}**')
            st.html(f'<div class="hm-total savings-amount" style="font-size:1.65rem;overflow-wrap:anywhere">'
                    f'{escape(amount)}</div>')
            for line in lines:
                # Escaping turns the fixed spaces inside amounts into ordinary ones; put them back.
                st.caption(re.sub(r'(?<=\d) (?=\d{3}\b|kr\b)', '\u00a0', safe(line)))


def savings_history():
    """The history with its warnings, or None after saying what is missing."""
    try:
        loaded = load_savings()
    except SavingsUnavailable as error:
        loaded = error.args[0]
    for problem in loaded.problems:
        st.warning(safe(problem))
    if loaded.series is None:
        st.info(safe(loaded.reason))
        return None
    return loaded


def savings_comparison(rows):
    headers = ('Global shares', 'Worst start', 'Middle start', 'Best start', 'Deepest fall')
    body = ''
    for row in rows:
        label = f'{row.share:.0%}' if row.share else '0% (safe interest only)'
        body += (f'<tr><th scope="row">{escape(label)}</th>'
                 + ''.join(f'<td>{kroner(outcome.final)}</td>' for outcome in (row.worst, row.middle, row.best))
                 + f'<td>{row.fall.depth:.0%}</td></tr>')
    savings_table(headers, body)


def show_savings():
    st.html(view.style())
    st.title('Long-term savings')
    first, second = st.columns(2)
    with first:
        start = float(st.number_input('Amount already saved (kr)', min_value=0, max_value=1_000_000_000,
                                      value=0, step=1000))
    with second:
        monthly = float(st.number_input('Amount per month (kr)', min_value=0, max_value=10_000_000,
                                        value=1000, step=100))
    first, second = st.columns(2)
    with first:
        years = st.slider('Years', 3, 20, 10)
    with second:
        share = st.slider('Global shares (%), the rest in safe interest', 0, 100, 80, step=10) / 100
    fee = st.number_input('Yearly fee on shares (%)', min_value=0.0, max_value=5.0,
                          value=0.3, step=0.1) / 100
    if start == monthly == 0:
        st.info('Enter an amount already saved or a monthly payment to see your plan.')
        return
    loaded = savings_history()
    if loaded is None:
        return
    try:
        result = savings.plan(loaded.series, start, monthly, years, share, fee)
    except ValueError as error:
        st.info(safe(str(error)))
        return
    st.write(f"You would have paid in {savings_nok(result.paid_in)}. In today's kroner it ended at:")
    start_cards((savings_nok(outcome.final),
                 f'{savings_month(outcome.start)} to {savings_month(outcome.end)}')
                for outcome in (result.worst, result.middle, result.best))
    savings_chart(result)
    st.subheader('The hard part')
    fall = savings.deepest_fall(loaded.series, share, fee)
    if not fall.depth:
        st.write('This mix had no fall from a peak in today\'s kroner.')
    else:
        recovery = (f'was back after {savings_length(fall.months)} ({savings_month(fall.recovery)})'
                    if fall.recovery else 'has not yet recovered')
        st.write(safe(f'This mix fell {fall.depth:.0%} from {savings_month(fall.peak)} to '
                      f'{savings_month(fall.low)} in today\'s kroner and {recovery}.'))
    st.subheader('Compare mixes')
    savings_comparison(savings.compare(loaded.series, start, monthly, years, fee))
    st.caption('Deepest fall is measured after price rises, so safe interest can fall too: '
               'that happens when prices rise faster than the interest.')
    st.write(f'History holds {result.separate} separate {years}-year period'
             f'{"" if result.separate == 1 else "s"}; '
             f'the {result.starts} start months overlap.')
    if result.evidence is None:
        st.caption('Too few separate periods for a probability.')
    else:
        evidence = result.evidence
        st.write(f'{evidence.k} of {evidence.n} separate periods ended above what was paid in '
                 f'({evidence.share:.0%}, 95% confidence interval {evidence.ci_low:.0%} to {evidence.ci_high:.0%}).')
    st.caption(STANDING)
    st.subheader('Not covered')
    st.write('Tax, bond funds (including high yield), emerging markets, your own fund\'s exact mix, and periods longer than 20 years.')
    st.caption('Global shares means companies in developed countries, dividends included. '
               'Safe interest uses Norges Bank\'s policy rate as a stand-in for a savings account. '
               'Actual savings accounts can pay different rates. Payments are assumed to rise with prices.')
    st.caption(safe(sources(loaded)))


def goal_input(widget, name, label, default, low, high, optional=False, **options):
    typed = st.session_state.setdefault('goal_typed', {})
    # A new job starts from the current figures, so its fields follow when those change.
    key = f'goal_{name}_{default}' if name.startswith('new_') else 'goal_' + name
    value = typed.get(name, default)
    if optional:
        # Keep the widget nullable even when a file supplied a starting figure.
        st.session_state[key] = value
        value = None
    else:
        value = min(max(value, low), high)
    return widget(label, min_value=low, max_value=high, key=key, value=value,
                  on_change=lambda: typed.update({name: st.session_state[key]}), **options)


def goal_inputs():
    start = goal.load()
    try:
        rows, _, problems = fund_values(holdings.load())
    except (OSError, ValueError):
        rows, problems = [], {}
    if problems:
        st.caption('Some fund prices could not be fetched; the amounts last typed in are used for those.')
    work = sum(row.amount_nok for row in rows if row.name.startswith('Pension:'))
    own = sum(row.amount_nok for row in rows) - work

    def number(name, label, default, limits=goal.MONEY, step=1000, **options):
        return goal_input(st.number_input, name, label, default, *limits, step=step, **options)

    def payments(defaults, prefix='', label=''):
        left, right = st.columns(2)
        with left:
            monthly = number(prefix + 'monthly', label + 'Own saving per month (kr)', defaults['monthly'])
        with right:
            employer = number(prefix + 'employer', label + 'Employer payment per month (kr)', defaults['employer'])
        st.caption("State pension per month at the chosen start age, from NAV. Leave unknown figures empty.")
        figures = {}
        for column, age in zip(st.columns(3), goal.COMMON_AGES):
            with column:
                value = number(prefix + f'state_{age}', label + f'If working until {age} (kr)',
                               defaults['state_pension'].get(age), optional=True)
                if value is not None:
                    figures[age] = value
        return dict(monthly=monthly, employer=employer, state_pension=figures)

    left, right = st.columns(2)
    with left:
        age = number('age', 'Age now', start['age'], goal.LIMITS['age'], 1)
    with right:
        stop = number('stop_age', 'Age to stop working', start['stop_age'], goal.STOP, 1,
                      help='The history can calculate 1 to 20 years ahead.')
    left, right = st.columns(2)
    with left:
        saved = number('saved', 'Own savings now (kr)', round(own), (0, goal.SAVED_MAX))
        wanted = number('wanted', 'Wanted per month after you stop (kr)', start['wanted'],
                        help="Before tax, in today's kroner. Enter zero to see the level income.")
    with right:
        workplace = number('workplace', 'Workplace pension now (kr)', round(work), (0, goal.SAVED_MAX))
        until = number('until_age', 'Money needed until age', start['until_age'], goal.LIMITS['until_age'], 1)
    state_age = number('state_age', 'State pension starts at age', start['state_age'], goal.LIMITS['state_age'], 1)
    current = payments(start)
    share = goal_input(st.slider, 'share', 'Global shares (%), the rest in safe interest',
                       start['share'], *goal.LIMITS['share'], step=10)
    fee = number('fee', 'Yearly fee on shares (%)', start['fee'], (0.0, 5.0), 0.1)
    typed = st.session_state['goal_typed']
    job = None
    if st.toggle('Compare with a new job', value=typed.get('compare', False), key='goal_compare',
                 on_change=lambda: typed.update(compare=st.session_state.goal_compare)):
        defaults = dict(current, state_pension={}) | start['new_job']
        months = number('months', 'New job starts in how many months?', defaults.get('months', 6),
                        (0, max(0, (stop - age) * 12 - 1)), 1)
        job = dict(payments(defaults, 'new_', 'New job: '), months=months)
        st.caption('Empty estimates keep the figures above. A higher salary normally gives more state pension.')
    st.caption('Numbers you type here last until the page is closed. They are not saved.')
    return dict(current, age=age, saved=saved, workplace=workplace, until_age=until,
                state_age=state_age, wanted=wanted, share=share, fee=fee), stop, job


def goal_estimate(result, stop):
    if result.source is None:
        st.write('No state pension estimate entered. The calculation counts 0 kr.')
        return
    if result.borrowed:
        st.write(f'Using your current state pension estimate, for working until {result.source}. A higher '
                 'salary normally gives more, and stopping earlier normally gives less.')
    elif result.source > stop:
        st.write(f'Using the estimate for working until {result.source}. This is a best case. '
                 'Stopping earlier normally gives less income and requires more saving.')
    elif result.source < stop:
        st.write(f'Using the estimate for working until {result.source}. Working longer normally gives more.')
    st.caption(f'State pension counted from the chosen pension age: {savings_nok(result.state)} a month.')


def goal_bound(result, stop, needed=False):
    if result.source and result.source > stop and not result.borrowed:
        return 'at least ' if needed else 'at most '
    return ''


def goal_gap(inputs, stop, result, bases):
    st.subheader('The gap')
    wanted = inputs['wanted']
    gaps = [max(0, wanted - sum(pair)) for pair in bases]
    spans = []
    for age, gap in enumerate(gaps, stop):
        if gap:
            if spans and spans[-1][1] == age - 1:
                spans[-1][1] = age
            else:
                spans.append([age, age])
    if spans:
        ages = ', '.join(str(a) if a == b else f'{a} to {b}' for a, b in spans)
        st.write(f'For the middle start, own savings would have to cover the shortfall at ages {ages}. '
                 f'That takes {goal_bound(result, stop, True)}{savings_nok(12 * sum(gaps))} at {stop} '
                 f'to provide {savings_nok(wanted)} a month.')
    else:
        st.write('For the middle start, pensions alone would have covered every year.')
    for name, amount in [('middle', result.needed_middle), ('worst', result.needed_worst)]:
        reached = 'reached' if inputs['monthly'] + 1e-8 >= amount else 'missed'
        st.write(f'The {name} start would have {reached} the goal. Own saving needed per month: '
                 f'{goal_bound(result, stop, True)}{savings_nok(goal.round_up(amount))}.')


def goal_chart(inputs, stop, result, new=False):
    bases = goal.pensions(stop, inputs['until_age'], inputs['state_age'], result.state, result.middle.workplace)
    if inputs['wanted'] and not new:
        goal_gap(inputs, stop, result, bases)
    st.subheader('Monthly income by age' + (' with the new job' if new else ''))
    target = inputs['wanted'] or result.middle.income
    st.caption(f'Middle start. The level income would have been {goal_bound(result, stop)}'
               f'{savings_nok(result.middle.income)} a month. Bars show how much of '
               f'{savings_nok(target)} each source covers. Pensions above that are shown in full.')
    labels = ['State', 'Workplace', 'Own savings', 'Missing']
    data = []
    for age, amounts in enumerate(goal.breakdown(bases, result.middle.own, inputs['wanted']), stop):
        for i, amount in enumerate(amounts):
            data.append({'Age': age, 'Source': labels[i], 'Amount': amount, 'Order': i,
                         **dict(zip(labels, amounts))})
    spec = {'data': {'values': data}, 'mark': 'bar', 'height': 340,
            'encoding': {
                'x': {'field': 'Age', 'type': 'ordinal', 'axis': {'labelOverlap': True}},
                'y': {'field': 'Amount', 'type': 'quantitative', 'title': 'Kr per month', 'stack': 'zero',
                      'axis': {'format': '~s'}},
                'order': {'field': 'Order', 'type': 'quantitative'},
                'color': {'field': 'Source', 'type': 'nominal', 'title': None,
                          'scale': {'domain': labels, 'range': ['#397bd4', '#009d81', '#e38b27', '#c4cad3']},
                          'legend': {'orient': 'top', 'columns': 2}},
                'tooltip': [{'field': 'Age', 'type': 'ordinal'}] + [
                    {'field': name, 'type': 'quantitative', 'format': ',.0f'} for name in labels]}}
    st.vega_lite_chart(spec=spec, theme='streamlit', width='stretch', key='job_chart' if new else 'goal_chart')


def goal_ages(rows, stop, wanted, jobs=None):
    headers = ['Stop at', 'Worst start', 'Middle start'] + (['Saving needed'] if wanted else [])
    body = ''
    for age, current in rows.items():
        lines = [('', current)] if jobs is None else [(', now', current), (', new job', jobs.get(age))]
        for label, plan in lines:
            chosen = ' (chosen)' if jobs is None and age == stop else ''
            body += f'<tr><th scope="row">{age}{label}{chosen}</th>'
            cells = 3 if wanted else 2
            if plan is None:
                body += '<td>&mdash;</td>' * cells + '</tr>'
                continue
            higher = plan.source and plan.source < age and not plan.borrowed
            for outcome in (plan.worst, plan.middle):
                note = 'normally higher<br>' if higher else goal_bound(plan, age)
                body += f'<td>{note}{kroner(outcome.income)}</td>'
            if wanted:
                body += f'<td>{goal_bound(plan, age, True)}{kroner(goal.round_up(plan.needed_middle))}</td>'
            body += '</tr>'
    if jobs is not None and None in map(jobs.get, rows):
        st.write('A dash means you would stop before the new job starts.')
    savings_table(headers, body, 'goal-jobs' if jobs is not None else 'goal-ages')
    st.caption("Monthly amounts in today's kroner." + (
        ' Saving needed is your own monthly saving for the middle start '
        + ('from now on, or in the new job rows from the new job on.' if jobs is not None
           else 'from now on.') if wanted else ''))
    if jobs is None and any(plan.source and plan.source != age for age, plan in rows.items()):
        st.caption('At most and at least use a later state pension estimate. Normally higher uses an earlier one.')


def goal_end_fall(series, result, inputs, stop):
    st.subheader('The last years before you stop')
    share, fee = inputs['share'] / 100, inputs['fee'] / 100
    fall = savings.deepest_fall(series, share, fee)
    if fall.depth:
        keep = 1 - fall.depth
        bases = goal.pensions(stop, inputs['until_age'], inputs['state_age'], result.state,
                              result.middle.workplace * keep)
        income = goal.level([sum(pair) for pair in bases], result.middle.own * keep)
        st.write(f"This mix's deepest fall since 1991 was {fall.depth:.0%}. Had it come right at the end, "
                 f'the middle start would have paid {goal_bound(result, stop)}{savings_nok(income)} a month.')
    else:
        st.write("This mix had no fall from a top since 1991 in today's kroner.")
    if share:
        st.write('Less in shares has meant a smaller fall. The Long-term savings page shows '
                 'what each mix gave in return.')


def goal_shares_now(series):
    st.subheader('Where global shares are now')
    below, found = goal.falls(series)
    where = ('at their top' if below < 1e-9 else 'less than 1% below their top' if below < 0.01
             else f'{int(below * 100 + 1e-9)}% below their top')  # rounded down: 19.6% is not a 20% fall
    st.write(f"At the end of {savings_month(series[-1].month)} global shares were {where}, in today's kroner and before fees.")
    if not found:
        st.write('They have had no fall of 20% or more since 1991.')
        return
    deepest = max(found, key=lambda fall: fall.depth)
    recovery = (f'were back after {savings_length(deepest.months)} ({savings_month(deepest.recovery)})'
                if deepest.recovery else 'have not yet been back')
    st.write('Since 1991 there has been one separate fall of 20% or more.' if len(found) == 1
             else f'Since 1991 there have been {len(found)} separate falls of 20% or more.')
    st.write(f'The deepest was {deepest.depth:.0%}, from {savings_month(deepest.peak)} to '
             f'{savings_month(deepest.low)}; they {recovery}.')


def show_goal():
    st.html(view.style())
    st.title('My goal')
    inputs, stop, job = goal_inputs()
    age, until = inputs['age'], inputs['until_age']
    reason = goal.not_covered(age, stop, until)
    if reason:
        st.info(safe(reason))
        return
    loaded = savings_history()
    if loaded is None:
        return
    series = loaded.series
    try:
        rows = {at: goal.plan(series, inputs, at) for at in goal.table_ages(age, stop)}
        jobs = {at: goal.plan(series, inputs, at, job) for at in rows
                if job and job['months'] < (at - age) * 12}
    except ValueError as error:
        st.info(safe(str(error)))
        return
    result = rows[stop]
    st.subheader(f'If you stop at {stop}')
    st.write(f"Monthly income from {stop} until {until}, before tax, in today's kroner. "
             "The workplace pension starts when you stop or at 62, whichever is later. "
             "It runs for at least 10 years and at least to 77 and cannot be taken faster here. "
             "Own savings must therefore cover any shortfall in the first years.")
    st.write('The amount is what every year would have had. Years with state pension can have more.')
    if until - stop < 10:
        st.info(f'Own savings are spread over only {until - stop} year{"" if until - stop == 1 else "s"}, so the '
                'income looks high. Raise "Money needed until age" to make them last longer.')
    goal_estimate(result, stop)
    start_cards((f'{goal_bound(result, stop)}{savings_nok(outcome.income)} a month',
                 f'Own savings at {stop}: {savings_nok(outcome.own)}',
                 f'Workplace pot at {stop}: {savings_nok(outcome.workplace)}',
                 f'{savings_month(outcome.start)} to {savings_month(outcome.end)}')
                for outcome in (result.worst, result.middle, result.best))
    if stop - age < 3:
        st.write(goal.SHORT_PERIOD)
    st.caption('Both pots use the same mix. Monthly payments rise with prices. After stopping, '
               'both pots only keep up with prices. Own savings top up the lowest years first.')
    goal_chart(inputs, stop, result)
    st.subheader('Stopping earlier or later')
    goal_ages(rows, stop, inputs['wanted'])
    if job:
        st.subheader('With a new job')
        goal_estimate(jobs[stop], stop)
        goal_chart(inputs, stop, jobs[stop], new=True)
        goal_ages(rows, stop, inputs['wanted'], jobs)
    goal_end_fall(series, result, inputs, stop)
    goal_shares_now(series)
    separate = len(series) // ((stop - age) * 12)
    st.write(f'History holds {separate} separate {stop - age}-year period{"" if separate == 1 else "s"}; '
             'the start months overlap. No chance of reaching a goal is shown.')
    if separate < 8:
        st.caption('Too few separate periods for a probability.')
    st.caption(STANDING)
    st.subheader('Not covered')
    st.write("Tax is not covered. Neither are state pension eligibility, faster payouts for small workplace pensions or investment returns after stopping.")
    st.caption(safe(sources(loaded)))


def load_radar():
    """(date, radar), or (None, None) when the file cannot be used."""
    try:
        with holdings.radar_path().open(encoding='utf-8') as file:
            return holdings.clean_radar(json.load(file))
    except (OSError, ValueError, KeyError, TypeError):
        return None, None


def fund_histories(rows, worths):
    """The daily prices behind the values, by ISIN; they come from the cache."""
    found = {}
    for isin in {row.isin for row in rows if row in worths}:
        try:
            found[isin] = fund_prices.prices(isin)
        except ValueError:
            pass
    return found


def plan_world(rows):
    """One line on the crisis of the day, for the largest holding the tool has history for."""
    day, radar_data = load_radar()
    body = ''
    if not radar_data:
        return my_plan.inner(my_plan.para('No radar today.'))
    covered = sorted((row for row in rows if row.kind != 'other'), key=lambda row: -row.amount_nok)
    if day < date.today() - timedelta(days=1):
        return my_plan.inner(my_plan.para(stale_text(f'The newest radar is from {day_text(day)};').replace('`', '')))
    if not covered:
        return my_plan.inner(my_plan.para('None of your holdings is a kind the tool has history for.'))
    signals = holdings.matching_signals(covered[0], radar_data)
    if not signals:
        body = my_plan.para(f"Nothing in today's news has history for {KIND_LABELS[covered[0].kind]}.")
    for category, asset in signals:
        body += (my_plan.para(f"{category['label'] or 'News'}, and what {KIND_LABELS[covered[0].kind]} did after such events") + my_plan.pill(asset['colour'], view.LABELS[asset['colour']])
                 + my_plan.para(holdings.plain_reason(category, asset), True))
    body += my_plan.para('This is background, not something to act on: tests on past events found no signal strong '
                         'enough to buy or sell on.')
    return my_plan.inner(body + my_plan.para(f'Radar from {day_text(day)}.', True))


@st.fragment
def goal_slider(series, inputs, stop, track):
    """Pull the goal up or down; only this part of the page is worked out again."""
    wanted = st.select_slider('Try another goal: pull it up or down (kr a month, your own choice)',
                              my_plan.goal_choices(inputs['wanted']), inputs['wanted'], savings_nok)
    found = my_plan.ways(series, inputs, wanted, stop)
    hand = my_plan.goal_in_hand(series, inputs, wanted, found[0].typical, stop)
    st.html(my_plan.ways_card(found, inputs, wanted, track, savings_nok, hand))


def plan_since(series, inputs, stop, rows, worths, prices):
    """The plan against a month ago, or why it cannot be compared."""
    today = date.today()
    whole = my_plan.change(rows, worths, prices, today)
    try:
        found = whole and my_plan.month_ago(series, inputs, stop, goal.load(today=whole.since)['age'],
                                            rows, worths, prices, today)
    except ValueError:
        return my_plan.inner(my_plan.para('Your age went up in the last month. With your age before that, the time until '
                                          'you stop is longer than the history can test, so there is no plan to '
                                          'compare with.', True))
    if not found:
        return my_plan.inner(my_plan.para('There is no plan from a month ago to compare with.', True))
    return my_plan.month_body(found, savings_nok, day_text)


def show_plan():
    st.html(f'{view.style()}<style>{my_plan.CSS}</style>')
    st.title('My plan')
    st.caption('Look here once a month. History, not a forecast or advice. You decide.')
    inputs = goal.load()
    stop = inputs['stop_age']
    try:
        rows, worths, problems = fund_values(holdings.load())
    except (OSError, ValueError) as error:
        st.error(f'Holdings file could not be loaded. Correct the file and reload.\n\n{error}')
        return
    work = sum(row.amount_nok for row in rows if row.name.startswith('Pension:'))
    total = sum(row.amount_nok for row in rows)
    inputs = my_plan.accounts(inputs | {'saved': total - work, 'workplace': work}, rows)
    for name in inputs.get('ask', {}).get('missing', []):
        st.warning(safe(f'Left out of ASK: {name}. Use the exact name of a holding outside your workplace pension.'))
    prices = fund_histories(rows, worths)
    now, following = my_plan.to_do(rows, worths, problems, inputs, date.today())

    # The history can be slow the first time, so what does not need it comes at once.
    short, this_month, helps, higher, falls, more = (st.container() for _ in range(6))
    this_month.html(my_plan.card('This month', my_plan.para(now or 'Nothing you need to do.')
                                 + (my_plan.para(following, True) if following else '')))
    with more:
        st.subheader('Show more')
        shorter, growth, meaning = (st.container() for _ in range(3))
        with st.expander('What changed since last month'):
            plan_change = st.container()
            st.subheader('Your money')
            st.html(my_plan.change_body(total, my_plan.change(rows, worths, prices, date.today()), savings_nok, day_text))
        with st.expander('News in the world'):
            st.html(plan_world(rows))
    with short:
        loaded = savings_history()
    found = None
    reason = goal.not_covered(inputs['age'], stop, inputs['until_age'])
    if reason:
        short.info(safe(reason))
    elif loaded:
        try:
            found = my_plan.tracks(loaded.series, inputs, stop)
        except ValueError as error:
            short.info(safe(str(error)))
    if found:
        months = (stop - inputs['age']) * 12
        short.html(my_plan.summary_card(found[0], inputs, stop, savings_nok))
        helps.html(my_plan.levers_card(my_plan.levers(loaded.series, inputs, stop), found[0], inputs, savings_nok))
        if inputs['wanted']:
            with higher:
                goal_slider(loaded.series, inputs, stop, found[0])
        plan_change.subheader('Your plan')
        plan_change.html(plan_since(loaded.series, inputs, stop, rows, worths, prices))
        with growth.expander('Does this count that my money grows?'):
            st.html(my_plan.growth_body(found[0], inputs, stop, len(loaded.series) // months, savings_nok))
        with meaning.expander('What do the numbers mean?'):
            st.html(my_plan.meaning_body(found[0], inputs, stop, len(loaded.series) - months + 1,
                                         len(loaded.series) // months, savings_nok))
        for track in found[1:]:
            with shorter.expander(f'If the money only had to last until {track.until}'):
                st.html(my_plan.shorter_body(track, inputs, stop, savings_nok, found[0]))
    falls.html(my_plan.fall_card(my_plan.below_top(rows, prices), inputs.get('fall_rule'),
                                 my_plan.fall_history(goal.falls(loaded.series)) if loaded else '', total, savings_nok))
    st.caption(STANDING)
    if loaded:
        st.caption(safe(sources(loaded)))


st.set_page_config(page_title='Huginn & Muninn', layout='wide')
st.sidebar.markdown('### Huginn & Muninn')
CATEGORIES = ['Middle East conflicts', 'Sudden CEO exits (stocks)', 'My plan', 'My holdings', 'My goal', 'Long-term savings']
if HOSTED:
    CATEGORIES = CATEGORIES[-4:] + CATEGORIES[:-4]
    if os.environ.get('HM_HOSTED_NOTE'):
        st.sidebar.warning(os.environ['HM_HOSTED_NOTE'])
category = st.sidebar.radio('View', CATEGORIES)

if category == 'My plan':
    show_plan()
    st.stop()

if category == 'My holdings':
    show_holdings()
    st.stop()

if category == 'My goal':
    show_goal()
    st.stop()

if category == 'Long-term savings':
    show_savings()
    st.stop()

if category.startswith('Sudden'):
    st.title('What happened to a stock after its CEO suddenly left?')
    st.caption('Historical base rates, not a forecast or advice. You make the decisions.')
    ceo_study = ceo_exit.load_study()
    if ceo_study is None:
        st.info('No stock prices yet. They need the Tiingo key (TIINGO_API_KEY) and the fetch-prices '
                'workflow; the case list is in data/events/ceo-exit.csv.')
        st.stop()
    st.write(f'**{len(ceo_study.cases)} cases** with prices, stock measured against SPY, '
             f'prices to {ceo_study.prices_to}.')
    st.subheader('Base rates')
    st.dataframe(pd.DataFrame(report.ceo_aggregate_rows(ceo_study)), hide_index=True, width='stretch')
    st.caption('Fewer than 8 cases: no percentage. CI = Wilson 95% interval. Baseline = the same stocks '
               'on ordinary days.')
    st.subheader('Cases')
    st.dataframe(pd.DataFrame(report.ceo_case_rows(ceo_study)), hide_index=True, width='stretch')
    st.caption('The case list was picked by hand and may overstate effects. See data/events/README.md.')
    st.stop()

st.title('What happened after Middle East conflicts?')
st.caption('Historical base rates, not a forecast or advice. You make the decisions.')

available = [a for a in ALL_ASSETS if a.csv_path.is_file()]
if not available:
    st.error('No price files yet. Run the fetch-prices workflow first.')
    st.stop()

with st.sidebar:
    asset = st.selectbox('Asset', available, format_func=lambda a: f'{a.label} ({a.unit})')
    entry_label = st.radio(
        'Start price',
        ['After the news (first close you could act on)', 'Before the news (includes the first jump)'],
    )
    entry = AFTER_NEWS if entry_label.startswith('After') else BEFORE_NEWS
    one_per_episode = st.checkbox('One event per crisis (independent sample)', value=True)
    use_era = st.checkbox('Limit to a period')
    era = None
    if use_era:
        start, end = st.slider('Period', 1987, date.today().year, (2000, date.today().year))
        era = (date(start, 1, 1), date(end, 12, 31))
    path_days = st.slider('Chart length (trading days)', 5, 120, 60)


@st.cache_data
def _load(path_str, mtime):
    return load_closes(path_str)


closes = _load(str(asset.csv_path), asset.csv_path.stat().st_mtime)
catalog = load_catalog(EVENTS)
chosen = first_per_episode(catalog) if one_per_episode else catalog
if era:
    chosen = [e for e in chosen if era[0] <= e.date_public <= era[1]]

st.write(f'**{len(chosen)} events** ({len(catalog)} in catalog). '
         f'{asset.label} prices {closes[0].on} to {closes[-1].on}.')

results = report.study(chosen, closes, entry, era)
st.subheader('Base rates')
st.dataframe(pd.DataFrame(report.base_rate_rows(results)), hide_index=True, width='stretch')
st.caption('Rose = change above 0. CI = Wilson 95% interval. Fewer than 8 events: no percentage. '
           'Baseline = every non-overlapping window of the same length in the same period.')

st.subheader(f'{asset.label} after each event (% from the start price)')
paths = report.paths(chosen, closes, path_days, entry)
if paths:
    frame = pd.DataFrame({k: dict(v) for k, v in paths.items()})
    frame['MEDIAN'] = frame.median(axis=1)
    st.line_chart(frame)
else:
    st.info('No event has price data for this selection.')

st.subheader('Events')
st.dataframe(
    pd.DataFrame(report.event_rows(chosen, closes, DEFAULT_HORIZONS, entry)),
    hide_index=True, width='stretch',
    column_config={'source': st.column_config.LinkColumn('source')},
)
st.caption('The event list was picked by hand and may overstate effects. See data/events/README.md.')
