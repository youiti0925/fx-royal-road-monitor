import pickle,pandas as pd,numpy as np,sys
sys.argv=["v","1","69"]
import v; v.MODE_GAPTR=1; v.WARM=69
d=v.prep(v.load())
O=pickle.load(open("op_trades.pkl","rb"))
print("spread diff bars:",(np.abs(O["spread"]/1e-4-d.spr.to_numpy())>1e-9).sum(), "atr maxdiff",np.nanmax(np.abs(O["atr"]-d.atr.to_numpy())), (np.isnan(O["atr"])!=d.atr.isna().to_numpy()).sum())
cells=pd.read_pickle("cells_1_69.pkl")
tot=0;nd=0
for key,df in cells.items():
    if key[0]=="SWITCH": continue
    ok_=f"{key[0]}|{key[1]}|{key[2] if key[2] else '-'}|{key[3]}"
    T=O["TRADES"][ok_]
    a=pd.DataFrame({"k":T["k"],"s":T["s"],"Po":T["P"],"xo":T["x"],"why":T["why"]})
    m=df.merge(a,on=["k","s"],how="outer",indicator=True)
    bad=m[(m._merge!="both")|((m.P-m.Po).abs()>1e-6)]
    tot+=len(m);nd+=len(bad)
    if len(bad) and key[1]==24 and key[0]=="FADE" and key[2]==1.5:
        b=bad.copy(); b["t"]=d.t.to_numpy()[b.k.to_numpy()+1]; b["spr_e"]=d.spr.to_numpy()[b.k+1]; b["spr_x"]=d.spr.to_numpy()[b.x.fillna(0).astype(int)]
        print(ok_); print(b.drop(columns=["_merge","D","R"]).head(12).to_string())
print(tot,nd)
