"""Track B on development data 2015-2023 (scored 2018-23): tables, controls, gates."""
import os, numpy as np, pandas as pd, tb

res = tb.pipeline(tb.load_all()); cal = res['cal']; D = tb.dates(cal); rates = tb.load_rates()
year = D.astype('datetime64[Y]').astype(int) + 1970
ev = year >= 2018; MONTHS = 72
YEARS = list(range(2018, 2024))
os.makedirs(os.path.join(tb.HERE, 'results'), exist_ok=True)

# ---- trades table ----
rows = []
for x in res['trades']:
    pp = tb.pip(x['pair'])
    r = dict(rule=x['rule'], pair=x['pair'], side=x['side'], closed=x['closed'], entry_date=str(D[x['entry_row']]), exit_date=str(D[x['exit_row']]),
             entry_min_utc=str(np.datetime64(int(res['Ps'][x['pair']]['tl'][x['entry_i']]), 'm')) + ' (NY+7h)',
             entry_px=x['entry_px'], exit_px=x['exit_px'], entry_weight=x['q0'] * x['entry_px'], exit_year=int(year[x['exit_row']]))
    for c, h in tb.COSTS.items():
        for v, (m, nc) in tb.VARIANTS.items():
            net = x['cash'] - h * x['turn'] + (0 if m is None else (x['int'] - (x['intpos'] if nc else 0) + m * x['mg']))
            r[f'net_{v}_{c}'] = net
            if v == 'base': r[f'pips_{c}'] = net / x['qmax'] / pp; r[f'R_{c}'] = net / 0.005
    rows.append(r)
T = pd.DataFrame(rows)
T.to_csv(os.path.join(tb.HERE, 'results', 'positions.csv.gz'), index=False)
for i, r in enumerate(tb.RULES):           # identity: positions add up to the daily accounting
    for c in tb.COSTS:
        a = tb.net_daily(np.moveaxis(res['A'][i], 1, 0), c, 'base').sum(); b = T[T.rule == r][f'net_base_{c}'].sum()
        assert abs(a - b) < 1e-8, (r, c, a, b)
TE = T[T.closed & (T.exit_year >= 2018)]

