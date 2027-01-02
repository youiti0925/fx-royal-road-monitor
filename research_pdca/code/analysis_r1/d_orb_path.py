"""ORB (b)-(e): path, stop/target/time exits, entry alternatives, spread, interactions. TRAIN only."""
import numpy as np, pandas as pd
from common import *
mkt = train_market(); d = load_trades("ORB"); ts = mkt.ts
d["i"] = np.searchsorted(ts, d.entry_time.values.astype("datetime64[ns]")); yrs = d.year.values
ctx = Context(mkt)
d["date"] = d.entry_time.dt.normalize()
d["hi"] = ctx.asia.hi.reindex(d.date).values; d["lo"] = ctx.asia.lo.reindex(d.date).values
d["width"] = (d.hi - d.lo) / PIP
d["ext_pips"] = d.side * (d.entry - d.level) / PIP          # how far beyond the range edge the fill is
d["ext_w"] = d.ext_pips / d.width
def run(r, stop=None, tr=1.0, clock=16, i=None, entry=None, cost=COST_PIPS, target=None, deadline=None):
    i = r.i if i is None else i; entry = mkt.entry_price(i, r.side) if entry is None else entry
    stop = r.stop if stop is None else stop
    risk = r.side * (entry - stop)
    if risk <= 0: return None
    target = entry + r.side * tr * risk if target is None else target
    dl = r.date + pd.Timedelta(hours=clock) if deadline is None else deadline
    if dl <= pd.Timestamp(ts[i]): return None
    k, px, why = mkt.run(i, r.side, stop, target, dl)
    g = r.side * (px - entry) / PIP - cost
    return g / (risk / PIP), g, why, k
base = [run(r) for r in d.itertuples()]
print("reproduce:", np.allclose([b[0] for b in base], d.post_R.values))
print("\n== path")
for name, g in (("stopped", d[d.post_exit_reason=="stop"]), ("target", d[d.post_exit_reason=="target"]), ("time", d[d.post_exit_reason=="time"])):
    print(name, len(g), "meanR", g.post_R.mean().round(3), "MFE_R q", g.post_mfe_R.quantile([.25,.5,.75,.9]).round(2).tolist(), "MAE_R q", g.post_mae_R.quantile([.25,.5,.75,.9]).round(2).tolist(),
          "min in trade q", g.post_min_in_trade.quantile([.25,.5,.75]).tolist())
L = d[d.post_exit_reason=="stop"]
print("stopped: share with MFE>=0.5R", (L.post_mfe_R>=.5).mean().round(3), ">=0.75R", (L.post_mfe_R>=.75).mean().round(3))
T = d[d.post_exit_reason=="time"]; print("time exits: win%", (T.post_pips>0).mean().round(3), "R quantiles", T.post_R.quantile([.1,.25,.5,.75,.9]).round(2).tolist())
print("ext_pips (fill beyond range edge) quantiles", d.ext_pips.quantile([.1,.25,.5,.75,.9]).round(1).tolist(), " ext/width", d.ext_w.quantile([.1,.25,.5,.75,.9]).round(2).tolist())
# after-stop: would the 1R target have been reached by 16:00 anyway?  and does price return inside the range before winning?
hit = []
for r, b in zip(d.itertuples(), base):
    if b[2] != "stop": continue
    end = np.searchsorted(ts, np.datetime64(r.date + pd.Timedelta(hours=16), "ns")); k = b[3]
    hit.append(((mkt.bh[k:end] >= r.target).any() if r.side > 0 else (mkt.al[k:end] <= r.target).any()) if end > k else False)
print("stopped then 1R target reached before 16:00:", np.mean(hit).round(3), "n", int(np.sum(hit)))

def variant(label, stopf=None, tr=1.0, clock=16, keep=None, **kw):
    R, P, Y = [], [], []
    for n_, r in enumerate(d.itertuples()):
        if keep is not None and not keep[n_]: continue
        x = run(r, stopf(r) if stopf else None, tr, clock, **kw)
        if x is None: continue
        R.append(x[0]); P.append(x[1]); Y.append(r.year)
    return summ(R, P, Y, label)
