import sys; from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"research_pdca/sheet20/code")]
import conditions_gate; B=conditions_gate.require(ROOT/"research_pdca/cut_fast")
import gen; from gen import np,pd
FLOOR,COST=.004,.5; HOLE=(pd.Timestamp("2023-06-30 20:59"),pd.Timestamp("2023-07-09 21:16"))
m=gen.load_m1(); t=m.t.values
bid={k:m[f"Bid{k}"].values for k in ("Open","High","Low","Close")}; ask={k:np.maximum(m[f"Ask{k}"].values,bid[k]+FLOOR) for k in bid}
def first(mask):
    i=int(np.argmax(mask)) if len(mask) else 0
    return i if len(mask) and mask[i] else 10**9
rows=[]
for size,bar in (("BIG","60min"),("SMALL","15min")):
    s=pd.read_csv(ROOT/f"research_pdca/broad_scenes/tables/scenes_{size}.csv",comment="#")
    for r in s.itertuples():
        T=pd.Timestamp(r.time_utc); i0=int(np.searchsorted(t,np.datetime64(T),"left"))
        if i0>=len(t): continue
        et=pd.Timestamp(t[i0]); dl=et+pd.Timedelta("3D")
        if et<HOLE[1] and dl>HOLE[0]: continue
        i1=int(np.searchsorted(t,np.datetime64(dl),"left")); sg=1 if r.side=="buy" else -1
        X,O=(bid,ask) if sg>0 else (ask,bid); e=sg*float(O["Open"][i0])
        fav=X["High"][i0:i1] if sg>0 else -X["Low"][i0:i1]; adv=X["Low"][i0:i1] if sg>0 else -X["High"][i0:i1]
        cl=sg*X["Close"][i0:i1]; op=sg*X["Open"][i0:i1]
        j0=int(np.searchsorted(t,np.datetime64(T-pd.Timedelta(bar)),"left"))
        if j0>=i0: continue
        A=float(r.atr_dir_pips)/100
        sig=(bid["Low"][j0:i0].min() if sg>0 else -bid["High"][j0:i0].max())-.1*A
        stops={"P0":sg*float(r.stop),"P1":sig,"P2":sig}
        mins=pd.DatetimeIndex(t[i0:i1]); end5=(mins.minute%5==4)
        for P,st in stops.items():
            risk=e-st
            if risk<=0.005: continue
            if P=="P2":
                k=first((cl<=st-1e-9)&end5); a=k+1 if k<10**9 and k+1<len(op) else (k if k<10**9 else 10**9)
                lossp=(lambda a=a: 100*(op[a]-e) if a<len(op) else 100*(cl[-1]-e))
            else:
                a=first(adv<=st+1e-9); lossp=(lambda: -100*risk)
            for R in (1,2,3,0):
                b=first(fav>=e+R*risk-1e-9) if R else 10**9
                if a<=b and a<10**9: p=lossp()
                elif b<10**9: p=100*R*risk
                else: p=100*(cl[-1]-e)
                rows.append((size,P,R,1 if et<pd.Timestamp("2023-02-01") else 2,p-COST,100*risk))
d=pd.DataFrame(rows,columns="size stop R year pips risk".split())
g=d.groupby(["size","stop","R"]).agg(n=("pips","size"),wins=("pips",lambda x:(x>0).sum()),winpct=("pips",lambda x:round((x>0).mean()*100,1)),pips=("pips",lambda x:round(x.sum())),risk_med=("risk",lambda x:round(x.median(),1)),avgwin=("pips",lambda x:round(x[x>0].mean(),1)),avgloss=("pips",lambda x:round(x[x<=0].mean(),1))).reset_index()
y=d.pivot_table(index=["size","stop","R"],columns="year",values="pips",aggfunc="sum").round().reset_index(); g["y1"]=y[1].values; g["y2"]=y[2].values
print(B); pd.set_option("display.width",200); print(g.to_string(index=False)); g.to_csv(ROOT/"research_pdca/cut_fast/results.csv",index=False)
