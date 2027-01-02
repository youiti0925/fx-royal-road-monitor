import json,pandas as pd,numpy as np
d=pd.read_csv('/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv');d=d[d.t_utc<'2025-07-01']
t=pd.to_datetime(d.t_utc,utc=True);d.index=t
R=json.load(open('res.json'))['cells']
L=d.index.tz_convert('Europe/London')
for nm,a,b,s in (("W1",7,11,-1),("W4",16,21,1)):
    out=[]
    for day,g in d.groupby(L.date):
        h=g.index.tz_convert('Europe/London').hour
        if a not in h or b not in h or day.weekday()>4: continue
        i=d.index.get_loc(g.index[h==a][0]); j=d.index.get_loc(g.index[h==b][0])
        sp=lambda k: (2.5 if d.index[k].tz_convert('America/New_York').hour==17 else 0.6 if 7<=d.index[k].hour<20 else 1.0)*1e-4
        o=d.open.values
        e=o[i]+sp(i)+2e-5 if s==1 else o[i]-2e-5
        px=None
        for k in range(i,j+1):
            ask=0 if s==1 else sp(k)
            st=e-s*40e-4
            if k>i and s*(o[k]+ask-st)<=0: px=o[k]+ask-s*5e-5;break
            if k==j: px=o[k]+ask;break
            if (d.low.values[k]<=st if s==1 else d.high.values[k]+ask>=st): px=st-s*5e-5;break
        out.append(s*(px-e)/1e-4)
    print(nm,len(out),np.mean(out),R[nm+'|base|all']['n'],R[nm+'|base|all']['pips'])
