"""The My goal page's figures (PLAN items 13a and 13b): what a stop age would have paid,
and what it would have taken to reach a wanted amount. All in today's kroner.
Pure functions, except `load`, which reads the optional starting values."""

import json
import os
from datetime import date, timedelta
from math import ceil
from pathlib import Path
from typing import NamedTuple

from src.huginn_muninn import holdings, savings


SHORT_PERIOD = ('The range only covers the time until you stop working. After that, we assume your savings '
                'just keep up with prices, so a later fall is missing from these figures.')
AHEAD = (1, 20)  # years from now to the stop age, as far as the history carries
STOP = (19, 99)  # stop ages that are kept as chosen, also when the history cannot calculate them
SAVED_MAX = 1_000_000_000
MONEY = (0, 10_000_000)
LIMITS = {'age': (18, 80), 'until_age': (71, 100), 'state_age': (62, 75),
          'share': (0, 100), 'fee': (0, 5)}
DEFAULTS = {'age': 45, 'stop_age': 65, 'monthly': 0, 'employer': 0, 'wanted': 0,
            'until_age': 77, 'state_age': 67, 'state_pension': {}, 'new_job': {},
            'share': 100, 'fee': 0.3}
COMMON_AGES = (62, 65, 67)
LARGE_FALL = 0.2


class Outcome(NamedTuple):
    income: float
    own: float
    workplace: float
    start: str
    end: str
    ask: float = 0.0


class Plan(NamedTuple):
    worst: Outcome
    middle: Outcome
    best: Outcome
    needed_middle: float
    needed_worst: float
    state: float
    source: int | None
    borrowed: bool = False  # a new job counted with the current job's state pension
    outcomes: tuple = ()  # every start, the lowest income first


def goal_path():
    path = os.environ.get('HM_GOAL_PATH')
    return Path(path) if path else holdings.holdings_path().parent / 'goal.json'


def _within(value, limits):
    """A plain number inside the limits; NaN, infinity and booleans are not."""
    return type(value) in (int, float) and limits[0] <= value <= limits[1]


def _years_since(text, today):
    try:
        then = date.fromisoformat(text)
    except (TypeError, ValueError):
        return 0
    return max(0, today.year - then.year - ((today.month, today.day) < (then.month, then.day)))


def load(path=None, today=None):
    """Starting values for every input. Anything missing, broken or out of range
    keeps its default, so a bad file never takes the page down."""
    values = dict(DEFAULTS)
    try:
        with Path(path if path is not None else goal_path()).open(encoding='utf-8-sig') as file:
            found = json.loads(file.read(10_000))
        if not isinstance(found, dict):
            return values
    except (OSError, ValueError, RecursionError):
        return values
    age = found.get('age')
    if _within(age, LIMITS['age']) and age == int(age):
        age = int(age) + _years_since(found.get('age_on'), today or date.today())
        if _within(age, LIMITS['age']):
            values['age'] = age
    for name in ('state_age', 'share', 'fee'):
        value = found.get(name)
        if _within(value, LIMITS[name]):
            if name == 'fee':
                values[name] = float(value)
            elif value == int(value) and (name != 'share' or value % 10 == 0):
                values[name] = int(value)
    stop = found.get('stop_age')
    if not _within(stop, STOP) or stop != int(stop):
        # No choice to keep: the default, as near as the history allows.
        low, high = stop_range(values['age'])
        stop = min(high, max(low, values['stop_age']))
    values['stop_age'] = int(stop)
    years = found.get('payout_years')
    until = found.get('until_age')
    if _within(until, LIMITS['until_age']) and until == int(until):
        values['until_age'] = int(until)
    elif _within(years, (5, 30)) and years == int(years):
        values['until_age'] = min(100, max(71, int(stop + years)))
    values['until_age'] = max(int(stop) + 1, values['until_age'])
    values.update(payments(found))
    if _within(found.get('paid_in'), (0, SAVED_MAX)):
        values['paid_in'] = round(found['paid_in'])
    ask = found.get('ask')
    if isinstance(ask, dict) and isinstance(ask.get('holdings'), list):
        names = [name for name in ask['holdings'] if isinstance(name, str) and name.strip()]
        if names:
            values['ask'] = {'holdings': list(dict.fromkeys(names))}
            if _within(ask.get('paid_in'), (0, SAVED_MAX)):
                values['ask']['paid_in'] = round(ask['paid_in'])
    if _within(found.get('wanted'), MONEY):
        values['wanted'] = round(found['wanted'])
    if isinstance(found.get('fall_rule'), str) and found['fall_rule'].strip():
        values['fall_rule'] = found['fall_rule'].strip()[:200]
    job = found.get('new_job')
    if isinstance(job, dict):
        new = payments(job)
        try:
            first = date.fromisoformat(job.get('from') + '-01')
            now = today or date.today()
            months = (first.year - now.year) * 12 + first.month - now.month
            if months == 12 * (int(stop) - values['age']) - 1:
                new['last_month'] = True
            new['months'] = max(0, min(12 * (int(stop) - values['age']) - 1, months))
        except (ValueError, TypeError):
            pass
        values['new_job'] = new
    return values


def payments(data):
    result = {name: round(data[name]) for name in ('monthly', 'employer')
              if _within(data.get(name), MONEY)}
    state = data.get('state_pension', {'67': data.get('other_pensions')})
    if isinstance(state, dict):
        result['state_pension'] = {age: round(state[str(age)]) for age in COMMON_AGES
                                   if _within(state.get(str(age)), MONEY)}
    return result


