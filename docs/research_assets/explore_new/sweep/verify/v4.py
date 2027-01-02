import sys,pickle,datetime as dt,numpy as np,json
sys.path.insert(0,'.'); import v
from v import *
UTC=dt.timezone.utc
# (1) file ordering & cut
import pandas as pd
d=pd.read_csv(v.CSV); t=pd.to_datetime(d.t_utc,utc=True)
print("csv monotonic:",t.is_monotonic_increasing,"dups:",int(t.duplicated().sum()),"rows<cut:",int((t<pd.Timestamp('2025-07-01',tz='UTC')).sum()),"first row>=cut index:",int((t>=pd.Timestamp('2025-07-01',tz='UTC')).argmax()))
# (3) prefix test, my code
B,sigs,_=build(); full={kr:trades(B,sigs,*kr,tg) for kr in sigs for tg in("T1",)}
for cut in(dt.datetime(2024,7,17,9,tzinfo=UTC),dt.datetime(2024,11,6,0,tzinfo=UTC),dt.datetime(2025,3,3,22,tzinfo=UTC),dt.datetime(2025,5,30,13,tzinfo=UTC)):
    Bp,sp,_=build(cut=cut); m=len(Bp); bad=0; tot=0
    assert all(Bp[i]["t"]==B[i]["t"] for i in range(m))
    for kr in sigs:
        a=[x for x in sigs[kr] if x[0]<m]; tot+=len(a); bad+= a!=sp[kr]
        for tg in("T1","T2","T3"):
            f=[t_ for t_ in trades(B,sigs,*kr,tg) if t_["x"]<m-1]; p=[t_ for t_ in trades(Bp,sp,*kr,tg) if t_["x"]<m-1]
            bad+= f!=p
    print("my prefix",cut,"bars",m,"signals compared",tot,"mismatching groups",bad)
# operator code prefix test: exec the top part of run.py with a different CUT
src=open('../run.py').read().split("MONTHS=sorted")[0]
def oper(cut):
    g={}; exec(src.replace('CUT=pd.Timestamp("2025-07-01T00:00:00Z")','CUT=pd.Timestamp("%s")'%cut),g)
    return g
G=oper("2025-07-01T00:00:00Z")
osig={(k_,r_):G["signals"](k_,r_) for k_ in("FAIL","BREAK") for r_ in("PD","PW","ASIA")}
# operator signals vs mine
print("operator signals == mine:",all([(a,b) for a,b,_ in osig[kr]]==sorted([(a,b) for a,b,_ in sigs[kr]]) for kr in sigs))
otr={(k_,r_,tg):G["trades"](k_,r_,tg)[0] for (k_,r_) in osig for tg in("T1","T2","T3")}
D=pickle.load(open('v.pkl','rb'))["allt"]
mm=0;nn=0
for key,tr in otr.items():
    mine=sorted(D[key],key=lambda t_:(t_["k"],t_["s"])); tr=sorted(tr,key=lambda t_:(t_["k"],t_["s"]))
    assert len(mine)==len(tr),key
    for a,b in zip(mine,tr):
        nn+=1; mm+= not(a["k"]==b["k"] and a["s"]==b["s"] and abs(a["pips"]-b["pips"])<1e-6 and a["x"]==b["x"] and abs(a["risk"]-b["risk"])<1e-12)
print("trade-by-trade: compared",nn,"mismatches",mm)
for cut in("2024-07-17T09:00:00Z","2024-11-06T00:00:00Z","2025-03-03T22:00:00Z"):
    P=oper(cut); m=P["n"]; bad=0
    for kr in osig:
        bad+= [x for x in osig[kr] if x[0]<m]!=P["signals"](*kr)
        for tg in("T1","T2","T3"):
            a=[t_ for t_ in otr[kr+(tg,)] if t_["x"]<m-1]; b=[t_ for t_ in P["trades"](*kr,tg)[0] if t_["x"]<m-1]; bad+= a!=b
    print("operator prefix",cut,"bars",m,"mismatching groups",bad)
# max month in res.json
r=json.load(open('../res.json')); print("best months max:",max(c["best_month"] for c in r["cells"].values() if c["n"]))
