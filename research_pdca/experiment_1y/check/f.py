from mine import *
for ts in ['2022-11-16 22:30','2022-12-22 15:55','2022-12-26 17:55','2022-04-10 21:10']:
    n='H1>M5'; x=run(n,'ask',0.0); d=entries(n); y=run(n,'bid',0.0)
    k=int(np.flatnonzero(d.time==pd.Timestamp(ts))[0]); r=d.iloc[k]; s=x.s[k]
    ds=x.ds[k]*P; dt=x.dt[k]*P
    print(ts,r.side,"entry",r.entry,"stop",round(r.entry-s*ds,3),"tgt",round(r.entry+s*dt,3),"strict",x.kind[k],round(x.net[k],1),"bid",y.kind[k])
    i=x.i[k]; j=min(x.x[k],NEV)
    cols=['t','BidOpen','BidHigh','BidLow','BidClose','AskOpen','AskHigh','AskLow','AskClose']
    print(M.loc[i:i,cols].to_string(index=False,header=False)); print(M.loc[j-1:j+1,cols].to_string(index=False,header=False))
