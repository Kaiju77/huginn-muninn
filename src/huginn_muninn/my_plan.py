"""The My plan page (PLAN item 17): what to do this month, whether the goal is in
reach, what would help most. Pure functions on figures the other pages use too.
"""

from bisect import bisect_left, bisect_right
from calendar import monthrange
from datetime import date, timedelta
from html import escape
from typing import NamedTuple

from src.huginn_muninn import goal
from src.huginn_muninn.fund_prices import MAX_JUMP, OLD_DAYS, PAYOUT_DROP

READ_AGAIN = 183  # days before units should be read off again
STEPS = (500, 1000)  # extra saving per month that is tried, in kr
STATUS = {'green': 'On track', 'yellow': 'Nearly there', 'red': 'Not yet'}


class Track(NamedTuple):
    until: int
    plan: goal.Plan
    colour: str | None  # None without a goal


class Lever(NamedTuple):
    label: str
    extra: float  # income a month in the middle case, against today's plan
    note: str = ''


class Change(NamedTuple):
    since: date
    before: float
    now: float
    paid: float
    left_out: tuple  # names of the holdings that are not in the figures

    @property
    def market(self):
        return self.now - self.before - self.paid


def hundreds(amount):
    """To the nearest 100 kr, as the page shows it."""
    return round(amount / 100) * 100


def _spaced(amount):
    return f'{amount:,}'.replace(',', '\u00a0')


def _old(worth, today):
    return (today - worth.price_date).days > OLD_DAYS


def _not_market(row, day, step):
    """A price step that is a split, an error or a bond fund's year-end payout, not the market."""
    year_end = (day.month, day.day) >= (12, 27) or (day.month, day.day) <= (1, 8)
    return abs(step) > MAX_JUMP or (row.kind == 'other' and year_end and step < -PAYOUT_DROP)


def _january_reading(row, read):
    """The first reading after a year end that can bring new units, or None."""
    return date(read.year + 1, 1, 9) if row.kind == 'other' else None


def to_do(rows, worths, problems, inputs, today):
    """(what to do now or None, what comes next or None)."""
    if not rows:
        return 'Add your holdings to the list on My holdings.', None
    funds = [row for row in rows if row.isin]
    old = [row for row in funds if (today - date.fromisoformat(row.units_on)).days > READ_AGAIN]
    paid_out = [row for row in funds if row.kind == 'other' and row in worths and worths[row].payout]
    if old or paid_out:
        names = ' and '.join(row.name for row in (old or paid_out))
        why = ('The last reading is over six months old.' if old else
               'The price fell sharply at year end. Bond funds often pay out new units then.')
        return f'Read off your units again: {names}. {why}', None
    if problems:
        return ('Look again tomorrow: some fund prices could not be fetched, so the amounts last typed in are '
                'used for ' + ' and '.join(row.name for row in problems) + '.'), None
    late = [row for row in funds if row in worths and _old(worths[row], today)]
    if late:
        return ('Look again in a few days: the newest price is old for ' + ' and '.join(row.name for row in late)
                + '. If it lasts, read off the amount yourself.'), None
    if inputs['new_job'].get('months') == 0:
        return "The new job's start month has come. Update your numbers (goal.json).", None
    if not inputs['wanted']:
        return 'Fill in what you want a month after you stop (wanted in goal.json).', None
    if not inputs['state_pension']:
        return 'Fill in your state pension estimate from NAV (state_pension in goal.json).', None
    dates = []
    for row in funds:
        read = date.fromisoformat(row.units_on)
        dates.append((read + timedelta(days=READ_AGAIN), 'The last reading is then six months old.'))
        january = _january_reading(row, read)
        if january and january >= today:
            dates.append((january, 'Bond funds often pay out new units at year end.'))
    if not dates:
        return None, None
    day, why = min(dates)
    when = f'early January {day.year}' if (day.month, day.day) == (1, 9) else f'{day:%B %Y}'
    return None, f'Next: {when}, read off your units again. {why}'


def workplace_end(stop):
    """The age the workplace pension runs to in `goal.pensions`."""
    return max(77, max(62, stop) + 10)


