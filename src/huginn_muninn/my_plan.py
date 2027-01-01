"""The My plan page (PLAN item 17): what to do this month, whether the goal is in
reach, what would help most. Pure functions on figures the other pages use too.
"""

from bisect import bisect_left, bisect_right
from calendar import monthrange
from datetime import date, timedelta
from html import escape
from math import floor
from typing import NamedTuple

from src.huginn_muninn import goal, tax
from src.huginn_muninn.fund_prices import MAX_JUMP, OLD_DAYS, PAYOUT_DROP

READ_AGAIN = 183  # days before units should be read off again
STEPS = (500, 1000)  # extra saving per month that is tried, in kr, besides what closes the gap
GOAL_STEP, BELOW, ABOVE = 1000, 10, 30  # the goal slider: kr a step, steps below and above the goal now
STATUS = {'green': 'On track', 'yellow': 'Nearly there', 'red': 'Not yet'}


class Track(NamedTuple):
    until: int
    plan: goal.Plan
    colour: str | None  # None without a goal


class Hand(NamedTuple):
    least: float  # left a month after tax, in the year that leaves the least
    tax: float  # a month, in the year with the most


class Lever(NamedTuple):
    label: str
    extra: float  # income a month in the middle case, against today's plan
    note: str = ''
    hand: Hand | None = None  # after tax, all in all


class Way(NamedTuple):
    """One way to a goal: the own saving a month it takes, rounded up as shown."""
    label: str
    typical: int
    worst: int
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


class Month(NamedTuple):
    """The plan a month ago against now; the parts are typical income a month."""
    since: date
    before: Track
    now: Track
    paid: float
    market: float
    older: float  # from the age going up in the month
    left_out: tuple


def hundreds(amount):
    """To the nearest 100 kr, as the page shows it."""
    return round(amount / 100) * 100


def reaches(income, wanted):
    """Compared in whole kroner, not as shown; half a krone is calculation noise."""
    return income >= wanted - 0.5


def missing(income, wanted, nok):
    """What is missing to the goal, in words that agree with the amounts shown."""
    short = hundreds(wanted) - hundreds(income)
    return f'about {nok(short)}' if short > 0 else 'less than 100 kr'


def shares_of(total, parts):
    """The parts in whole hundreds that add up to ``total``. Each goes to the hundred just below or above it,
    so none ever changes sign."""
    low = [floor(round(part, 6) / 100) * 100 for part in parts]
    left = round((total - sum(low)) / 100)
    for index in sorted(range(len(parts)), key=lambda i: low[i] - parts[i])[:max(0, left)]:
        low[index] += 100
    return low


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
        return f'Read off your units (andeler) again: {names}. {why}', None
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
    return None, f'Next: {when}, read off your units (andeler) again. {why}'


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
        colour = (None if not wanted else 'green' if reaches(plan.worst.income, wanted)
                  else 'yellow' if reaches(plan.middle.income, wanted) else 'red')
        found.append(Track(until, plan, colour))
    return found


def accounts(inputs, rows):
    """Use today's payment split for every alternative plan."""
    ask = inputs.get('ask')
    if not ask:
        return inputs
    own = [row for row in rows if not row.name.startswith('Pension:')]
    chosen = [row for row in own if row.name in ask['holdings']]
    names = {row.name for row in chosen}
    missing = [name for name in ask['holdings'] if name not in names]
    saved = sum(row.amount_nok for row in chosen)
    monthly = sum(row.monthly_nok for row in own)
    fraction = (sum(row.monthly_nok for row in chosen) / monthly if monthly else
                saved / inputs['saved'] if inputs['saved'] else 0)
    return inputs | {'ask': ask | {'saved': saved, 'fraction': min(1, fraction), 'missing': missing}}


