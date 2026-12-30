"""The public site's front page and shared look (PLAN item 15).

Every figure is computed from the repo when the site is built. Only counts and
the backtest's intervals are used; nothing here reads private files.
"""

import re
from html import escape

from src.huginn_muninn.assets import BY_ID

REPO = 'https://github.com/Kaiju77/huginn-muninn'
BEAT = 'beat the baseline'
LISTS = {'mideast-conflict': 'Middle East conflicts', 'mideast-conflict-ucdp': 'Middle East conflicts (rule-based list)',
         'ceo-exit': 'Sudden CEO exits'}  # lists with a report on the site; others are drawn without a name
WORDS = ('None', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine')

CSS = '''
:root{color-scheme:light dark;--bg:#fff;--ink:#14181d;--soft:#55606c;--line:#d9dfe5;--panel:#eef3f6;--mark:#c8102e;--dot:#6d8494;--link:#155e85}
@media(prefers-color-scheme:dark){:root{--bg:#10171d;--ink:#e9eef2;--soft:#a3b0bb;--line:#2c3841;--panel:#18222a;--mark:#ff6b78;--dot:#7f98a9;--link:#85c3e6}}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-wrap:break-word}
a{color:var(--link);text-underline-offset:3px}
a:focus-visible{outline:3px solid var(--link);outline-offset:3px}
h1,h2,h3{line-height:1.15;text-wrap:balance}
h1,.front h2{font-family:Charter,"Iowan Old Style","Palatino Linotype",Georgia,serif;font-weight:600}
.wrap{max-width:1080px;margin:auto;padding:0 20px}
header{border-bottom:1px solid var(--line)}
header .wrap{display:flex;flex-wrap:wrap;gap:0 24px;align-items:center;padding-block:10px}
header a{display:inline-block;padding:8px 0;color:var(--ink);text-decoration:none}
header a:hover{text-decoration:underline}
header .name{font-weight:700;margin-right:auto}
header [aria-current]{color:var(--mark);font-weight:600}
nav{display:flex;flex-wrap:wrap;gap:0 20px;font-size:15px}
.partial{border-left:4px solid var(--mark);background:var(--panel);margin-block:16px 0;padding-block:10px}
footer{border-top:1px solid var(--line);margin-top:56px;padding-block:20px 40px;color:var(--soft);font-size:14px}
main.report{max-width:860px;padding-block:20px}
.report h1{font-size:clamp(1.7rem,5vw,2.3rem)}
.report table{display:block;overflow-x:auto;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
.report th,.report td{border-bottom:1px solid var(--line);padding:8px 14px 8px 0;text-align:left;vertical-align:top;overflow-wrap:normal}
.report summary{cursor:pointer}
.report code{background:var(--panel);padding:1px 4px;font-size:.9em}
.report hr{border:0;border-top:1px solid var(--line)}
.brief{overflow-wrap:anywhere}
.brief>h1{margin:10px 0 0;padding-bottom:10px;border-bottom:3px double var(--ink);font:600 .85rem/1.5 system-ui;letter-spacing:.07em;text-transform:uppercase}
.brief>h2{font:600 clamp(2rem,5vw,3rem)/1.1 Charter,"Iowan Old Style","Palatino Linotype",Georgia,serif;letter-spacing:-.025em;margin:24px 0 12px}
.brief>p{max-width:68ch;margin:10px 0}
.brief>h2+p{font-size:clamp(1.08rem,2.4vw,1.28rem);line-height:1.48;max-width:60ch}
.brief>h2+p+p{border-left:3px solid var(--dot);padding:6px 14px;color:var(--soft)}
.brief>h3{border-top:1px solid var(--line);padding-top:16px;margin:24px 0 10px;font-size:1.05rem}
.brief>ul{padding:0;list-style:none;margin:0}
.brief>ul>li{padding:5px 0}
.brief>ul>li+li{border-top:1px solid var(--line)}
.brief>ul strong{font-variant-numeric:tabular-nums}
.brief>h3:last-of-type,.brief>h3:last-of-type+p{color:var(--soft);font-size:.95rem}
.brief>details{margin-top:24px;border-block:1px solid var(--line)}
.brief summary{background:var(--panel);padding:14px 16px;font-weight:600}
.brief summary:hover,.brief summary:focus-visible{color:var(--link);text-decoration:underline}
.brief details h2{border-top:1px solid var(--line);margin:32px 0 12px;padding-top:16px;font-size:1.35rem}
.brief details h2:first-of-type{border:0;margin-top:8px}
.brief details ul{padding-left:1.3em}
.brief table{line-height:1.45;max-width:100%}
.brief th,.brief td{padding:10px 12px;min-width:6em}
.brief th{background:var(--panel)}
.brief td:last-child{min-width:13em}
.brief table:has(th:nth-child(3):last-child) td{min-width:13em;width:33.33%}
.brief table:has(th:nth-child(3):last-child) tr:nth-child(odd) td{border-top:2px solid var(--dot)}
@media(max-width:640px){
.brief table:has(th:nth-child(3):last-child) tr{display:grid;grid-template-columns:1fr 1fr}
.brief table:has(th:nth-child(3):last-child) :is(th,td){min-width:0;width:auto;padding:8px;overflow-wrap:anywhere}
.brief table:has(th:nth-child(3):last-child) :is(th,td):first-child{grid-column:1/-1;background:var(--panel)}
.brief table:has(th:nth-child(3):last-child) tr:nth-child(odd) td:not(:first-child){border-top:0}
}
.front h1{font-size:clamp(2.1rem,6vw,3.4rem);margin:44px 0 16px;max-width:17em}
.lede{font-size:clamp(1.05rem,2.2vw,1.2rem);max-width:41em;margin:0 0 22px}
.go{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:36px}
.go a{padding:11px 18px;border:1px solid var(--ink);color:var(--ink);text-decoration:none;font-weight:600}
.go a:first-child{background:var(--ink);color:var(--bg)}
figure{margin:0;background:var(--panel);padding:20px}
figure h2{font:600 1.05rem/1.4 inherit;font-family:inherit;margin:0 0 14px}
.plot{position:relative;height:330px;margin-left:0}
.plot svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.plot line{vector-effect:non-scaling-stroke}
.plot span{position:absolute;font-size:14px;color:var(--soft);background:var(--panel);padding-right:6px}
.key{display:flex;flex-wrap:wrap;gap:4px 22px;font-size:14px;margin:12px 0 0;padding:0;list-style:none}
.key i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px;background:var(--dot)}
.key .win{background:var(--mark)}
figcaption{font-size:14.5px;color:var(--soft);margin-top:12px;max-width:62em}
.front h2{font-size:clamp(1.5rem,3.6vw,2rem);margin:56px 0 18px}
.front figure h2{font-size:1.05rem;margin:0 0 14px;font-family:inherit}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:26px 40px;margin:0;padding:0;list-style:none}
.grid h3{font-size:1.05rem;margin:0 0 6px}
.grid p{margin:0}
ol.steps{counter-reset:s;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:26px 24px}
.steps li{counter-increment:s;border-top:2px solid var(--ink);padding-top:12px}
.steps h3::before{content:counter(s) ". "}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:20px;margin:0}
.facts dt{color:var(--soft);font-size:14.5px}
.facts dd{margin:0;font-size:2.1rem;font-weight:650;line-height:1.1}
.facts div{display:flex;flex-direction:column-reverse;justify-content:flex-end}
'''


def header(menu, current):
    links = ''.join(f'<a href="{href}"{' aria-current="page"' if href == current else ""}>{escape(label)}</a>'
                    for href, label in menu)
    return ('<header><div class="wrap"><a class="name" href="./">Huginn &amp; Muninn</a>'
            f'<nav aria-label="Pages">{links}<a href="{REPO}">Source code</a></nav></div></header>')


FOOTER = ('<footer><div class="wrap">Huginn &amp; Muninn reports what prices did after comparable past events. '
          f'Not a forecast or advice. <a href="{REPO}">Source code on GitHub</a></div></footer>')


def shell(title, description, body, menu, current):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="description" content="{description}"><meta property="og:title" content="{title}">'
            f'<meta property="og:description" content="{description}"><link rel="stylesheet" href="style.css">'
            f'</head><body>{header(menu, current)}{body}{FOOTER}</body></html>\n')


