import pickle,json,numpy as np,sys,datetime as dt
sys.path.insert(0,'.'); import v
from v import *
D=pickle.load(open('v.pkl','rb')); B,sigs,allt,months,BOOT=D['B'],D['sigs'],D['allt'],D['months'],D['BOOT']
res=json.load(open('../res.json'))['cells']
# 1. field-level comparison
bad=0
for (kind,ref,tg),tr in allt.items():
    for sl in("ALL","NOEV","LON","REST"):
        s=stats(B,[t for t in tr if inslice(B,t,sl)],months,BOOT); o=res[f"{kind}|{ref}|{tg}|{sl}"]
        chk=[s["streak"]==o["streak"],abs(s["worst"]-o["worst"])<1e-6,abs(s["dd"]-o["dd"])<1e-6,s["tail"]==o["tail"],abs(s["be"]-o["be"])<1e-9,
             abs(s["pf"]-o["pf"])<1e-6,s["best"]==o["best_month"],all(a[0]==b_["n"] and (a[1] is None or abs(a[1]-b_["R"])<1e-9) for a,b_ in zip(s["subs"],o["sub"])),
             abs(s["wil"][0]-o["wilson"][0])<1e-6, abs(s["ciP"][0]-o["pips_ci"][0])<0.6 and abs(s["ciP"][1]-o["pips_ci"][1])<0.6]
        if not all(chk): bad+=1; print("FIELD DIFF",kind,ref,tg,sl,chk)
print("field-level mismatching cells:",bad)
# 2. random control (same hour, side, same stop/target distance in price), 1000 seeds
n=len(B); hours=np.array([b["hr"] for b in B]); elig=np.array([b["elig"] for b in B]); near=np.array([b["near"] for b in B])
nearE=near|np.r_[False,near[:-1]]
cache={}
def ctl(tr,sl,seed,nseed=1000):
    rng=np.random.default_rng(seed); tot=np.zeros(nseed)
    for t in tr:
        hr=B[t["e"]]["hr"]; key=(hr,t["s"],round(t["risk"],9),round(t["rew"],9))
        if key not in cache:
            E=np.flatnonzero(elig&(hours==hr)); r=[sim(B,int(e),t["s"],t["risk"],t["rew"]) for e in E]
            good=np.array([x is not None for x in r]); cache[key]=(E[good],np.array([x[0] for x in r if x is not None])*PIP/t["risk"])
        E,R=cache[key]
        if sl=="NOEV": m=~nearE[E]; R=R[m]
        tot+=R[rng.integers(0,len(R),nseed)]
    return tot/len(tr)
print("\ncontrol: real R | random mean | percentile (mine) | operator's random mean, pct")
pc={}
for (kind,ref,tg),tr in allt.items():
    for sl in("ALL","NOEV","LON","REST"):
        if not(kind=="FAIL" or sl=="ALL"): continue
        tt=[t for t in tr if inslice(B,t,sl)]; real=np.mean([t["R"] for t in tt]); m=ctl(tt,sl,hash((kind,ref,tg,sl))%10**6)
        o=res[f"{kind}|{ref}|{tg}|{sl}"]["rand"]; pc[(kind,ref,tg,sl)]=100*(m<real).mean()
        print("%-20s %+.3f | %+.3f | %5.1f | %+.3f %5.1f"%(f"{kind}|{ref}|{tg}|{sl}",real,m.mean(),100*(m<real).mean(),o["R"],o["pct"]))
pickle.dump(pc,open('pc.pkl','wb'))
# 3. alt control: random bar same hour+side, stop built from ITS OWN previous bar (+/-2 pips), T1/T2
print("\nalt control (stop from the random bar's own preceding bar):")
alt={}
for hr in range(24):
    for s in(1,-1):
        for mult in(1,2):
            out=[]
            for e in np.flatnonzero(elig&(hours==hr)):
                e=int(e);k=e-1; stop=B[k]["l"]-2*PIP if s==1 else B[k]["h"]+2*PIP
                if s*(B[e]["o"]-stop)<=EPS: continue
                entry=B[e]["o"]+B[e]["sp"]+0.2*PIP if s==1 else B[e]["o"]-0.2*PIP
                risk=s*(entry-stop); r=sim(B,e,s,risk,mult*risk)
                if r: out.append((r[0]*PIP/risk,nearE[e]))
            alt[(hr,s,mult)]=np.array(out)
for ref in("PD","PW","ASIA"):
  for tg,mult in(("T1",1),("T2",2)):
    for sl in("ALL","LON","NOEV"):
        tt=[t for t in allt[("FAIL",ref,tg)] if inslice(B,t,sl)]; real=np.mean([t["R"] for t in tt]); rng=np.random.default_rng(5); tot=np.zeros(1000)
        for t in tt:
            a=alt[(B[t["e"]]["hr"],t["s"],mult)]; R=a[:,0] if sl!="NOEV" else a[a[:,1]==0,0]; tot+=R[rng.integers(0,len(R),1000)]
        tot/=len(tt); print("FAIL|%s|%s|%s real %+.3f alt-random %+.3f pct %.1f"%(ref,tg,sl,real,tot.mean(),100*(tot<real).mean()))