print("\n== exit variants (R on the variant's own risk)")
rows = [variant("baseline: stop mid, 1R, 16:00")]
for tr in (0.5, 0.75, 1.25, 1.5, 2.0, 9): rows.append(variant(f"stop mid, target {tr}R, 16:00", tr=tr))
for cl in (13, 14, 15, 18, 20, 21): rows.append(variant(f"stop mid, 1R, exit {cl}:00", clock=cl))
for tr in (1.5, 2.0, 9): rows.append(variant(f"stop mid, target {tr}R, exit 20:00", tr=tr, clock=20))
rows.append(variant("stop far side of range, 1R, 16:00", lambda r: r.lo if r.side > 0 else r.hi))
rows.append(variant("stop far side of range, 0.5R, 16:00", lambda r: r.lo if r.side > 0 else r.hi, tr=0.5))
rows.append(variant("stop far side, 1R, 20:00", lambda r: r.lo if r.side > 0 else r.hi, clock=20))
for q in (0.25, 0.75):
    rows.append(variant(f"stop at {q} into range from broken edge, 1R", lambda r, q=q: r.level - r.side * q * r.width * PIP))
h1 = ctx.h1
rows.append(variant("stop = signal bar far extreme - 2 pips, 1R", lambda r: (h1.bl.at[r.signal_bar] - 2*PIP) if r.side > 0 else (h1.bh.at[r.signal_bar] + 2*PIP)))
# target = fixed multiple of the range width from the edge
for m_ in (0.5, 1.0):
    R=[];P=[];Y=[]
    for r in d.itertuples():
        tg = r.level + r.side * m_ * r.width * PIP
        if r.side * (tg - r.entry) <= 2 * PIP: continue
        x = run(r, target=tg); R.append(x[0]); P.append(x[1]); Y.append(r.year)
    rows.append(summ(R, P, Y, f"stop mid, target = edge + {m_} x width"))
show(rows)

print("\n== open R at N minutes vs final")
for N in (30, 60, 120, 180):
    st = []
    for r, b in zip(d.itertuples(), base):
        j = np.searchsorted(ts, np.datetime64(r.entry_time + pd.Timedelta(minutes=N), "ns"))
        if j > b[3]: st.append(np.nan); continue
        px = mkt.bc[j-1] if r.side > 0 else mkt.ac[j-1]; st.append(r.side * (px - r.entry) / PIP / r.stop_pips)
    st = np.array(st); alive = np.isfinite(st); print(f"N={N}: alive {alive.sum()}")
    for lo, hi in ((-9, -0.5), (-0.5, 0), (0, 0.5), (0.5, 9)):
        m = alive & (st > lo) & (st <= hi)
        if m.sum(): print(f"    open R ({lo},{hi}]: n {m.sum()}, final win% {(d.post_pips[m]>0).mean()*100:.0f}, final R {d.post_R[m].mean():+.3f}, open R {st[m].mean():+.2f}, remaining {d.post_R[m].mean()-st[m].mean():+.3f}")

print("\n== (c) entry alternatives (stop = mid, target 1R from the actual fill, exit 16:00)")
rows = [variant("baseline (market after H1 close)")]
def limit(label, pricef, until_clock=12, keep=None, tr=1.0, clock=16):
    R, P, Y, miss = [], [], [], []
    for n_, r in enumerate(d.itertuples()):
        if keep is not None and not keep[n_]: continue
        lim = pricef(r)
        if r.side * (lim - r.entry) >= 0: x = run(r, tr=tr, clock=clock); R.append(x[0]); P.append(x[1]); Y.append(r.year); continue
        end = np.searchsorted(ts, np.datetime64(r.date + pd.Timedelta(hours=until_clock), "ns"))
        hitm = (mkt.al[r.i:end] <= lim) if r.side > 0 else (mkt.bh[r.i:end] >= lim)
        if not hitm.any(): miss.append(r.post_R); continue
        j = r.i + int(hitm.argmax()); x = run(r, i=j, entry=lim, tr=tr, clock=clock)
        if x is None: miss.append(r.post_R); continue
        R.append(x[0]); P.append(x[1]); Y.append(r.year)
    s = summ(R, P, Y, label); s["missed_n"] = len(miss); s["missed_baseR"] = np.mean(miss) if miss else np.nan; return s
