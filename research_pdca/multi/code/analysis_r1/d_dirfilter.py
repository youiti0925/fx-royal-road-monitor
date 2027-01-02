"""Direction filter: with vs against previous day, by strength of the previous day (TRAIN, all first breaks)."""
import warnings; warnings.filterwarnings("ignore")
from common import *
u=pd.concat([pd.read_csv(OUT/"analysis_r1"/f"orb_unfiltered_{p}.csv") for p in PAIRS],ignore_index=True)
u["R"]=u.post_R; u["win"]=(u.R>0).astype(int); u["al"]=u.prev_day_dir_align
u["ym"]=pd.to_datetime(u.entry_time).dt.to_period("M")
pd.set_option("display.width",250)
def tab(u,key):
    g=u.groupby([key,"al"],observed=True).R.agg(["size","mean"]).unstack()
    pp=u.pivot_table(index=key,columns=["pair"],values="R",aggfunc="mean",observed=True)
    w=u[u.al==1].pivot_table(index=key,columns="pair",values="R",aggfunc="mean",observed=True)[PAIRS]
    ag=u[u.al==-1].pivot_table(index=key,columns="pair",values="R",aggfunc="mean",observed=True)[PAIRS]
    print(g.round(3).to_string()); print("with - against per pair"); print((w-ag).round(3).to_string())
print("ALL first breaks:",len(u),round(u.R.mean(),3)); print(u.groupby("al").R.agg(["size","mean"]).round(3))
print(u.pivot_table(index="al",columns="pair",values="R",aggfunc="mean")[PAIRS].round(3))
# bootstrap diff with - against by month
rng=np.random.default_rng(1); ms=u.ym.unique(); gb={m:g for m,g in u.groupby("ym")}; ds=[]
for _ in range(2000):
    s=pd.concat([gb[m] for m in rng.choice(ms,len(ms))]); ds.append(s.R[s.al==1].mean()-s.R[s.al==-1].mean())
print("with-against pooled diff",round(u.R[u.al==1].mean()-u.R[u.al==-1].mean(),3),np.percentile(ds,[2.5,97.5]).round(3))
for f,cuts in (("prev_body_frac",[0,.25,.5,.75,1]),("prev_range_over_adr",[0,.75,1.0,1.3,9]),("prev_range_pctl60",[0,33,67,100]),("consec_days_same_dir",[0,1,2,20]),("sig_range_pctl60",[0,64,88,100]),("hour",[7,8,9,12]),("asia_over_adr",[0,.25,.4,.55,9])):
    print("=====",f); u["b"]=pd.cut(u[f],cuts); tab(u,"b")
# strong previous day defined two ways
u["strong"]=(u.prev_body_frac>=0.5)&(u.prev_range_over_adr>=1.0)
print("===== strong prev day (body>=0.5 & range>=ADR)"); tab(u,"strong")
# by half-year: is the with-against premium stable?
u["hy"]=pd.to_datetime(u.entry_time).dt.year.astype(str)+"H"+((pd.to_datetime(u.entry_time).dt.month>6)+1).astype(str)
print("===== half-year"); tab(u,"hy")
