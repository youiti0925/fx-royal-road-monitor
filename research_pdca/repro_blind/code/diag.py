"""Why does each unmatched reference trade differ? Looks at my visits/signals around it."""
import pandas as pd, numpy as np
import blind, compare
d = blind.load(); m = blind.m15_bars(d)
vis = blind.signals(m, blind.OPT); kept = blind.dedupe(vis, blind.OPT)
ids = {id(v) for v in kept}
r = compare.ref(); mine = pd.read_csv(f'{compare.B}/repro_blind/tables/trades_blind.csv')
pr = compare.match(mine, r); mj = {j for _, j in pr}
end = m.end; why = {}
for j in r.index:
    if j in mj: continue
    t = r.time[j]; s = r.side[j]
    cands = [v for v in vis if v['side'] == s and v['sig'] and abs((end.iat[v['sig']['i']] - t).total_seconds()) <= 900]
    if cands:
        k = 'I had the signal, removed by my overlap rule'
    else:
        live = [v for v in vis if v['side'] == s and end.iat[v['touch_i']] - pd.Timedelta('15min') <= t <= end.iat[v['close_i']]]
        if not live: k = 'I had no open visit at that time'
        elif all(v['done'] for v in live): k = 'my open visit had already used its one signal'
        else: k = 'my open visit, no signal there'
    why.setdefault((r.period[j], k), []).append(j)
for k, v in sorted(why.items()): print(k, len(v))
x = r[r.period == 'P3']
for k, v in sorted(why.items()):
    if k[0] != 'P3': continue
    print(k)
    for j in v[:5]:
        t = r.time[j]; s = r.side[j]
        print('  REF', t, s, r.frame[j], 'start', r.wstart[j], 'top', r.wtop[j], 'stop', r.stop[j])
        for u in vis:
            if u['side'] == s and end.iat[u['touch_i']] - pd.Timedelta('2D') <= t <= end.iat[u['close_i']] + pd.Timedelta('1D'):
                print('     mine', u['frame'], 'w', round(abs(u['start']),3), round(abs(u['end']),3), 'hi@', m.t.iat[u['end_i']].strftime('%m-%d %H:%M'),
                      'touch', m.t.iat[u['touch_i']].strftime('%m-%d %H:%M'), 'close', m.t.iat[u['close_i']].strftime('%m-%d %H:%M'), u['why'],
                      'sig', end.iat[u['sig']['i']].strftime('%m-%d %H:%M') if u['sig'] else None, 'kept', id(u) in ids)
