"""Round 3, SWEEP on TRAIN only. Current rules = baseline + R1-S1 (stop >= 12 pips) + R2-S2 (against-prev-day only from the 12:00 bar).
(b) path, (c) entry timing, (d) cost, (e) two-feature tables, (f) full-rule variants incl. frequency recovery."""
from common3 import *
mkt = train_market(); ctx = Context(mkt); h1 = ctx.h1
tr = current3(mkt, ctx, "SWEEP"); tr["year"] = tr.entry_time.dt.year
def st(R, t, label, risk=None):
    R = np.asarray(R, float); t = pd.DatetimeIndex(t)
    s = summ(R, None, t.year.values, label); 
    if s["n"] == 0: return s
    s["q_pos"] = qpos(R, t); w = R > 0; b = c = 0
    for x in w: c = 0 if x else c + 1; b = max(b, c)
    s["maxLS"] = b; return s
print(f"SWEEP current TRAIN n={len(tr)}"); show([st(tr.R, tr.entry_time, "current")])
print("exits", tr.exit_reason.value_counts().to_dict())

print("\n== (b) PATH")
L = tr[tr.exit_reason == "stop"]; W = tr[tr.exit_reason == "target"]
print(f"stopped {len(L)}: reached +0.5R first {(L.post_mfe_R>=.5).sum()}, +0.75R {(L.post_mfe_R>=.75).sum()}, +1R {(L.post_mfe_R>=1).sum()}; median MFE {L.post_mfe_R.median():.2f}R; median minutes to stop {L.post_min_in_trade.median():.0f}")
print("stopped: minutes to stop quantiles", L.post_min_in_trade.quantile([.1,.25,.5,.75,.9]).round(0).tolist())
print(f"targets {len(W)}: median MAE {W.post_mae_R.median():.2f}R, MAE>0.5R {(W.post_mae_R>.5).sum()}, MAE>0.75R {(W.post_mae_R>.75).sum()}; minutes to target quantiles", W.post_min_in_trade.quantile([.1,.25,.5,.75,.9]).round(0).tolist())
print("target distance in R (rr) quantiles", tr.rr.quantile([.1,.25,.5,.75,.9]).round(2).tolist())
print("would a wider stop have saved the stopped trades?  (stop moved k x further, same target, R in ORIGINAL risk units / and in new risk units)")
rows = []
for k in (1.25, 1.5, 2.0):
    res = [managed(mkt, t, stop=t.entry - t.side * k * t.risk_pips * PIP) for t in tr.itertuples(index=False)]
    p = np.array([r[0] for r in res]); s = st(p / (k * tr.risk_pips.values), tr.entry_time, f"stop x{k} (R in new risk)"); s["win%"] = (p > 0).mean() * 100; s["pips"] = p.mean(); rows.append(s)
show(rows)
print("exit variants (same entries):")
rows = [st(tr.R, tr.entry_time, "as is (target = prev-day midpoint)")]
def var(label, **kw):
    s, R = apply(mkt, tr, label, **kw); s2 = st(R, tr.entry_time, label); s2["exits"] = s["exits"]; rows.append(s2); return R
for k in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
    var(f"target = nearer of midpoint and {k}R", per=lambda t, k=k: dict(target=t.entry + t.side * min(abs(t.target - t.entry), k * t.risk_pips * PIP)))