def stop_range(age):
    return age + AHEAD[0], min(99, age + AHEAD[1])


def not_covered(age, stop, until):
    """Why the history cannot calculate this stop age, in words, or None. The age is never changed."""
    _, high = stop_range(age)
    kept = f'You chose to stop working at {stop}, and that choice is kept. '
    if stop <= age:
        return kept + f'You are {age} now, so there is no saving period left to calculate.'
    if stop > high:
        return kept + (f'It is more than {AHEAD[1]} years ahead. The history since 1991 is too short for that, '
                       'so no income is shown.')
    if stop >= until:
        return kept + f'The money is only meant to last until {until}, so there is nothing to calculate.'
    return None


def table_ages(age, stop):
    """The chosen stop age and the common ones the history can carry."""
    low, high = stop_range(age)
    return sorted({stop} | {other for other in COMMON_AGES if low <= other <= high})


def pension(figures, stop):
    if not figures:
        return 0, None
    source = min((age for age in figures if age >= stop), default=max(figures))
    return figures[source], source


def pensions(stop, until, state_age, state, workplace):
    """Monthly state and workplace amounts at each whole age."""
    first = max(62, stop)
    end = max(77, first + 10)
    payment = workplace / (12 * (end - first))
    return [(state if age >= state_age else 0, payment if first <= age < end else 0)
            for age in range(stop, until)]


def level(bases, own):
    """Raise the lowest years together until the next base or the money runs out."""
    budget = own / 12
    for count, base in enumerate(sorted(bases)):
        if count and budget <= count * base:
            return budget / count
        budget += base
    return budget / len(bases)


def breakdown(bases, own, wanted):
    income = level([sum(pair) for pair in bases], own)
    for state, work in bases:
        top_up = max(0, min(income, wanted or income) - state - work)
        yield state, work, top_up, max(0, wanted - state - work - top_up)


def plan(series, inputs, stop, job=None):
    months = round((stop - inputs['age']) * 12)
    if not 12 <= months <= 240 or stop >= inputs['until_age']:
        raise ValueError('Choose a stop age 1 to 20 years ahead and before the final age.')
    rates = savings._mix(series, inputs['share'] / 100, inputs['fee'] / 100)
    if len(rates) < months:
        raise ValueError('There are too few complete months for this saving period.')
    change = job['months'] if job else 0
    if not 0 <= change < months:
        raise ValueError('The new job must start before you stop.')
    pay = job or inputs
    state, source = pension(inputs['state_pension'] | pay['state_pension'], stop)
    account = inputs.get('ask', {})
    outcomes, needed = [], []
    for start in range(len(rates) - months + 1):
        # Growth of the initial balance and each of the two payment streams.
        a, before, after = 1.0, 0.0, 0.0
        for i, rate in enumerate(rates[start:start + months]):
            a *= 1 + rate
            before = (before + (i < change)) * (1 + rate)
            after = (after + (i >= change)) * (1 + rate)
        fixed = a * inputs['saved'] + before * inputs['monthly']
        own = fixed + after * pay['monthly']
        ask = 0.0
        if 'fraction' in account:
            payments = before * inputs['monthly'] + after * pay['monthly']
            ask = min(own, a * account['saved'] + payments * account['fraction'])
        work = a * inputs['workplace'] + before * inputs['employer'] + after * pay['employer']
        bases = [sum(pair) for pair in pensions(stop, inputs['until_age'], inputs['state_age'], state, work)]
        target = 12 * sum(max(0, inputs['wanted'] - base) for base in bases)
        needed.append(max(0, (target - fixed) / after))
        outcomes.append(Outcome(level(bases, own), own, work, series[start].month,
                                series[start + months - 1].month, ask))
    outcomes.sort(key=lambda row: row.income)
    # Lower median income requires the upper median contribution.
    needed.sort(reverse=True)
    mid = (len(outcomes) - 1) // 2
    return Plan(outcomes[0], outcomes[mid], outcomes[-1], needed[mid], needed[0], state, source,
                bool(job) and source is not None and source not in job['state_pension'], tuple(outcomes))


def round_up(amount):
    """Up to the next 100 kr, for display; float noise does not add a step."""
    return ceil(round(amount, 8) / 100) * 100


def falls(series, share=1.0, fee=0.0):
    """(how far below its top the mix ends, its separate falls of 20% or more).
    A fall runs from a top until the value is back at it, or is still open."""
    returns = savings._mix(series, share, fee)
    if not series:
        return 0.0, ()
    # The first top is the month before the first return.
    peak_month = (date.fromisoformat(series[0].month + '-01') - timedelta(days=1)).isoformat()[:7]
    value = peak = 1.0
    peak_index, depth, low, found = -1, 0.0, None, []
    for i, (row, rate) in enumerate(zip(series, returns)):
        value *= 1 + rate
        if value >= peak * (1 - 1e-12):
            if depth >= LARGE_FALL - 1e-12:
                found.append(savings.Fall(depth, peak_month, low, row.month, i - peak_index))
            peak, peak_index, peak_month, depth = max(value, peak), i, row.month, 0.0
        elif 1 - value / peak > depth:
            depth, low = 1 - value / peak, row.month
    if depth >= LARGE_FALL - 1e-12:
        found.append(savings.Fall(depth, peak_month, low, None, None))
    return max(0.0, 1 - value / peak), tuple(found)
