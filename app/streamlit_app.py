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

from src.huginn_muninn import ceo_exit, goal, holdings, holdings_view as view, report, savings, savings_data  # noqa: E402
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
            },
        )
        submitted = st.form_submit_button('Save holdings')
    return edited, submitted


def edit_holdings(rows):
    """The list itself: read-only in the hosted app, an editor on Kai's PC."""
    st.subheader('Your list')
    if HOSTED:
        if rows:
            st.html(view.table(rows, KIND_LABELS))
        st.caption(HOSTED_EDIT)
        return
    frame = pd.DataFrame([(row.name, KIND_LABELS[row.kind], row.amount_nok, row.note)
                          for row in rows], columns=holdings.FIELDS)
    edited, submitted = holdings_editor(frame.astype({'amount_nok': 'float64'}))
    if submitted:
        updated = [holdings.Holding(row.name, LABEL_KINDS.get(row.kind), row.amount_nok,
                                    '' if pd.isna(row.note) else row.note)
                   for row in edited.itertuples(index=False)]
        try:
            holdings.save(updated)
        except (OSError, ValueError) as error:
            st.error(f'Holdings could not be saved.\n\n{error}')
        else:
            st.session_state['holdings_saved'] = True
            st.rerun()


def show_card(row, signals, radar_data):
    with st.container(border=True):
        head = view.card_head(row.name, row.amount_nok)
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
                   'interval. Line: how often in ordinary 20-day periods.')
    cards = view.ordered(matched)
    for start in range(0, len(cards), 2):  # row by row, so the order holds on a phone
        for column, (row, signals) in zip(st.columns(2), cards[start:start + 2]):
            with column:
                show_card(row, signals, radar_data)
    edit_holdings(rows)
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


def goal_input(widget, name, label, default, low, high, **options):
    """An input that keeps what was typed for as long as the page is open, also
    while another view is shown. Nothing typed is written anywhere."""
    typed = st.session_state.setdefault('goal_typed', {})
    key = 'goal_' + name
    # `value` is also what a cleared field goes back to; without it that is the lowest allowed.
    return widget(label, min_value=low, max_value=high, key=key,
                  value=min(max(typed.get(name, default), low), high),
                  on_change=lambda: typed.update({name: st.session_state[key]}), **options)


def goal_inputs():
    start = goal.load()
    try:
        saved = round(sum(row.amount_nok for row in holdings.load()))
    except (OSError, ValueError):
        saved = 0  # the holdings page says what is wrong with the file

    def amount(name, label, default, high=None, **options):
        return goal_input(st.number_input, name, label, default, 0,
                          high or goal.LIMITS[name][1], step=1000, **options)

    first, second = st.columns(2)
    with first:
        age = goal_input(st.number_input, 'age', 'Age now', start['age'], *goal.LIMITS['age'], step=1)
    with second:
        stop = goal_input(st.number_input, 'stop_age', 'Age to stop working', start['stop_age'],
                          *goal.stop_range(age), step=1, help='From 3 to 20 years ahead.')
    first, second = st.columns(2)
    with first:
        saved = amount('saved', 'Already saved (kr)', saved, goal.SAVED_MAX)
    with second:
        monthly = amount('monthly', 'Saved per month (kr)', start['monthly'],
                         help="Include the employer's part. Kron or your payslip shows it.")
    first, second = st.columns(2)
    with first:
        wanted = amount('wanted', 'Wanted per month after you stop (kr)', start['wanted'],
                        help="From the day you stop, before tax, in today's kroner.")
    with second:
        other = amount('other_pensions', 'Other pensions per month (kr)', start['other_pensions'],
                       help="See norskpensjon.no and NAV's pension calculator.")
    first, second = st.columns(2)
    with first:
        payout = goal_input(st.slider, 'payout_years', 'Years the savings should last',
                            start['payout_years'], *goal.LIMITS['payout_years'])
    with second:
        share = goal_input(st.slider, 'share', 'Global shares (%), the rest in safe interest',
                           start['share'], *goal.LIMITS['share'], step=10)
    low, high = goal.LIMITS['fee']
    fee = goal_input(st.number_input, 'fee', 'Yearly fee on shares (%)', start['fee'],
                     float(low), float(high), step=0.1)
    st.caption('Numbers you type here last until the page is closed. They are not saved.')
    return age, stop, float(saved), float(monthly), wanted, other, payout, share / 100, fee / 100


def goal_gap(wanted, other, payout, target, result, amounts):
    st.subheader('The gap')
    if not target:
        st.write(f'Your other pensions already cover the {savings_nok(wanted)} a month you want, '
                 'so the savings do not need to pay any of it.')
        return
    st.write(f'The savings would have to pay {savings_nok(wanted - other)} a month: {savings_nok(wanted)} '
             f'wanted, less {savings_nok(other)} from other pensions. For {payout} years that takes '
             f'{savings_nok(target)} in savings on the day you stop.')
    if result:
        middle, worst = (outcome.final >= target - 0.01 for outcome in (result.middle, result.worst))
        reached = ('both the middle and the worst start would have reached it' if worst
                   else 'the middle start would have reached it, but not the worst start' if middle
                   else 'neither the middle nor the worst start would have reached it')
        st.write(f'With what you save now, {reached}.')
    for amount, who in zip(amounts, ('the middle start', 'even the worst start')):
        if amount := goal.round_up(amount):
            st.write(f'With {savings_nok(amount)} saved a month, {who} would have reached it.')
        else:
            st.write(f'With no further monthly saving, {who} would have reached it.')


