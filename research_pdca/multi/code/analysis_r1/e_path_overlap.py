"""ORB TRAIN: break-bar size on all first breaks, loss decomposition by path, overlap across pairs."""
import warnings; warnings.filterwarnings("ignore")
from common import *
from b_bins import table
pd.set_option("display.width",250)
u=pd.concat([pd.read_csv(OUT/"analysis_r1"/f"orb_unfiltered_{p}.csv") for p in PAIRS],ignore_index=True)
u["R"]=u.post_R; u["win"]=(u.R>0).astype(int); u["al"]=u.prev_day_dir_align
print("##### break-bar size, ALL first breaks (with and against)")
table(u,"sig_range_pctl60",cuts=[0,40,55,67,80,90,100])
print("against only"); table(u[u.al==-1],"sig_range_pctl60",cuts=[0,55,67,80,90,100])
print("with only"); table(u[u.al==1],"sig_range_pctl60",cuts=[0,55,67,80,90,100])
table(u,"sig_range_atr",cuts=[0,1.0,1.3,1.6,2.0,2.5,9])
table(u[u.al==1],"sig_range_atr",cuts=[0,1.0,1.3,1.6,2.0,2.5,9])
table(u,"sig_range_asiar",cuts=[0,.35,.5,.7,.9,1.2,9])
t=load("ORB")
print("##### exit decomposition (filtered trades)")
g=t.groupby("post_exit_reason"); print(pd.DataFrame({"n":g.R.size(),"R":g.R.mean(),"sum":g.R.sum(),"mfe":g.post_mfe_R.mean(),"mae":g.post_mae_R.mean(),"min":g.post_min_in_trade.median()}).round(3))
print(t.pivot_table(index="post_exit_reason",columns="pair",values="R",aggfunc=["size","sum"]).round(1))
st=t[t.post_exit_reason=="stop"]
print("stopped trades: MFE before stop (R) distribution", st.post_mfe_R.describe().round(3).to_dict())
for th in (0.25,0.5,0.75):
    print(f" stopped after reaching +{th}R: {(st.post_mfe_R>=th).sum()} of {len(st)}; per pair", st.groupby('pair').apply(lambda s:(s.post_mfe_R>=th).mean()).round(2).to_dict())
print(" stopped within 30/60/120 min:", [(st.post_min_in_trade<=m).mean().round(2) for m in (30,60,120)])
tm=t[t.post_exit_reason=="time"]; print("time exits: mean R",tm.R.mean().round(3),"share positive",(tm.R>0).mean().round(2), tm.groupby("pair").R.mean().round(3).to_dict())
print("winners: MAE distribution", t[t.post_exit_reason=="target"].post_mae_R.quantile([.25,.5,.75,.9]).round(2).to_dict())
print("##### overlap")
t["date"]=t.entry_time.dt.normalize()
dd=t.groupby("date").agg(n=("R","size"),sumR=("R","sum"),meanR=("R","mean"))
print(dd.groupby("n").agg(days=("sumR","size"),meanR_per_trade=("meanR","mean"),sd_daysum=("sumR","std"),worst=("sumR","min"),best=("sumR","max")).round(3))
print("share of trades on days with >=3 trades:", (t.groupby("date").R.transform("size")>=3).mean().round(3))
# currency exposure: net USD / JPY / EUR bet per day
exp={"EURUSD":{"EUR":1,"USD":-1},"GBPUSD":{"GBP":1,"USD":-1},"USDJPY":{"USD":1,"JPY":-1},"AUDUSD":{"AUD":1,"USD":-1},"EURJPY":{"EUR":1,"JPY":-1}}
rows=[]
for r in t.itertuples():
    for c,s in exp[r.pair].items(): rows.append((r.date,c,s*r.side,r.R,r.pair))
e=pd.DataFrame(rows,columns=["date","ccy","s","R","pair"])
k=e.groupby(["date","ccy"]).agg(net=("s","sum"),n=("s","size"),R=("R","mean")).reset_index()
print("same-currency same-direction stacks (|net| trades on one currency):"); print(k.groupby(k.net.abs()).agg(cases=("R","size"),meanR=("R","mean")).round(3))
# pairwise correlation of R on shared days, same currency-direction
piv=t.pivot_table(index="date",columns="pair",values="R")
print("pairwise corr of R on days both traded (n):")
for i,a in enumerate(PAIRS):
    for b in PAIRS[i+1:]:
        s=piv[[a,b]].dropna(); print(f"  {a}-{b} n={len(s)} corr={s[a].corr(s[b]):+.2f}",end=";")
print()
table(t,"cosig_confirm_n",cuts=[-1,0,1,2,4])
t["first_of_day"]=(t.groupby("date").entry_time.rank(method="first")==1).astype(int)
t["rank_in_day"]=t.groupby("date").entry_time.rank(method="first")
table(t,"rank_in_day",cuts=[0,1,2,5])
# portfolio: cap one trade per day (first signal; ties -> all at same time kept?) vs all
first=t[t.rank_in_day==1]
def dd_(s): c=s.cumsum(); return (c.cummax()-c).max()
for name,s in (("all",t),("first signal of the day only",first),("max 2 per day",t[t.rank_in_day<=2])):
    s=s.sort_values("entry_time"); m=s.groupby("ym").R.sum()
    print(f"{name}: n={len(s)} meanR={s.R.mean():+.3f} total={s.R.sum():+.1f} maxDD={dd_(s.R):.1f} worst month={m.min():+.1f}")
