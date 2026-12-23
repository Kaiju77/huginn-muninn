"""The My goal page's figures (PLAN item 12): what a stop age would have paid,
and what it would have taken to reach a wanted amount. All in today's kroner.
Pure functions, except `load`, which reads the optional starting values."""

import json
import os
from datetime import date, timedelta
from math import ceil
from pathlib import Path
from typing import NamedTuple

from src.huginn_muninn import holdings, savings


AHEAD = (3, 20)  # years from now to the stop age, as far as the history carries
SAVED_MAX = 1_000_000_000
LIMITS = {'age': (18, 80), 'monthly': (0, 10_000_000), 'wanted': (0, 10_000_000),
          'other_pensions': (0, 10_000_000), 'payout_years': (5, 30), 'share': (0, 100), 'fee': (0, 5)}
DEFAULTS = {'age': 45, 'stop_age': 65, 'monthly': 0, 'wanted': 0, 'other_pensions': 0,
            'payout_years': 10, 'share': 100, 'fee': 0.3}
COMMON_AGES = (62, 65, 67)
LARGE_FALL = 0.2


class Needed(NamedTuple):
    middle: float
    worst: float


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
    for name in ('monthly', 'wanted', 'other_pensions', 'payout_years', 'share', 'fee'):
        value = found.get(name)
        if not _within(value, LIMITS[name]):
            continue
        if name == 'fee':
            values[name] = float(value)
        elif name in ('payout_years', 'share'):
            if value == int(value) and (name != 'share' or value % 10 == 0):
                values[name] = int(value)
        else:
            values[name] = round(value)
    stop = found.get('stop_age')
    if _within(stop, stop_range(values['age'])) and stop == int(stop):
        values['stop_age'] = int(stop)
    return values


def stop_range(age):
    return age + AHEAD[0], age + AHEAD[1]


def table_ages(age, stop):
    """The chosen stop age and the common ones the history can carry."""
    low, high = stop_range(age)
    return sorted({stop} | {other for other in COMMON_AGES if low <= other <= high})


def pot_needed(wanted, other_pensions, payout_years):
    """Savings needed on the stop day for the part other pensions do not cover."""
    return max(0, wanted - other_pensions) * 12 * payout_years


def monthly_payment(pot, payout_years):
    """The pot is assumed only to keep up with prices after stopping."""
    return pot / (12 * payout_years)


def _factors(series, years, share, fee):
    """For each start month, (a, b): the result is a * saved + b * monthly."""
    if type(years) is not int or not AHEAD[0] <= years <= AHEAD[1]:
        raise ValueError('Choose a whole number of years from 3 to 20.')
    months = years * 12
    returns = savings._mix(series, share, fee)
    if len(returns) < months:
        raise ValueError('There are too few complete months for this saving period.')
    result = []
    for start in range(len(returns) - months + 1):
        a, b = 1.0, 0.0
        for rate in returns[start:start + months]:
            a *= 1 + rate
            b = (b + 1) * (1 + rate)
        result.append((a, b))
    return result


def needed(series, saved, target, years, share, fee):
    """The monthly amounts with which the middle start and the worst start would
    have reached the target. Exact, and never below zero."""
    amounts = sorted(max(0.0, (target - a * saved) / b) for a, b in _factors(series, years, share, fee))
    # savings.plan's middle is the lower median, so more than half must reach it.
    return Needed(amounts[len(amounts) - (len(amounts) - 1) // 2 - 1], amounts[-1])


def round_up(amount):
    """Up to the next 100 kr, for display; float noise does not add a step."""
    return ceil(round(amount, 2) / 100) * 100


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
