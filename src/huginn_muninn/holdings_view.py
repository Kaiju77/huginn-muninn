"""HTML pieces of the My holdings page (PLAN item 10). Pure functions returning
strings; every text from a file is escaped here."""

from html import escape

from .holdings import COLOUR_ORDER, comparison, how_many

# Kai's radar colours. A label always goes with the colour.
PARTS = (('red', 'Rose less often than usual'), ('yellow', 'No clear difference'),
         ('green', 'Rose more often than usual'), ('none', 'No figures'))
LABELS = dict(PARTS, grey='Too few cases')

# Colours derive from the page's own text colour, so they follow a switch between
# light and dark at once; Streamlit does not rerun the page on a switch.
CSS = '''
.hm-muted{color:color-mix(in srgb,currentColor 72%,transparent);font-size:.875rem;line-height:1.45}
.hm-total{font-size:3rem;font-weight:650;line-height:1.1;letter-spacing:-.02em;margin:.1rem 0 .3rem}
.hm-bar{display:flex;gap:2px;height:12px;margin:.5rem 0 .9rem}
.hm-lead{margin-top:1.1rem}
.hm-bar span{min-width:4px;border-radius:4px}
.hm-red{background:#dc3c3d}.hm-yellow{background:#fbb315}.hm-green{background:#0aac23}
.hm-none,.hm-grey{background:#8b95a5}
.hm-legend{display:flex;flex-wrap:wrap;gap:.75rem 2rem}
.hm-key{display:flex;gap:.55rem;font-size:.875rem;line-height:1.4}
.hm-key i,.hm-pill i{flex:none;width:10px;height:10px;border-radius:50%;margin-top:.3rem}
.hm-key b{display:block;font-weight:600}
.hm-head{display:flex;justify-content:space-between;gap:1rem;font-weight:600;overflow-wrap:anywhere}
.hm-head span:last-child{white-space:nowrap}
.hm-pill{display:flex;gap:.45rem;font-size:.875rem;line-height:1.4;margin:.25rem 0 0}
.hm-chart{position:relative;height:20px;margin:1rem 7px .35rem}
.hm-chart *{position:absolute;display:block}
.hm-track{left:0;right:0;top:7px;height:6px;border-radius:3px;background:color-mix(in srgb,currentColor 14%,transparent)}
.hm-band{top:7px;height:6px;border-radius:3px;background:#3f85e0;opacity:.5}
.hm-usual{top:0;height:20px;width:2px;margin-left:-1px;background:currentColor}
.hm-dot{top:4px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:#3f85e0}
.hm-ends{display:flex;justify-content:space-between;color:color-mix(in srgb,currentColor 72%,transparent);font-size:.75rem;margin:0 0 .5rem}
.hm-table{width:100%;border-collapse:collapse;font-size:.9375rem}
.hm-table td,.hm-table th{padding:.6rem 0;border:0;border-bottom:1px solid color-mix(in srgb,currentColor 14%,transparent);text-align:left;
vertical-align:top;overflow-wrap:anywhere}
.hm-table th{color:color-mix(in srgb,currentColor 72%,transparent);font-weight:500;font-size:.8125rem}
.hm-table td:last-child,.hm-table th:last-child{text-align:right;white-space:nowrap;padding-left:1rem;
font-variant-numeric:tabular-nums}
'''


def style():
    return f'<style>{CSS}</style>'


def nok(amount):
    return 'NOK ' + f'{amount + 0:,.2f}'.rstrip('0').rstrip('.')


def card_colour(signals):
    """The colour on a holding's card: its strongest negative signal first."""
    return signals[0][1]['colour'] if signals else 'none'


def colour_totals(matched):
    """NOK per part of the bar. Each holding counts once, under its card's colour."""
    totals = {key: 0.0 for key, _ in PARTS}
    for holding, signals in matched:
        colour = card_colour(signals)
        totals[colour if colour in totals else 'none'] += holding.amount_nok
    return totals


def ordered(matched):
    """Signals first by colour, largest amount first; uncovered holdings last."""
    def rank(match):
        row, signals = match
        first = COLOUR_ORDER[card_colour(signals)] if signals else 5 if row.kind == 'other' else 4
        return first, -row.amount_nok
    return sorted(matched, key=rank)


