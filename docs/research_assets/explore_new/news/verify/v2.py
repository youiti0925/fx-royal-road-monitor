import json,itertools,time
import numpy as np, pandas as pd
from v import *
T0=time.time()
d=load(); m=prep(d); ev=events(); idx={int(x):i for i,x in enumerate(m.ts)}
E=pd.read_pickle("E.pkl"); res=pd.read_pickle("res.pkl"); trades=pd.read_pickle("trades.pkl")
# (1) data-rule: full file vs truncated -> identical trades? and max exit index time
mx=max(int(t.exit_i.max()) for t in trades.values()); print("latest exit bar",d.t[mx],"last bar",d.t.iloc[-1])
# (3) prefix test: recompute ATR and reaction with data truncated at bar e (inclusive)
bad=0
for r in E.itertuples():
    if not r.ok: continue
    dd=d.iloc[:r.e+1].reset_index(drop=True); mm=prep(dd)
    re=(mm.c[r.e]-mm.o[r.e])/mm.atr[r.e-1]
    if re!=r.re or mm.atr[r.e-1]!=m.atr[r.e-1]: bad+=1
print("prefix mismatches (signal, ATR):",bad)
# also: full file (with later data) gives same signals -> shows nothing depends on future
df=load("2099-01-01T00:00:00Z"); mf=prep(df); print("full-file ATR identical on prefix:",np.array_equal(mf.atr[:m.n],m.atr,equal_nan=True))
# trade recomputed on data truncated at exit bar+0
bad=0
for key,t in trades.items():
    for x in t.itertuples():
        dd=d.iloc[:x.exit_i+2].reset_index(drop=True); mm=prep(dd)   # need i+1 to know week/day boundary
        y=sim(mm,x.k,x.s,key[3])
        if abs(y["pips"]-x.pips)>1e-9: bad+=1
print("trade prefix mismatches:",bad)
# exit reasons
for key in [("CPI","REV",1.5,"H4"),("CPI","REV",1.0,"H4"),("FOMC","CONT",1.0,"H4"),("FOMC","CONT",1.0,"NY17"),("NFP","REV",0.5,"TS15"),("NFP","CONT",0.5,"H4"),("ECB","REV",0.5,"H4")]:
    t=trades[key]; print(key,"n",len(t),t.why.value_counts().to_dict(),"R:",np.round(sorted(t.R.to_numpy()),2).tolist())
    R=t.R.to_numpy(); print("   leave-best-out mean R",round((R.sum()-R.max())/(len(R)-1),3),"leave-2-best",round((R.sum()-np.sort(R)[-2:].sum())/(len(R)-2),3),"median",round(np.median(R),3), "stop dist pips med",round(t.rp.median(),1))
allt=pd.concat([t.assign(ex=k[3],fam=k[0],rule=k[1],X=k[2]) for k,t in trades.items()])
u=allt[allt.X==0.5]
print("stop-out share by exit (X=0.5 all fams):"); print(u.groupby("ex").why.value_counts(normalize=True).round(2).unstack().to_string())
print("stop distance pips (2ATR) median:",u[u.ex=="H4"].rp.median()," event bar range median 41")
# (5) sign-flip null: per event choose CONT or REV result at random
def signflip(f,X,ex):
    a=trades[(f,"CONT",X,ex)].sort_values("k"); b=trades[(f,"REV",X,ex)].sort_values("k")
    assert (a.k.values==b.k.values).all()
    A=a.R.to_numpy(); B=b.R.to_numpy(); n=len(A)
    if n<=16:
        bits=np.array(list(itertools.product([0,1],repeat=n)))
    else: bits=np.random.default_rng(1).integers(0,2,(20000,n))
    mR=np.where(bits==1,A,B).mean(1)
    pc=lambda v:((mR<v-1e-12).mean()+0.5*(np.abs(mR-v)<=1e-12).mean())*100
    return pc(A.mean()),pc(B.mean()),mR.std()
rows=[]
for f in ["NFP","CPI","FOMC","ECB"]:
    for X in [0.5,1.0,1.5]:
        for ex in EXITS:
            pa,pb,sd=signflip(f,X,ex); rows.append((f,X,ex,len(trades[(f,"CONT",X,ex)]),round(pa,1),round(pb,1),round(sd,3)))
sf=pd.DataFrame(rows,columns=["fam","X","ex","n","pct_CONT","pct_REV","null_sd"]); print(sf.to_string())
allp=np.r_[sf.pct_CONT,sf.pct_REV]; print("signflip: >97.5:",(allp>97.5).sum(),"<2.5:",(allp<2.5).sum(),">95:",(allp>95).sum(),"<5:",(allp<5).sum())
sf.to_pickle("sf.pkl")
# (5b) my own matched control (hour-of-entry & side, exclude event bars), 1000 seeds
evbars=set(E.e)|{idx[int(x.timestamp())] for x in ev.bar if int(x.timestamp()) in idx}
pool={}
for k in range(1,m.n-1):
    if k in evbars or not eligible(m,k): continue
    for s in (1,-1):
        for ex in EXITS:
            y=sim(m,k,s,ex); pool.setdefault((ex,s,y["hour"]),[]).append((y["R"],y["pips"]))
pool={k:np.array(v) for k,v in pool.items()}
print("pool built",time.time()-T0, "pool sizes",min(len(v) for v in pool.values()),max(len(v) for v in pool.values()))
rng=np.random.default_rng(99); out=[]
for key,t in trades.items():
    cols=[]
    for x in t.itertuples():
        p=pool[(key[3],x.s,x.hour)]; cols.append(p[rng.integers(0,len(p),1000),0])
    C=np.stack(cols,1); mR=C.mean(1); v=t.R.mean()
    out.append(dict(fam=key[0],rule=key[1],X=key[2],ex=key[3],n=len(t),R=v,ctlR=mR.mean(),ctl_sd=mR.std(),pct=((mR<v).mean())*100,
        real_sd_of_mean=t.R.std(ddof=1)/np.sqrt(len(t)) if len(t)>1 else np.nan, ctl_trade_sd=C.std(), real_trade_sd=t.R.std(ddof=1)))
ct=pd.DataFrame(out); ct=ct.merge(res[["fam","rule","X","ex","op_pct"]])
print(ct.round(3).to_string())
print("max |pct-op_pct|",(ct.pct-ct.op_pct).abs().max())
print("mine: >97.5:",(ct.pct>97.5).sum(),"<2.5:",(ct.pct<2.5).sum(),"; outside 10-90:",((ct.pct>90)|(ct.pct<10)).sum(),"of 96 (nominal 19.2)")
print("avg control per-trade sd",ct.ctl_trade_sd.mean(),"avg real per-trade sd",ct.real_trade_sd.mean())
ct.to_pickle("ct.pkl")
print("rt",time.time()-T0)
