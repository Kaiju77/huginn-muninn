"""The early-warning test (docs/PLAN.md item 16). Research only: needs numpy and pandas.

    python research/early_warning.py <folder with the downloaded files>

The folder holds the outside data, which is never committed: 49 industries and
factors (Kenneth R. French, daily), gpr.csv (Caldara and Iacoviello, daily),
epu.csv (US policy uncertainty, daily) and VIXCLS, T10Y3M, BAA10Y, ICSA (FRED).
"""
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.huginn_muninn import ucdp_events as ucdp  # noqa: E402

START, END, SPLIT = '1990-01-01', '2026-10-30', '2008-01-01'
GAP = 60            # trading days between two warnings of one signal
MIN_N = 8
COST = 0.005
RNG = np.random.default_rng(20261225)


def french(path):
    """The first daily block of a French library file, as fractions."""
    rows, head = [], None
    for line in path.read_text(encoding='latin1').splitlines():
        if head is None:
            if line.startswith(','):
                head = [c.strip() for c in line.split(',')[1:]]
        elif re.match(r'\s*\d{8}\s*,', line):
            cells = line.split(',')
            rows.append([cells[0].strip()] + [float(c) for c in cells[1:]])
        elif rows:
            break
    frame = pd.DataFrame(rows, columns=['day'] + head)
    frame.index = pd.to_datetime(frame.pop('day'), format='%Y%m%d')
    return frame.where(frame > -99) / 100


def fred(folder, name):
    frame = pd.read_csv(folder / f'{name}.csv')
    return pd.Series(pd.to_numeric(frame[name], errors='coerce').values,
                     index=pd.to_datetime(frame['observation_date'])).dropna()


def ged():
    rows = []
    with (ROOT / 'data/ucdp/ged_mideast.csv').open(encoding='utf8') as f:
        next(f)
        for line in f:
            c = line.rstrip('\n').split(',')
            rows.append(ucdp.GedRow(c[0], date.fromisoformat(c[1]), date.fromisoformat(c[2]), int(c[3]),
                                    c[4], int(c[5]), c[6], int(c[7]), int(c[8])))
    return rows


def conflict_days(rows):
    """Per country: daily deaths, calm days and onsets, on a calendar index."""
    per_country, names = ucdp.daily_deaths(rows, ucdp.OnsetRule())
    onsets = ucdp.find_onsets(rows)
    days = pd.date_range('1989-01-01', '2025-12-31')
    out = {}
    for cid, deaths in per_country.items():
        d = pd.Series({pd.Timestamp(k): v for k, v in deaths.items()}, dtype=float).reindex(days, fill_value=0)
        hot = d.rolling(7, min_periods=1).sum() >= 25
        calm = hot.rolling(91).sum() == 0          # today and the 90 days before
        d28 = d.rolling(28).sum()
        out[names[cid]] = pd.DataFrame({
            'calm': calm, 'week': d.rolling(7).sum(), 'some_deaths': d28 >= 10,
            'deaths_rising': (d28 >= 10) & (d28 >= 2 * d28.shift(28)),
            'onset': days.isin([pd.Timestamp(o.day) for o in onsets if o.country_id == cid])}, index=days)
    return out


def above_own_past(series, window):
    """The average of the last ``window`` days against the 95th percentile of the year before."""
    avg = series.rolling(window).mean()
    return avg > avg.shift(1).rolling(365, min_periods=300).quantile(0.95)


def firsts(on, gap):
    """Positions where a state starts, at least ``gap`` after the last one."""
    on = np.asarray(on, bool)
    starts, last = [], -10 ** 9
    for i in np.flatnonzero(on & ~np.r_[False, on[:-1]]):
        if i - last >= gap:
            starts.append(i)
            last = i
    return np.array(starts, int)


def ahead_max(p, h):
    return pd.concat([p.shift(-k) for k in range(1, h + 1)], axis=1).max(axis=1, skipna=False) / p - 1


def ahead_min(p, h):
    return pd.concat([p.shift(-k) for k in range(1, h + 1)], axis=1).min(axis=1, skipna=False) / p - 1


def shift_means(y, starts):
    """Mean of y at the warnings, for every circular shift in time (shift 0 is the real one)."""
    n = len(y)
    marks = np.zeros(n)
    marks[starts] = 1
    f = np.fft.rfft(marks)
    total = np.fft.irfft(np.conj(f)[:, None] * np.fft.rfft(y, axis=0), n, axis=0)
    return total / len(starts)


def judge(y, starts):
    """Observed mean, and the standardised value for every other shift."""
    m = shift_means(y, starts)
    chance = m[1:]
    return m[0], (m[0] - chance.mean(0)) / chance.std(0), (chance - chance.mean(0)) / chance.std(0)


def pct(x):
    return f'{100 * x:.0f}%'