def in_hand(plan, inputs, stop, until, income=None, job=None):
    """What is left after tax in a typical period, for ``income`` a month or for what the plan gives.
    None when the pensions alone give more than ``income`` every year. Worked out for every period before the
    middle is taken, so more saving never seems to leave less because another period became the middle one."""
    def pensions(outcome):
        return goal.pensions(stop, until, inputs['state_age'], plan.state, outcome.workplace)

    if income is not None and min(sum(pair) for pair in pensions(plan.middle)) > income:
        return None
    months = round((stop - inputs['age']) * 12)
    change = job['months'] if job else 0
    payments = [inputs['monthly']] * change + [(job or inputs)['monthly']] * (months - change)
    shares = inputs['share'] / 100
    ask = inputs.get('ask', {})
    fraction = ask.get('fraction', 0)
    deposits = 0
    if 'saved' in ask:
        deposits = tax.paid_at_stop(ask['saved'], [p * fraction for p in payments], ask.get('paid_in'))
        payments = [p * (1 - fraction) for p in payments]
    ordinary = inputs['saved'] - ask.get('saved', 0)
    least, most = [], []
    for outcome in plan.outcomes:
        balance = outcome.own - outcome.ask
        gain = tax.gain_share(balance, ordinary, payments, until - stop, inputs.get('paid_in'))
        # Equal growth and proportional withdrawals keep this split constant.
        part = outcome.ask / outcome.own if outcome.own else 0
        share = shares
        if outcome.ask and balance:
            share = max(0, min(1, (shares * outcome.own - outcome.ask) / balance))
        paid = deposits
        left, taxes = [], []
        for state, work in pensions(outcome):
            pension = 12 * (state + work)
            top_up = max(0, 12 * (outcome.income if income is None else income) - pension)
            ask_gain = 0
            if part:
                ask_gain, paid = tax.ask_withdrawal(top_up * part, paid)
            other_gain = top_up * (1 - part) * gain
            due = tax.yearly(pension, ask_gain + other_gain * share, other_gain * (1 - share), state > 0)
            taxes.append(due / 12)
            left.append((pension + top_up - due) / 12)
        least.append(min(left))
        most.append(max(taxes))
    middle = (len(least) - 1) // 2
    return Hand(sorted(least)[middle], sorted(most)[middle])


def hand_text(hand, income, nok):
    if hand.tax < 100:
        return 'Almost no tax would come off this.'
    if hundreds(hand.least) >= hundreds(income):
        return ('After tax, at least as much is left in your hand: in the years when tax comes off, your pensions '
                'also give more.')
    return f'After tax, at least about {nok(hundreds(hand.least))} is left in your hand.'


def gain_text(inputs, nok):
    """What the tax on own savings takes as paid in, in words; '' without savings."""
    if inputs.get('ask', {}).get('saved'):
        ask = inputs['ask']
        saved = ask['saved']
        ordinary = inputs['saved'] - saved
        blank = 'paid_in' not in ask or (ordinary > 0 and inputs.get('paid_in') is None)
        return (f'Share savings account (ASK): {nok(saved)} today. We count {nok(ask.get("paid_in", saved))} as paid in. '
                'That comes out first, tax free. We take the same percentage from each account each year. '
                'This is an example, not advice on which to use first. '
                + (f'For your other savings we count {nok(inputs.get("paid_in", ordinary))} as paid in. '
                   if ordinary > 0 else '')
                + ('Where you have not filled in what you paid in, we use the value today, with no gain yet. If part of '
                   'it is gain, the tax may be higher. In goal.json, ask.paid_in is for the ASK and paid_in is for '
                   'the rest.' if blank else '')).strip()
    if not inputs['saved']:
        return ''
    if inputs.get('paid_in') is None:
        return (f'The tax counts all of the {nok(inputs["saved"])} you have saved yourself today as paid in, with no gain '
                'yet. If part of it is gain, the tax may be higher. To count it, fill in what you paid in '
                '(paid_in in goal.json).')
    return (f'The tax counts {nok(inputs["paid_in"])} as paid in for the {nok(inputs["saved"])} you have saved yourself '
            'today.')


def provisional(plan, stop):
    """The state pension counted is for working longer than planned, so the result can be too good."""
    return bool(plan.source and plan.source > stop)


BORROWED = 'Counts your current state pension. A higher salary normally gives more.'


def _one_more_year(series, inputs, stop):
    """The age one year later, or None when the plan or the history cannot carry it."""
    later = stop + 1
    fits = (later <= goal.stop_range(inputs['age'])[1] and later < inputs['until_age']
            and (later - inputs['age']) * 12 <= len(series))
    return later if fits else None


