"""Norwegian tax on a pension and on own savings, as an estimate (PLAN item 17).
Whole years, one person, everything in the money of the year of the rates.
"""

from typing import NamedTuple


class Rates(NamedTuple):
    year: int
    personal: float  # personfradrag
    pension_cut: float  # minstefradrag for pensions: 40%, at most this
    steps: tuple  # trinnskatt: (from, rate)
    credit: float  # skattefradrag for pensjonsinntekt, reduced in two steps
    credit_steps: tuple  # (from, rate)


GENERAL = 0.22
CUT = 0.40
SHARE_FACTOR = 1.72  # gains on shares count 1.72 times
HEALTH, HEALTH_FROM, HEALTH_RISE = 0.051, 99650, 0.25  # trygdeavgift on pensions, 2026 and 2027
PRICE_RISE = 0.02  # a year; the central bank's target. Tax is also paid on the part of a gain that is price rise.

# The Ministry of Finance's table for 2027 after the budget agreement, 8 December 2026. Renew every January.
# All rates and limits here, the 1.72 included, were checked against that table on 29 December 2026; the step tax and
# the health contribution also against skatteetaten.no/satser (its personfradrag page still showed 2026 that day):
# https://www.regjeringen.no/no/tema/okonomi-og-budsjett/skatter-og-avgifter/skatte-og-avgiftssatser/skattesatser-2027/id3173438/
RATES = Rates(2027, 121155, 77950,
              ((235150, 0.017), (331050, 0.040), (754050, 0.137), (1019300, 0.169), (1525900, 0.179)),
              40750, ((306250, 0.191), (457550, 0.060)))


def _stepped(amount, steps):
    """Each rate on the part between its own start and the next one's."""
    ends = [start for start, _ in steps[1:]] + [float('inf')]
    return sum(rate * max(0, min(amount, end) - start) for (start, rate), end in zip(steps, ends))


def credit(pension, rates=RATES):
    return max(0, rates.credit - _stepped(pension, rates.credit_steps))


def yearly(pension, share_gain=0, other_gain=0, old_age=True, rates=RATES):
    """Tax for a year. The pension credit needs an old-age pension from the state (``old_age``)."""
    general = pension - min(CUT * pension, rates.pension_cut) + SHARE_FACTOR * share_gain + other_gain
    tax = (GENERAL * max(0, general - rates.personal) + _stepped(pension, rates.steps)
           + min(HEALTH * pension, HEALTH_RISE * max(0, pension - HEALTH_FROM)))
    return max(0, tax - (credit(pension, rates) if old_age else 0))


def gain_share(own, saved, payments, payout_years, paid_in=None):
    """The part of the savings at the stop that is gain. ``payments`` holds one amount a month until the stop,
    in today's money. What was paid in loses value to price rises, also while the savings are paid out;
    ``paid_in`` is what was paid in for the savings held today. Without it, all of them count as paid in, with no
    gain yet."""
    if own <= 0:
        return 0.0
    paid = paid_at_stop(saved, payments, paid_in)
    return max(0.0, 1 - paid * (1 + PRICE_RISE) ** (-payout_years / 2) / own)


def paid_at_stop(saved, payments, paid_in=None):
    keep = (1 + PRICE_RISE) ** (-1 / 12)
    return (saved if paid_in is None else paid_in) * keep ** len(payments) + sum(
        amount * keep ** (len(payments) - i) for i, amount in enumerate(payments))


def ask_withdrawal(amount, paid):
    """Share gain this year and unspent deposits in next year's buying power."""
    return max(0, amount - paid), max(0, paid - amount) / (1 + PRICE_RISE)
