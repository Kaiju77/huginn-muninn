"""Compare episode forecasts with their paired market baselines."""

from collections import defaultdict

from src.huginn_muninn import calibration, ceo_exit, predictions
from src.huginn_muninn.assets import CATEGORY_ASSETS
from src.huginn_muninn.catalog import first_per_episode
from src.huginn_muninn.study import DEFAULT_HORIZONS, DEFAULT_MIN_N
from src.huginn_muninn.ucdp_events import CATEGORY as UCDP

RESAMPLES = 20_000
ALPHA = 0.05
NOTES = {
    'ceo-exit': 'Hand-picked CEO exits were selected with hindsight; each stock is compared with SPY. Exits close in time share market days, so cases are not fully independent.',
    'mideast-conflict': 'Hand-picked Middle East cases were selected with hindsight.',
    UCDP: 'UCDP onsets follow a fixed rule. Historical records may arrive late or be revised.',
    'tech-shock': 'DeFiLlama thefts use a fixed rule. Disclosure can lag theft, and hand cases were selected with hindsight.',
}


def status(n, interval):
    """``n``: the cases, with overlapping ones counted once."""
    if n < DEFAULT_MIN_N or interval is None:
        return 'too few'
    _, low, high = interval
    if high < 0:
        return 'beat the baseline'
    if low > 0:
        return 'worse than the baseline'
    return 'no better than the baseline'


def comparison(sample, confidence):
    interval = calibration.bootstrap_diff(sample, resamples=RESAMPLES, seed=0,
                                          confidence=confidence)
    diff, low, high = interval or (None, None, None)
    groups = len(calibration.separate(sample))
    return dict(n=len(sample), groups=groups, diff=diff, low=low, high=high, confidence=confidence,
                status=status(groups, interval))


def confidence_for(samples):
    count = sum(len(calibration.separate(s)) >= DEFAULT_MIN_N for s in samples)
    return 1 - ALPHA / max(1, count)


def _cell(category, name, asset, horizon, preds, scored=()):
    paired = [p for p in preds if p.p_baseline is not None]
    actual = [calibration.Prediction(r.event_id, horizon, r.n, r.p_rose,
                                     r.baseline_p, r.rose, r.change,
                                     (r.entry_date, r.exit_date) if r.entry_date and r.exit_date else None)
              for r in scored if r.p_rose is not None and r.baseline_p is not None
              and r.rose is not None]
    score = calibration.score(paired, horizon)
    cell = dict(category=category, event_list=name, asset_id=asset, horizon=horizon,
                hits=score.hits, baseline_hits=calibration.baseline_side_hits(paired),
                brier_event=score.brier_event, brier_baseline=score.brier_baseline,
                live_n=len(scored))
    return cell, paired, actual


def build(lists, prices, rows=(), horizons=DEFAULT_HORIZONS, ceo=None):
    """One record per list, available asset and horizon. Correct each test
    family (historical and live) across all its eligible cells together."""
    live = defaultdict(list)
    for r in rows:
        if r.status == predictions.SCORED:
            live[r.category, r.asset_id, r.horizon].append(r)

    cells = []
    for name, catalog in lists.items():
        category = 'mideast-conflict' if name == UCDP else name
        events = first_per_episode(catalog)
        for asset in CATEGORY_ASSETS[category]:
            if asset not in prices:
                continue
            for horizon in horizons:
                preds = calibration.walk_forward(events, prices[asset], horizon)
                cells.append(_cell(category, name, asset, horizon, preds, live[name, asset, horizon]))
    if ceo is not None:
        cells.append(_cell(ceo_exit.CATEGORY, ceo_exit.CATEGORY, ceo_exit.RELATIVE_ASSET,
                           ceo_exit.TRACK_HORIZON, ceo))

    confidence = confidence_for(sample for _, sample, _ in cells)
    live_confidence = confidence_for(actual for _, _, actual in cells)
    for cell, sample, actual in cells:
        cell.update(comparison(sample, confidence))
        result = comparison(actual, live_confidence)
        cell['live_paired_n'] = result.pop('n')
        cell.update({f'live_{key}': value for key, value in result.items()})
    return [cell for cell, _, _ in cells]


def number(value):
    return '—' if value is None else f'{value:.5g}'


def cases(n, groups):
    return f'{n} ({groups} separate)' if groups < n else str(n)


def markdown(cells, today=None):
    lines = ['# Scorecard', '', *([f'Generated {today.isoformat()}.', ''] if today else []),
             'One opener per episode. Lower Brier scores are better. The difference is tool minus baseline.',
             'Each family uses 20,000 bootstrap draws per cell and Bonferroni intervals '
             '(1 − 0.05 / eligible cells). At least eight paired outcomes are required.',
             'Cases whose outcome periods overlap share price moves. They are drawn together and count as one '
             'towards the eight; "separate" shows how many that leaves.',
             'Live counts show all scored outcomes and those with both probabilities.', '']
    for label, field in [('Backtest', 'groups'), ('Live', 'live_groups')]:
        count = sum(c[field] >= DEFAULT_MIN_N for c in cells)
        lines.append(f'{label}: {count} cells with at least eight separate cases. If the tool had no edge '
                     f'anywhere, the chance that any of them shows "beat the baseline" by luck '
                     f'alone would be at most {ALPHA / 2:g} with exact intervals; with this few cases '
                     f'they are approximate and the real chance is higher. With the plain 95% test about '
                     f'{count * ALPHA / 2:.1f} cells would pass by luck alone.')
        lines.append('')
    for category in dict.fromkeys(c['category'] for c in cells):
        group = [c for c in cells if c['category'] == category]
        lines.extend([f'## {category}', ''])
        for name in dict.fromkeys(c['event_list'] for c in group):
            lines.extend([f'**{name}** — {NOTES[name]}', ''])
        lines.extend(['| List | Asset | Days | n | Tool right | Baseline right | Tool Brier | '
                      'Baseline Brier | Difference | Interval | Status | Live scored | Live paired | '
                      'Live difference | Live status |', '|' + '---|' * 15])
        for c in group:
            interval = (f"{number(c['low'])} to {number(c['high'])}"
                        if c['low'] is not None else '—')
            values = [c['event_list'], c['asset_id'], c['horizon'], cases(c['n'], c['groups']), c['hits'],
                      c['baseline_hits'], number(c['brier_event']), number(c['brier_baseline']),
                      number(c['diff']), interval, c['status'], c['live_n'],
                      cases(c['live_paired_n'], c['live_groups']),
                      number(c['live_diff']), c['live_status']]
            lines.append('| ' + ' | '.join(map(str, values)) + ' |')
        lines.append('')
    return '\n'.join(lines)
