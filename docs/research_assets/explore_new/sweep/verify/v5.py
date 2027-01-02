import sys,numpy as np
sys.path.insert(0,'.'); from v import *
def run(thr):
    B,sg,_=build(thr=thr); mo=sorted({b["ym"] for b in B}); rng=np.random.default_rng(7)
    idx=rng.integers(0,len(mo),(2000,len(mo))); BOOT=np.stack([np.bincount(r,minlength=len(mo)) for r in idx]).astype(float)
    hours=np.array([b["hr"] for b in B]); elig=np.array([b["elig"] for b in B]); cache={}
    for ref in("PD","PW","ASIA"):
      for tg in("T1","T2","T3"):
        tr0=trades(B,sg,"FAIL",ref,tg)
        for sl in("ALL","LON"):
            if ref!="PD" and sl=="LON": continue
            tr=[t for t in tr0 if inslice(B,t,sl)]; s=stats(B,tr,mo,BOOT); r_=np.random.default_rng(11); tot=np.zeros(1000)
            for t in tr:
                hr=B[t["e"]]["hr"]; key=(hr,t["s"],round(t["risk"],9),round(t["rew"],9))
                if key not in cache:
                    R=[sim(B,int(e),t["s"],t["risk"],t["rew"]) for e in np.flatnonzero(elig&(hours==hr))]
                    cache[key]=np.array([x[0] for x in R if x])*PIP/t["risk"]
                tot+=cache[key][r_.integers(0,len(cache[key]),1000)]
            tot/=len(tr)
            print("thr%.1f %s|%s|%s n=%d win %.1f%% be %.0f%% R %+.3f [%+.2f,%+.2f] pips %+.2f sub %s | random %+.3f pct %.1f"%(thr,ref,tg,sl,s["n"],100*s["win"],100*s["be"],s["R"],*s["ciR"],s["pips"]," ".join("%+.2f(%d)"%(b,a) for a,b in s["subs"]),tot.mean(),100*(tot<s["R"]).mean()))
for thr in(1.0,1.2,1.9): run(thr)
# tick size range
B,_,_=build(); px=sorted({round(b[k],6) for b in B for k in "ohlc"}); d=np.diff(px)/PIP; d=d[d>0.5]; print("tick pips min/med/max",d.min(),np.median(d),np.percentile(d,99))
