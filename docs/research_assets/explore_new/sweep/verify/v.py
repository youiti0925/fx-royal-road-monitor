# independent verifier, written from the specification (scalar loops, causal state machine)
import sys, json, math, pickle, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
EVF="/home/user/fx-royal-road-monitor/owner_inputs/history_events_long.csv"
NY=ZoneInfo("America/New_York"); UTC=dt.timezone.utc
PIP=1e-4; EPS=1e-9
def load(cut):
    rows=[]
    with open(CSV) as f:
        next(f)
        for ln in f:
            a=ln.strip().split(",")
            t=dt.datetime.fromisoformat(a[0])
            if t>=cut: break
            rows.append((t,float(a[1]),float(a[2]),float(a[3]),float(a[4])))
    return rows
def build(cut=dt.datetime(2025,7,1,tzinfo=UTC), thr=1.2, first_mode="cond", drop_weekend=True):
    rows=load(cut); raw=len(rows)
    B=[]
    for t,o,h,l,c in rows:
        n_=t.astimezone(NY); lab=(n_+dt.timedelta(hours=7)).date()   # NY-17:00 day label
        if drop_weekend and lab.weekday()>=5: continue
        wk=lab-dt.timedelta(days=lab.weekday())
        B.append(dict(t=t,ts=int(t.timestamp()),o=o,h=h,l=l,c=c,day=lab,wk=wk,hr=t.hour,ny17=(n_.hour==17),
                      sp=(2.5 if n_.hour==17 else (0.6 if 7<=t.hour<20 else 1.0))*PIP, ym=t.strftime("%Y-%m")))
    n=len(B)
    # entry eligibility
    for i,b in enumerate(B):
        ws=dt.datetime.combine(b["wk"]-dt.timedelta(days=1),dt.time(17),NY).timestamp()
        we=dt.datetime.combine(b["wk"]+dt.timedelta(days=4),dt.time(17),NY).timestamp()
        b["elig"]= i>0 and (b["ts"]>=ws+7200) and (b["ts"]+3600<=we-7200) and (b["ts"]-B[i-1]["ts"]==3600)
    # events
    ev=set()
    with open(EVF) as f:
        next(f)
        for ln in f:
            ev.add(int(dt.datetime.fromisoformat(ln.split(",")[0].replace("Z","+00:00")).timestamp()))
    ev=sorted(ev)
    for b in B:
        b["near"]=any((b["ts"]+3600>x-7200) and (b["ts"]<=x+7200) for x in ev)
    # causal references + signals
    sigs={(kd,rf):[] for kd in("FAIL","BREAK") for rf in("PD","PW","ASIA")}
    cur_day=None; cur_wk=None; dh=dl=None; pdh=pdl=None; wh=wl=None; pwh=pwl=None; ah=al=None
    fired={}
    for k,b in enumerate(B):
        if b["day"]!=cur_day:
            if cur_day is not None: pdh,pdl=dh,dl
            cur_day=b["day"]; dh=-1e9; dl=1e9; ah=al=None; fired={}
            if b["wk"]!=cur_wk:
                if cur_wk is not None: pwh,pwl=wh,wl
                cur_wk=b["wk"]; wh=-1e9; wl=1e9
        refs={}
        if pdh is not None: refs["PD"]=(pdh,pdl)
        if pwh is not None: refs["PW"]=(pwh,pwl)
        if b["hr"]>=7 and ah is not None and b["t"].date()==asia_date: refs["ASIA"]=(ah,al)
        for rf,(rh,rl) in refs.items():
            for up in (True,False):
                pierce=(b["h"]-rh>=thr*PIP-EPS) if up else (rl-b["l"]>=thr*PIP-EPS)
                if not pierce: continue
                back=(b["c"]<rh-EPS) if up else (b["c"]>rl+EPS)
                beyond=(b["c"]>rh+EPS) if up else (b["c"]<rl-EPS)
                if first_mode=="pierce":
                    if fired.get((rf,up)): continue
                    fired[(rf,up)]=True
                    if back: sigs[("FAIL",rf)].append((k,-1 if up else 1,(rh+rl)/2))
                    if beyond: sigs[("BREAK",rf)].append((k,1 if up else -1,(rh+rl)/2))
                else:
                    if back and not fired.get(("F",rf,up)):
                        fired[("F",rf,up)]=True; sigs[("FAIL",rf)].append((k,-1 if up else 1,(rh+rl)/2))
                    if beyond and not fired.get(("B",rf,up)):
                        fired[("B",rf,up)]=True; sigs[("BREAK",rf)].append((k,1 if up else -1,(rh+rl)/2))
        # update state AFTER the decision of bar k
        dh=max(dh,b["h"]); dl=min(dl,b["l"]); wh=max(wh,b["h"]); wl=min(wl,b["l"])
        if b["hr"]<7:
            if ah is None or asia_date!=b["t"].date(): ah,al,asia_date=b["h"],b["l"],b["t"].date()
            else: ah=max(ah,b["h"]); al=min(al,b["l"])
    return B,sigs,raw