for k in (1.0, 1.5): var(f"target fixed {k}R", per=lambda t, k=k: dict(target=t.entry + t.side * k * t.risk_pips * PIP))
for a, lock in ((0.5, 0.0), (0.75, 0.0), (1.0, 0.0), (1.0, 0.25)): var(f"stop to entry+{lock}R after +{a}R", be_at=a, be_lock=lock)
for N, x in ((30, 0.0), (60, 0.0), (120, 0.0), (240, 0.0), (60, -0.25), (120, 0.25)): var(f"time stop: at {N} min leave if open profit < {x}R", time_stop=(N, x))
for hh in (4, 8, 12): var(f"timeout {hh}h", per=lambda t, hh=hh: dict(deadline=t.entry_time + hh * H))
var("exit 20:00 UTC same day", per=lambda t: dict(deadline=min(t.entry_time.normalize() + 20 * H + (pd.Timedelta(0) if t.entry_time.hour < 20 else pd.Timedelta(days=1)), t.deadline)))
# partial: half at 1R (or midpoint if nearer), rest to midpoint with stop to entry
Ra = apply(mkt, tr, "", per=lambda t: dict(target=t.entry + t.side * min(abs(t.target - t.entry), 1.0 * t.risk_pips * PIP)))[1]
Rb = apply(mkt, tr, "", be_at=1.0)[1]
s = st((Ra + Rb) / 2, tr.entry_time, "partial: half off at 1R, rest to midpoint with stop at entry"); s["win%"] = (((Ra + Rb) / 2) > 0).mean() * 100; rows.append(s)
show(rows)
print("how fast do trades work?  open profit (R) at minute N -> final R")
for N in (15, 30, 60, 120):
    prof = []
    for t in tr.itertuples(index=False):
        k = min(int(np.searchsorted(mkt.ts, mkt.ts[t.i_entry] + np.timedelta64(N, "m"))), t.i_exit)
        px = (mkt.bo if t.side > 0 else mkt.ao)[k]; prof.append(t.R if k >= t.i_exit else t.side * (px - t.entry) / PIP / t.risk_pips)
    prof = np.array(prof); done = (tr.post_min_in_trade.values <= N)
    g = pd.cut(prof[~done], [-9, -0.5, 0, 0.5, 9]); x = tr[~done].groupby(g, observed=True).R.agg(["size", "mean", lambda r: (r > 0).mean() * 100]).round(2)
    print(f" minute {N}: already closed {done.sum()} (mean R {tr.R[done].mean():+.2f}); open:", {str(k): v for k, v in zip(x.index, x.values.tolist())})

print("\n== (c) ENTRY TIMING (stop and target prices unchanged; R on the new risk)")
rows = [st(tr.R, tr.entry_time, "as is: market at next minute open")]
def reenter(t, i, need=None):
    side = t.side; e = mkt.entry_price(i, side); risk = side * (e - t.stop)
    if risk <= 1e-9 or side * (t.target - e) <= 0: return np.nan
    if need is not None and not need(e, risk): return np.nan
    k, px, why = mkt.run(i, side, t.stop, t.target, t.deadline); return (side * (px - e) / PIP - COST_PIPS) / (risk / PIP)
for N in (1, 5, 15):
    R = [reenter(t, t.i_entry + N) for t in tr.itertuples(index=False)]; rows.append(st(R, tr.entry_time, f"delay {N} min, unconditional"))
    R = np.array([reenter(t, t.i_entry + N, need=lambda e, r, t=t: t.side * (e - t.entry) > 0) for t in tr.itertuples(index=False)])
    s = st(R[np.isfinite(R)], tr.entry_time[np.isfinite(R)], f"delay {N} min, only if price moved in favour"); s["missedR"] = tr.R[~np.isfinite(R)].mean(); rows.append(s)
    R = np.array([reenter(t, t.i_entry + N, need=lambda e, r, t=t: t.side * (e - t.entry) <= 0) for t in tr.itertuples(index=False)])
    s = st(R[np.isfinite(R)], tr.entry_time[np.isfinite(R)], f"delay {N} min, only if price is same or better for us"); s["missedR"] = tr.R[~np.isfinite(R)].mean(); rows.append(s)
for x, lab in ((3, "3 pips better"), (5, "5 pips better"), ("q", "25% of the way to the stop")):
    R = []
    for t in tr.itertuples(index=False):
        off = (0.25 * t.risk_pips if x == "q" else x) * PIP; lim = t.entry - t.side * off; i = t.i_entry
        j = min(int(np.searchsorted(mkt.ts, mkt.ts[i] + np.timedelta64(60, "m"))), len(mkt.ts) - 1)
        seg = (mkt.al[i:j] <= lim) if t.side > 0 else (mkt.bh[i:j] >= lim)
        k0, px0, why0 = mkt.run(i, t.side, t.stop, t.target, mkt.ts[j])
        if not seg.any() or i + int(seg.argmax()) > k0 or (why0 in ("stop", "target") and i + int(seg.argmax()) == k0): R.append(np.nan); continue
        f = i + int(seg.argmax()); risk = t.side * (lim - t.stop)
        k, px, why = mkt.run(f, t.side, t.stop, t.target, t.deadline)   # conservative: the fill minute can also stop it
        R.append((t.side * (px - lim) / PIP - COST_PIPS) / (risk / PIP))
    R = np.array(R); s = st(R[np.isfinite(R)], tr.entry_time[np.isfinite(R)], f"limit {lab}, valid 60 min"); s["missedR"] = tr.R[~np.isfinite(R)].mean(); rows.append(s)