def partial(status):
    """A line on every page when the last daily run was incomplete, otherwise ''."""
    if not status['problems']:
        return ''
    text = f"Partial update {status['date']}. {' '.join(status['problems'])}"
    return f'<p class="wrap partial" role="note">{escape(text)}</p>'


def tested(cells):
    """The cells with enough cases to judge."""
    return [cell for cell in cells if cell['status'] != 'too few']


def headline(cells):
    wins = sum(cell['status'] == BEAT for cell in cells)
    count = WORDS[wins] if wins < len(WORDS) else str(wins)
    return f'{len(cells)} market signals tested. {count} beat the usual pattern.'


def name(cell):
    if cell['event_list'] not in LISTS:
        return ''
    asset = BY_ID[cell['asset_id']].label if cell['asset_id'] in BY_ID else 'stocks against the S&P 500'
    return f"{LISTS[cell['event_list']]}: {asset}, {cell['horizon']} trading days, {cell['n']} cases"


def chart(cells):
    """One interval per signal, best first; up is better than the usual pattern."""
    ranked = sorted(cells, key=lambda cell: cell['diff'])
    top = max(0.05, *(-cell['low'] for cell in cells)) * 1.12
    bottom = min(-0.05, *(-cell['high'] for cell in cells)) * 1.12

    def y(value):
        return round((top - value) / (top - bottom) * 100, 2)

    marks = ''
    for index, cell in enumerate(ranked):
        x = round((index + 0.5) / len(ranked) * 100, 3)
        win = cell['status'] == BEAT
        ink = 'var(--mark)' if win else 'var(--dot)'
        title = f'<title>{escape(name(cell))}</title>' if name(cell) else ''
        marks += (f'<g stroke="{ink}">{title}<line x1="{x}" x2="{x}" y1="{y(-cell["low"])}" y2="{y(-cell["high"])}" '
                  f'stroke-width="{2.5 if win else 1.5}" opacity="{1 if win else 0.9}"/>'
                  f'<line x1="{x}" x2="{x}" y1="{y(-cell["diff"])}" y2="{y(-cell["diff"])}" stroke-width="{9 if win else 6}" '
                  'stroke-linecap="round"/></g>')
    zero = y(0)
    label = escape(f'{headline(cells)} Each signal is drawn as a dot with its interval. {winners(cells)}'.strip())
    return (f'<div class="plot"><svg viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="{label}">'
            f'<line x1="0" x2="100" y1="{zero}" y2="{zero}" stroke="var(--ink)" stroke-width="1.5"/>{marks}</svg>'
            '<span style="right:0;top:0">Better than the usual pattern</span>'
            '<span style="left:0;bottom:0">Worse than the usual pattern</span></div>')


