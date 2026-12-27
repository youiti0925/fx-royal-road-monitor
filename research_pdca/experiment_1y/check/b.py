from mine import *
V=[("S0 ask/bid, entry at signal-bar close quote, gap fills",dict(noentry_shift=True,cost=0.0)),
   ("S1 ask/bid, next 1m open, gap fills, levels fixed",dict(cost=0.0)),
   ("S1b same, levels re-based on fill",dict(cost=0.0,rebase=True)),
   ("S2 S1 + 0.6 pip extra (slip/commission)",dict(cost=0.6)),
   ("S3 S1 + target needs +0.3 pip through",dict(cost=0.0,through=0.3)),
   ("S4 S1 + 0.6 extra + 0.5 through",dict(cost=0.6,through=0.5))]
for n in CFG:
    print("==",n)
    for nm,kw in V:
        c=kw.pop('cost'); x=run(n,'ask',c,**kw); kw['cost']=c
        print(f"  {nm}: {summ(x)}")
    d=entries(n); x=run(n,'ask',0.0)
    g=[]
    for r in x.itertuples():
        if r.x<NEV:
            sl=T[r.i:r.x+1]
            if len(sl)>1 and np.diff(sl).max()>np.timedelta64(12,'h'): g.append((str(r.time),r.side,r.kind,round(r.net,1),round(r.ds,1)))
    print("  held over weekend:",g)