def after_the_fact(conflicts, starts, market, brent, late):
    print('\n## Checks added after seeing the results (not part of the rules)\n')
    print('Rising deaths, a new conflict within 30 days, made harder step by step:\n')
    print('| Check | Warnings | Came true | Usual |\n|---|---|---|---|')
    for label, skip, most, near in (
            ('as in test A', 0, None, False),
            ('usual chance from the same country within two years of the warning', 0, None, True),
            ('no conflict in the first 7 days: does one come on days 8 to 30?', 7, None, True),
            ('at most 10 deaths in the week of the warning', 0, 10, True)):
        n = hits = usual = 0
        for frame in conflicts.values():
            onset = frame['onset'].values
            risk = frame['calm'].values & (frame.index >= START)
            risk[-30:] = False
            soon = np.array([onset[i + 1 + skip:i + 31].any() for i in range(len(onset))])
            pos = np.flatnonzero(risk)
            s = pos[firsts(frame['deaths_rising'].values[risk], 90)]
            if skip:        # a day whose conflict came in the first week cannot have a later one
                early = np.array([onset[i + 1:i + 1 + skip].any() for i in range(len(onset))])
                pos, s = pos[~early[pos]], s[~early[s]]
            if most is not None:
                s = s[frame['week'].values[s] <= most]
            for i in s:
                pool = pos[np.abs(pos - i) <= 730] if near else pos
                usual += soon[pool].mean()
            n, hits = n + len(s), hits + soon[s].sum()
        print(f'| {label} | {n} | {int(hits)} ({pct(hits / n)}) | {pct(usual / n)} |')
    print('\nThe two shock warnings that passed test B, over the next 60 trading days:\n')
    print('| Warning | What | Warnings | After the warning | Usual |\n|---|---|---|---|---|')
    oil = brent.ffill()
    for name, what, y in (
            ('credit', 'market falls 10% at some point', ahead_min(market, 60) <= -0.10),
            ('credit', 'market rises 10% at some point', ahead_max(market, 60) >= 0.10),
            ('credit', 'market higher at the end', market.shift(-60) > market),
            ('fear', 'oil rises 20% at some point', ahead_max(oil, 60) >= 0.20),
            ('fear', 'oil falls 20% at some point', ahead_min(oil, 60) <= -0.20),
            ('fear', 'oil higher at the end', oil.shift(-60) > oil)):
        y = y.iloc[:-60]
        s = starts[name][starts[name] < len(y)]
        print(f'| {name} | {what} | {len(s)} | {int(y.values[s].sum())} ({pct(y.values[s].mean())}) | {pct(y.mean())} |')


