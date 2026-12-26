"""SWEEP (c) entry timing, (d) spread, (e) two-feature interactions. TRAIN only."""
import numpy as np, pandas as pd
from common import *
mkt = train_market(); d = load_trades("SWEEP"); ts = mkt.ts
d["i"] = np.searchsorted(ts, d.entry_time.values.astype("datetime64[ns]")); yrs = d.year.values
def run_from(r, i, entry, stop, target, deadline, cost=COST_PIPS):
    k, px, why = mkt.run(i, r.side, stop, target, deadline)
    g = r.side * (px - entry) / PIP - cost
    return g / (r.side * (entry - stop) / PIP), g
print("== (c) limit entry at a better price (same stop, same target, deadline = original 24h from signal close); unfilled = no trade")
rows = [summ(d.post_R, d.post_pips, yrs, "baseline market entry")]
def limit(label, pricef, wait_min, keep=None):
    R, P, Y, miss_R = [], [], [], []
    for n_, r in enumerate(d.itertuples()):
        if keep is not None and not keep[n_]: continue
        lim = pricef(r)
        if r.side * (lim - r.entry) >= 0:  # limit not better than market: take market
            R.append(r.post_R); P.append(r.post_pips); Y.append(r.year); continue
        end = np.searchsorted(ts, np.datetime64(r.entry_time + pd.Timedelta(minutes=wait_min), "ns"))
        end = min(end, mkt.week_last[r.i] + 1)
        # long buys at ask: filled when ask low <= lim ; short sells at bid: bid high >= lim
        hit = (mkt.al[r.i:end] <= lim) if r.side > 0 else (mkt.bh[r.i:end] >= lim)
        # cancel if the target is reached first (on exit side) before fill
        tg = (mkt.bh[r.i:end] >= r.target) if r.side > 0 else (mkt.al[r.i:end] <= r.target)
        if not hit.any() or (tg.any() and tg.argmax() < hit.argmax()): miss_R.append(r.post_R); continue
        j = r.i + int(hit.argmax())
        # same bar may also touch the stop -> Market.run starts at bar j and books the stop (conservative)
        x = run_from(r, j, lim, r.stop, r.target, r.entry_time + pd.Timedelta(hours=24)); R.append(x[0]); P.append(x[1]); Y.append(r.year)
    s = summ(R, P, Y, label); s["missed_n"] = len(miss_R); s["missed_baseR"] = np.mean(miss_R) if miss_R else np.nan
    return s
for w in (60, 240):
    rows.append(limit(f"limit at the level, wait {w}m", lambda r: r.level, w))
    for f in (0.25, 0.5):
        rows.append(limit(f"limit {f:.2f} of the way to the stop, wait {w}m", lambda r, f=f: r.entry - r.side * f * r.stop_pips * PIP, w))
    for p in (3, 5):
        rows.append(limit(f"limit {p} pips better, wait {w}m", lambda r, p=p: r.entry - r.side * p * PIP, w))
show(rows)
print("\n== (c) delayed / confirmed market entry (stop and target prices unchanged; R on new risk)")
rows = []
for N in (5, 15, 30):
    for cond in ("any", "favourable", "adverse"):
        R, P, Y = [], [], []
        for r in d.itertuples():
            j = np.searchsorted(ts, np.datetime64(r.entry_time + pd.Timedelta(minutes=N), "ns"))
            if j > mkt.week_last[r.i]: continue
            # stop/target touched before j -> no entry
            if r.side > 0: dead = (mkt.bl[r.i:j] <= r.stop).any() or (mkt.bh[r.i:j] >= r.target).any()
            else: dead = (mkt.ah[r.i:j] >= r.stop).any() or (mkt.al[r.i:j] <= r.target).any()
            if dead: continue
            e = mkt.entry_price(j, r.side); mv = r.side * (e - r.entry)
            if cond == "favourable" and mv <= 0: continue
            if cond == "adverse" and mv > 0: continue
            if r.side * (e - r.stop) <= 0 or r.side * (r.target - e) < 0.5 * r.side * (e - r.stop): continue
            x = run_from(r, j, e, r.stop, r.target, r.entry_time + pd.Timedelta(hours=24)); R.append(x[0]); P.append(x[1]); Y.append(r.year)
        rows.append(summ(R, P, Y, f"enter {N} min later, {cond}"))
