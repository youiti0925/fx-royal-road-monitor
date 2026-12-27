"""Match the blind trade list against the reference tables (opened only after the blind list was written)."""
import pandas as pd, numpy as np, os
B = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
def ref():
    out = []
    for y, p in ((1, 'P1'), (2, 'P2')):
        t = pd.read_csv(f'{B}/zone_year2/tables/trades_y{y}.csv')
        t = t[(t.row == 'E2 push s786') & (t.exit == 'fixed') & (t.cost == 0.4)]
        out.append(pd.DataFrame(dict(period=p, time=t.time, side=t.side, frame=t.ladder.str[:2], raw=t.value)))
    t = pd.read_csv(f'{B}/confirm_2024/tables/trades.csv')
    t = t[t.row == 'main']
    a = t[t.reading.str.startswith('main')]; b = t[t.reading.str.startswith('ref')]
    x = a[['time', 's', 'htf', 'pips', 'close', 'stop', 'target', 'wstart', 'wtop']].merge(
        b[['time', 's', 'htf', 'pips']].rename(columns={'pips': 'raw'}), on=['time', 's', 'htf'], how='left')
    x = x.rename(columns={'s': 'side', 'htf': 'frame', 'pips': 'main'}); x['period'] = 'P3'
    out.append(x)
    r = pd.concat(out, ignore_index=True)
    r['time'] = pd.to_datetime(r.time, utc=True)
    return r
def match(mine, r):
    mine = mine.reset_index(drop=True)
    s = np.where(mine.side == 'buy', 1, -1)
    et = pd.to_datetime(mine.entry_time, utc=True)
    pairs = sorted((abs((et[i] - r.time[j]).total_seconds()), i, j)
                   for i in mine.index for j in r.index[r.side == s[i]]
                   if abs((et[i] - r.time[j]).total_seconds()) <= 900)
    mi, mj, res = set(), set(), []
    for dt, i, j in pairs:
        if i not in mi and j not in mj:
            mi.add(i); mj.add(j); res.append((i, j))
    return res
def report(mine, r, label=''):
    pr = match(mine, r)
    s = []
    for p in ('P1', 'P2', 'P3'):
        nm, nr = (mine.period == p).sum(), (r.period == p).sum()
        k = sum(r.period[j] == p for _, j in pr)
        s.append(f'{p} ref {nr} mine {nm} matched {k} missing {nr-k} extra {nm-k}')
    print(label, ' | '.join(s), '| all', len(pr), '/', len(r))
    return pr
if __name__ == '__main__':
    mine = pd.read_csv(f'{B}/repro_blind/tables/trades_blind.csv'); r = ref()
    pr = report(mine, r)
    et = pd.to_datetime(mine.entry_time, utc=True)
    print('offset min', pd.Series([(et[i]-r.time[j]).total_seconds()/60 for i,j in pr]).value_counts().to_dict())
    mm = {j: i for i, j in pr}; rows = []
    for j in r.index:
        i = mm.get(j)
        rows.append(dict(period=r.period[j], ref_time=r.time[j], ref_side=r.side[j], ref_frame=r.frame[j],
            ref_raw=r.raw[j], ref_main=r['main'][j], status='matched' if i is not None else 'missing',
            my_time=None if i is None else et[i], my_raw=None if i is None else mine.pips_raw[i],
            my_main=None if i is None else mine.pips_main[i], my_frame=None if i is None else mine.frame[i]))
    used = set(mm.values())
    for i in mine.index:
        if i not in used:
            rows.append(dict(period=mine.period[i], status='extra', my_time=et[i], my_raw=mine.pips_raw[i],
                             my_main=mine.pips_main[i], my_frame=mine.frame[i]))
    c = pd.DataFrame(rows); c.to_csv(f'{B}/repro_blind/tables/compare.csv', index=False)
    for p, g in c.groupby('period'):
        for st, h in g.groupby('status'):
            print(p, st, len(h), 'ref_raw', round(h.ref_raw.sum(),1), 'ref_main', round(h.ref_main.sum(),1),
                  'my_raw', round(h.my_raw.astype(float).sum(),1), 'my_main', round(h.my_main.astype(float).sum(),1))
    m = c[c.status=='matched']
    print('matched pips equal(raw, 1pip):', int((abs(m.ref_raw-m.my_raw.astype(float))<1).sum()), 'of', len(m), 'frame same', int((m.ref_frame==m.my_frame).sum()))
