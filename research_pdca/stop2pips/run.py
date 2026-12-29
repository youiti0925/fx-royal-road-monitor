import sys; from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"research_pdca/sheet20/code"),str(ROOT/"research_pdca/broad_outcome/code")]
import conditions_gate; B=conditions_gate.require(ROOT/"research_pdca/stop2pips")
import gen; from gen import np,pd
FLOOR,COST=.004,.5; HOLE=(pd.Timestamp("2023-06-30 20:59"),pd.Timestamp("2023-07-09 21:16"))
m=gen.load_m1(); t=m.t.values
bid={k:m[f"Bid{k}"].values for k in ("Open","High","Low","Close")}; ask={k:np.maximum(m[f"Ask{k}"].values,bid[k]+FLOOR) for k in bid}
def first(mask):
    i=int(np.argmax(mask)) if len(mask) else 0
    return i if len(mask) and mask[i] else 10**9
rows=[]
for size in ("BIG","SMALL"):
    s=pd.read_csv(ROOT/f"research_pdca/broad_scenes/tables/scenes_{size}.csv",comment="#")
    for r in s.itertuples():
        T=pd.Timestamp(r.time_utc); i0=int(np.searchsorted(t,np.datetime64(T),"left"))
        if i0>=len(t): continue
        et=pd.Timestamp(t[i0]); dl=et+pd.Timedelta("3D")
        if (et<HOLE[1] and dl>HOLE[0]): continue
        i1=int(np.searchsorted(t,np.datetime64(dl),"left")); sg=1 if r.side=="buy" else -1
        X,O=(bid,ask) if sg>0 else (ask,bid); e=sg*float(O["Open"][i0])
        fav=X["High"][i0:i1] if sg>0 else -X["Low"][i0:i1]; adv=X["Low"][i0:i1] if sg>0 else -X["High"][i0:i1]
        cl=sg*X["Close"][i0:i1]
        for sp in (2,5,10):
            a=first(adv<=e-sp/100+1e-9)
            for tp in (2,4,6,10,20,40):
                b=first(fav>=e+tp/100-1e-9)
                if a<=b and a<10**9: p=-sp
                elif b<10**9: p=tp
                else: p=100*(cl[-1]-e)
                rows.append((size,sp,tp,1 if et<pd.Timestamp("2023-02-01") else 2,p-COST))
d=pd.DataFrame(rows,columns="size stop target year pips".split())
g=d.groupby(["size","stop","target"]).pips.agg(n="size",wins=lambda x:(x>0).sum(),winpct=lambda x:round((x>0).mean()*100,1),pips=lambda x:round(x.sum()),).reset_index()
y=d.pivot_table(index=["size","stop","target"],columns="year",values="pips",aggfunc="sum").round().reset_index(); g["y1"]=y[1].values; g["y2"]=y[2].values
g["need_winpct"]=((g.stop+COST)/(g.stop+g.target)*100).round(1)
print(B); print(g.to_string(index=False)); g.to_csv(ROOT/"research_pdca/stop2pips/results.csv",index=False)
