"""Results page: historical base rates after Middle East conflicts.

    pip install -r requirements-app.txt
    streamlit run app/streamlit_app.py
"""

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.huginn_muninn import ceo_exit, holdings, holdings_view as view, report  # noqa: E402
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


st.set_page_config(page_title='Huginn & Muninn', layout='wide')
st.sidebar.markdown('### Huginn & Muninn')
CATEGORIES = ['Middle East conflicts', 'Sudden CEO exits (stocks)', 'My holdings']
if HOSTED:
    CATEGORIES = CATEGORIES[-1:] + CATEGORIES[:-1]
    if os.environ.get('HM_HOSTED_NOTE'):
        st.sidebar.warning(os.environ['HM_HOSTED_NOTE'])
category = st.sidebar.radio('View', CATEGORIES)

if category == 'My holdings':
    show_holdings()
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