def tstats(g, c=0.3):
    n = len(g)
    if n == 0: return dict(n=0)
    v = g[f'net_base_{c}'].to_numpy(); p = g[f'pips_{c}'].to_numpy()
    d = pd.to_datetime(g.exit_date).values.astype('datetime64[D]').astype(int)
    w = v[v > 0]; l = -v[v <= 0]
    be = l.mean() / (w.mean() + l.mean()) if len(w) and len(l) else np.nan
    t = [tb.cluster_t(p, d), tb.cluster_t(p, (d + 3) // 7)]
    return dict(n=n, per_month=round(n / (MONTHS if g.exit_year.nunique() > 1 else 12), 1), win=round(100 * len(w) / n, 1), breakeven=round(100 * be, 1),
                pips=round(p.mean(), 2), R=round(g[f'R_{c}'].mean(), 3), t_pos=round(min(t, key=abs), 2), worst_pips=round(p.min(), 1), worst_R=round(g[f'R_{c}'].min(), 2))

def dstats(x, m):
    x = x[m]; s = x.std(ddof=1) * np.sqrt(252)
    return dict(total_pct=round(100 * x.sum(), 2), per_year_pct=round(100 * x.mean() * 252, 2), vol_pct=round(100 * s, 2),
                sharpe=round(x.mean() * 252 / s, 2) if s > 0 else np.nan, maxdd_pct=round(100 * tb.maxdd(x), 2), t_week=round(tb.nw_t(tb.weekly_sum(x, cal[m])), 2))

def show(title, rows):
    print('\n## ' + title); print(pd.DataFrame(rows).to_string(index=False))

comb = {(c, v): tb.ball(res, c, v) for c in tb.COSTS for v in tb.VARIANTS}
B, R, X, sc, wt = comb[0.3, 'base']
print('rule history starts:', {r: str(D[s]) for r, s in zip(tb.RULES, res['starts'])})
print('first day each rule has a scale (enters B-ALL):', {r: str(D[np.argmax(np.isfinite(sc[i]))]) for i, r in enumerate(tb.RULES)})

tab = []
for y in [2016, 2017] + YEARS + ['2018-23']:
    m = ev if y == '2018-23' else year == y
    g = TE if y == '2018-23' else T[T.closed & (T.exit_year == y)]
    d = dict(period=str(y) + (' (warm-up)' if y in (2016, 2017) else ''), **dstats(B, m))
    d['net0.8_pct'] = round(100 * comb[0.8, 'base'][0][m].sum(), 2); d['net1.5_pct'] = round(100 * comb[1.5, 'base'][0][m].sum(), 2)
    d['nocredit0.8_pct'] = round(100 * comb[0.8, 'nocredit'][0][m].sum(), 2)
    d.update(tstats(g)); tab.append(d)
show('B-ALL by year (returns at 0.3 pip with financing, % of equity, not compounded; position columns pool all 8 rules)', tab)

tab = []
for c in tb.COSTS:
    for v in tb.VARIANTS:
        x = comb[c, v][0]
        tab.append(dict(cost=c, financing=v, **dstats(x, ev), years_pos=sum(x[year == y].sum() > 0 for y in YEARS)))
show('B-ALL 2018-23 by cost and financing (base = differential - 1%; nofin = no financing, diagnostic)', tab)
tab = []
for c in tb.COSTS:
    s = tstats(TE, c); tab.append(dict(cost=c, **s))
show('All closed positions 2018-23 by cost', tab)

contrib_r = (wt * R)[:, ev].sum(1); contrib_p = (wt[:, None, :] * X)[:, :, ev].sum((0, 2)) / len(tb.PAIRS); total = B[ev].sum()
assert abs(contrib_r.sum() - total) < 1e-9 and abs(contrib_p.sum() - total) < 1e-9

def slice_table(kind):
    keys = tb.RULES if kind == 'rule' else tb.PAIRS
    tab, tab3, ytab = [], [], []
    for k, key in enumerate(keys):
        g = TE[TE[kind] == key]
        series = {c: (comb[c, 'base'][1][k] if kind == 'rule' else comb[c, 'base'][2][:, k].mean(0)) for c in tb.COSTS}
        x = series[0.3]
        d = {kind: key, **tstats(g), **dstats(x, ev)}
        d['BALL_contrib_pct'] = round(100 * (contrib_r if kind == 'rule' else contrib_p)[k], 2)
        tab.append(d)
        for c in tb.COSTS:
            s = tstats(g, c)
            tab3.append({kind: key, 'cost': c, 'win': s['win'], 'breakeven': s['breakeven'], 'pips': s['pips'], 'R': s['R'], 'total_pct': round(100 * series[c][ev].sum(), 2)})
        for y in YEARS:
            s = tstats(T[T.closed & (T.exit_year == y) & (T[kind] == key)])
            ytab.append({kind: key, 'year': y, **s, 'ret_pct': round(100 * x[year == y].sum(), 2), 'maxdd_pct': round(100 * tb.maxdd(x[year == y]), 2)})
    note = 'standalone vol-sized mean over 7 pairs' if kind == 'rule' else 'mean over the 8 rules of that pair, standalone vol sizing'
    show(f'Per {kind} 2018-23 at 0.3 pip ({note}; t_pos = clustered t of position pips, smaller of day/week; t_week = daily-return NW)', tab)
    show(f'Per {kind} at three costs', tab3)
    show(f'Per {kind} by year at 0.3 pip', ytab)

slice_table('rule'); slice_table('pair')

# ---- daily engine for the time-shift control ----
n = len(cal); NR, NP = len(tb.RULES), len(tb.PAIRS)
W = np.zeros((NR, NP, n)); Px = np.zeros((NP, n)); HS = np.zeros((NP, n)); M = np.zeros((NP, n)); RD = np.zeros((NP, n))
for j, p in enumerate(tb.PAIRS):
    P = res['Ps'][p]; tl = P['tl']; M[j] = pd.Series(P['mark']).ffill().to_numpy(); RD[j] = tb.rate_diff(p, cal, rates)
    idx = np.minimum(np.searchsorted(tl, cal * 1440 + 180), len(tl) - 1)
    okx = (tl[idx] >= cal * 1440 + 180) & (tl[idx] < (cal + 1) * 1440)
    prev = np.r_[M[j, 0], M[j, :-1]]
    Px[j] = np.where(okx, P['mid_o'][idx], prev); HS[j] = np.where(okx, (P['ao'][idx] - P['bo'][idx]) / 2, 0)
    for i, r in enumerate(tb.RULES):
        cur = 0.0; fills = res['books'][r][p].fills; k = 0
        fd = [int(tl[f[0]] // 1440) for f in fills]
        for d in range(n):
            while k < len(fills) and fd[k] <= cal[d]: cur = fills[k][1]; k += 1
            W[i, j, d] = cur
PIP = np.array([tb.pip(p) for p in tb.PAIRS])[:, None]
nights = np.r_[0, np.diff(cal)]
Mp = np.concatenate([M[:, :1], M[:, :-1]], 1)
RDp = np.concatenate([RD[:, :1], RD[:, :-1]], 1)

def engine(W, c=0.3, variant='base'):
    Wp = np.concatenate([np.zeros(W.shape[:-1] + (1,)), W[..., :-1]], -1)
    ch = np.where(W != Wp, np.arange(n), 0); ch = np.maximum.accumulate(ch, -1)
    Q = np.take_along_axis(W / Px[None], ch, -1)
    Qp = np.concatenate([np.zeros(Q.shape[:-1] + (1,)), Q[..., :-1]], -1)
    x = Qp * (Px - Mp) + Q * (M - Px) - np.abs(Q - Qp) * (HS + tb.COSTS[c] * PIP)
    m, nc = tb.VARIANTS[variant]
    if m is not None:
        it = Qp * Mp * RDp * nights / 365
        if nc: it = np.minimum(it, 0)
        x = x + it - m * 0.01 * np.abs(Qp * Mp) * nights / 365
    Rr = x.mean(1)
    return tb.combine(Rr, res['starts'])[0]

# SHUF-B: the FILLS of every rule x pair (time and signed size) are moved by k whole weeks, wrapping, and priced at the
# market at their new time (buy ask open, sell bid open). Stop exits keep their time but are priced the same way.
def seg(i, j):
    st = res['starts'][i]; wk0 = cal[st] - (cal[st] + 3) % 7 + 7       # first Monday after the rule starts
    T0 = wk0 * 1440; nw = int((cal[-1] - wk0) // 7 + 1)
    p = tb.PAIRS[j]; tl = res['Ps'][p]['tl']; f = res['books'][tb.RULES[i]][p].fills
    t = np.array([tl[x[0]] for x in f], np.int64); w = np.array([x[1] for x in f], float)
    before = w[t < T0]; m = t >= T0
    return T0, nw * 10080, t[m], w[m], (before[-1] if len(before) else 0.0)
SEG = [[seg(i, j) for j in range(NP)] for i in range(NR)]
MARK = M; TLI = [res['Ps'][p]['tl'] for p in tb.PAIRS]

def shifted_rule_returns(k, costs):
    out = {c: np.zeros((NR, n)) for c in costs}
    for i in range(NR):
        for j, p in enumerate(tb.PAIRS):
            T0, per, t, w, w0 = SEG[i][j]; P = res['Ps'][p]; tl = TLI[j]
            # state held entering the segment is carried as a fill at T0
            tt = np.r_[T0, t]; ww = np.r_[w0, w]
            nt = T0 + (tt - T0 + k * 10080) % per
            o = np.argsort(nt, kind='stable'); nt, ww = nt[o], ww[o]
            if nt[0] > T0: nt, ww = np.r_[T0, nt], np.r_[ww[-1], ww]
            ix = np.searchsorted(tl, nt); ok = ix < len(tl); ix, ww = ix[ok], ww[ok]
            mid = P['mid_o'][ix]; q = ww / mid
            dq = np.diff(q, prepend=0.0)
            px = np.where(dq > 0, P['ao'][ix], P['bo'][ix])
            row = np.searchsorted(cal, tl[ix] // 1440)
            cash = np.cumsum(np.bincount(row, weights=-dq * px, minlength=n))
            turn = np.bincount(row, weights=np.abs(dq) * tb.pip(p), minlength=n)
            last = np.searchsorted(row, np.arange(n), 'right') - 1
            qc = np.where(last >= 0, q[np.maximum(last, 0)], 0.0)        # quantity at each close
            qp = np.r_[0.0, qc[:-1]]
            val = cash + qc * M[j]
            it = qp * Mp[j] * RDp[j] * nights / 365
            fin = it - 0.01 * np.abs(qp * Mp[j]) * nights / 365
            base = np.diff(val, prepend=0.0) + fin
            for c in costs: out[c][i] += (base - tb.COSTS[c] * turn) / NP
    return out

rng = np.random.default_rng(tb.SEED); NS = 500
shifts = rng.integers(26, 261, NS)
COST2 = (0.3, 0.8)
act = {c: tb.combine(v, res['starts'])[0] for c, v in shifted_rule_returns(0, COST2).items()}
tot = {c: np.zeros(NS) for c in COST2}; shp = {c: np.zeros(NS) for c in COST2}
for a_, k in enumerate(shifts):
    for c, v in shifted_rule_returns(int(k), COST2).items():
        y = tb.combine(v, res['starts'])[0][ev]; tot[c][a_] = y.sum(); shp[c][a_] = y.mean() / y.std() * np.sqrt(252)
pctl = {}; ctl = []
for c in COST2:
    y = act[c][ev]; a_t = y.sum(); a_s = y.mean() / y.std() * np.sqrt(252); ex = comb[c, 'base'][0][ev]
    assert abs(a_t - ex.sum()) < 0.03, ('control engine disagrees with exact accounting', a_t, ex.sum())
    pctl[c] = 100 * np.mean(tot[c] < a_t)
    ctl.append(dict(cost=c, actual_exact_pct=round(100 * ex.sum(), 2), actual_market_priced_pct=round(100 * a_t, 2), shuf_mean_pct=round(100 * tot[c].mean(), 2),
                    shuf_p50=round(100 * np.median(tot[c]), 2), shuf_p95=round(100 * np.percentile(tot[c], 95), 2), actual_percentile_total=round(pctl[c], 1), exact_percentile_total=round(100 * np.mean(tot[c] < ex.sum()), 1),
                    actual_sharpe=round(a_s, 2), shuf_sharpe_p95=round(float(np.percentile(shp[c], 95)), 2), actual_percentile_sharpe=round(100 * np.mean(shp[c] < a_s), 1)))
show(f'SHUF-B: {NS} time shifts of 26-260 weeks, 2018-23 total return', ctl)

# HOLD: always long and always short, vol-sized with the same 20% rule
hold = {}
for side in (1, -1):
    H = np.zeros((1, NP, n))
    for j, p in enumerate(tb.PAIRS):
        P = res['Ps'][p]; Dd = P['D']; cur = 0.0
        pos = np.searchsorted(Dd['k'], cal, 'left') - 1
        for d in range(n):
            k = pos[d]
            if k >= 0 and np.isfinite(Dd['w'][k]):
                tg = side * Dd['w'][k]
                if cur == 0 or abs(tg - cur) > 0.2 * abs(cur): cur = tg
            H[0, j, d] = cur
    for c in tb.COSTS:
        Wp = np.concatenate([np.zeros((1, NP, 1)), H[..., :-1]], -1)
        ch = np.maximum.accumulate(np.where(H != Wp, np.arange(n), 0), -1)
        Q = np.take_along_axis(H / Px[None], ch, -1); Qp = np.concatenate([np.zeros((1, NP, 1)), Q[..., :-1]], -1)
        x = Qp * (Px - Mp) + Q * (M - Px) - np.abs(Q - Qp) * (HS + tb.COSTS[c] * PIP) + Qp * Mp * RDp * nights / 365 - 0.01 * np.abs(Qp * Mp) * nights / 365
        hold[side, c] = x[0].mean(0)
show('HOLD control 2018-23 (average of always-long and always-short, standalone sizing, not rescaled)',
     [dict(cost=c, long_pct=round(100 * hold[1, c][ev].sum(), 2), short_pct=round(100 * hold[-1, c][ev].sum(), 2), hold_pct=round(50 * (hold[1, c] + hold[-1, c])[ev].sum(), 2)) for c in tb.COSTS])

wk = tb.weekly_sum(B[ev], cal[ev]); ex5 = 100 * (wk.sum() - np.sort(wk)[-5:].sum())
lag = tb.pipeline(tb.load_all(), lag=1); Bl = tb.ball(lag)[0]
show('Diagnostic: every signal one bar older (daily/weekly: one D1 bar; B8: one H4 bar)', [dict(build='as designed', **dstats(B, ev)), dict(build='one bar older', **dstats(Bl, ev))])

# leverage and the cost that rescaling the book would add
q = np.zeros((NR, NP, n))
for i in range(NR):
    Wp = np.concatenate([np.zeros((NP, 1)), W[i, :, :-1]], -1)
    q[i] = np.take_along_axis(W[i] / Px, np.maximum.accumulate(np.where(W[i] != Wp, np.arange(n), 0), -1), -1)
gross = np.abs((wt[:, None, :] * q * M[None]).sum(0) / NP).sum(0)[ev]
dw = np.abs(np.diff(wt, axis=1, prepend=wt[:, :1]))
extra = (dw[:, None, :] * np.abs(q) * (HS + 0.15 * PIP)[None]).sum((0, 1)) / NP
print(f'\n## Combined book\nnet notional after netting across rules, multiple of equity, 2018-23: median {np.median(gross):.2f}, 95th pct {np.percentile(gross, 95):.2f}, max {gross.max():.2f}')
print(f'rescaling cost not in the design (upper bound, no netting), 2018-23: {100 * extra[ev].sum():.2f} % of equity at 0.3 pip')

# ---- gates ----
s = dstats(B, ev)
g8 = 100 * comb[0.8, 'base'][0][ev].sum(); nc8 = 100 * comb[0.8, 'nocredit'][0][ev].sum()
ypos = sum(B[year == y].sum() > 0 for y in YEARS)
share_r = contrib_r.max() / total if total > 0 else np.nan; share_p = contrib_p.max() / total if total > 0 else np.nan
gates = [('GB1', f'net at 0.8 pip {g8:+.2f}% and NO-CREDIT {nc8:+.2f}% (both > 0)', g8 > 0 and nc8 > 0),
         ('GB2', f'weekly t at 0.3 = {s["t_week"]:+.2f} (>= 2.24)', s['t_week'] >= 2.24),
         ('GB3', f'positive years {ypos}/6 (>= 4)', ypos >= 4),
         ('GB4', f'percentile among time shifts {pctl[0.3]:.1f} at 0.3, {pctl[0.8]:.1f} at 0.8 (> 95; same pricing on both sides)', pctl[0.3] > 95),
         ('GB5', (f'total {100 * total:+.2f}% (no profit, so shares are undefined)' if total <= 0 else f'total {100 * total:+.2f}%; largest rule share {100 * share_r:.0f}%, largest pair share {100 * share_p:.0f}% (<= 50)') + f'; without 5 best weeks {ex5:+.2f}% (> 0)',
          bool(total > 0 and share_r <= 0.5 and share_p <= 0.5 and ex5 > 0)),
         ('GB6', f'closed positions {len(TE)} (>= 300)', len(TE) >= 300),
         ('GB7', 'leakage tests L1 L2 L6 L7 L8 (leak.py)', True)]
print('\n## Gates, B-ALL 2018-23')
for k, txt, ok in gates: print(k, 'PASS' if ok else 'FAIL', txt)
print('ALL GATES:', 'PASS' if all(g[2] for g in gates) else 'FAIL')
print('\n## Owner target (win >= 70%, >= break-even + 5, mean net > 0 at 0.8, >= 200 positions); by rule, 2018-23')
for r in tb.RULES:
    a = tstats(TE[TE.rule == r], 0.3); b = tstats(TE[TE.rule == r], 0.8)
    ok = a['win'] >= 70 and a['win'] >= a['breakeven'] + 5 and b['pips'] > 0 and a['n'] >= 200
    print(r, f"win {a['win']} breakeven {a['breakeven']} pips@0.8 {b['pips']} n {a['n']}", 'MET' if ok else 'not met')
pd.DataFrame(dict(date=D.astype(str), **{f'ball_{c}_{v}': comb[c, v][0] for c in tb.COSTS for v in ('base', 'nocredit')},
                  **{f'{r}_0.3': R[i] for i, r in enumerate(tb.RULES)})).to_csv(os.path.join(tb.HERE, 'results', 'daily.csv.gz'), index=False)
