"""python -B checks.py <scratch dir with sets.pkl> : added AFTER results: T1 concentration, long/short, overlap."""
import sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd, rules as R
sets = pd.read_pickle(sys.argv[1] + "/sets.pkl")
a, b = sets["T1a"], sets["T1c"]
for y in (1, 2):
    t1 = a[a.year == y].time.values; t2 = b[b.year == y].time.values
    print("T1a entries with a T1c entry within 24h, y", y, sum((np.abs(t2 - t) <= np.timedelta64(24, "h")).any() for t in t1), "of", len(t1))
for n in ('T1a','T1c','T1b'):
    d=sets[n].copy(); d['p']=d.pips0-.5; d['days']=(d.exit_time-d.time).dt.total_seconds()/86400
    d['sd']=(d.px-d.stop)/.01; d['td']=(d.tg-d.px)/.01
    print(n)
    for y,z in d.groupby('year'):
        sp=z.sort_values('p'); print(' y',y,'wo best3',round(sp.p[:-3].sum()),'best3',sp.p[-3:].round().tolist(),'worst3',sp.p[:3].round().tolist(),
          'long',(z.s==1).sum(),round(z[z.s==1].p.sum()),'short',(z.s==-1).sum(),round(z[z.s==-1].p.sum()),'hold med/max d',round(z.days.median(),2),round(z.days.max(),1),'sd max',round(z.sd.max()))
        ov=max(((z.time<=t)&(z.exit_time>t)).sum() for t in z.time); print('  max open at once',ov)
    print(d.sort_values('p')[['time','s','sd','td','p','days','exit_time']].iloc[list(range(3))+list(range(-5,0))].to_string(index=False))