show(rows)

print("\n== (d) COST")
g = tr.groupby("hour"); print(pd.DataFrame({"n": g.size(), "median spread": g.spread_pips.median(), "cost/stop %": g.apply(lambda x: ((x.spread_pips + .3) / x.risk_pips).median() * 100), "meanR": g.R.mean()}).round(3).to_string())
print("zero-cost mean R", (tr.gross_pips / tr.risk_pips).mean().round(3), " cost 0.8:", ((tr.gross_pips - .8) / tr.risk_pips).mean().round(3))

print("\n== (e) two-feature tables (wide bins)")
tr["with_pd"] = np.where(tr.prev_day_dir_align > 0, "with", "against"); tr["rr_bin"] = pd.cut(tr.rr, [0, 1.0, 1.5, 2.5, 99]); tr["sig15"] = np.where(tr.signal_bar.dt.hour == 15, "bar15", "bar07-14")
tr["stopatr_bin"] = pd.cut(tr.stop_atr, [0, 1.0, 1.4, 9]); tr["body"] = np.where(tr.sig_body_with_trade > 0, "body_with_trade", "body_against")
tr["d1s"] = np.where(tr.d1_slope_side.isna(), "na", np.where(tr.d1_slope_side < 0, "against_D1_slope", "with_D1_slope"))
def tab(keys):
    g = tr.groupby(keys, observed=True)
    print(pd.DataFrame({"n": g.size(), "win%": g.R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.R.mean(), "sumR": g.R.sum(), "R22": g.apply(lambda x: x.R[x.year == 2022].mean()), "R23": g.apply(lambda x: x.R[x.year == 2023].mean())}).round(3).to_string()); print()
for keys in (["rr_bin"], ["stopatr_bin"], ["sig15"], ["with_pd", "sig15"], ["with_pd", "rr_bin"], ["with_pd", "side_name"], ["body"], ["with_pd", "body"], ["d1s"], ["with_pd", "d1s"], ["rr_bin", "stopatr_bin"], ["sig15", "rr_bin"]): tab(keys)

print("\n== (f) FULL-RULE variants (signals regenerated)")
def sweep(min_stop=12.0, hours=(7, 15), noon=12, with_hours=None, all_events=False, min_rr=0.5, last_against=15, pierce=1.2, cap=None, tmo=24):
    win = h1[(h1.index.hour >= min(hours[0], (with_hours or hours)[0])) & (h1.index.hour <= max(hours[1], (with_hours or hours)[1]))]; out = []
    for day, bars in win.groupby("day"):
        if day not in ctx.prev.index or not np.isfinite(ctx.prev.at[day, "ph"]): continue
        ph, pl, pdir = ctx.prev.at[day, "ph"], ctx.prev.at[day, "pl"], ctx.prev.at[day, "pdir"]
        if not (pdir == 1 or pdir == -1): continue
        for side, level in ((-1, ph), (1, pl)):
            hh = (with_hours or hours) if side == pdir else hours
            b_ = bars[(bars.index.hour >= hh[0]) & (bars.index.hour <= hh[1])]
            m = (b_.bh >= level + pierce * PIP - 1e-9) & (b_.bc < level - 1e-9) if side < 0 else (b_.bl <= level - pierce * PIP + 1e-9) & (b_.bc > level + 1e-9)
            if not m.any(): continue
            for t in (m.index[m] if all_events else [m.idxmax()]):
                if side != pdir and (t.hour < noon or t.hour > last_against): continue
                b = b_.loc[t]; stop = b.bh + 2 * PIP if side < 0 else b.bl - 2 * PIP
                out.append({"signal_close": t + H, "side": side, "stop": stop, "target": (ph + pl) / 2, "min_rr": min_rr, "min_risk_pips": min_stop, "timeout_h": tmo, "deadline": t + (tmo + 2) * H,
                            "meta": {"method": "SWEEP", "signal_bar": t, "day": day, "level": level, "with_pd": side == pdir}})
    x, sk = simulate(mkt, sorted(out, key=lambda s: s["signal_close"]))
    if all_events:
        keep, last = [], {}
        for r in x.itertuples():
            k = (r.day, r.side)
            if k in last and r.entry_time <= last[k]: continue
            last[k] = r.exit_time; keep.append(r.Index)
        x = x.loc[keep]
    x = x[x.entry_time < TRAIN_END].reset_index(drop=True); x["deadline"] = x.entry_time + tmo * H; x["rr"] = (x.side * (x.target - x.entry) / PIP) / x.risk_pips
    return x