def main(folder):
    folder = Path(folder)
    x = folder / 'x'
    ind = french(x / '49_Industry_Portfolios_Daily.csv')
    fac = french(x / 'F-F_Research_Data_Factors_daily.csv')
    ret = ind.assign(Market=fac['Mkt-RF'] + fac['RF']).loc['1988':END]
    price = (1 + ret).cumprod()
    days = ret.index
    gpr = pd.read_csv(folder / 'gpr.csv')
    gpr.index = pd.to_datetime(gpr['DAY'].astype(str))
    epu = pd.read_csv(folder / 'epu.csv')
    epu = pd.Series(epu['daily_policy_index'].values, index=pd.to_datetime(epu[['year', 'month', 'day']]))
    brent = pd.read_csv(ROOT / 'data/prices/brent.csv', parse_dates=['date']).set_index('date').iloc[:, 0]
    brent = brent.reindex(days, method='ffill', limit=5)
    conflicts = conflict_days(ged())

    def daily(s, limit=7):
        return s.reindex(days, method='ffill', limit=limit)
    vix, curve, credit = (daily(fred(folder, n)) for n in ('VIXCLS', 'T10Y3M', 'BAA10Y'))
    claims = fred(folder, 'ICSA').rolling(4).mean()
    jobs = claims >= 1.1 * claims.rolling(26).min()
    jobs.index = jobs.index + pd.Timedelta(days=7)
    rising = pd.concat([c['calm'] & c['deaths_rising'] for c in conflicts.values()], axis=1).any(axis=1)
    threats, acts = above_own_past(gpr['GPRD_THREAT'], 7), above_own_past(gpr['GPRD_ACT'], 7)
    market = price['Market']
    state = {
        'fear': vix > 30, 'curve': curve < 0, 'credit': credit - credit.shift(60) >= 0.5,
        'downtrend': market < market.rolling(200).mean(), 'oil_jump': brent / brent.shift(60) >= 1.25,
        'war_threats': daily(threats.astype(float)) == 1, 'war_acts': daily(acts.astype(float)) == 1,
        'policy': daily(above_own_past(epu, 30).astype(float)) == 1,
        'jobs': daily(jobs.astype(float), 10) == 1, 'hot_market': market / market.shift(250) >= 1.30,
        'deaths_rising': daily(rising.astype(float)) == 1,
    }
    use = days >= START
    days, price, ret, brent = days[use], price[use], ret[use], brent[use]
    market = price['Market']
    starts = {k: firsts(v[use], GAP) for k, v in state.items()}
    late = days >= SPLIT

    print('## Test A: did the warning signs come before new conflicts?\n')
    print('| Warning | Within | Warnings | Came true | False alarms | Usual chance | 1990-2007 | 2008-2025 | Onsets with a warning | Chance p |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    results, world = [], threats.reindex(next(iter(conflicts.values())).index, fill_value=False)
    for sign in ('deaths_rising', 'some_deaths', 'war_threats'):
        for h in (30, 90):
            blocks = []
            for frame in conflicts.values():
                on = world if sign == 'war_threats' else frame[sign]
                soon = frame['onset'][::-1].rolling(h, min_periods=1).max()[::-1].shift(-1)
                risk = frame['calm'] & soon.notna() & (frame.index >= START)
                risk.iloc[-h:] = False
                y, s = soon[risk].values, firsts(on[risk].values, 90)
                warned = risk.index[risk][s]
                caught = [((warned < d) & (warned >= d - pd.Timedelta(days=h))).any()
                          for d in frame.index[frame['onset'] & (frame.index >= START)]]
                blocks.append((y, s, caught, risk.index[risk] >= SPLIT))
            n = sum(len(s) for _, s, *_ in blocks)
            hits = sum(y[s].sum() for y, s, *_ in blocks)
            usual = sum(len(s) * y.mean() for y, s, *_ in blocks) / n
            sims = np.zeros(20000)
            for y, s, *_ in blocks:
                if len(s):
                    sims += y[(s[:, None] + RNG.integers(0, len(y), 20000)) % len(y)].sum(0)
            p = (1 + (sims >= hits).sum()) / 20001
            caught = [c for b in blocks for c in b[2]]
            results.append(p)
            half = []
            for c in (False, True):
                m = sum((g[s] == c).sum() for _, s, _, g in blocks)
                a = sum(y[s[g[s] == c]].sum() for y, s, _, g in blocks)
                u = sum((g[s] == c).sum() * y[g == c].mean() for y, s, _, g in blocks if (g[s] == c).any()) / m
                half.append(f'{int(a)} of {m} (usual {pct(u)})')
            print(f'| {sign} | {h} days | {n} | {int(hits)} ({pct(hits / n)}) | {int(n - hits)} | {pct(usual)} | {half[0]} | {half[1]} | '
                  f'{sum(caught)} of {len(caught)} | {p:.4f} |')
    print(f'\nCells: {len(results)}; the limit after allowing for all of them is p < {0.05 / len(results):.4f}.\n')

    print('## Test B: did the warning signs come before market shocks?\n')
    shock = pd.DataFrame({'market falls 10%': ahead_min(market, 60) <= -0.10,
                          'oil rises 20%': ahead_max(brent.ffill(), 60) >= 0.20}).iloc[:-60]
    print('| Warning | Shock within 60 days | Warnings | Came true | Usual | 1990-2007 | 2008-2026 | Passes |')
    print('|---|---|---|---|---|---|---|---|')
    y, cut = shock.values.astype(float), late[:len(shock)]
    cells, chance = [], []
    for name, s in starts.items():
        s = s[s < len(shock)]
        if len(s) < MIN_N:
            print(f'| {name} | too few | {len(s)} | | | | | |')
            continue
        obs, z, null = judge(y, s)
        chance.append(np.abs(null))
        for j, target in enumerate(shock):
            half = [(y[s[cut[s] == c], j].sum(), (cut[s] == c).sum(), y[cut == c, j].mean()) for c in (False, True)]
            cells.append((name, target, len(s), y[s, j].sum(), y[:, j].mean(), half, z[j]))
    limit = np.quantile(np.concatenate(chance, axis=1).max(1), 0.95)
    for name, target, n, hits, usual, half, z in cells:
        same = all(m and (a / m - u) * z > 0 for a, m, u in half)
        both = [f'{int(a)} of {m} (usual {pct(u)})' for a, m, u in half]
        print(f'| {name} | {target} | {n} | {int(hits)} ({pct(hits / n)}) | {pct(usual)} | {both[0]} | {both[1]} | '
              f'{"yes" if abs(z) > limit and same else "no"} (z {z:.1f}) |')
    print(f'\nCells: {len(cells)}; a cell needs |z| above {limit:.2f}.\n')

    print('## Test C: what rose after each warning?\n')
    fwd = {h: (price.shift(-1 - h) / price.shift(-1) - 1).iloc[:-61] for h in (20, 60)}
    y = np.concatenate([fwd[20].values, fwd[60].values], axis=1)
    label = [(a, h) for h in (20, 60) for a in price]
    cut = late[:len(y)]
    cells, chance = [], []
    for name, s in starts.items():
        s = s[s < len(y)]
        if len(s) < MIN_N:
            continue
        obs, z, null = judge(y, s)
        chance.append(np.abs(null).max(1))
        early, after = s[~cut[s]], s[cut[s]]
        for j, (asset, h) in enumerate(label):
            cells.append(dict(signal=name, asset=asset, h=h, n=len(s), z=z[j], extra=obs[j] - y[:, j].mean(),
                              n1=len(early), extra1=y[early, j].mean() - y[~cut, j].mean() if len(early) else np.nan,
                              n2=len(after), extra2=y[after, j].mean() - y[cut, j].mean() if len(after) else np.nan,
                              up2=(y[after, j] > 0).mean() if len(after) else np.nan, usual_up2=(y[cut, j] > 0).mean()))
    table = pd.DataFrame(cells)
    limit = np.quantile(np.max(chance, axis=0), 0.95)
    table['passes'] = (table.z.abs() > limit) & (table.extra1 * table.extra2 > 0)
    print(f'{len(table)} pairs of a warning and an asset; a pair needs |z| above {limit:.2f}. '
          f'Above 1.96, where 5% would land by luck: {(table.z.abs() > 1.96).sum()} ({pct((table.z.abs() > 1.96).mean())}). '
          f'Passing: {table.passes.sum()}.\n')
    print('The strongest ten over the whole period (extra return against the usual for that asset):\n')
    print('| Warning | Asset | Days | Warnings | Extra | 1990-2007 | 2008-2026 | z | Passes |\n|---|---|---|---|---|---|---|---|---|')
    for r in table.loc[table.z.abs().sort_values(ascending=False).index].head(10).itertuples():
        print(f'| {r.signal} | {r.asset} | {r.h} | {r.n} | {r.extra:+.1%} | {r.extra1:+.1%} | {r.extra2:+.1%} | {r.z:.1f} | {"yes" if r.passes else "no"} |')
    print('\nThe ten best of 1990-2007 (at least 8 warnings), followed in 2008-2026:\n')
    print('| Warning | Asset | Days | Extra 1990-2007 | Warnings after | Extra 2008-2026 | Rose after | Usually rose |\n|---|---|---|---|---|---|---|---|')
    best = table[(table.n1 >= MIN_N)].sort_values('extra1', ascending=False).head(10)
    for r in best.itertuples():
        print(f'| {r.signal} | {r.asset} | {r.h} | {r.extra1:+.1%} | {r.n2} | {r.extra2:+.1%} | {pct(r.up2)} | {pct(r.usual_up2)} |')
    print(f'\nAverage of the ten: {best.extra1.mean():+.1%} before, {best.extra2.mean():+.1%} after.\n')

    print('## Test D: buy at the warning, sell again if it does not rise\n')
    print('| Bought | Rule | Purchases | Sold at a loss | Average loss | Worst | Average result | Same rule, any day | Holding the market instead | z |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    every = np.unique(np.concatenate([s for s in starts.values()]))
    cells, chance = [], []
    n = len(days) - 61
    for asset in ('Oil', 'Guns', 'Gold', 'Market'):
        p, m = price[asset].values, market.values
        path = np.stack([p[1 + k:1 + k + n] / p[1:1 + n] - 1 for k in range(61)], axis=1)
        mpath = np.stack([m[1 + k:1 + k + n] / m[1:1 + n] - 1 for k in range(61)], axis=1)
        for rule in ('sell after 20 days if not up', 'also sell at 5% down'):
            out = np.where(path[:, 20] <= 0, 20, 60)
            if rule.startswith('also'):
                low = path <= -0.05
                hit = np.where(low.any(1), low.argmax(1), 99)
                out = np.minimum(out, hit)
            y = path[np.arange(n), out] - COST
            hold = mpath[np.arange(n), out]
            s = every[every < n]
            obs, z, null = judge(y[:, None], s)
            chance.append(np.abs(null[:, 0]))
            cells.append((asset, rule, y, hold, s, z[0]))
    limit = np.quantile(np.max(chance, axis=0), 0.95)
    for asset, rule, y, hold, s, z in cells:
        r = y[s]
        print(f'| {asset} | {rule} | {len(s)} | {pct((r < 0).mean())} | {r[r < 0].mean():.1%} | {r.min():.1%} | '
              f'{r.mean():+.2%} | {y.mean():+.2%} | {hold[s].mean():+.2%} | {z:.1f} |')
    print(f'\nA line needs |z| above {limit:.2f}.')
    after_the_fact(conflicts, starts, market, brent, late)
    print('\nWarnings per signal: ' + ', '.join(f'{k} {len(v)}' for k, v in starts.items()) + '.')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1])