def sim(B,e,s,risk,rew,bidtrig=False,xcost=0.0):
    """returns (pips, exit index, reason) or None if still open at the end of data"""
    n=len(B); b=B[e]
    entry=b["o"]+b["sp"]+0.2*PIP if s==1 else b["o"]-0.2*PIP
    stop=entry-s*risk; tgt=entry+s*rew
    for i in range(e,n):
        x=B[i]; a=0.0 if (s==1 or bidtrig) else x["sp"]
        oo,hh,ll,cc=x["o"]+a,x["h"]+a,x["l"]+a,x["c"]+a
        extra=(x["sp"] if (s==-1 and bidtrig) else 0.0)
        if (ll<=stop+EPS) if s==1 else (hh>=stop-EPS):
            gap=(oo<=stop+EPS) if s==1 else (oo>=stop-EPS)
            px=(oo if gap else stop)-s*0.5*PIP-s*extra
            return (s*(px-entry)/PIP-xcost,i,"STOPGAP" if gap else "STOP")
        if bidtrig and s==-1:
            if ll+x["sp"]<=tgt+EPS: return (s*(tgt-entry)/PIP-xcost,i,"TGT")
        elif (hh>=tgt-EPS) if s==1 else (ll<=tgt+EPS):
            return (s*(tgt-entry)/PIP-xcost,i,"TGT")
        last_of_week = (i+1<n and B[i+1]["wk"]!=b["wk"])
        if i-e==23 or last_of_week:
            return (s*(cc+extra-entry)/PIP-xcost,i,"TIME" if i-e==23 else "WEEK")
    return None
def trades(B,sigs,kind,ref,tg,**kw):
    out=[]; n=len(B)
    for k,s,mid in sigs[(kind,ref)]:
        e=k+1
        if e>=n or not B[e]["elig"]: continue
        stop=B[k]["l"]-2*PIP if s==1 else B[k]["h"]+2*PIP
        if s*(B[e]["o"]-stop)<=EPS: continue
        entry=B[e]["o"]+B[e]["sp"]+0.2*PIP if s==1 else B[e]["o"]-0.2*PIP
        risk=s*(entry-stop)
        if tg=="T1": rew=risk
        elif tg=="T2": rew=2*risk
        elif kind=="FAIL":
            rew=s*(mid-entry)
            if rew<=EPS: continue
        else: rew=abs(entry-mid)
        r=sim(B,e,s,risk,rew,**kw)
        if r is None: continue
        out.append(dict(k=k,e=e,s=s,risk=risk,rew=rew,pips=r[0],R=r[0]*PIP/risk,x=r[1],why=r[2]))
    return out
def inslice(B,t,sl):
    k,e=t["k"],t["e"]
    if sl=="ALL": return True
    if sl=="NOEV": return not(B[k]["near"] or B[e]["near"])
    lon=7<=B[e]["hr"]<16
    return lon if sl=="LON" else not lon
