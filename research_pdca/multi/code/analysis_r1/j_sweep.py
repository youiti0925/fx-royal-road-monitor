"""SWEEP TRAIN: candidate multi-pair causes, and what is left after removing them (vs random entry -0.048)."""
import warnings; warnings.filterwarnings("ignore")
from common import *
from b_bins import table, be
t=load("SWEEP"); t["cost_R"]=(t.spread_pips+0.3)/t.risk_pips
sb=t.signal_bar.dt.hour
def ev(name,k,s=t):
    k=k.fillna(True)
    imp=sum(s[(s.pair==p)&k].R.mean()>s[s.pair==p].R.mean() for p in PAIRS)
    rng=np.random.default_rng(7); ms=s.ym.unique(); idx={m:np.where(s.ym.values==m)[0] for m in ms}; R=s.R.values; K=k.values; ds=[]; ab=[]
    for _ in range(2000):
        ii=np.concatenate([idx[m] for m in rng.choice(ms,len(ms))]); ds.append(R[ii][K[ii]].mean()-R[ii].mean()); ab.append(R[ii][K[ii]].mean())
    lo,hi=np.percentile(ds,[2.5,97.5]); alo,ahi=np.percentile(ab,[2.5,97.5])
    print(f"{name}: n {len(s)}->{k.sum()} R {s.R.mean():+.3f}->{s[k].R.mean():+.3f} [{alo:+.3f},{ahi:+.3f}] win {s[k].win.mean()*100:.1f}/BE {be(s[k].R)*100:.1f}; diff CI [{lo:+.3f},{hi:+.3f}]; removed {(~k).sum()} @ {s[~k].R.mean():+.3f}; improved {imp}/5\n   "+" ".join(f"{p[:6]} {s[s.pair==p].R.mean():+.3f}->{s[(s.pair==p)&k].R.mean():+.3f}" for p in PAIRS))
table(t,"stop_over_adr",cuts=[0,.08,.10,.12,.14,.17,.21,.27,2]); table(t,"stop_pctl60",cuts=[-1,15,30,45,60,75,90,100]); table(t,"cost_R",cuts=[0,.02,.03,.045,.06,.09,1])
ev("S-A stop >= 0.12 ADR20",t.stop_over_adr>=0.12); ev("S-A' stop >= 30th pctl of trailing H1 ranges",t.stop_pctl60>=30); ev("S-A'' stop >= 0.75 ATR14",t.stop_atr>=0.75)
ev("S-B cost<=0.06R",t.cost_R<=0.06)
ev("R1-S1 raw 12 pips",t.risk_pips>=12)
ev("R2-S2 with pdir or signal bar>=12h",(t.prev_day_dir_align==1)|(sb>=12))
ev("R3-S2 no 15h bar",sb<=14)
ev("S-C rr<=2.5",t.rr<=2.5)
ev("S-D rv_ratio_5_60>=0.88",t.rv_ratio_5_60>=0.88)
k=t.stop_over_adr.fillna(1)>=0.12
print("--- after S-A:"); s=t[k]
print(s.pivot_table(index=s.prev_day_dir_align,columns="pair",values="R",aggfunc="mean").round(3)); print(s.groupby("prev_day_dir_align").R.agg(["size","mean"]).round(3))
print(s.groupby(s.signal_bar.dt.hour).R.agg(["size","mean"]).round(3).T)
hy=s.entry_time.dt.year.astype(str)+"H"+((s.entry_time.dt.month>6)+1).astype(str); print(s.pivot_table(index=hy,columns="pair",values="R").round(3)); print(s.groupby(hy).R.agg(["size","mean"]).round(3).T)
ev("after S-A: R2-S2",((s.prev_day_dir_align==1)|(s.signal_bar.dt.hour>=12)),s)
ev("after S-A: with pdir only",(s.prev_day_dir_align==1),s)
ev("after S-A: rv_ratio>=0.88",s.rv_ratio_5_60>=0.88,s)
ev("after S-A: rr<=2.5",s.rr<=2.5,s)
ev("frozen-like neutral: S-A + R2-S2 + R3-S2",(t.stop_over_adr>=0.12)&((t.prev_day_dir_align==1)|(sb>=12))&(sb<=14))
print("=== after S-A, against pdir, by signal-bar block per pair")
ag=s[s.prev_day_dir_align==-1]; blk=pd.cut(ag.signal_bar.dt.hour,[6,11,14,15],labels=["07-11","12-14","15"])
print(ag.pivot_table(index=blk,columns="pair",values="R",aggfunc="mean",observed=True).round(3)); print(ag.groupby(blk,observed=True).R.agg(["size","mean"]).round(3).T)
wi=s[s.prev_day_dir_align==1]; blk=pd.cut(wi.signal_bar.dt.hour,[6,11,14,15],labels=["07-11","12-14","15"])
print("with pdir"); print(wi.pivot_table(index=blk,columns="pair",values="R",aggfunc="mean",observed=True).round(3)); print(wi.groupby(blk,observed=True).R.agg(["size","mean"]).round(3).T)
hy=wi.entry_time.dt.year.astype(str)+"H"+((wi.entry_time.dt.month>6)+1).astype(str); print("with pdir after S-A by half-year",wi.groupby(hy).R.agg(["size","mean"]).round(3).to_dict("index"))
ev("M-S1+M-S2 vs original: stop>=0.12ADR & with pdir",(t.stop_over_adr>=0.12)&(t.prev_day_dir_align==1))
ev("with pdir alone vs original",(t.prev_day_dir_align==1))
m=t[(t.stop_over_adr.fillna(1)>=0.12)&(t.prev_day_dir_align==1)].sort_values("entry_time"); c=m.R.cumsum(); print("S1+S2 TRAIN maxDD",round((c.cummax()-c).max(),1),"worst month",round(m.groupby("ym").R.sum().min(),1),"trades/pair-month",round(len(m)/120,2))