def winners(cells):
    """The winners by name, and whether the rule-based list agrees with the hand-picked one."""
    text = ''
    for cell in cells:
        if cell['status'] != BEAT or not name(cell):
            continue
        text += f'In red: {name(cell)}. '
        for twin in cells:
            if (cell['event_list'], twin['event_list']) == ('mideast-conflict', 'mideast-conflict-ucdp') and (
                    twin['asset_id'], twin['horizon']) == (cell['asset_id'], cell['horizon']) and twin['status'] != BEAT:
                text += (f"The same signal on the list built by a fixed rule ({twin['n']} cases) is no better than "
                         'the usual pattern, so this win may not last. ')
    return text


def review_rounds(text):
    return max((int(n) for n in re.findall(r'^## .*review round (\d+)', text, re.M)), default=0)


def index(cells, menu, facts, banner=''):
    """The front page. `facts` is [(number, label)]."""
    cells = tested(cells)
    title = 'Huginn &amp; Muninn: market signals, tested honestly'
    description = ('A daily pipeline that matches news with similar past events, reports what prices did next, '
                   'and scores itself.')
    if cells:
        hidden = any(not name(cell) for cell in cells)
        picture = (f'<h1>{escape(headline(cells))}</h1>', f'''<figure><h2>How each signal did against simply using ordinary periods</h2>
{chart(cells)}
<ul class="key"><li><i class="win"></i>Interval clearly above the line</li><li><i></i>Not clearly better</li></ul>
<figcaption>Each dot is one kind of event, one asset and one time span, tested only on events that came after the ones it learned from. The line through it is its uncertainty, widened because {len(cells)} signals were tested at once. Cases whose periods overlap are counted together. {escape(winners(cells))}With so few cases the intervals are approximate.{' Some signals come from event lists whose reports are not on this site yet.' if hidden else ''} The Backtest page shows a smaller set with ordinary, unwidened intervals. <a href="{REPO}/blob/main/reports/scorecard.md">All the figures</a></figcaption></figure>''')
    else:
        picture = ('<h1>Market signals, tested honestly</h1>', '')
    numbers = ''.join(f'<div><dt>{escape(label)}</dt><dd>{number:,}</dd></div>' for number, label in facts if number)
    return shell(title, description, f'''{banner}<main class="wrap front">
{picture[0]}
<p class="lede">When news breaks, what did prices do after similar events in the past? Huginn &amp; Muninn answers that every day from public data, then checks whether the answer was any use. Mostly it was not, and the tool says so.</p>
<p class="go"><a href="{REPO}">See the source code</a><a href="brief.html">Read today's brief</a></p>
{picture[1]}
<h2>From headline to figure</h2>
<ol class="grid steps">
<li><h3>Collect</h3><p>Scheduled jobs fetch prices, news and company filings from public sources every day, and try again when a source fails.</p></li>
<li><h3>Screen</h3><p>Keyword rules and a language model suggest which headlines may be new events. The model's answer is checked by code. It cannot add an event or set a figure.</p></li>
<li><h3>Approve</h3><p>A person approves each event the screen suggests. Other lists are built by a fixed rule, to test how much hand-picking matters.</p></li>
<li><h3>Compare</h3><p>The tool counts how often prices rose after similar events, and in ordinary periods. Below eight cases it gives no percentage.</p></li>
<li><h3>Score</h3><p>A backtest replays history without looking ahead. A live log records the figures for each new crisis before the period ends, and marks them afterwards.</p></li>
</ol>
<h2>Problems worth reading about</h2>
<ul class="grid">
<li><h3>AI never sets a probability</h3><p>The language model reads untrusted headlines, so its output is treated as untrusted too: regions, sources and event types are validated before anything is stored. <a href="{REPO}/blob/main/src/huginn_muninn/ai_screen.py">Code</a></p></li>
<li><h3>A headline could inject markup</h3><p>A review found that a news title could put HTML on this public site. All outside text now goes through one escaper, with regression tests. <a href="{REPO}/blob/main/src/huginn_muninn/mdsafe.py">Code</a></p></li>
<li><h3>Testing many signals finds false ones</h3><p>Test enough signals and some will look good by chance. The intervals are widened for the number of tests, so a lucky result is unlikely to count as a win. <a href="{REPO}/blob/main/src/huginn_muninn/scorecard.py">Code</a></p></li>
</ul>
<h2>How it is built</h2>
<p class="lede">Kai sets the goals, the rules and what counts as evidence, and directs AI coding agents that write most of the code. After each larger change, a separate AI reviewer tries to break it. Its findings are fixed, tested and <a href="{REPO}/blob/main/REVIEW.md">logged in public</a>. The core is Python's standard library, run by GitHub Actions.</p>
<dl class="facts">{numbers}</dl>
<h2>What it cannot do</h2>
<p class="lede">It does not forecast, recommend or trade. Most event lists hold only a few dozen cases, some picked with hindsight, so the uncertainty is wide. A price move after an event does not prove the event caused it.</p>
</main>''', menu, './')
