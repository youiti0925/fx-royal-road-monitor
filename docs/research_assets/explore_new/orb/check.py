import pandas as pd,numpy as np
d=pd.read_csv("/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv",parse_dates=["t_utc"])
d=d[d.t_utc<pd.Timestamp("2025-07-01",tz="UTC")].reset_index(drop=True)
ev=pd.read_csv("/home/user/fx-royal-road-monitor/owner_inputs/history_events_long.csv",parse_dates=["ts_utc"])
quiet_bad=set(ev[ev.ts_utc.dt.hour<16].ts_utc.dt.date)
d["date"]=d.t_utc.dt.date
daily=d[d.t_utc.dt.dayofweek<5].groupby("date").close.last()
out=[]
for date,g in d.groupby("date"):
    a=g[g.t_utc.dt.hour<7]
    if len(a)!=7: continue
    hi,lo=a.high.max(),a.low.min()
    g=g.set_index(g.t_utc.dt.hour)
    for h in range(7,12):
        if h not in g.index: continue
        cl=g.close[h]
        s=1 if cl>hi else -1 if cl<lo else 0
        if not s: continue
        prev=daily[[x<date for x in daily.index]].iloc[-2:]
        if len(prev)<2 or np.sign(round(prev.iloc[1]-prev.iloc[0],6))!=s or date in quiet_bad: break
        e=g.loc[h+1]; mid=(hi+lo)/2
        entry=e.open+(0.8e-4 if s==1 else -0.2e-4); risk=s*(entry-mid); tgt=entry+s*risk; px=None
        for hh in range(h+1,16):
            if hh not in g.index: continue
            r=g.loc[hh]; ask=0 if s==1 else 0.6e-4
            O,H,L,C=r.open+ask,r.high+ask,r.low+ask,r.close+ask
            if hh>h+1 and s*(O-mid)<=0: px=O-s*0.5e-4;break
            if (L if s==1 else H)*s<=mid*s: px=mid-s*0.5e-4;break
            if (H if s==1 else L)*s>=tgt*s: px=tgt;break
            px_c=C
        if px is None: px=px_c
        out.append((date,s,s*(px-entry)/1e-4,s*(px-entry)/risk))
        break
o=pd.DataFrame(out,columns=["d","s","p","R"]); print(len(o),o.p.mean(),o.R.mean(),(o.p>0).mean())
