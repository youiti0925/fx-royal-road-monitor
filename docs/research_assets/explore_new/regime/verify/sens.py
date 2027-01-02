import numpy as np,pandas as pd
import v; v.MODE_GAPTR=1; v.WARM=69; v.FRI17=1
d=v.prep(v.load()); base,thr,ok,D=v.run(d)
keys=[("FADE",24,1.5,"low"),("FADE",24,2.0,"low"),("FOLLOW",48,None,"mid"),("FADE",48,2.5,"high"),("FADE",48,2.0,"high")]
def show(tag,cells):
    print(tag); 
    for k in keys:
        df=cells[k]; s=v.summ(df,d)
        print(f"  {str(k):28s} n={s['n']:4d} win={s['win']*100:.1f} P={s['P']:+.2f} R={s['R']:+.3f} ci[{s['Rci'][0]:+.3f},{s['Rci'][1]:+.3f}] sub="+" ".join(f"{r:+.3f}" for _,r,_ in s['sub']))
    print("  cells R>0:",sum(c.R.mean()>0 for c in cells.values()),"of",len(cells), " all-3-subs-positive:",sum(all(r>0 for _,r,_ in v.subs(c,d)) for c in cells.values()))
show("A. matched conventions (operator's)",base)
v.FRI17=0; c2,_,_,_=v.run(d); show("B. forced exit at the last bar present in the data week (Fri 17:00 NY bar, 2.5 spread)",c2); v.FRI17=1
# C. target must be traded through by one price-grid step (1.2 pips) - wrap simulate
orig=v.simulate
def sim_strict(D,k,s,dist):
    p,x,why=orig(D,k,s,dist)
    if why!="tgt": return p,x,why
    # re-walk with stricter target: emulate by moving target 1.2 pips further but paying out at original target
    o,h,l,c,spr,wk,HL=D; e=k+1; n=len(o)
    entry=o[e]+(spr[e]+0.2)*1e-4 if s==1 else o[e]-0.2*1e-4
    stop=entry-s*dist; tgt=entry+s*dist; tg2=tgt+s*1.2e-4
    for i in range(e,e+24):
        if i>=n: return None,None,None
        add=0.0 if s==1 else spr[i]*1e-4
        oo,hh,ll,cc=o[i]+add,h[i]+add,l[i]+add,c[i]+add
        if i>e and s*(oo-stop)<=0: return s*(oo-s*0.5e-4-entry)/1e-4,i,"gap"
        if (ll<=stop if s==1 else hh>=stop): return s*(stop-s*0.5e-4-entry)/1e-4,i,"stop"
        if (hh>=tg2 if s==1 else ll<=tg2): return s*(tgt-entry)/1e-4,i,"tgt"
        if (i+1<n and (wk[i+1]!=wk[i] or HL[i+1]<=0)) or HL[i]<=1 or i==e+23: return s*(cc-entry)/1e-4,i,"time"
        if i+1>=n: return None,None,None
v.simulate=sim_strict; c3,_,_,_=v.run(d); show("C. target counts only if price trades 1.2 pips (one grid step) beyond it",c3); v.simulate=orig
# D. extra 0.5 pip cost per trade
c4={k:df.assign(P=df.P-0.5,R=(df.P-0.5)/df.D) for k,df in base.items()}; show("D. +0.5 pip extra cost per trade",c4)
# E. one position per signal type BEFORE the ER split: rebuild
import itertools
o,h,l,c,spr,wk,HL=D; atr,sma=d.atr.to_numpy(),d.sma.to_numpy()
cE={}
for N in (24,48):
    er=d[f"er{N}"]; q=thr[N]; ter=np.where(er.isna(),-1,np.where(er<=q[0],0,np.where(er<=q[1],1,2)))
    for typ,Z in [("FADE",1.5),("FADE",2.0),("FADE",2.5),("FOLLOW",None)]:
        with np.errstate(invalid="ignore"):
            sg=np.where(c-sma>Z*atr,-1,np.where(sma-c>Z*atr,1,0)) if typ=="FADE" else np.where(c>d.pmax.to_numpy(),1,np.where(c<d.pmin.to_numpy(),-1,0))
        rows={0:[],1:[],2:[]}; free=-1
        for k in np.flatnonzero((sg!=0)&ok&(ter>=0)):
            if k<free: continue
            s=int(sg[k]); e=k+1
            if typ=="FADE":
                entry=o[e]+(spr[e]+0.2)*1e-4 if s==1 else o[e]-0.2*1e-4; dist=s*(sma[k]-entry)
                if dist<=0: continue
            else: dist=1.5*atr[k]
            p,x,why=v.simulate(D,k,s,dist)
            if p is None: free=len(o)+1; continue
            free=x; rows[ter[k]].append((k,s,dist/1e-4,p,p/(dist/1e-4),x,why))
        for ti,tn in enumerate(["low","mid","high"]): cE[(typ,N,Z,tn)]=pd.DataFrame(rows[ti],columns=["k","s","D","P","R","x","why"])
show("E. one position per signal type applied BEFORE the ER split (tercile = label of the trade taken)",cE)
for N in (24,48):
    print("  E map N",N)
    for typ,Z in [("FADE",1.5),("FADE",2.0),("FADE",2.5),("FOLLOW",None)]:
        print("   ",typ,Z," ".join(f"{cE[(typ,N,Z,t)].R.mean():+.3f}(n={len(cE[(typ,N,Z,t)])})" for t in ["low","mid","high"]), " all:",f"{pd.concat([cE[(typ,N,Z,t)] for t in ['low','mid','high']]).R.mean():+.3f}")
# F. does the ER label add anything? cell vs random same-size subsets of the unconditioned stream (E)
rng=np.random.default_rng(1)
print("F. percentile of each tercile's mean R among random same-size subsets of the same signal's unconditioned trades (E stream)")
for N in (24,48):
    for typ,Z in [("FADE",1.5),("FADE",2.0),("FADE",2.5),("FOLLOW",None)]:
        allR=np.concatenate([cE[(typ,N,Z,t)].R.to_numpy() for t in ["low","mid","high"]]); out=[]
        for t in ["low","mid","high"]:
            r=cE[(typ,N,Z,t)].R; m=len(r)
            sm=np.array([rng.choice(allR,m,replace=False).mean() for _ in range(2000)])
            out.append(f"{t}:{(sm<r.mean()).mean()*100:.0f}")
        print("   ",typ,N,Z," ".join(out))
