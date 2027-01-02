from mine import *
for n in CFG:
    x=run(n,'bid',0.4); y=run(n,'ask',0.0); d=entries(n)
    l=np.sort(x.net[x.net<=0].values)
    print("==",n,"losses",len(l),l.round(1).tolist())
    w=x.net[x.net>0]; print(" mean win",round(w.mean(),1),"median win",round(w.median(),1),"mean loss",round(l.mean(),1),"wins to repay worst",round(-l[0]/w.mean(),1))
    print(" total",round(x.net.sum(),1),"2 worst doubled",round(x.net.sum()+l[:2].sum(),1),"strict:",round(y.net.sum()+np.sort(y.net.values)[:2].sum(),1),
      "max stop dist",round(x.ds.max(),1),"two max-stops lost",round(x.net.sum()-2*x.ds.max(),1))
    for g in (100,300,500): print(f"  one extra loss of {g} pips -> total {x.net.sum()-g:+.0f}")
    diff=pd.DataFrame(dict(time=x.time,side=x.side,bid=x.net.round(1),strict=y.net.round(1),kb=x.kind,ks=y.kind,dt=x.dt.round(1),ds=x.ds.round(1)))
    print(diff[(diff.bid-diff.strict).abs()>3].to_string(index=False))
    # concurrency and intraday exposure
    ev=[(T[r.i],1) for r in x.itertuples()]+[(T[min(r.x,len(T)-1)],-1) for r in x.itertuples()]
    c=mx=0
    for t,k in sorted(ev): c+=k; mx=max(mx,c)
    hold=[(T[min(r.x,len(T)-1)]-T[r.i]).astype('timedelta64[m]').astype(int) for r in x.itertuples()]
    print(" max concurrent",mx,"hold min median/max",int(np.median(hold)),max(hold))
# largest 1-min / 5-min adverse moves and weekend gaps in window
w=M.t>=START
r5=M[w].set_index('t').resample('5min').agg({'BidHigh':'max','BidLow':'min'}).dropna()
rg=((r5.BidHigh-r5.BidLow)/P).sort_values(ascending=False)
print("largest 5m ranges",[(str(a),round(b)) for a,b in rg.head(6).items()])
gap=M[w][M[w].t.diff()>pd.Timedelta('12h')]
g=((M.BidOpen-M.BidClose.shift())/P).loc[gap.index].abs()
print("weekend gaps abs pips q50/q90/max",g.quantile([.5,.9,1]).round(1).tolist())
