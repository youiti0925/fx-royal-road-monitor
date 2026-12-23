"""Candidate ORB rules on TRAIN: per pair and pooled, month-bootstrap of the improvement, replication on the
'against previous day' first breaks (never traded, not used in the feature scan)."""
import warnings; warnings.filterwarnings("ignore")
from common import *
from b_bins import table, be
pd.set_option("display.width",250)
u=pd.read_pickle(OUT/"analysis_r1"/"orb_unfiltered_breadth.pkl")
u["entry_time"]=pd.to_datetime(u.entry_time); u["ym"]=u.entry_time.dt.to_period("M"); u["signal_bar"]=pd.to_datetime(u.signal_bar)
parts=[]
for p in PAIRS:
    d=pd.read_pickle(OUT/f"build_{p}.pkl")["days"]; d=d[(d.index>="2022-01-01")&(d.index<"2024-01-01")].copy()
    d["night_pips"]=d.gap_night.abs(); d["pair"]=p; d["date"]=d.index; parts.append(d[["pair","date","night_pips","gap_night"]])
u=u.merge(pd.concat(parts),on=["pair","date"],how="left")
u["night_adr"]=u.night_pips/u.adr20_pips; u["night_asia"]=u.night_pips/u.asia_width_pips; u["night_al_adr"]=u.gap_night*u.side/u.adr20_pips
u["cost_R"]=(u.spread_pips+0.3)/u.risk_pips
w=u[u.al==1].copy(); a=u[u.al==-1].copy()
print("##### overnight move / ADR20"); 
for nm,s in (("WITH",w),("AGAINST",a)):
    print(nm); table(s,"night_adr",cuts=[-1,.07,.14,.22,.35,9]); table(s,"night_al_adr",cuts=[-9,-.2,-.07,.07,.2,9]); table(s,"cost_R",cuts=[0,.02,.03,.04,.06,1])
table(w,"night_asia",cuts=[-1,.15,.3,.5,.75,9])
def ev(name,keepfun):
    out=[]
    for nm,s in (("WITH",w),("AGAINST",a)):
        k=keepfun(s).fillna(True)
        imp=sum(s[(s.pair==p)&k].R.mean()>s[s.pair==p].R.mean() for p in PAIRS)
        rng=np.random.default_rng(7); ms=s.ym.unique(); gb={m:(g.R.values,keepfun(g).fillna(True).values) for m,g in s.groupby("ym")}; ds=[]
        for _ in range(2000):
            pick=rng.choice(ms,len(ms)); r=np.concatenate([gb[m][0] for m in pick]); kk=np.concatenate([gb[m][1] for m in pick]); ds.append(r[kk].mean()-r.mean())
        lo,hi=np.percentile(ds,[2.5,97.5]); rem=s[~k]
        out.append(f"  {nm}: n {len(s)}->{k.sum()}  R {s.R.mean():+.3f}->{s[k].R.mean():+.3f} (win {s[k].win.mean()*100:.1f}/BE {be(s[k].R)*100:.1f}) diff CI [{lo:+.3f},{hi:+.3f}] removed {len(rem)} @ {rem.R.mean():+.3f}; pairs improved {imp}/5: "+" ".join(f"{p[:6]} {s[s.pair==p].R.mean():+.3f}->{s[(s.pair==p)&k].R.mean():+.3f}({(~k[s.pair==p]).sum()} out @ {s[(s.pair==p)&~k].R.mean():+.2f})" for p in PAIRS))
    print(name); print("\n".join(out))
ev("O-A break bar pctl60 >= 67", lambda s: s.sig_range_pctl60>=67)
ev("O-A' break bar pctl60 >= 50", lambda s: s.sig_range_pctl60>=50)
ev("O-A'' break bar pctl60 >= 80", lambda s: s.sig_range_pctl60>=80)
ev("O-A3 break bar >= 0.35 x asia width", lambda s: s.sig_range_asiar>=0.35)
ev("O-A4 break bar >= 1.0 ATR14(H1)", lambda s: s.sig_range_atr>=1.0)
ev("O-B overnight move >= 0.07 ADR", lambda s: s.night_adr>=0.07)
ev("O-B' overnight move >= 0.14 ADR", lambda s: s.night_adr>=0.14)
ev("O-C cost <= 0.05R", lambda s: s.cost_R<=0.05)
ev("O-C' cost <= 0.04R", lambda s: s.cost_R<=0.04)
ev("O-D skip Monday", lambda s: s.signal_bar.dt.weekday!=0)
ev("O-E signal bar hour <=10", lambda s: s.signal_bar.dt.hour<=10)
ev("O-F signal bar = 07:00 only", lambda s: s.signal_bar.dt.hour==7)
ev("frozen (D+E)", lambda s: (s.signal_bar.dt.weekday!=0)&(s.signal_bar.dt.hour<=10))
ev("frozen + O-A", lambda s: (s.signal_bar.dt.weekday!=0)&(s.signal_bar.dt.hour<=10)&(s.sig_range_pctl60>=67))
ev("frozen + O-A + O-B", lambda s: (s.signal_bar.dt.weekday!=0)&(s.signal_bar.dt.hour<=10)&(s.sig_range_pctl60>=67)&(s.night_adr>=0.07))
ev("O-A + O-B", lambda s: (s.sig_range_pctl60>=67)&(s.night_adr>=0.07))
print("corr of removal flags (WITH):"); f=pd.DataFrame({"weakbar":w.sig_range_pctl60<67,"flatnight":w.night_adr<0.07,"mon":w.signal_bar.dt.weekday==0,"h11":w.signal_bar.dt.hour==11,"cost":w.cost_R>0.05}); print(f.corr().round(2)); print(f.mean().round(3).to_dict())
print("Monday x with/against:", u.groupby([u.signal_bar.dt.weekday==0,"al"]).R.agg(["size","mean"]).round(3).to_dict())
