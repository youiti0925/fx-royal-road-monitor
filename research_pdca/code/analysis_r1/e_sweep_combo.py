"""SWEEP: thresholds, stability by quarter, exits on the filtered set. TRAIN only."""
import numpy as np, pandas as pd
from common import *
mkt = train_market(); d = load_trades("SWEEP"); ts = mkt.ts
d["i"] = np.searchsorted(ts, d.entry_time.values.astype("datetime64[ns]")); d["q"] = d.entry_time.dt.to_period("Q")
def S(m, label): return summ(d.post_R[m], d.post_pips[m], d.year[m].values, label)
print("== stop-distance threshold scan (skip below)"); show([S(d.stop_pips >= k, f"stop>={k}") for k in (0, 8, 9, 10, 11, 12, 13, 14, 16)])
print("== stop/ATR threshold scan"); show([S(d.stop_atr >= k, f"stop_atr>={k}") for k in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)])
print("== pierce threshold scan (all trades)"); show([S(d.pierce_pips >= k, f"pierce>={k}") for k in (1.2, 3, 4, 5, 6, 7, 8, 10, 12)])
print("== pierce threshold scan within stop>=12"); show([S((d.stop_pips >= 12) & (d.pierce_pips >= k), f"stop>=12 & pierce>={k}") for k in (1.2, 3, 4, 5, 6, 7, 8, 10)])
d["pierce_atr"] = d.pierce_pips / d.atr14_pips
print("== pierce/ATR scan"); show([S(d.pierce_atr >= k, f"pierce>={k} ATR") for k in (0.2, 0.3, 0.4, 0.5, 0.6, 0.8)])
print("quarters negative: stop<12:", (d[d.stop_pips < 12].groupby("q").post_R.mean() < 0).sum(), "/8 ; pierce<7:", (d[d.pierce_pips < 7].groupby("q").post_R.mean() < 0).sum(),
      "/8 ; pierce<5:", (d[d.pierce_pips < 5].groupby("q").post_R.mean() < 0).sum(), "/8")
for nm, m in (("stop>=12", d.stop_pips >= 12), ("stop>=12&pierce>=5", (d.stop_pips >= 12) & (d.pierce_pips >= 5)), ("stop>=12&pierce>=7", (d.stop_pips >= 12) & (d.pierce_pips >= 7)), ("pierce>=7", d.pierce_pips >= 7)):
    print(nm, "by quarter:", d[m].groupby("q").post_R.agg(["size", "mean"]).round(2).values.tolist())
f = d[d.stop_pips >= 12]
print("\nwithin stop>=12:"); 
for c, m in (("body_with", f.sig_body_with_trade == 1), ("pdir_align", f.prev_day_dir_align == 1), ("entry h>=13", f.hour >= 13), ("atr_pct>=33", f.atr14_pctile >= 33), ("rr<=3", f.rr <= 3), ("long", f.side > 0)):
    print(f"  {c}: yes n {m.sum()} meanR {f.post_R[m].mean():+.3f} [2022 {f.post_R[m & (f.year==2022)].mean():+.3f}, 2023 {f.post_R[m & (f.year==2023)].mean():+.3f}] | no n {(~m).sum()} meanR {f.post_R[~m].mean():+.3f} [2022 {f.post_R[~m & (f.year==2022)].mean():+.3f}, 2023 {f.post_R[~m & (f.year==2023)].mean():+.3f}]")
print("  hour table within stop>=12 & pierce>=5:"); g = d[(d.stop_pips >= 12) & (d.pierce_pips >= 5)]; print(g.groupby("hour").post_R.agg(["size", "mean"]).round(2).T)
print("  why are small pierces bad? stopped share / minutes:", d.groupby(d.pierce_pips >= 7).agg(n=("post_R", "size"), stopped=("post_exit_reason", lambda x: (x == "stop").mean()), med_min=("post_min_in_trade", "median"), mfeR=("post_mfe_R", "median"), stop=("stop_pips", "median"), rr=("rr", "median")).round(2))

print("\n== exits on the filtered set")
def run(r, stop, target, hours=24, be_at=None, be_to=0.0, deadline=None):
    """be_at: once the exit-side quote has moved be_at*R in favour (bar close basis not needed: touch), stop moves to entry + be_to*R from the NEXT bar."""
    side = r.side; risk = side * (r.entry - stop)
    dl = r.entry_time + pd.Timedelta(hours=hours) if deadline is None else deadline
    if be_at is None:
        k, px, why = mkt.run(r.i, side, stop, target, dl)
    else:
        trig = r.entry + side * be_at * risk
        j = int(np.searchsorted(ts, np.datetime64(dl, "ns"))); end = min(j, mkt.week_last[r.i] + 1)
        hit = (mkt.bh[r.i:end] >= trig) if side > 0 else (mkt.al[r.i:end] <= trig)
        k, px, why = mkt.run(r.i, side, stop, target, dl)
        if hit.any() and r.i + int(hit.argmax()) < k:
            k2 = r.i + int(hit.argmax()) + 1
            k, px, why = mkt.run(k2, side, r.entry + side * be_to * risk, target, dl)
    g = side * (px - r.entry) / PIP - COST_PIPS
    return g / (risk / PIP), g
def variant(g, label, targf=None, **kw):
    R, P = [], []
    for r in g.itertuples():
        tg = targf(r) if targf else r.target
        x = run(r, r.stop, tg, **kw); R.append(x[0]); P.append(x[1])
    return summ(R, P, g.year.values, label)
for nm, g in (("stop>=12", d[d.stop_pips >= 12]), ("stop>=12 & pierce>=5", d[(d.stop_pips >= 12) & (d.pierce_pips >= 5)]), ("stop>=12 & pierce>=7", d[(d.stop_pips >= 12) & (d.pierce_pips >= 7)])):
    print("---", nm)
    rows = [variant(g, "mid target, 24h (as is)")]
    for tr in (1.0, 1.5, 2.0, 3.0):
        rows.append(variant(g, f"target min(mid, {tr}R)", lambda r, tr=tr: r.entry + r.side * min(abs(r.target - r.entry), tr * r.stop_pips * PIP)))
    for tr in (1.0, 1.5, 2.0):
        rows.append(variant(g, f"target {tr}R fixed", lambda r, tr=tr: r.entry + r.side * tr * r.stop_pips * PIP))
    for be in (0.75, 1.0, 1.5):
        rows.append(variant(g, f"mid target + stop to entry after +{be}R", be_at=be, be_to=0.0))
    rows.append(variant(g, "mid target + stop to +0.3R after +1R", be_at=1.0, be_to=0.3))
    for h in (4, 8): rows.append(variant(g, f"mid target, timeout {h}h", hours=h))
    R = []; P = []
    for r in g.itertuples():
        dl = r.entry_time.normalize() + pd.Timedelta(hours=20)
        x = run(r, r.stop, r.target, deadline=dl); R.append(x[0]); P.append(x[1])
    rows.append(summ(R, P, g.year.values, "mid target, exit 20:00 UTC same day"))
    show(rows)
    L = g[g.post_exit_reason == "stop"]; print("   stopped", len(L), "of", len(g), "; stopped with MFE>=1R:", int((L.post_mfe_R >= 1).sum()), " MFE>=1.5R:", int((L.post_mfe_R >= 1.5).sum()),
        "; rr median", g.rr.median().round(2), " rr>3 share", (g.rr > 3).mean().round(2), " rr>3 meanR", g.post_R[g.rr > 3].mean().round(3), " rr<=3 meanR", g.post_R[g.rr <= 3].mean().round(3))