def _new_job(inputs, stop):
    """The new job from goal.json with its gaps filled, and when it starts; (None, '') without one."""
    if not inputs['new_job']:
        return None, ''
    job = {name: inputs[name] for name in ('monthly', 'employer')} | {'state_pension': {}, 'months': 6}
    job |= inputs['new_job']
    last = (stop - inputs['age']) * 12 - 1
    if job['months'] > last or (job['months'] == last and not job.get('last_month')):
        return None, ''
    return job, 'now' if not job['months'] else f'in {job["months"]} month' + 's' * (job['months'] != 1)


def levers(series, inputs, stop):
    """One change at a time, the most extra income in a typical period first."""
    plan = goal.plan(series, inputs, stop)
    now = plan.middle.income
    gap = goal.round_up(plan.needed_middle) - inputs['monthly'] if not reaches(now, inputs['wanted']) else 0
    until, found = inputs['until_age'], []
    for step in sorted({*STEPS, *([gap] if gap > 0 else [])}):
        given = inputs | {'monthly': inputs['monthly'] + step}
        plan = goal.plan(series, given, stop)
        found.append(Lever(f'Save {_spaced(step)} kr more a month', plan.middle.income - now,
                           hand=in_hand(plan, given, stop, until)))
    later = _one_more_year(series, inputs, stop)
    if later:
        plan = goal.plan(series, inputs, later)
        note = (f'Counts the same state pension as for working until {plan.source}.'
                if plan.source and plan.source != later else '')
        found.append(Lever('Work one more year', plan.middle.income - now, note, in_hand(plan, inputs, later, until)))
    job, start = _new_job(inputs, stop)
    if job:
        plan = goal.plan(series, inputs, stop, job)
        text = (f'A new job {start}: you save {_spaced(job["monthly"])} kr, '
                f'your employer pays {_spaced(job["employer"])} kr')
        found.append(Lever(text, plan.middle.income - now, BORROWED if plan.borrowed else '',
                           in_hand(plan, inputs, stop, until, job=job)))
    return sorted(found, key=lambda lever: -lever.extra)