for uc in (12, 14):
    rows.append(limit(f"limit at the broken range edge (retest), valid to {uc}:00", lambda r: r.level, uc))
    rows.append(limit(f"limit edge + 3 pips outside, valid to {uc}:00", lambda r: r.level + r.side * 3 * PIP, uc))
    rows.append(limit(f"limit halfway entry->edge, valid to {uc}:00", lambda r: (r.level + r.entry) / 2, uc))
# stop-entry at the range edge intrabar (first 1-min touch beyond edge + 1 pip during 07:00-11:59), same direction filter
R=[];P=[];Y=[]
for r in d.itertuples():
    a = np.searchsorted(ts, np.datetime64(r.date + pd.Timedelta(hours=7), "ns"))
    trig = r.level + r.side * 1.0 * PIP
    seg = (mkt.ah[a:r.i] >= trig) if r.side > 0 else (mkt.bl[a:r.i] <= trig)
    if not seg.any(): continue
    j = a + int(seg.argmax()); e = max(trig, mkt.ao[j]) if r.side > 0 else min(trig, mkt.bo[j])
    x = run(r, i=j, entry=e)
    if x: R.append(x[0]); P.append(x[1]); Y.append(r.year)
rows.append(summ(R, P, Y, "stop-entry 1 pip beyond edge on same days (intrabar, hindsight on which day)"))
show(rows)

print("\n== (d) spread/cost"); d["cost_ratio"] = (d.spread_pips + .3) / d.stop_pips
print("cost ratio q", d.cost_ratio.quantile([.1,.5,.9,.99]).round(3).tolist()); b = pd.qcut(d.cost_ratio, 4)
print(d.groupby(b, observed=True).agg(n=("post_R","size"), win=("post_pips", lambda x:(x>0).mean()), meanR=("post_R","mean"), stop=("stop_pips","median")).round(3))
print(d.groupby("hour").agg(n=("post_R","size"), spread=("spread_pips","median"), stop=("stop_pips","median"), meanR=("post_R","mean")).round(3))

print("\n== (e) conditions")
for c in ("ext_pips", "ext_w", "width"):
    b = pd.qcut(d[c], 4); print(d.groupby(b, observed=True).agg(n=("post_R","size"), win=("post_pips", lambda x:(x>0).mean()*100), meanR=("post_R","mean")).round(3))
    t = pd.qcut(d[c], 3); print(d.groupby([t,"year"], observed=True).post_R.agg(["size","mean"]).round(3).unstack())
C = {"not_monday": d.weekday != 0, "h4_not_against": d.h4_trade_align >= 0, "signal<=10h": d.hour <= 11, "signal<=9h": d.hour <= 10, "signal 7h": d.hour == 8,
     "atr_pct<20": d.atr14_pctile < 20, "prev_range_pct<=30": d.prev_range_pctile <= 30, "d1_align>=0": d.d1_trade_align >= 0, "width<=26": d.width <= 26.1,
     "d1_vs75_align": d.d1_vs_sma75_align == 1}
rows = []
for k, m in C.items():
    m = m.fillna(False).values; rows.append(summ(d.post_R[m], d.post_pips[m], yrs[m], k)); rows.append(summ(d.post_R[~m], d.post_pips[~m], yrs[~m], "  NOT " + k))
show(rows)
print(d.groupby(["weekday","year"]).post_R.agg(["size","mean"]).round(3).unstack())
print("weekday by quarter (Monday)"); print(d[d.weekday==0].groupby(d.entry_time.dt.to_period("Q")).post_R.agg(["size","mean"]).round(2).T)
print("h4 against by year"); print(d.groupby([d.h4_trade_align, "year"]).post_R.agg(["size","mean"]).round(3).unstack())