def tracks(series, inputs, stop):
    """The plan to the chosen final age first, then to the shortest payout when that is earlier."""
    shortest = workplace_end(stop)
    ages = [inputs['until_age']] + ([shortest] if shortest < inputs['until_age'] else [])
    found = []
    for until in ages:
        plan = goal.plan(series, inputs | {'until_age': until}, stop)
        wanted = inputs['wanted']
        colour = (None if not wanted else 'green' if hundreds(plan.worst.income) >= wanted
                  else 'yellow' if hundreds(plan.middle.income) >= wanted else 'red')
        found.append(Track(until, plan, colour))
    return found


def levers(series, inputs, stop):
    """One change at a time, the most extra income in the middle case first."""
    now = goal.plan(series, inputs, stop).middle.income
    found = [Lever(f'Save {_spaced(step)} kr more a month', goal.plan(
        series, inputs | {'monthly': inputs['monthly'] + step}, stop).middle.income - now) for step in STEPS]
    later = stop + 1
    if later <= goal.stop_range(inputs['age'])[1] and later < inputs['until_age'] \
            and (later - inputs['age']) * 12 <= len(series):
        plan = goal.plan(series, inputs, later)
        note = (f'Counts the same state pension as for working until {plan.source}.'
                if plan.source and plan.source != later else '')
        found.append(Lever('Work one more year', plan.middle.income - now, note))
    if inputs['new_job']:
        job = {name: inputs[name] for name in ('monthly', 'employer')} | {'state_pension': {}, 'months': 6}
        job |= inputs['new_job']
        if job['months'] < (stop - inputs['age']) * 12 - 1:  # a later start is cut to the month before
            plan = goal.plan(series, inputs, stop, job)
            start = 'now' if not job['months'] else f'in {job["months"]} month' + 's' * (job['months'] != 1)
            text = (f'A new job {start}: you save {_spaced(job["monthly"])} kr, '
                    f'your employer pays {_spaced(job["employer"])} kr')
            found.append(Lever(text, plan.middle.income - now,
                               'Counts your current state pension. A higher salary normally gives more.'
                               if plan.borrowed else ''))
    return sorted(found, key=lambda lever: -lever.extra)


def _month_before(day):
    year, month = (day.year - 1, 12) if day.month == 1 else (day.year, day.month - 1)
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def _bought(row, series, start, end):
    """(units, kr) from the assumed payments after index ``start``, at the first price on or after each."""
    days = [day for day, _ in series]
    units = paid = 0.0
    if not row.monthly_nok:
        return units, paid
    first = _month_before(days[start])
    year, month = first.year, first.month
    while (day := date(year, month, row.monthly_day)) <= end:
        index = bisect_left(days, day)
        if start < index < len(days):
            units += row.monthly_nok / series[index][1]
            paid += row.monthly_nok
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return units, paid


def change(rows, worths, history, today):
    """The funds' change over the last month, split into payments and market, or None.

    ``history`` holds each fund's daily prices by ISIN. Every payment is assumed
    made on its day. A fund with old prices is left out, and so is one with a year-end payout
    or a jump in the month: its price alone does not say what happened."""
    before = now = paid = 0.0
    since, left_out = None, []
    for row in rows:
        series, worth = history.get(row.isin), worths.get(row)
        if not row.isin or not series or not worth or _old(worth, today):
            left_out.append(row.name)
            continue
        days = [day for day, _ in series]
        start = bisect_right(days, _month_before(worth.price_date)) - 1
        steps = [(day, after / price - 1) for (_, price), (day, after) in zip(series[start:], series[start + 1:])]
        units, money = _bought(row, series, start, worth.price_date) if start >= 0 else (0, 0)
        if (start < 0 or units > worth.units or any(_not_market(row, day, step) for day, step in steps)):
            left_out.append(row.name)
            continue
        since = min(since or days[start], days[start])
        before += (worth.units - units) * series[start][1]
        now += worth.amount
        paid += money
    return Change(since, before, now, paid, tuple(left_out)) if since else None


