import pandas as pd, numpy as np, compare
r = compare.ref()
t = pd.read_csv(f'{compare.B}/repro_blind/tables/trades_fitted_after_compare.csv'); pr = compare.match(t, r)
rows = []
for i, j in pr:
    rows.append(dict(p=r.period[j], time=r.time[j], frame=r.frame[j], myframe=t.frame[i], ref_raw=r.raw[j], my_raw=t.pips_raw[i],
        ref_main=r['main'][j], my_main=t.pips_main[i], ref_stop=r.stop[j], my_stop=t.stop[i], ref_tg=r.target[j], my_tg=t.target[i],
        ref_w=(r.wstart[j], r.wtop[j]), my_w=(t.wave_start[i], t.wave_end[i])))
c = pd.DataFrame(rows); c['d'] = c.my_raw - c.ref_raw
for p, g in c.groupby('p'):
    print(p, 'matched', len(g), 'ref raw', round(g.ref_raw.sum(),1), 'mine', round(g.my_raw.sum(),1), '| equal within 1 pip', int((g.d.abs()<1).sum()), 'differ', int((g.d.abs()>=1).sum()))
g = c[c.p=='P3']
print('P3 stop equal', int((abs(g.ref_stop-g.my_stop)<0.005).sum()), 'target equal', int((abs(g.ref_tg-g.my_tg)<0.005).sum()), 'of', len(g))
print(c[c.d.abs()>=1][['p','time','frame','myframe','ref_raw','my_raw','ref_stop','my_stop','ref_tg','my_tg','ref_w','my_w']].to_string(index=False))
mj={j for _,j in pr}; mi={i for i,_ in pr}
print('missing'); print(r[[j not in mj for j in r.index]][['period','time','side','frame','raw','main']].to_string(index=False))
print('extra'); print(t[[i not in mi for i in t.index]][['period','entry_time','side','frame','pips_raw','pips_main','wave_start','wave_end']].to_string(index=False))