def goal_choices(wanted):
    """The amounts on the slider: whole steps from the goal now, never below one step or so."""
    below = min(BELOW, max(0, (wanted - 1) // GOAL_STEP))
    return [wanted + step * GOAL_STEP for step in range(-below, ABOVE + 1)]


def ways(series, inputs, wanted, stop):
    """What each way to the goal takes in own saving a month; never above today's when that is enough."""
    given = inputs | {'wanted': wanted}

    def saving(plan, now):
        return [min(now, goal.round_up(needed)) if now is not None and reaches(start.income, wanted)
                else goal.round_up(needed)
                for start, needed in ((plan.middle, plan.needed_middle), (plan.worst, plan.needed_worst))]

    plan = goal.plan(series, given, stop)
    best_case = (f'Counts the state pension for working until {plan.source}. Stopping at {stop} normally gives less.'
                 if plan.source and plan.source > stop else '')
    found = [Way(f'Stop at {stop}, as planned', *saving(plan, inputs['monthly']), best_case)]
    later = _one_more_year(series, inputs, stop)
    if later:
        plan = goal.plan(series, given, later)
        note = (f'Counts the same state pension as for working until {plan.source}.'
                if plan.source and plan.source != later else '')
        found.append(Way(f'Work one more year, to {later}', *saving(plan, inputs['monthly']), note))
    job, start = _new_job(inputs, stop)
    if job:
        plan = goal.plan(series, given, stop, job)
        found.append(Way(f'A new job {start}, where your employer pays {_spaced(job["employer"])} kr',
                         *saving(plan, None), ' '.join(filter(None, (
                             f'You save {_spaced(inputs["monthly"])} kr until then.' if job['months'] else '',
                             BORROWED if plan.borrowed else '', best_case)))))
    return found


def goal_in_hand(series, inputs, wanted, saving, stop):
    """The goal after tax, when ``saving`` a month is what reaches it."""
    given = inputs | {'wanted': wanted, 'monthly': saving}
    return in_hand(goal.plan(series, given, stop), given, stop, inputs['until_age'], wanted)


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


def month_ago(series, inputs, stop, age_then, rows, worths, history, today):
    """The plan as it would have looked a month ago and what moved it since, or None without prices.
    Only the savings and the age differ; every other number is today's."""
    whole = change(rows, worths, history, today)
    if not whole:
        return None
    then, paid = {}, {}
    for pot, work in (('saved', False), ('workplace', True)):
        found = change([row for row in rows if row.name.startswith('Pension:') == work], worths, history, today)
        then[pot] = max(0, inputs[pot] - (found.now - found.before if found else 0))
        paid[pot] = then[pot] + (found.paid if found else 0)
    if 'saved' in inputs.get('ask', {}):
        ask = inputs['ask']
        chosen = [row for row in rows if row.name in ask['holdings'] and not row.name.startswith('Pension:')]
        found = change(chosen, worths, history, today)
        saved = max(0, ask['saved'] - (found.now - found.before if found else 0))
        then['ask'] = ask | {'saved': min(then['saved'], saved)}
        paid['ask'] = ask | {'saved': min(paid['saved'], saved + (found.paid if found else 0))}
    # One thing changes at a time: the age, then the payments, then the market.
    steps = [tracks(series, given, stop)[0] for given in
             (inputs | then | {'age': age_then}, inputs | then, inputs | paid, inputs)]
    start, older, payments, now = (track.plan.middle.income for track in steps)
    return Month(whole.since, steps[0], steps[-1], payments - older, now - payments, older - start, whole.left_out)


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
.hm-plan p,.hm-inner p{margin:.5rem 0 0}
.hm-inner{max-width:42rem;line-height:1.5}
.hm-inner p:first-child{margin-top:0}
.hm-line{display:flex;justify-content:space-between;gap:1rem;align-items:baseline;margin-top:.5rem}
.hm-line>:last-child{white-space:nowrap;font-weight:600}
.hm-plan .hm-pill{margin:0}
.hm-status{display:flex;flex-wrap:wrap;gap:.35rem .8rem;align-items:center;margin-bottom:.5rem}
.hm-status>:last-child{flex:1 1 16rem}
.hm-part{border-top:1px solid color-mix(in srgb,currentColor 14%,transparent);margin-top:1rem;padding-top:.5rem}
.hm-help{height:8px;border-radius:4px;background:#3f85e0;margin:.3rem 0 .2rem}
.hm-range{position:relative;height:20px;margin:1.9rem 7px .35rem}
.hm-range *{position:absolute;display:block}
.hm-goal{top:-1.35rem;transform:translateX(-50%);font-size:.8rem;white-space:nowrap}
.hm-sum{font-size:1.65rem;font-weight:650}
'''


def card(title, body):
    return f'<section class="hm-plan"><h2>{escape(title)}</h2>{body}</section>'


def inner(body):
    """The content of a section that opens on a click."""
    return f'<div class="hm-inner">{body}</div>'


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


def _part_of_income(plan, inputs, stop, nok):
    """Where the typical income comes from, when the state pension has started by the stop."""
    income = hundreds(plan.middle.income)
    if not plan.state or inputs['state_age'] > stop or income <= plan.state:
        return ''
    return (f'Of this, {nok(plan.state)} is your state pension. The other {nok(income - plan.state)} comes from '
            'your savings and your workplace pension.')


def summary_card(track, inputs, stop, nok):
    """The answer in everyday words, first on the page."""
    wanted, plan = inputs['wanted'], track.plan
    middle, worst = hundreds(plan.middle.income), hundreds(plan.worst.income)
    years = stop - inputs['age']
    body = (para(f'If you go on like now, saving {nok(inputs["monthly"])} a month while your employer pays '
                 f'{nok(inputs["employer"])}, and stop working at {stop}, you could have about')
            + f'<div class="hm-sum">{escape(nok(middle))} a month</div>'
            + para(f"until you are {track.until}, before tax and in today's money. "
                   + hand_text(in_hand(plan, inputs, stop, track.until), plan.middle.income, nok)))
    body += para('This counts that your money grows until you stop. See "Does this count that my money grows?" further '
                 'down.', True)
    if years < 3:
        body += para(goal.SHORT_PERIOD)
    if gain_text(inputs, nok):
        body += para(gain_text(inputs, nok), True)
    if not wanted:
        said = 'You have not filled in what you want a month (wanted in goal.json), so there is no goal to compare with.'
    elif track.colour == 'green':
        said = f'The goal you chose is {nok(wanted)} a month before tax. You would have reached that even in the worst period since 1991.'
    elif track.colour == 'yellow':
        said = (f'The goal you chose is {nok(wanted)} a month before tax, so a typical period is enough. In the worst period since 1991 you would have '
                f'had {nok(worst)}, which is {missing(plan.worst.income, wanted, nok)} too little.')
    else:
        more = goal.round_up(plan.needed_middle) - inputs['monthly']
        said = (f'The goal you chose is {nok(wanted)} a month before tax, so {missing(plan.middle.income, wanted, nok)} a month is missing. Saving about {nok(more)} '
                f'more a month from now on would have closed the gap in a typical period. You have {years} year{"" if years == 1 else "s"} to '
                'change this.')
    body += para(said) + income_range(track, wanted, 1.15 * max(wanted, plan.best.income, 1), nok)
    body += para('Dot: a typical period since 1991. Band: from the worst to the best.' + (' Line: your goal.' if wanted else ''), True)
    source = _part_of_income(plan, inputs, stop, nok)
    if source:
        body += para(source)
    if not plan.state:
        body += para('No state pension is counted, because none is filled in (state_pension in goal.json).')
    unsure = provisional(plan, stop)
    reason = (f'This counts the state pension for working until {plan.source}, not {stop}. Stopping at {stop} normally '
              'gives less, so this is a best case.') if unsure else ''
    head = pill(track.colour, STATUS[track.colour] + (', provisional' if unsure else '')) if track.colour else ''
    if unsure:
        head = f'<div class="hm-status">{head}<span>{escape(reason)}</span></div>'
    return card('In short', head + body)


def after_text(track, inputs, stop, nok):
    """What is left once the own savings are used up."""
    state = track.plan.state
    rest = f'the state pension, {nok(state)} a month' if state else 'no state pension, as none is filled in'
    if state and inputs['state_age'] > track.until:
        rest += f' from {inputs["state_age"]}'
    if workplace_end(stop) > track.until and track.plan.middle.workplace > 0:
        rest += f', and your workplace pension until {workplace_end(stop)}'
    return f'Your own savings are counted as used up at {track.until}. After that you would have {rest}.'


def shorter_body(track, inputs, stop, nok, main):
    """The same money over fewer years."""
    wanted = inputs['wanted']
    middle, worst = hundreds(track.plan.middle.income), hundreds(track.plan.worst.income)
    more = middle > hundreds(main.plan.middle.income)
    text = ('The same money over fewer years gives more each month: ' if more else
            'Fewer years would not give more here, because the first years take most of the money: ')
    text += (f'typically {nok(middle)} before tax. '
             + hand_text(in_hand(track.plan, inputs, stop, track.until), track.plan.middle.income, nok)
             + f' In the worst period since 1991 it would have been {nok(worst)} before tax.')
    if wanted:
        text += {'green': f' Both reach the {nok(wanted)} you want.',
                 'yellow': f' The typical one reaches the {nok(wanted)} you want, the worst does not.',
                 'red': f' Neither reaches the {nok(wanted)} you want.'}[track.colour]
        short = {'yellow': track.plan.worst, 'red': track.plan.middle}.get(track.colour)
        if short and hundreds(short.income) >= hundreds(wanted):
            text += f' The {"worst" if track.colour == "yellow" else "typical"} one is less than 100 kr short.'
        if provisional(track.plan, stop) and track.colour != 'red':
            text += f' This is provisional: it counts the state pension for working until {track.plan.source}.'
    return inner(para(text) + para(after_text(track, inputs, stop, nok)))


def growth_body(track, inputs, stop, separate, nok):
    """Whether growth is counted, where it comes from, and what it did to the own savings in this plan."""
    years = stop - inputs['age']
    span = f'{years}-year'
    saved, monthly = inputs['saved'], inputs['monthly']
    paid = saved + monthly * round(years * 12)
    share = f'{inputs["share"]:g}'
    mix = {'100': '', '0': ' Your plan is set to 0% shares, so it uses Norwegian interest rates instead, with no fee.'}.get(
        share, f' Your plan is set to {share}% shares; the rest follows Norwegian interest rates, with no fee.')
    body = para('Yes, until you stop working. The page does not use how your own funds have done, because a few years say '
                'little about a long plan. It uses the history of shares in all developed countries since 1991, '
                'in kroner, with price rises and your yearly fee taken off. That is close to what a global index fund '
                f'owns.{mix}')
    if paid:
        pots = sorted(outcome.own for outcome in track.plan.outcomes)
        what = ' and '.join(filter(None, (f'the {nok(hundreds(saved))} you have saved yourself' if saved else '',
                                          f'{nok(monthly)} a month for {years} year{"" if years == 1 else "s"}'
                                          if monthly else '')))
        body += (para(f'Your own savings when you stop, from {what}, in today\'s money:')
                 + line('Savings today plus what you pay in', escape(nok(hundreds(paid))))
                 + ''.join(line(f'{name} {span} period', escape(nok(hundreds(pot)))) for name, pot in (
                     ('Worst', pots[0]), ('Typical', pots[(len(pots) - 1) // 2]), ('Best', pots[-1])))
                 + para('Your workplace pension grows in the same way, but is not in these amounts.', True))
    return inner(body + para(
        'After you stop, the page assumes that the money only keeps up with prices. If it stays invested, it can grow more, '
        'or fall. All your funds are counted alike, but each can grow more or less than this, and bond funds normally grow less '
        'than shares. And this is '
        f'what has happened, not what will: {separate} {span} period{" has" if separate == 1 else "s have"} passed '
        'since 1991 without overlapping.'))


def meaning_body(track, inputs, stop, starts, separate, nok):
    """What the words and numbers on the page mean."""
    years = stop - inputs['age']
    certainty = (f'{separate} periods fit without overlapping. Most of the uncertainty is in the years after you stop.'
                 if years < 3 else
                 f'The periods overlap, and only {separate} of them {"fits" if separate == 1 else "fit"} without overlapping.')
    return inner(
        para(f'Typical and worst: your plan was tried on {starts} periods of {years} year{"" if years == 1 else "s"} since 1991, one starting '
             'each month. Half gave more than the typical amount and half gave less. The worst is the lowest of them all.')
        + para(f'How sure is it? Not very. {certainty} So the page shows no chance of reaching the goal, '
               'and the future can be worse than the worst period here.')
        + para("Today's money: what the amount would buy today, with price rises taken out. Your payments are counted as "
               'rising with prices.')
        + para(f'After tax is an estimate with the tax rates for {tax.RATES.year}, and assumes that the limits rise with '
               'prices. At least means the year that leaves the least; other years can leave more. A low pension is taxed little. Pensions are taxed as pension. Of your own savings only the gain is taxed, 37.84% on shares and '
               '22% on the rest. Prices are assumed to rise 2% a year. Not counted: tax on wealth, debt or other '
               'deductions, and later changes in the rules. The calculator at skatteetaten.no is more exact.')
        + (para('We leave out the shielding deduction, so tax may be a little too high. We also leave out '
                'individual pension savings (IPS) and wealth tax.') if 'ask' in inputs else '')
        + para(after_text(track, inputs, stop, nok))
        + para('To try other numbers, use the My goal page.'))


def levers_card(found, track, inputs, nok):
    now, wanted = track.plan.middle.income, inputs['wanted']
    most = max([lever.extra for lever in found] + [1])
    body = para(f'What you could have a month until {track.until} in a typical period, before tax, if you change one thing. '
                f'Now: {nok(hundreds(now))}.')
    for lever in found:
        then = hundreds(now + lever.extra)
        amount = then - hundreds(now)  # so it adds up as shown
        reached = ''
        if wanted and not reaches(now, wanted):
            reached = (' Reaches your goal.' if reaches(now + lever.extra, wanted) else
                       ' Less than 100 kr short of your goal.' if then >= hundreds(wanted) else '')
        body += (line(lever.label, escape(nok(then)))
                 + f'<div class="hm-help" style="width:{max(1, 100 * lever.extra / most):.0f}%"></div>'
                 + para((f'{"+" if amount > 0 else ""}{nok(amount)} a month.' if amount or round(lever.extra) <= 0 else
                         'Less than 100 kr more a month.') + reached
                        + (f' {hand_text(lever.hand, now + lever.extra, nok)}' if lever.hand else '')
                        + (f' {lever.note}' if lever.note else ''), True))
    return card('What would help most?', body)


def ways_card(found, inputs, wanted, track, nok, hand=None):
    """What the goal on the slider would take."""
    now = inputs['monthly']
    body = para(f'What you would have to save yourself each month to have this until {track.until}, before tax and in '
                f"today's money. You save {nok(now)} now.")
    body += para(hand_text(hand, wanted, nok) if hand else
                 'Your pensions alone would give more than this.')
    for number, way in enumerate(found):
        job = number and way.label.startswith('A new job')
        body += line(way.label, escape(f'{nok(way.typical)} a month'))
        if not job and way.typical == now:
            text = 'What you save now is enough in a typical period.'
        else:
            text = f'That is {nok(abs(way.typical - now))} {"more" if way.typical > now else "less"} than now.' \
                if way.typical != now else 'The same as now.'
        text += (f' In the worst period since 1991: {nok(way.worst)}.' if way.worst != way.typical else
                 ' It was enough in the worst period since 1991 too.')
        body += para(text + (f' {way.note}' if way.note else ''), True)
    if any(way.worst > way.typical for way in found):
        body += para('Typical means enough in at least half the periods, and too little in the others.', True)
    body += para('History, not a promise.', True)
    chosen = ' (your goal now)' if wanted == inputs['wanted'] else ''
    return card(f'What {nok(wanted)} a month would take{chosen}', body + para(
        'The slider only changes this card. To keep a new goal, change wanted in goal.json.', True))


def month_body(found, nok, day_text):
    """The plan now against a month ago, and why it moved."""
    before, now = (hundreds(track.plan.middle.income) for track in (found.before, found.now))
    body = (para(f'What you could have a month until {found.now.until} in a typical period, before tax:')
            + line(f'With your savings on {day_text(found.since)}', escape(nok(before)))
            + line('Now', escape(nok(now))))
    if before == now:
        body += para('That is about the same: less than 100 kr a month apart.')
    else:
        parts = {'Paid in by you and your employer': found.paid, 'The market': found.market}
        if found.older:
            parts['Your age went up: one year less until you stop'] = found.older
        shown = dict(zip(parts, shares_of(now - before, list(parts.values()))))  # so the lines add up as shown
        body += para('Why it changed:') + ''.join(
            line(name, ('+' if part > 0 else '') + escape(nok(part))) for name, part in shown.items())
    if found.before.colour != found.now.colour:
        body += para(f'Your goal was "{STATUS[found.before.colour]}" and is now "{STATUS[found.now.colour]}".')
    body += para("Both use today's numbers in goal.json, so a change you made there does not show. The page counts whole "
                 'years until you stop: payments lift the amount a little each month, and it usually falls when your age goes up.',
                 True)
    if found.left_out:
        body += para("Counted with today's amount both times: " + ', '.join(found.left_out) + '.', True)
    return inner(body)


def change_body(total, found, nok, day_text):
    body = f'<div class="hm-sum">{escape(nok(total))}</div>'
    if not found:
        return inner(body + para('There is nothing to compare with a month ago: the daily prices are missing, too old, '
                                 'or changed by more than the market.', True))

    def signed(amount):
        return ('+' if round(amount) > 0 else '') + escape(nok(amount))
    market = round(found.now - found.before) - round(found.paid)  # so the two lines add up as shown
    body += (line(f'Change since {day_text(found.since)}', signed(found.now - found.before))
             + line('Paid in by you and your employer', signed(found.paid)) + line('The market', signed(market))
             + para('One month says little: a few percent up or down is common, and one day can change it a lot. '
                    'Paid in counts only the monthly payments in your holdings list, assumed made on their day and not '
                    'checked with your account.', True))
    if found.left_out:
        body += para('Not in the change: ' + ', '.join(found.left_out) + '.', True)
    return inner(body)


def fall_card(where, rule, history, total=0, nok=str):
    body = ''
    if where:
        name, below = where
        share = int(below * 100 + 1e-9)  # rounded down: 19.6% is not a 20% fall
        text = f'{name} is ' + (f'{share}% below its highest price.' if share else 'at or near its highest price.')
        body += para(text + (' This is a large fall. Now your rule counts.' if below >= goal.LARGE_FALL and rule else ''))
    body += (f'<p>Your rule: <b>{escape(rule)}</b></p>' if rule else
             para('You have not written a rule yet. It is easier to follow one you made on a calm day '
                  '(fall_rule in goal.json).'))
    if total:
        body += para(f'What it can look like: a 20% fall would turn {nok(total)} into {nok(total * 0.8)}, and a 50% fall '
                     f'into {nok(total * 0.5)}, if all your funds fell as much.')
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