def below_top(rows, history):
    """(name, how far the largest followed fund is below its highest price), or None.
    Splits and year-end payouts are not counted as falls."""
    funds = [row for row in rows if history.get(row.isin)]
    if not funds:
        return None
    row = max(funds, key=lambda row: row.amount_nok)
    series = history[row.isin]
    value = top = 1.0
    for (_, price), (day, after) in zip(series, series[1:]):
        if not _not_market(row, day, after / price - 1):
            value *= after / price
            top = max(top, value)
    return row.name, 1 - value / top


# --- The page's own HTML; every text from a file is escaped here.

CSS = '''
.hm-plan{max-width:44rem;border:1px solid color-mix(in srgb,currentColor 18%,transparent);border-radius:.6rem;padding:1rem;line-height:1.5}
.hm-plan h2{font-size:1.15rem;font-weight:600;margin:0 0 .5rem;padding:0}
.hm-plan p{margin:.4rem 0 0}
.hm-line{display:flex;justify-content:space-between;gap:1rem;align-items:baseline;margin-top:.5rem}
.hm-line>:last-child{white-space:nowrap;font-weight:600}
.hm-plan .hm-pill{margin:0}
.hm-part{border-top:1px solid color-mix(in srgb,currentColor 14%,transparent);margin-top:1rem;padding-top:.5rem}
.hm-help{height:8px;border-radius:4px;background:#3f85e0;margin:.3rem 0 .2rem}
.hm-range{position:relative;height:20px;margin:1.9rem 7px .35rem}
.hm-range *{position:absolute;display:block}
.hm-goal{top:-1.35rem;transform:translateX(-50%);font-size:.8rem;white-space:nowrap}
.hm-sum{font-size:1.65rem;font-weight:650}
'''


def card(title, body):
    return f'<section class="hm-plan"><h2>{escape(title)}</h2>{body}</section>'


def para(text, muted=False):
    return ('<p class="hm-muted">' if muted else '<p>') + escape(text) + '</p>'


def line(left, right):
    return f'<div class="hm-line"><span>{escape(left)}</span><span>{right}</span></div>'


def pill(colour, label):
    return f'<span class="hm-pill"><i class="hm-{colour}"></i>{escape(label)}</span>'


def income_range(track, wanted, top, nok):
    """Worst to best start as a band, the middle as a dot, the goal as a line."""
    def at(amount):
        return f'{100 * min(1, max(0, amount / top)):.2f}%'
    low, middle, high = (track.plan.worst.income, track.plan.middle.income, track.plan.best.income)
    label = f'Worst {nok(hundreds(low))}, middle {nok(hundreds(middle))}, best {nok(hundreds(high))}'
    mark = ''
    if wanted:
        label += f', goal {nok(wanted)}'
        mark = (f'<span class="hm-usual" style="left:{at(wanted)}"></span>'
                f'<span class="hm-goal" style="left:{at(wanted)}">goal</span>')
    width = 100 * (min(1, max(0, high / top)) - min(1, max(0, low / top)))
    return (f'<div class="hm-range" role="img" aria-label="{escape(label)}" title="{escape(label)}">'
            f'<span class="hm-track"></span><span class="hm-band" style="left:{at(low)};width:{width:.2f}%"></span>'
            f'{mark}<span class="hm-dot" style="left:{at(middle)}"></span></div>')


