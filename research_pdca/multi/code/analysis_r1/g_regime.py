"""Regime (TRAIN only): do the variables that changed after 2025-07 (range level, Asian width, Asian/daily ratio,
overnight move) separate ORB winners from losers inside TRAIN?  Day tables are cut to TRAIN before any use."""
import warnings; warnings.filterwarnings("ignore")
from common import *
from b_bins import table
pd.set_option("display.width",250)
t=load("ORB"); t["date"]=t.entry_time.dt.normalize()
parts=[]
for p in PAIRS:
    d=pd.read_pickle(OUT/f"build_{p}.pkl")["days"]; d=d[(d.index>="2022-01-01")&(d.index<"2024-01-01")].copy()
    med_r, med_a = d.range.median(), d.asia.median()
    d["range_rel20"]=(d.range/med_r).rolling(20,min_periods=15).mean().shift(1)     # known before the day
    d["asia_rel"]=d.asia/med_a                                                      # today's Asian width, known at 07:00
    d["asia_rel20"]=(d.asia/med_a).rolling(20,min_periods=15).mean().shift(1)
    d["asia_ratio20"]=d.asia_ratio.rolling(20,min_periods=15).mean().shift(1)
    d["night_rel"]=d.gap_night.abs()/med_r                                          # NY close -> 07:00, known at 07:00
    d["night_align_raw"]=d.gap_night/med_r
    d["brk1r_20"]=d.brk_1r.rolling(20,min_periods=10).mean().shift(1)               # trailing break follow-through
    d["pair"]=p; d["date"]=d.index; parts.append(d)
D=pd.concat(parts); t=t.merge(D[["pair","date","range_rel20","asia_rel","asia_rel20","asia_ratio20","night_rel","night_align_raw","brk1r_20"]],on=["pair","date"],how="left")
t["night_align"]=t.night_align_raw*t.side
t["night_share_of_asia"]=(t.night_align_raw.abs()*0+1)  # placeholder not used
for f,c in (("range_rel20",[0,.8,.95,1.1,1.3,9]),("asia_rel",[0,.7,.9,1.1,1.4,9]),("asia_rel20",[0,.8,.95,1.1,1.3,9]),("asia_ratio20",[0,.4,.45,.5,.55,2]),("night_rel",[-1,.08,.16,.27,.45,9]),("night_align",[-9,-.2,-.05,.05,.2,9]),("brk1r_20",[-1,.3,.4,.5,1])):
    table(t,f,cuts=c)
# pair-month level: mean R vs regime
t["rr"]=t.range_rel20
m=t.groupby(["pair","ym"]).agg(R=("R","mean"),n=("R","size"),range_rel=("range_rel20","mean"),asia_ratio=("asia_ratio20","mean"),night=("night_rel","mean")).dropna()
print("pair-month corr of mean R with regime (n=%d):"%len(m), m[["R","range_rel","asia_ratio","night"]].corr(method="spearman").R.round(3).to_dict())
print("per pair spearman R~range_rel:", {p:round(g.R.corr(g.range_rel,method='spearman'),2) for p,g in m.reset_index().groupby('pair')})
