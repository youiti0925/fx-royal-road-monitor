"""SWEEP (b)(c): path, stop placement, target, time exits, entry alternatives. TRAIN only."""
import numpy as np, pandas as pd
from common import *
mkt = train_market(); d = load_trades("SWEEP")
ts = mkt.ts
d["i"] = np.searchsorted(ts, d.entry_time.values.astype("datetime64[ns]"))
assert (ts[d.i.values] == d.entry_time.values.astype("datetime64[ns]")).all()
yrs = d.year.values
def run(row, stop=None, target=None, hours=24, i=None, entry=None, deadline=None, cost=COST_PIPS):
    i = row.i if i is None else i; side = row.side
    entry = mkt.entry_price(i, side) if entry is None else entry
    stop = row.stop if stop is None else stop; target = row.target if target is None else target
    dl = pd.Timestamp(ts[i]) + pd.Timedelta(hours=hours) if deadline is None else deadline
    k, px, why = mkt.run(i, side, stop, target, dl)
    g = side * (px - entry) / PIP - cost
    return g / (side * (entry - stop) / PIP), g, why, k
base = [run(r) for r in d.itertuples()]
print("check reproduce:", np.allclose([b[0] for b in base], d.post_R.values))
print("\n== MAE/MFE of the baseline")
L = d[d.post_exit_reason == "stop"]; W = d[d.post_pips > 0]
print("stopped n", len(L), "MFE_R before stop quantiles", L.post_mfe_R.quantile([.1,.25,.5,.75,.9]).round(2).tolist())
print("stopped: share MFE>=0.5R", (L.post_mfe_R>=.5).mean().round(3), ">=1R", (L.post_mfe_R>=1).mean().round(3), "min to stop median", L.post_min_in_trade.median(),
      "q25/q75", L.post_min_in_trade.quantile([.25,.75]).tolist())
print("stopped: MFE pips median", L.post_mfe_pips.median(), " share stopped within 30/60/120 min", [(L.post_min_in_trade<=m).mean().round(3) for m in (30,60,120)])
print("winners MAE_R quantiles", W.post_mae_R.quantile([.25,.5,.75,.9,.95]).round(2).tolist(), "min in trade median", W.post_min_in_trade.median())
print("winners min_to_mfe / in trade", W.post_min_to_mfe.median(), W.post_min_in_trade.quantile([.25,.5,.75]).tolist())
# after-stop: does price reach the target before the 24h deadline (stopped just before turning)?
res = []
for r in L.itertuples():
    k = np.searchsorted(ts, np.datetime64(r.post_exit_time, "ns"))
    dl = np.searchsorted(ts, np.datetime64(r.entry_time + pd.Timedelta(hours=24), "ns")); end = min(dl, mkt.week_last[r.i] + 1)
    if r.side > 0: hit = (mkt.bh[k:end] >= r.target).any(); worse = (r.stop - mkt.bl[k:end].min()) / PIP if end > k else 0
    else: hit = (mkt.al[k:end] <= r.target).any(); worse = (mkt.ah[k:end].max() - r.stop) / PIP if end > k else 0
    res.append((hit, worse))
res = pd.DataFrame(res, columns=["hit_after", "overshoot_pips"], index=L.index)
print("after stop: target later reached within the original 24h:", res.hit_after.mean().round(3), "n", int(res.hit_after.sum()))
print("overshoot beyond stop (pips) quantiles all stopped:", res.overshoot_pips.quantile([.1,.25,.5,.75,.9]).round(1).tolist())
print("  ... among those that later hit target:", res.overshoot_pips[res.hit_after].quantile([.25,.5,.75,.9]).round(1).tolist())
for b in ((0,12.1),(12.1,17.7),(17.7,99)):
    m = (L.stop_pips > b[0]) & (L.stop_pips <= b[1]); a=(d.stop_pips > b[0]) & (d.stop_pips <= b[1])
    print(f"stop_pips {b}: trades {a.sum()} stopped {m.sum()} ({m.sum()/a.sum():.2f}), later-hit share {res.hit_after[m].mean():.2f}, overshoot median {res.overshoot_pips[m].median():.1f}")