def goal_ages(rows, stop, payout, other):
    """Rows of (stop age, plan or None, monthly amount needed or None)."""
    st.subheader('Stopping earlier or later')
    plans, amounts = rows[0][1] is not None, rows[0][2] is not None
    headers = (['Stop at'] + (['Worst start', 'Middle start'] if plans else [])
               + (['Monthly saving needed'] if amounts else []))
    body = ''
    for age, result, needed in rows:
        chosen = ' (chosen)' if age == stop else ''
        body += f'<tr><th scope="row">{age}{chosen}</th>'
        if result:
            body += ''.join(
                f'<td>{kroner(outcome.final)}<br><span class="hm-muted">'
                f'{kroner(goal.monthly_payment(outcome.final, payout))} a month</span></td>'
                for outcome in (result.worst, result.middle))
        if needed:
            body += f'<td>{kroner(goal.round_up(needed.middle))}</td>'
        body += '</tr>'
    savings_table(headers, body, 'goal-ages')
    words = []
    if plans:
        words.append('Savings on the day you stop, and under them what they could pay per month.')
    if amounts:
        words.append('Monthly saving needed: for the goal, with the middle start.')
    st.caption(' '.join(words + ["All in today's kroner."]))
    if amounts and other:
        st.caption(f'Every row counts {savings_nok(other)} a month from other pensions. They are often lower, '
                   'or not started yet, if you stop earlier, and then you need to save more than the table says.')


def goal_end_fall(series, result, payout, share, fee):
    st.subheader('The last years before you stop')
    fall = savings.deepest_fall(series, share, fee)
    if fall.depth:
        left = result.middle.final * (1 - fall.depth)
        st.write(f"This mix's deepest fall since 1991 was {fall.depth:.0%}. Had it come right at the end, "
                 f'the middle result of {savings_nok(result.middle.final)} would have been '
                 f'{savings_nok(left)}, or {savings_nok(goal.monthly_payment(left, payout))} a month.')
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
    age, stop, saved, monthly, wanted, other, payout, share, fee = goal_inputs()
    saving = saved > 0 or monthly > 0
    if not saving:
        st.info('Enter an amount already saved or a monthly payment to see what it could pay.')
    loaded = savings_history()
    if loaded is None:
        return
    series = loaded.series
    target = goal.pot_needed(wanted, other, payout)
    try:
        rows = []
        for at in goal.table_ages(age, stop):
            result = savings.plan(series, saved, monthly, at - age, share, fee) if saving else None
            needed = goal.needed(series, saved, target, at - age, share, fee) if target else None
            rows.append((at, result, needed))
    except ValueError as error:
        st.info(safe(str(error)))
        return
    result, needed = next((result, needed) for at, result, needed in rows if at == stop)
    if result:
        st.subheader(f'If you stop at {stop}')
        st.write(f"What the savings could have paid per month for {payout} years, in today's kroner.")
        start_cards((f'{savings_nok(goal.monthly_payment(outcome.final, payout))} a month',
                     f'Savings at {stop}: {savings_nok(outcome.final)}',
                     f'{savings_month(outcome.start)} to {savings_month(outcome.end)}')
                    for outcome in (result.worst, result.middle, result.best))
        st.caption('After you stop, the savings are assumed only to keep up with prices. Monthly payments '
                   'until then are assumed to rise with prices.')
    if wanted:
        goal_gap(wanted, other, payout, target, result, needed)
    if result or target:
        goal_ages(rows, stop, payout, other)
    if result:
        goal_end_fall(series, result, payout, share, fee)
    goal_shares_now(series)
    separate = len(series) // ((stop - age) * 12)
    st.write(f'History holds {separate} separate {stop - age}-year period{"" if separate == 1 else "s"}; '
             'the start months overlap. No chance of reaching a goal is shown.')
    st.caption(STANDING)
    st.subheader('Not covered')
    st.write("Tax, the state pension's rules, returns after you stop, and periods longer than 20 years.")
    st.caption(safe(sources(loaded)))


st.set_page_config(page_title='Huginn & Muninn', layout='wide')
st.sidebar.markdown('### Huginn & Muninn')
CATEGORIES = ['Middle East conflicts', 'Sudden CEO exits (stocks)', 'My holdings', 'My goal', 'Long-term savings']
if HOSTED:
    CATEGORIES = CATEGORIES[-3:] + CATEGORIES[:-3]
    if os.environ.get('HM_HOSTED_NOTE'):
        st.sidebar.warning(os.environ['HM_HOSTED_NOTE'])
category = st.sidebar.radio('View', CATEGORIES)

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