def S(x, label, R=None):
    s = st(x.R if R is None else R, x.entry_time, label); s["c0.8"] = ((x.gross_pips - .8) / x.risk_pips).mean() if R is None else np.nan; return s
cur = sweep(); assert len(cur) == len(tr) and np.allclose(cur.R.values, tr.R.values)
rows = [S(cur, "current (R1-S1 + R2-S2)")]
rows.append(S(sweep(hours=(7, 14), with_hours=(7, 14)), "F1 no signal in the 15:00 bar (level stays unused)"))
rows.append(S(sweep(last_against=14), "F1b against-prev-day only bars 12-14; with-prev-day 07-15"))
for r in (0.75, 1.0, 1.25, 1.5): rows.append(S(sweep(min_rr=r), f"F2 target must be >= {r}R away (baseline 0.5R)"))
rows.append(S(sweep(all_events=True), "G1 every failed-break bar (not only the first), one open trade per level"))
rows.append(S(sweep(with_hours=(7, 19)), "G2 with-prev-day signal bars 07-19"))
rows.append(S(sweep(with_hours=(1, 15)), "G3 with-prev-day signal bars 01-15"))
rows.append(S(sweep(with_hours=(1, 19)), "G4 with-prev-day signal bars 01-19"))
rows.append(S(sweep(with_hours=(1, 19), all_events=True), "G5 = G4 + every failed-break bar"))
rows.append(S(sweep(min_stop=10), "G6 stop >= 10 pips (instead of 12)"))
rows.append(S(sweep(min_stop=8), "G7 stop >= 8 pips"))
rows.append(S(sweep(noon=11), "G8 against-prev-day from the 11:00 bar"))
rows.append(S(sweep(noon=13), "   against-prev-day from the 13:00 bar"))
for tm in (8, 12): rows.append(S(sweep(tmo=tm), f"timeout {tm}h"))
show(rows)
for lab, x in (("G1", sweep(all_events=True)), ("G4", sweep(with_hours=(1, 19)))):
    new = x[~x.signal_bar.isin(cur.signal_bar) | ~x.set_index(["signal_bar", "side"]).index.isin(cur.set_index(["signal_bar", "side"]).index)]
    print(f"{lab}: trades not in current: n={len(new)} meanR={new.R.mean():+.3f} win%={(new.R>0).mean()*100:.1f} 2022 {new.R[new.entry_time.dt.year==2022].mean():+.3f} 2023 {new.R[new.entry_time.dt.year==2023].mean():+.3f}; by with_pd", new.groupby("with_pd").R.agg(["size", "mean"]).round(3).to_dict("index"))
g4 = sweep(with_hours=(1, 19)); g4["sh"] = g4.signal_bar.dt.hour
print("G4 with-prev-day trades by signal-bar block:"); w_ = g4[g4.with_pd]; print(w_.groupby(pd.cut(w_.sh, [-1, 6, 11, 15, 19])).R.agg(["size", "mean", lambda r: (r > 0).mean() * 100]).round(3).to_string())
