"""Round 2 (c): entry timing on the current rule sets, TRAIN only.
confirm N: enter at the open of minute N after the normal fill time, only if the price has then moved in favour (>= 0) / not against.
limit f: resting limit f x risk better than the normal fill price, valid 60 minutes, same stop; SWEEP keeps the midpoint target, ORB target = 1R of the new risk."""
from common2 import *
mkt = train_market(); ctx = Context(mkt)
def rerun(t, j, entry, method):
    side = int(t.side); risk = side * (entry - t.stop)
    if risk <= 0 or pd.Timestamp(mkt.ts[j]) >= t.deadline: return None
    target = t.target if method == "SWEEP" else entry + side * risk
    if method == "SWEEP" and side * (target - entry) < 0.5 * risk: return None
    k, px, why = mkt.run(j, side, t.stop, target, t.deadline)
    return (side * (px - entry) / PIP - COST_PIPS) / (risk / PIP)
for method in ("SWEEP", "ORB"):
    tr = current(mkt, ctx, method); yrs = tr.entry_time.dt.year.values; rows = [summ(tr.R.values, None, yrs, "as is")]
    for N in (1, 5, 15):
        for lab, cond in (("moved in favour", lambda m: m > 0), ("not against by > 2 pips", lambda m: m > -2), ("no condition", lambda m: True)):
            R = []
            for t in tr.itertuples(index=False):
                i = int(t.i_entry); j = int(np.searchsorted(mkt.ts, mkt.ts[i] + np.timedelta64(N, "m"))); side = int(t.side)
                if j >= len(mkt.ts) or j > t.i_exit: R.append(t.R if j > t.i_exit and cond(1) and lab == "no condition" else np.nan); continue
                px = mkt.ao[j] if side > 0 else mkt.bo[j]
                move = side * ((mkt.bo[j] if side > 0 else mkt.ao[j]) - t.entry) / PIP
                r = rerun(t, j, px, method) if cond(move) else None
                R.append(np.nan if r is None else r)
            R = np.array(R); s = summ(R, None, yrs, f"confirm {N} min: {lab}"); s["missed_n"] = int(np.isnan(R).sum()); s["missed_meanR_asis"] = tr.R.values[np.isnan(R)].mean() if np.isnan(R).any() else np.nan; rows.append(s)
    for f in (0.15, 0.25, 0.4):
        R = []
        for t in tr.itertuples(index=False):
            i = int(t.i_entry); side = int(t.side); lim = t.entry - side * f * t.risk_pips * PIP
            end = int(np.searchsorted(mkt.ts, mkt.ts[i] + np.timedelta64(60, "m")))
            seg = (mkt.al[i:end] <= lim) if side > 0 else (mkt.bh[i:end] >= lim)
            stopped = (mkt.bl[i:end] <= t.stop) if side > 0 else (mkt.ah[i:end] >= t.stop)
            if not seg.any(): R.append(np.nan); continue
            j = i + int(seg.argmax())
            r = rerun(t, j, lim, method)   # filled at the limit inside bar j; the stop/target check starts in the same bar (stop first)
            R.append(np.nan if r is None else r)
        R = np.array(R); s = summ(R, None, yrs, f"limit {f}R better, 60 min"); s["missed_n"] = int(np.isnan(R).sum()); s["missed_meanR_asis"] = tr.R.values[np.isnan(R)].mean(); rows.append(s)
    print(f"\n{method} current rules, entry variants (TRAIN, cost 0.3)"); show(rows)