def sub_of(ym): return 0 if ym<="2024-08" else (1 if ym<="2025-01" else 2)
def stats(B,tr,months,BOOT):
    N=len(tr)
    if N==0: return dict(n=0)
    R=np.array([t["R"] for t in tr]); P=np.array([t["pips"] for t in tr])
    mi=np.array([months.index(B[t["e"]]["ym"]) for t in tr]); NM=len(months)
    cnt=np.bincount(mi,minlength=NM).astype(float); sR=np.bincount(mi,R,NM); sP=np.bincount(mi,P,NM)
    den=BOOT@cnt; ok=den>0
    ciR=np.percentile((BOOT@sR)[ok]/den[ok],[2.5,97.5]); ciP=np.percentile((BOOT@sP)[ok]/den[ok],[2.5,97.5])
    w=int((P>0).sum()); z=1.959964; p=w/N
    q=1+z*z/N; ctr=(p+z*z/(2*N))/q; hw=z*math.sqrt(p*(1-p)/N+z*z/(4*N*N))/q
    order=sorted(range(N),key=lambda i:(tr[i]["x"],tr[i]["e"]))
    st=cu=0; eq=0; pk=0; dd=0
    for i in order:
        cu=cu+1 if P[i]<=0 else 0; st=max(st,cu); eq+=R[i]; pk=max(pk,eq); dd=max(dd,pk-eq)
    sb=[sub_of(B[t["e"]]["ym"]) for t in tr]
    subs=[(int(sum(1 for x in sb if x==q_)), float(np.mean([R[i] for i in range(N) if sb[i]==q_])) if any(x==q_ for x in sb) else None) for q_ in range(3)]
    be=float(np.mean([(t["risk"]+0.5*PIP)/(t["rew"]+t["risk"]+0.5*PIP) for t in tr]))
    return dict(n=N,win=p,wil=(ctr-hw,ctr+hw),be=be,pips=float(P.mean()),ciP=tuple(ciP),R=float(R.mean()),ciR=tuple(ciR),
        pf=float(P[P>0].sum()/-P[P<0].sum()),streak=st,worst=float(R.min()),dd=dd,tail=int((R<-1.2).sum()),tot=float(R.sum()),
        best=months[int(sR.argmax())],bestR=float(sR.max()),subs=subs,
        whys={w_:sum(1 for t in tr if t["why"]==w_) for w_ in("TGT","STOP","STOPGAP","TIME","WEEK")})
def fmt(key,s):
    if s["n"]==0: return key+" n=0"
    return "%-22s n=%3d win %4.1f%% [%2.0f,%2.0f] be %2.0f%% pips %+5.2f [%+5.2f,%+5.2f] R %+6.3f [%+5.2f,%+5.2f] PF %4.2f sub %s streak %d worst %+.2f dd %.1f tail %d tot %+.1f best %s %+.1f"%(
      key,s["n"],100*s["win"],100*s["wil"][0],100*s["wil"][1],100*s["be"],s["pips"],*s["ciP"],s["R"],*s["ciR"],s["pf"],
      " ".join("%+.2f(%d)"%(r,n_) if r is not None else "NA" for n_,r in s["subs"]),s["streak"],s["worst"],s["dd"],s["tail"],s["tot"],s["best"],s["bestR"])
if __name__=="__main__":
    B,sigs,raw=build()
    print("raw rows",raw,"kept",len(B),"first",B[0]["t"],"last",B[-1]["t"],"elig",sum(b["elig"] for b in B),"near",sum(b["near"] for b in B))
    months=sorted({b["ym"] for b in B}); rng=np.random.default_rng(7)
    idx=rng.integers(0,len(months),(2000,len(months))); BOOT=np.stack([np.bincount(r,minlength=len(months)) for r in idx]).astype(float)
    allt={}
    for kind in("FAIL","BREAK"):
        for ref in("PD","PW","ASIA"):
            print(kind,ref,"signals",len(sigs[(kind,ref)]))
            for tg in("T1","T2","T3"):
                tr=trades(B,sigs,kind,ref,tg); allt[(kind,ref,tg)]=tr
                for sl in("ALL","NOEV","LON","REST"):
                    print(fmt(f"{kind}|{ref}|{tg}|{sl}",stats(B,[t for t in tr if inslice(B,t,sl)],months,BOOT)))
    pickle.dump(dict(B=B,sigs=sigs,allt=allt,months=months,BOOT=BOOT),open("/tmp/claude-0/s/297670254253/scratchpad/explore_new/sweep/verify/v.pkl","wb"))
