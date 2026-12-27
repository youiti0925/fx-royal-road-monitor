from mine import *
print("rows",len(M),M.t.min(),M.t.max())
for n in CFG:
    for c in (0.4,1.0):
        print("REPL",n,c,summ(run(n,'bid',c)))
# list exits
for n,tf in (('big','M15'),('H1>M5','M5')):
    d=entries(n); res=[]
    for r in d.itertuples():
        s=1 if r.side=='long' else -1
        res.append(trade(tf,np.datetime64(r.time,'ns'),s,r.entry,s*(r.entry-r.stop),s*(r.target-r.entry),None,'bid')[2])
    print("LIST",n,len(d),pd.Series(res).value_counts().to_dict())
# spread
sp=(M.AskClose-M.BidClose)/P; so=(M.AskOpen-M.BidOpen)/P
w=M.t>=START
for nm,v in (('close',sp[w]),('open',so[w])):
    print("spread",nm,v.quantile([0,.01,.1,.5,.9,.99,.999,1]).round(2).tolist(),"<=0 share",round((v<=0).mean(),4))
hr=sp[w].groupby(M.t[w].dt.hour).median(); print("median spread by UTC hour",hr.round(2).to_dict())
for k in ('High','Low'):
    v=(M['Ask'+k]-M['Bid'+k])[w]/P; print("ask-bid",k,v.quantile([.01,.5,.99]).round(2).tolist(),"neg",(v<0).mean().round(4))
o=((M.BidOpen-M.BidClose.shift())/P)[w].abs(); print("open-prevclose abs pips q",o.quantile([.5,.99,.999,1]).round(1).tolist())
for n in CFG:
    d=entries(n); i=np.searchsorted(T,d.time.values.astype('datetime64[ns]'))
    s=sp.values[i-1]; lag=(T[i]-d.time.values).astype('timedelta64[s]').astype(int)
    ds=(d.entry-d.stop).abs()/P; dt=(d.target-d.entry).abs()/P
    print(n,"spread at signal q",np.quantile(s,[0,.5,.9,1]).round(2),"next-open lag s max",lag.max(),"close-match max pips",round(float(np.abs(d.entry.values-B['Close'][i-1]).max()/P),4),
     "list stop med",ds.median().round(1),"list tgt med",dt.median().round(1))
    x=run(n,'bid',0.0); print(n,"tgt pips q",x.dt.quantile([0,.25,.5,.75,1]).round(1).tolist(),"stop q",x.ds.quantile([0,.5,1]).round(1).tolist(),"tgt<=0.4:",int((x.dt<=0.4).sum()),"tgt<=1.0:",int((x.dt<=1).sum()),"tgt<=2:",int((x.dt<=2).sum()))
