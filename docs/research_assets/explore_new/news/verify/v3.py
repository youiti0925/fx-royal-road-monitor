import json,itertools,time
import numpy as np, pandas as pd
from v import *
d=load(); m=prep(d); ev=events(); idx={int(x):i for i,x in enumerate(m.ts)}
E=pd.read_pickle("E.pkl"); trades=pd.read_pickle("trades.pkl")
pd.set_option("display.width",250)
t=trades[("CPI","REV",1.5,"H4")].copy(); t["bar_e"]=[str(d.t[k]) for k in t.k]; t["atr_pips"]=t.rp/2
print(t[["bar_e","s","entry","px","pips","R","why","atr_pips","month"]].round(5).to_string())
# hand check one trade
x=t.iloc[t.R.argmax()]; k=int(x.k); print(d.iloc[k-1:k+6].to_string()); print("atr[k-1] pips",m.atr[k-1]/PIP,"spread e+1",m.sp[k+1]/PIP)
x=trades[("NFP","CONT",0.5,"H4")].iloc[0]; k=int(x.k); print(dict(x)); print(d.iloc[k-1:k+6].to_string()); print("atr[k-1] pips",m.atr[k-1]/PIP,"spread e+1",m.sp[k+1]/PIP)
# both stop and target reachable in same bar (TS15)
cnt=0;tot=0
for key,tt in trades.items():
    if key[3]!="TS15" or key[2]!=0.5: continue
    for x in tt.itertuples():
        i=x.exit_i; a=0 if x.s==1 else m.sp[i]; tot+=1
        stop=x.entry-x.s*x.rp*PIP; tgt=x.entry+x.s*x.rp*PIP
        hs=(m.l[i]+a<=stop) if x.s==1 else (m.h[i]+a>=stop); ht=(m.h[i]+a>=tgt) if x.s==1 else (m.l[i]+a<=tgt)
        cnt+=hs and ht
print("TS15 X=0.5 trades with both reachable in exit bar:",cnt,"of",tot)
# sensitivity A: no warm-up (include 2 early events) ; B: +1.5 pip extra cost per trade; C: reaction = close[e]-close[e-1]
def cells(m,E,extra=0.0,react="oc"):
    out={}
    for f in ["NFP","CPI","FOMC","ECB"]:
      for rule in ["CONT","REV"]:
        for X in [0.5,1.0,1.5]:
          for ex in EXITS:
            R=[];P=[]
            for r in E.itertuples():
                if r.fam!=f or not eligible(m,r.e): continue
                re=((m.c[r.e]-m.o[r.e]) if react=="oc" else (m.c[r.e]-m.c[r.e-1]))/m.atr[r.e-1]
                if abs(re)<X: continue
                y=sim(m,r.e,int(np.sign(re))*(1 if rule=="CONT" else -1),ex); R.append((y["pips"]-extra)/y["rp"]); P.append(y["pips"]-extra)
            out[(f,rule,X,ex)]=(len(R),np.mean(R),np.mean(P))
    return out
base=cells(m,E)
m2=prep(d,warm=15); A=cells(m2,E); B=cells(m,E,extra=1.5); C=cells(m,E,react="cc")
for key in [("CPI","REV",1.5,"H4"),("CPI","REV",1.0,"H4"),("FOMC","CONT",1.0,"H4"),("FOMC","CONT",1.0,"NY17"),("FOMC","CONT",0.5,"H4"),("NFP","REV",0.5,"TS15"),("NFP","CONT",0.5,"H4"),("ECB","REV",0.5,"H4"),("ECB","REV",1.0,"H12")]:
    print(key,"base",np.round(base[key],3),"| no-warmup",np.round(A[key],3),"| +1.5pip cost",np.round(B[key],3),"| react close-prevclose",np.round(C[key],3))
flip=sum(np.sign(m.c[r.e]-m.o[r.e])!=np.sign(m.c[r.e]-m.c[r.e-1]) for r in E.itertuples() if r.fam=="FOMC")
print("FOMC events where sign(close-open)!=sign(close-prevclose):",flip,"of 11")
# descriptive
allbars=sorted({idx[int(x.timestamp())] for x in ev.bar if int(x.timestamp()) in idx}); print("event bars incl unverified",len(allbars))
rngp=(m.h-m.l)/PIP; ordm=np.ones(m.n,bool); ordm[allbars]=False
print("event range median",np.median(rngp[allbars]))
# hour-mix weighted ordinary median
vals=[];w=[]
for e in allbars:
    v=rngp[ordm&(m.hour==m.hour[e])]; vals.append(v); w.append(np.full(len(v),1/len(v)))
vals=np.concatenate(vals); w=np.concatenate(w); o=np.argsort(vals); cw=np.cumsum(w[o])/w.sum(); print("ordinary same-hour weighted median",vals[o][np.searchsorted(cw,.5)])
gap=np.full(m.n,np.nan); gap[:-1]=np.abs(m.o[1:]-m.c[:-1])/PIP; cont=np.r_[np.diff(m.ts)==3600,False]; gap[~cont]=np.nan
print("gap next median event",np.nanmedian(gap[allbars]),"p90",np.nanpercentile(gap[allbars],90),"max",np.nanmax(gap[allbars]))
ra=rngp/np.r_[np.nan,m.atr[:-1]/PIP]; print("range/ATR median event",np.nanmedian(ra[allbars]))
# adverse
def adv(ks):
    ks=[k for k in ks if k>=1 and m.ts[k]-m.ts[k-1]==3600]
    up=(m.h[ks]-m.c[np.array(ks)-1])/PIP; dn=(m.c[np.array(ks)-1]-m.l[ks])/PIP; a=np.r_[up,dn]
    at=np.r_[up,dn]/np.r_[m.atr[np.array(ks)-1],m.atr[np.array(ks)-1]]*PIP; at=at[~np.isnan(at)]
    return [round(float((a>=x).mean()),3) for x in (10,20,30,50)]+[round(float((at>=2).mean()),3)]
print("adverse ALL event",adv(allbars))
hrs=[m.hour[e] for e in allbars]; b={h:adv([k for k in range(1,m.n) if m.hour[k]==h and ordm[k]]) for h in set(hrs)}
print("adverse ordinary",np.round(np.mean([b[h] for h in hrs],0),3))
for f in ["NFP","CPI","FOMC","ECB"]:
    ks=sorted(set(E[E.fam==f].e)); print(f,len(ks),adv(ks))