print("\n== stop variants (target = prev-day midpoint, 24h); R measured on the new risk")
rows = [summ(d.post_R, d.post_pips, yrs, "baseline")]
atr = d.atr14_pips.values
def variant(label, stopf, targf=None, hours=24, keep=None, min_rr=0.5):
    R, P, Y = [], [], []
    for n_, r in enumerate(d.itertuples()):
        if keep is not None and not keep[n_]: continue
        st = stopf(r) if stopf else r.stop
        tg = targf(r, st) if targf else r.target
        risk = r.side * (r.entry - st)
        if risk <= 0 or r.side * (tg - r.entry) < min_rr * risk - 1e-9: continue
        x = run(r, st, tg, hours); R.append(x[0]); P.append(x[1]); Y.append(r.year)
    return summ(R, P, Y, label)
for buf in (5, 8, 12):
    rows.append(variant(f"stop = bar extreme + {buf} pips", lambda r, b=buf: r.stop - r.side * (b - 2) * PIP))
for k in (0.8, 1.0, 1.25, 1.5):
    rows.append(variant(f"stop dist >= {k} ATR14 (widen)", lambda r, k=k: r.entry - r.side * max(r.stop_pips, k * r.atr14_pips) * PIP))
for k in (12, 15, 18):
    rows.append(variant(f"stop dist >= {k} pips (widen)", lambda r, k=k: r.entry - r.side * max(r.stop_pips, k) * PIP))
for k in (10, 12, 14):
    rows.append(variant(f"SKIP if stop dist < {k} pips", None, keep=(d.stop_pips >= k).values))
for k in (0.8, 1.0):
    rows.append(variant(f"SKIP if stop dist < {k} ATR", None, keep=(d.stop_atr >= k).values))
show(rows)

print("\n== target / time-exit variants (baseline stop)")
rows = [summ(d.post_R, d.post_pips, yrs, "baseline (mid, 24h)")]
for tr in (0.75, 1.0, 1.5, 2.0):
    rows.append(variant(f"target {tr}R, 24h", None, lambda r, st, tr=tr: r.entry + r.side * tr * abs(r.entry - st), min_rr=0))
for tr in (1.0, 1.5, 2.0):
    rows.append(variant(f"target min(mid, {tr}R), 24h", None, lambda r, st, tr=tr: r.entry + r.side * min(abs(r.target - r.entry), tr * abs(r.entry - st))))
for h in (2, 4, 8, 12):
    rows.append(variant(f"mid target, timeout {h}h", None, None, hours=h))
show(rows)
# exit at fixed clock
rows = []
for clock in (16, 18, 20, 21):
    R, P = [], []
    for r in d.itertuples():
        dl = r.entry_time.normalize() + pd.Timedelta(hours=clock)
        if dl <= r.entry_time: dl = r.entry_time + pd.Timedelta(hours=1)
        x = run(r, deadline=dl); R.append(x[0]); P.append(x[1])
    rows.append(summ(R, P, yrs, f"mid target, exit at {clock}:00 UTC"))
show(rows)

print("\n== how fast do good trades work?  open-trade R (mark on exit side close) at N minutes vs final baseline R")
for N in (15, 30, 60, 120, 240):
    st = []
    for r, b in zip(d.itertuples(), base):
        j = np.searchsorted(ts, np.datetime64(r.entry_time + pd.Timedelta(minutes=N), "ns"))
        if j > b[3]: st.append(np.nan); continue  # already closed
        px = mkt.bc[j-1] if r.side > 0 else mkt.ac[j-1]
        st.append(r.side * (px - r.entry) / PIP / r.stop_pips)
    st = np.array(st); alive = np.isfinite(st)
    print(f"N={N}: alive {alive.sum()} (closed: {(~alive).sum()}, their meanR {d.post_R[~alive].mean():+.3f})")
    for lo, hi in ((-9, -0.5), (-0.5, 0), (0, 0.5), (0.5, 9)):
        m = alive & (st > lo) & (st <= hi)
        if m.sum(): print(f"    open R in ({lo},{hi}]: n {m.sum()}, final win% {(d.post_pips[m]>0).mean()*100:.0f}, final meanR {d.post_R[m].mean():+.3f}, mean open R {st[m].mean():+.2f}, => remaining edge {d.post_R[m].mean()-st[m].mean():+.3f}")
