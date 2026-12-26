import sys; sys.dont_write_bytecode=True
from v import *
import v
op=json.load(open("../res.json")); R=op["res"]
df=load(); d=prep(df)
print("max t",df.t.max(), "n",len(df), "op first/last",op["first"],op["last"],op["n"])
# (A) PDH with repo-like rule: drop days with <12 bars
g=d["daytab"]; g2=g[g.n>=12]
import pandas as pd
days=pd.Series(d["day"])
# prev kept day strictly before bar's day
idx=np.searchsorted(g2.index.values, d["day"], side="left")-1
d2=dict(d); d2["pdh_e"]=np.where(idx>=0,g2.h.values[np.maximum(idx,0)],np.nan); d2["pdl_e"]=np.where(idx>=0,g2.l.values[np.maximum(idx,0)],np.nan)
rng=np.random.default_rng(1)
for name,T,S in EXITS:
    for fv in FILLS:
        for lv in ("PDH","PDL"):
            tr=run(d2,lv,fv,T,S); st=stats(d2,tr,S,rng); o_=R[f"{lv}|{name}|{fv}"]
            print("A",lv,name,fv,st["n"],o_["n"],round(st["pips"],4),round(o_["pips"],4),[round(x,2) for x in st["sub"]])
# (B) prefix test: signals on truncated data must be identical
for cutn in (3000,5555,7000):
    dfp=df.iloc[:cutn].reset_index(drop=True); dp=prep(dfp)
    bad=0; tot=0
    for arr in ("atr","sma","pdh_e","pdl_e","elig","sp"):
        a=dp[arr]; b=d[arr][:cutn]
        if not np.array_equal(a,b,equal_nan=True) if a.dtype!=bool else not np.array_equal(a,b): print("  PREFIX MISMATCH array",arr,cutn)
    for lv in LEVELS:
        for k in range(cutn-1):
            if levels(dp,lv,k)!=levels(d,lv,k): bad+=1
            tot+=1
        for name,T,S in EXITS:
            for fv in FILLS:
                a=[t for t in run(dp,lv,fv,T,S)]; b=[t for t in run(d,lv,fv,T,S) if t["x"]<cutn-1]
                a2=[t for t in a if t["x"]<cutn-1]
                if a2!=b[:len(a2)] or len(a2)!=len(b): bad+=1; print("  trade mismatch",lv,name,fv,len(a2),len(b))
    print("B prefix",cutn,"order mismatches",bad,"of",tot)
# (C) aggregates
keys=[f"{lv}|{n}|{fv}" for lv in LEVELS for n,_,_ in EXITS for fv in FILLS]
M=json.load(open("mine.json"))
for fv in FILLS: print("C mean",fv,np.mean([M[k]["pips"] for k in keys if k.endswith(fv)]),np.mean([R[k]["pips"] for k in keys if k.endswith(fv)]))
print("C mine: pos",sum(M[k]["pips"]>0 for k in keys),"ci>0",sum(M[k]["ci"][0]>0 for k in keys),"ci<0",sum(M[k]["ci"][1]<0 for k in keys),"all3pos",sum(all(x>0 for x in M[k]["sub"]) for k in keys),"pct>=97.5",sum(M[k]["pct"]>=97.5 for k in keys),"pct<=2.5",sum(M[k]["pct"]<=2.5 for k in keys))
print("C op ci<0",sum(R[k]["pips_ci"][1]<0 for k in keys))
up=[k for k in keys if not k.endswith("MARKET")]
print("C upper mine: mean OPT",np.mean([M[k]["upper"][1] for k in up if k.endswith("OPT")]),"STRICT",np.mean([M[k]["upper"][1] for k in up if k.endswith("STRICT")]),"pos",[(k,round(M[k]["upper"][1],2),[round(x,2) for x in M[k]["upper"][3]],[round(x,2) for x in M[k]["upper"][2]]) for k in up if M[k]["upper"][1]>0])
print("C upper op pos",[(k,round(R[k]["upper"]["pips"],2),[round(x,2) for x in R[k]["upper"]["sub"]],[round(x,2) for x in R[k]["upper"]["ci"]]) for k in up if R[k]["upper"]["pips"]>0])
opt=[k for k in keys if k.endswith("OPT")]
print("C thru/touch mine", np.mean([M[k]["thru"][1] for k in opt]), np.mean([M[k]["touch"][1] for k in opt]), "touch n", [M[k]["touch"][0] for k in opt])
# (D) worst trades
tr=run(d,"SMA20","OPT",10,10); w=sorted(tr,key=lambda t:t["pips"])[:4]
for t in w: print("D",t, df.t[t["e"]], df.t[t["x"]], df.iloc[t["x"]-1:t["x"]+1][["t_utc","open","high","low","close"]].values.tolist())
# (E) hand check of costs on first 3 trades of one cell each side
for lv,fv in (("RN50","OPT"),("RN50","MARKET")):
    tr=run(d,lv,fv,10,10)
    for s in (1,-1):
        t=[x for x in tr if x["s"]==s][0]; e=t["e"]
        print("E",lv,fv,t); print(df.iloc[e-2:t["x"]+1][["t_utc","open","high","low","close"]].to_string(), "sp",d["sp"][e-1:t["x"]+1]/PIP, "atr",d["atr"][e-1]/PIP)
# (F) entry-bar decomposition for OPT cells: share exiting on entry bar
for k in ("PDH|T15S15|OPT","RN50|T10S10|OPT"): print("F",k,{x:R[k][x] for x in ("n","entrybar","tgt_skipped","gapfill","why","orders","dropped")})
# (G) sensitivity: timeout exit counted, eligible entry hours etc. spread 17:00NY bars
ny=df.t.dt.tz_convert("America/New_York"); print("G n 2.5 bars",(d["sp"]>2e-4).sum(), "NY17 bars",(ny.dt.hour==17).sum())