def track_card(found, inputs, stop, nok):
    wanted = inputs['wanted']
    body = para(f'Your goal: {nok(wanted)} a month before tax, from {stop}.' if wanted
                else f'Monthly income before tax, from {stop}. No goal is filled in.', True)
    top = 1.15 * max([wanted, 1] + [track.plan.best.income for track in found])
    for i, track in enumerate(found):
        amounts = [hundreds(outcome.income) for outcome in (track.plan.middle, track.plan.worst)]
        said = [f'{name}: {nok(amount)}' + (f', which is {nok(wanted - amount)} short' if amount < wanted else '')
                for name, amount in zip(('Middle of history', 'Worst'), amounts)]
        part = (f'<div class="hm-line"><b>Money until {track.until}</b>'
                + (pill(track.colour, STATUS[track.colour]) if track.colour else '<span></span>') + '</div>'
                + income_range(track, wanted, top, nok) + para('. '.join(said) + '.'))
        body += f'<div class="hm-part">{part}</div>' if i else part
    last = found[-1]
    rest = f'the state pension, {nok(last.plan.state)} a month' if last.plan.state else 'no state pension, as none is filled in'
    if last.plan.state and inputs['state_age'] > last.until:
        rest += f' from {inputs["state_age"]}'
    if workplace_end(stop) > last.until:
        rest += f', and your workplace pension until {workplace_end(stop)}'
    body += para(f'Your own savings are counted as used up at {last.until}'
                 + (f' or {found[0].until}' if len(found) > 1 else '') + f'. After that you would have {rest}.', True)
    if last.plan.source and last.plan.source > stop:
        body += para(f'This counts the state pension for working until {last.plan.source}, so it is a best case.', True)
    return card('Are you on track?', body)


def levers_card(found, track, inputs, nok):
    most = max([lever.extra for lever in found] + [1])
    body = para(f'Extra income each month until {track.until}, middle of history, one change at a time.', True)
    for lever in found:
        amount = hundreds(lever.extra)
        body += (line(lever.label, ('+' if amount > 0 else '') + escape(nok(amount)))
                 + f'<div class="hm-help" style="width:{max(1, 100 * lever.extra / most):.0f}%"></div>'
                 + (para(lever.note, True) if lever.note else ''))
    if inputs['wanted']:
        body += para(f'Reaching {nok(inputs["wanted"])} until {track.until} took '
                     f'{nok(goal.round_up(track.plan.needed_middle))} a month of own saving in the middle of history. '
                     f'You save {nok(inputs["monthly"])} now.', True)
    return card('What would help most?', body)


def change_card(total, found, nok, day_text):
    body = f'<div class="hm-sum">{escape(nok(total))}</div>'
    if not found:
        return card('Since last month', body + para('There is nothing to compare with a month ago: the daily prices are missing, too old, or changed by more than the market.', True))

    def signed(amount):
        return ('+' if round(amount) > 0 else '') + escape(nok(amount))
    market = round(found.now - found.before) - round(found.paid)  # so the two lines add up as shown
    body += (line(f'Change since {day_text(found.since)}', signed(found.now - found.before))
             + line('Paid in by you and your employer', signed(found.paid)) + line('The market', signed(market))
             + para('One month says little: a few percent up or down is common, and one day can change it a lot. '
                    'Payments are assumed made on their day, not checked with your account.', True))
    if found.left_out:
        body += para('Not in the change: ' + ', '.join(found.left_out) + '.', True)
    return card('Since last month', body)


def fall_card(where, rule, history):
    body = ''
    if where:
        name, below = where
        share = int(below * 100 + 1e-9)  # rounded down: 19.6% is not a 20% fall
        text = f'{name} is ' + (f'{share}% below its highest price.' if share else 'at or near its highest price.')
        body += para(text + (' This is a large fall. Now your rule counts.' if below >= goal.LARGE_FALL and rule else ''))
    body += (f'<p>Your rule: <b>{escape(rule)}</b></p>' if rule else
             para('You have not written a rule yet. It is easier to follow one you made on a calm day '
                  '(fall_rule in goal.json).'))
    return card('If the market falls', body + (para(history, True) if history else ''))


def fall_history(falls):
    """One sentence on the large falls of global shares since 1991."""
    _, found = falls
    if not found:
        return "Global shares have had no fall of 20% or more since 1991, in today's kroner."
    deepest = max(found, key=lambda fall: fall.depth)
    times = {1: 'once', 2: 'twice'}.get(len(found), f'{len(found)} times')
    back = (f'took {deepest.months / 12:.0f} years to win back' if deepest.recovery and deepest.months >= 18 else
            f'took {deepest.months} months to win back' if deepest.recovery else 'has not been won back yet')
    return (f"Since 1991 global shares have fallen 20% or more {times}, in today's kroner. "
            f'The deepest fall was {deepest.depth:.0%} and {back}.')
