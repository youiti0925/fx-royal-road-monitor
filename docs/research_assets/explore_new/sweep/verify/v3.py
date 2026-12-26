import pickle,sys,numpy as np,datetime as dt
sys.path.insert(0,'.'); from v import *
D=pickle.load(open('v.pkl','rb')); B,sigs,allt,months,BOOT=D['B'],D['sigs'],D['allt'],D['months'],D['BOOT']
def line(tag,tr):
    s=stats(B,tr,months,BOOT); print(fmt(tag,s))
print("== base favourable cells (my bootstrap seed)")
for tg in("T1","T2","T3"):
    for sl in("ALL","NOEV","LON"):
        line(f"PD|{tg}|{sl}",[t for t in allt[("FAIL","PD",tg)] if inslice(B,t,sl)])
line("PW|T1|LON",[t for t in allt[("FAIL","PW","T1")] if inslice(B,t,"LON")])
print("== long/short split")
for tg in("T2","T3"):
    for sl in("ALL","LON"):
        for s in(1,-1):
            line(f"PD|{tg}|{sl}|{'L' if s==1 else 'S'}",[t for t in allt[("FAIL","PD",tg)] if inslice(B,t,sl) and t["s"]==s])
print("== monthly total R, PD T2 ALL / PD T3 ALL / PD T3 LON")
for tg,sl in(("T2","ALL"),("T3","ALL"),("T2","LON"),("T3","LON")):
    tr=[t for t in allt[("FAIL","PD",tg)] if inslice(B,t,sl)]
    m={ym:0.0 for ym in months}
    for t in tr: m[B[t["e"]]["ym"]]+=t["R"]
    v_=list(m.values()); print(tg,sl," ".join("%+.1f"%x for x in v_),"| positive months %d/%d"%(sum(x>0 for x in v_),len(v_)))
    R=sorted([t["R"] for t in tr],reverse=True); print("   total %+.1f, without best month %+.1f, without best 5 trades %+.1f, top5 %s"%(sum(R),sum(R)-max(v_),sum(R[5:]),["%.1f"%x for x in R[:5]]))
print("== exit reasons / gap c[k]->o[k+1] in favour of the trade (pips)")
for tg in("T2","T3"):
    tr=allt[("FAIL","PD",tg)]; print(tg,stats(B,tr,months,BOOT)["whys"],"mean risk %.1f median %.1f pips; mean s*(o[e]-c[k]) %+.3f pips"%(np.mean([t["risk"] for t in tr])/PIP,np.median([t["risk"] for t in tr])/PIP,np.mean([-t["s"]*(B[t["e"]]["o"]-B[t["k"]]["c"]) for t in tr])/PIP))
print("== sensitivity variants (FAIL PD)")
def variant(tag,**bk):
    simkw={k_:bk.pop(k_) for k_ in list(bk) if k_ in("bidtrig","xcost")}
    B2,s2,_=build(**bk); mo=sorted({b["ym"] for b in B2})
    global B; B0=B; B=B2
    for tg in("T1","T2","T3"):
        tr=trades(B2,s2,"FAIL","PD",tg,**simkw)
        for sl in("ALL","LON"):
            st=stats(B2,[t for t in tr if inslice(B2,t,sl)],mo,BOOT); print(fmt(f"{tag}|{tg}|{sl}",st))
    B=B0
variant("thr1.0",thr=1.0)
variant("thr2.5",thr=2.5)
variant("firstpierce",first_mode="pierce")
variant("bidtrig",bidtrig=True)
variant("cost+0.5",xcost=0.5)
variant("cost+1.0",xcost=1.0)
variant("keepwkend",drop_weekend=False)
