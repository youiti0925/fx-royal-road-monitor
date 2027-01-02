"""Increment of each ORB candidate on top of the kept package (skip Monday + signal hour <= 10), TRAIN."""
import warnings; warnings.filterwarnings("ignore")
exec(open("h_candidates.py").read().split("def ev(")[0].split('print("##### overnight')[0])
base=w[(w.signal_bar.dt.weekday!=0)&(w.signal_bar.dt.hour<=10)].copy()
def dd(s):
    s=s.sort_values("entry_time"); c=s.R.cumsum(); return (c.cummax()-c).max(), s.groupby("ym").R.sum().min()
def ev(name,k):
    k=k.fillna(True); s=base
    imp=sum(s[(s.pair==p)&k].R.mean()>s[s.pair==p].R.mean() for p in PAIRS)
    rng=np.random.default_rng(7); ms=s.ym.unique(); ds=[]
    idx={m:np.where(s.ym.values==m)[0] for m in ms}; R=s.R.values; K=k.values
    for _ in range(2000):
        ii=np.concatenate([idx[m] for m in rng.choice(ms,len(ms))]); ds.append(R[ii][K[ii]].mean()-R[ii].mean())
    lo,hi=np.percentile(ds,[2.5,97.5]); d0=dd(s); d1=dd(s[k])
    print(f"{name}: n {len(s)}->{k.sum()} R {s.R.mean():+.3f}->{s[k].R.mean():+.3f} win {s[k].win.mean()*100:.1f}/BE {be(s[k].R)*100:.1f} (base {s.win.mean()*100:.1f}/{be(s.R)*100:.1f}) diff CI [{lo:+.3f},{hi:+.3f}] removed @ {s[~k].R.mean():+.3f}; improved {imp}/5; maxDD {d0[0]:.1f}->{d1[0]:.1f} worst month {d0[1]:+.1f}->{d1[1]:+.1f}\n   "+" ".join(f"{p[:6]} {s[s.pair==p].R.mean():+.3f}->{s[(s.pair==p)&k].R.mean():+.3f}" for p in PAIRS))
ev("A67",base.sig_range_pctl60>=67); ev("A80",base.sig_range_pctl60>=80); ev("B.14",base.night_adr>=0.14); ev("B.07",base.night_adr>=0.07)
ev("A67+B.14",(base.sig_range_pctl60>=67)&(base.night_adr>=0.14)); ev("A80+B.14",(base.sig_range_pctl60>=80)&(base.night_adr>=0.14))
ev("n_sofar_with>=1",base.n_sofar_with>=1)
from b_bins import table
table(base,"sig_range_pctl60",cuts=[0,55,67,80,90,100]); table(base,"night_adr",cuts=[-1,.07,.14,.22,.35,9])
hy=base.entry_time.dt.year.astype(str)+"H"+((base.entry_time.dt.month>6)+1).astype(str)
for nm,k in (("A67",base.sig_range_pctl60>=67),("B.14",base.night_adr>=0.14)):
    print(nm,"removed-trade mean R by half-year:",base[~k.fillna(True)].groupby(hy).R.agg(["size","mean"]).round(3).to_dict("index"))
for nm,k in (("A80",base.sig_range_pctl60>=80),):
    kk=k.fillna(True); print(nm,"kept / removed mean R by half-year:",{h:(round(base[kk&(hy==h)].R.mean(),3),round(base[~kk&(hy==h)].R.mean(),3),int((~kk&(hy==h)).sum())) for h in sorted(hy.unique())})
mon=w[w.signal_bar.dt.weekday==0]; hm=mon.entry_time.dt.year.astype(str)+"H"+((mon.entry_time.dt.month>6)+1).astype(str)
print("Monday trades (with) by half-year:",mon.groupby(hm).R.agg(["size","mean"]).round(3).to_dict("index"))
print("A80 on all WITH (original baseline): ", {p:(round(w[w.pair==p].R.mean(),3),round(w[(w.pair==p)&(w.sig_range_pctl60>=80)].R.mean(),3)) for p in PAIRS})
print("share kept by A80 per pair:",base.groupby("pair").apply(lambda s:(s.sig_range_pctl60>=80).mean()).round(2).to_dict(), "by hour:",base.groupby(base.signal_bar.dt.hour).apply(lambda s:(s.sig_range_pctl60>=80).mean()).round(2).to_dict())