def _percent(part, total):
    share = part / total
    return '<1%' if 0 < share < 0.005 else f'{share:.0%}'


def summary(total, totals, date_text):
    """The total, and the bar with a worded legend. Without `totals` only the total."""
    out = (f'<div class="hm-muted">Total holdings</div><div class="hm-total">{nok(total)}</div>'
           f'<div class="hm-muted">{escape(date_text)}</div>')
    parts = [(key, label, totals[key]) for key, label in PARTS if totals and totals[key] > 0]
    if not total or not parts:
        return out
    words = [f'{label}: {nok(amount)} ({_percent(amount, total)})' for _, label, amount in parts]
    bar = ''.join(f'<span class="hm-{key}" style="flex:{amount / total:.6f} 1 0" title="{escape(text)}"></span>'
                  for (key, _, amount), text in zip(parts, words))
    legend = ''.join(f'<div class="hm-key"><i class="hm-{key}"></i><div><b>{label}</b>'
                     f'<span class="hm-muted">{nok(amount)} · {escape(_percent(amount, total))}</span></div></div>'
                     for key, label, amount in parts)
    return (out + '<div class="hm-muted hm-lead">Your money, by how often each kind was higher 20 days after '
            'similar past events</div>'
            f'<div class="hm-bar" role="img" aria-label="{escape("; ".join(words))}">{bar}</div>'
            f'<div class="hm-legend">{legend}</div>')


def card_head(name, amount):
    return f'<div class="hm-head"><span>{escape(name)}</span><span>{nok(amount)}</span></div>'


def signal(category, asset):
    """Colour label, chart and counts for one signal; no chart when too few cases."""
    colour = asset['colour']
    what = escape(category['label'] or 'such events')
    figures = comparison(asset)
    if figures is None:
        n = (asset.get('figures20') or ({},))[0].get('n')
        so_far = f' ({how_many(asset, "")} so far)' if n is not None else ''
        return (f'<div class="hm-pill"><i class="hm-grey"></i>{LABELS["grey"]}</div>'
                f'<div class="hm-muted">Too few similar past events ({what}) to compare{so_far}.</div>')
    n, rises, share, low, high, usual = figures
    verb = 'did better than the S&amp;P 500' if asset.get('relative') else 'higher'
    label = f'After similar events {share:.0%}, 95% CI {low:.0%}-{high:.0%}'
    line = against = ''
    if usual is not None:
        label += f'; usually {usual:.0%}'
        line = f'<span class="hm-usual" style="left:{usual:.2%}"></span>'
        against = f' Usually <b>{usual:.0%}</b>.'
    return (f'<div class="hm-pill"><i class="hm-{colour}"></i>{LABELS[colour]}</div>'
            f'<div class="hm-chart" role="img" aria-label="{label}" title="{label}">'
            f'<span class="hm-track"></span>'
            f'<span class="hm-band" style="left:{low:.2%};width:{high - low:.2%}"></span>{line}'
            f'<span class="hm-dot" style="left:{share:.2%}"></span></div>'
            f'<div class="hm-ends"><span>0%</span><span>100%</span></div>'
            f'<div class="hm-muted">After similar events ({what}), {verb} 20 days later in {int(rises)} of {how_many(asset)}: <b>{share:.0%}</b> '
            f'(95% CI {low:.0%}-{high:.0%}).{against}</div>')


def note(text):
    return f'<div class="hm-muted" style="margin-top:.25rem">{escape(text)}</div>'


def table(rows, kind_labels):
    """The holdings list; kind and note sit under the name so it fits a phone."""
    body = ''
    for row in rows:
        under = kind_labels[row.kind] + (f' · {row.note}' if row.note else '')
        body += (f'<tr><td>{escape(row.name)}<div class="hm-muted">{escape(under)}</div></td>'
                 f'<td>{nok(row.amount_nok)}</td></tr>')
    return f'<table class="hm-table"><tr><th>Holding</th><th>Amount</th></tr>{body}</table>'