show(rows)
# M5 confirmation: first M5 close (within 60 min) beyond the signal bar's close in trade direction
print("\n== (d) spread at entry")
d["cost_ratio"] = (d.spread_pips + 0.3) / d.stop_pips
print("cost(spread+0.3)/stop quantiles", d.cost_ratio.quantile([.1,.25,.5,.75,.9,.99]).round(3).tolist())
print(d.groupby("hour").agg(n=("post_R","size"), spread=("spread_pips","median"), stop=("stop_pips","median"), cost_ratio=("cost_ratio","median"), meanR=("post_R","mean")).round(3))
b = pd.qcut(d.cost_ratio, 4); print(d.groupby(b, observed=True).agg(n=("post_R","size"), win=("post_pips", lambda x: (x>0).mean()), meanR=("post_R","mean"), stop=("stop_pips","median")).round(3))
print("corr cost_ratio vs stop_pips (spearman)", d[["cost_ratio","stop_pips"]].corr(method="spearman").iloc[0,1].round(3))
print("within stop>=12: spread<=0.2 vs >0.2:"); g=d[d.stop_pips>=12]; print(g.groupby(g.spread_pips>0.2001).post_R.agg(["size","mean"]).round(3))
print("gross (zero extra cost, zero spread) mean pips: mid-to-mid approx =", (d.post_pips + 0.3 + d.spread_pips).mean().round(2), " net", d.post_pips.mean().round(2))

print("\n== (e) candidate conditions, per year, and pairwise")
C = {"stop>=12": d.stop_pips >= 12, "pierce>=7": d.pierce_pips >= 7, "pierce>=5": d.pierce_pips >= 5, "pdir_align": d.prev_day_dir_align == 1,
     "body_with": d.sig_body_with_trade == 1, "entry_h13-15": d.hour.between(13, 15), "entry_h>=13": d.hour >= 13, "atr_pct>=33": d.atr14_pctile >= 33,
     "h4_not_against": d.h4_trade_align >= 0, "rr<=3": d.rr <= 3, "spread<=0.2": d.spread_pips <= 0.2001, "short": d.side < 0,
     "mon_or_thu": d.weekday.isin([0, 3])}
rows = []
for k, m in C.items():
    rows.append(summ(d.post_R[m], d.post_pips[m], yrs[m], k)); rows.append(summ(d.post_R[~m], d.post_pips[~m], yrs[~m], "  NOT " + k))
show(rows)
keys = ["stop>=12", "pierce>=7", "pdir_align", "body_with", "entry_h>=13", "atr_pct>=33", "rr<=3"]
rows = []
for a in range(len(keys)):
    for b_ in range(a + 1, len(keys)):
        m = C[keys[a]] & C[keys[b_]]; rows.append(summ(d.post_R[m], d.post_pips[m], yrs[m], f"{keys[a]} & {keys[b_]}"))
show(rows)
print("\n2x2 stop>=12 x pdir_align"); print(d.groupby([C["stop>=12"].rename("stop>=12"), C["pdir_align"].rename("pdir_align")]).post_R.agg(["size","mean"]).round(3))
print("2x2 stop>=12 x pierce>=7"); print(d.groupby([C["stop>=12"].rename("stop>=12"), C["pierce>=7"].rename("pierce>=7")]).post_R.agg(["size","mean"]).round(3))
print("2x2 stop>=12 x entry_h>=13"); print(d.groupby([C["stop>=12"].rename("stop>=12"), C["entry_h>=13"].rename("h>=13")]).post_R.agg(["size","mean"]).round(3))
print("2x2 pdir_align x entry_h>=13"); print(d.groupby([C["pdir_align"].rename("pdir"), C["entry_h>=13"].rename("h>=13")]).post_R.agg(["size","mean"]).round(3))
print("pdir_align by side/year"); print(d.groupby([C["pdir_align"].rename("pdir"), "year"]).post_R.agg(["size","mean"]).round(3)); print(d.groupby([C["pdir_align"].rename("pdir"), "side_name"]).post_R.agg(["size","mean"]).round(3))
print("pdir_align by half-year"); print(d.groupby([C["pdir_align"].rename("pdir"), d.entry_time.dt.to_period("2Q")]).post_R.agg(["size","mean"]).round(2).unstack(0))
print("stop>=12 by half-year"); print(d.groupby([C["stop>=12"].rename("s"), d.entry_time.dt.to_period("2Q")]).post_R.agg(["size","mean"]).round(2).unstack(0))
