"""Historical monthly saving plans in real Norwegian kroner."""

from dataclasses import dataclass
from datetime import date
from math import isfinite
from statistics import median_low

from src.huginn_muninn.study import wilson_interval


@dataclass(frozen=True)
class Month:
    month: str
    shares_real: float
    safe_real: float


@dataclass(frozen=True)
class Outcome:
    start: str
    end: str
    final: float


@dataclass(frozen=True)
class PathPoint:
    month: int
    paid_in: float
    worst: float
    middle: float
    best: float


@dataclass(frozen=True)
class Evidence:
    k: int
    n: int
    share: float
    ci_low: float
    ci_high: float


@dataclass(frozen=True)
class Plan:
    paid_in: float
    worst: Outcome
    middle: Outcome
    best: Outcome
    path: tuple
    starts: int
    separate: int
    evidence: Evidence | None


@dataclass(frozen=True)
class Fall:
    depth: float
    peak: str | None
    low: str | None
    recovery: str | None
    months: int | None


@dataclass(frozen=True)
class Comparison:
    share: float
    worst: Outcome
    middle: Outcome
    best: Outcome
    fall: Fall


def next_month(month):
    day = date.fromisoformat(month + '-01')
    return f'{day.year + (day.month == 12):04d}-{day.month % 12 + 1:02d}'


def build_series(shares, rates, fx, cpi):
    """Shares and rates are percentages, FX and CPI are levels."""
    if not all((shares, rates, fx, cpi)):
        raise ValueError('A monthly source is empty.')
    last = min(max(source) for source in (shares, rates, fx, cpi))
    month, previous = '1991-01', '1990-12'
    result = []
    while month <= last:
        for source, name, needed in ((shares, 'Global shares', month),
                                     (rates, 'Policy rate', month),
                                     (fx, 'USD/NOK', month), (fx, 'USD/NOK', previous),
                                     (cpi, 'Consumer prices', month), (cpi, 'Consumer prices', previous)):
            if needed not in source:
                raise ValueError(f'{name} is missing {needed}.')
        inflation = cpi[month] / cpi[previous]
        shares_nok = (1 + shares[month] / 100) * fx[month] / fx[previous] - 1
        safe_nok = rates[month] / 100 / 12
        real = Month(month, (1 + shares_nok) / inflation - 1,
                     (1 + safe_nok) / inflation - 1)
        if not all(isfinite(r) and r >= -1 for r in (real.shares_real, real.safe_real)):
            raise ValueError(f'Invalid return in {month}.')
        result.append(real)
        previous, month = month, next_month(month)
    if not result:
        raise ValueError('No common monthly history since 1991.')
    return tuple(result)


def _mix(series, share, fee):
    if not isfinite(share) or not 0 <= share <= 1:
        raise ValueError('Choose a share between 0% and 100%.')
    if not isfinite(fee) or not 0 <= fee <= 0.05:
        raise ValueError('Choose a yearly fee between 0% and 5%.')
    fee_factor = (1 - fee) ** (1 / 12)
    return [share * ((1 + row.shares_real) * fee_factor - 1)
            + (1 - share) * row.safe_real for row in series]


def plan(series, start_amount, monthly, years, share, fee):
    if isinstance(years, bool) or not isinstance(years, int) or not 3 <= years <= 20:
        raise ValueError('Choose a whole number of years from 3 to 20.')
    if not all(isfinite(amount) and amount >= 0 for amount in (start_amount, monthly)):
        raise ValueError('Enter amounts of zero or more.')
    if start_amount == monthly == 0:
        raise ValueError('Enter an amount already saved or a monthly payment to see your plan.')
    months = years * 12
    returns = _mix(series, share, fee)
    starts = len(returns) - months + 1
    if starts < 1:
        raise ValueError('There are too few complete months for this saving period.')
    outcomes = []
    paths = [[start_amount] for _ in range(starts)]
    for start, path in enumerate(paths):
        for rate in returns[start:start + months]:
            path.append((path[-1] + monthly) * (1 + rate))
        outcomes.append(Outcome(series[start].month, series[start + months - 1].month, path[-1]))
    ranked = sorted(outcomes, key=lambda outcome: outcome.final)
    paid_in = start_amount + monthly * months
    points = tuple(PathPoint(i, start_amount + monthly * i, min(values), median_low(values), max(values))
                   for i, values in enumerate(zip(*paths)))
    separate = len(returns) // months
    evidence = None
    if separate >= 8:
        k = sum(outcomes[len(returns) - j * months].final > paid_in for j in range(1, separate + 1))
        low, high = wilson_interval(k, separate)
        evidence = Evidence(k, separate, k / separate, low, high)
    return Plan(paid_in, ranked[0], ranked[(starts - 1) // 2], ranked[-1],
                points, starts, separate, evidence)


def deepest_fall(series, share, fee):
    returns = _mix(series, share, fee)
    if not series:
        return Fall(0, None, None, None, None)
    # A lump sum starts immediately before the first monthly return.
    first = date.fromisoformat(series[0].month + '-01')
    initial_month = f'{first.year - (first.month == 1):04d}-{(first.month - 2) % 12 + 1:02d}'
    value = peak = 1.0
    peak_index = -1
    depth = 0.0
    worst_peak = low = -1
    target = None
    recovered = None
    for i, rate in enumerate(returns):
        value *= 1 + rate
        if value >= peak:
            peak, peak_index = value, i
        if target is not None and recovered is None and value >= target:
            recovered = i
        fall = 1 - value / peak
        if fall > depth:
            depth, worst_peak, low = fall, peak_index, i
            target, recovered = peak, None
    if depth == 0:
        return Fall(0, None, None, None, None)
    return Fall(depth, initial_month if worst_peak == -1 else series[worst_peak].month,
                series[low].month, series[recovered].month if recovered is not None else None,
                recovered - worst_peak if recovered is not None else None)


def compare(series, start_amount, monthly, years, fee):
    rows = []
    for share in (1.0, 0.8, 0.6, 0.4, 0.0):
        result = plan(series, start_amount, monthly, years, share, fee)
        rows.append(Comparison(share, result.worst, result.middle, result.best,
                               deepest_fall(series, share, fee)))
    return tuple(rows)
