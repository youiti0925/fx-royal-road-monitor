"""Round 3, ORB on TRAIN only. Current rules = baseline + R1-O2 (signal bars 07-10) + R2-O1 (no Monday).
(b) path, (c) entry timing, (d) cost, (e) two-feature tables, (f) full-rule variants."""
from common3 import *
mkt = train_market(); ctx = Context(mkt); h1 = ctx.h1
tr = current3(mkt, ctx, "ORB"); tr["year"] = tr.entry_time.dt.year
def st(R, t, label):
    R = np.asarray(R, float); t = pd.DatetimeIndex(t); s = summ(R, None, t.year.values, label)
    if s["n"] == 0: return s
    s["q_pos"] = qpos(R, t); w = R > 0; b = c = 0
    for x in w: c = 0 if x else c + 1; b = max(b, c)
    s["maxLS"] = b; return s
print(f"ORB current TRAIN n={len(tr)}"); show([st(tr.R, tr.entry_time, "current")]); print("exits", tr.exit_reason.value_counts().to_dict())
print("\n== (b) PATH")
L = tr[tr.exit_reason == "stop"]; W = tr[tr.exit_reason == "target"]; T = tr[tr.exit_reason == "time"]
print(f"stopped {len(L)}: reached +0.5R first {(L.post_mfe_R>=.5).sum()}, +0.75R {(L.post_mfe_R>=.75).sum()}; median MFE {L.post_mfe_R.median():.2f}R; minutes to stop quantiles", L.post_min_in_trade.quantile([.1,.25,.5,.75,.9]).round(0).tolist())
print(f"targets {len(W)}: median MAE {W.post_mae_R.median():.2f}R, MAE>0.5R {(W.post_mae_R>.5).sum()}, >0.75R {(W.post_mae_R>.75).sum()}; minutes to target quantiles", W.post_min_in_trade.quantile([.1,.25,.5,.75,.9]).round(0).tolist())
print(f"time exits {len(T)}: mean R {T.R.mean():+.2f}, win% {(T.R>0).mean()*100:.0f}, median MFE {T.post_mfe_R.median():.2f}R")
# stopped then would have reached the target before 16:00?
n_rev = 0
for t in L.itertuples(index=False):
    k, px, why = mkt.run(t.i_exit, t.side, t.entry - t.side * 99 * PIP, t.target, t.deadline); n_rev += why == "target"
print(f"stopped trades that reached the 1R target before 16:00 anyway: {n_rev} of {len(L)}")
rows = [st(tr.R, tr.entry_time, "as is (stop mid, target 1R, exit 16:00)")]
def var(label, **kw):
    s, R = apply(mkt, tr, label, **kw); s2 = st(R, tr.entry_time, label); s2["exits"] = s["exits"]; rows.append(s2); return R
for k in (0.5, 0.75, 1.25, 1.5, 2.0): var(f"target {k}R", per=lambda t, k=k: dict(target=t.entry + t.side * k * t.risk_pips * PIP))
for a, lock in ((0.5, 0.0), (0.75, 0.0), (0.75, 0.25)): var(f"stop to entry+{lock}R after +{a}R", be_at=a, be_lock=lock)
for N, x in ((30, 0.0), (60, 0.0), (120, 0.0), (60, -0.25), (120, 0.25), (180, 0.0)): var(f"time stop: at {N} min leave if open profit < {x}R", time_stop=(N, x))
for hh in (12, 13, 14, 18, 20): var(f"exit {hh}:00", per=lambda t, hh=hh: dict(deadline=t.entry_time.normalize() + hh * H))
Ra = apply(mkt, tr, "", per=lambda t: dict(target=t.entry + t.side * 0.75 * t.risk_pips * PIP))[1]
Rb = apply(mkt, tr, "", be_at=0.75, per=None, target=None) [1] if False else apply(mkt, tr, "", per=lambda t: dict(target=t.entry + t.side * 2.0 * t.risk_pips * PIP, be_at=0.75))[1]
s = st((Ra + Rb) / 2, tr.entry_time, "partial: half off at 0.75R, rest to 2R with stop at entry"); rows.append(s)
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

print("\n== (c) ENTRY TIMING (stop price unchanged; target = 1R from the new fill)")
rows = [st(tr.R, tr.entry_time, "as is: market at next minute open")]
def reenter(t, i, need=None):
    side = t.side; e = mkt.entry_price(i, side); risk = side * (e - t.stop)
    if risk <= 1e-9 or mkt.ts[i] >= np.datetime64(t.deadline, "ns"): return np.nan
    if need is not None and not need(e): return np.nan
    k, px, why = mkt.run(i, side, t.stop, e + side * risk, t.deadline); return (side * (px - e) / PIP - COST_PIPS) / (risk / PIP)
for N in (1, 5, 15):
    R = np.array([reenter(t, t.i_entry + N) for t in tr.itertuples(index=False)]); rows.append(st(R, tr.entry_time, f"delay {N} min, unconditional"))
    for lab, f in (("only if price moved in favour", lambda e, t: t.side * (e - t.entry) > 0), ("only if price is same or better for us", lambda e, t: t.side * (e - t.entry) <= 0)):
        R = np.array([reenter(t, t.i_entry + N, need=lambda e, t=t: f(e, t)) for t in tr.itertuples(index=False)]); ok = np.isfinite(R)
        s = st(R[ok], tr.entry_time[ok], f"delay {N} min, {lab}"); s["missedR"] = tr.R[~ok].mean(); rows.append(s)
for x, lab in ((3, "3 pips better"), ("lvl", "at the broken range edge"), ("q", "25% of the way to the stop")):
    R = []
    for t in tr.itertuples(index=False):
        lim = t.level if x == "lvl" else t.entry - t.side * (0.25 * t.risk_pips if x == "q" else x) * PIP; i = t.i_entry
        if t.side * (t.entry - lim) <= 0: lim = t.entry
        j = min(int(np.searchsorted(mkt.ts, mkt.ts[i] + np.timedelta64(120, "m"))), int(np.searchsorted(mkt.ts, np.datetime64(t.deadline, "ns"))))
        seg = (mkt.al[i:j] <= lim) if t.side > 0 else (mkt.bh[i:j] >= lim)
        tgt0 = t.target
        if not seg.any(): R.append(np.nan); continue
        f = i + int(seg.argmax()); risk = t.side * (lim - t.stop)
        k, px, why = mkt.run(f, t.side, t.stop, lim + t.side * risk, t.deadline); R.append((t.side * (px - lim) / PIP - COST_PIPS) / (risk / PIP))
    R = np.array(R); ok = np.isfinite(R); s = st(R[ok], tr.entry_time[ok], f"limit {lab}, valid 120 min"); s["missedR"] = tr.R[~ok].mean(); rows.append(s)
show(rows)

print("\n== (d) COST")
g = tr.groupby("hour"); print(pd.DataFrame({"n": g.size(), "median spread": g.spread_pips.median(), "cost/stop %": g.apply(lambda x: ((x.spread_pips + .3) / x.risk_pips).median() * 100), "meanR": g.R.mean()}).round(3).to_string())
print("zero-cost mean R", (tr.gross_pips / tr.risk_pips).mean().round(3), " cost 0.8:", ((tr.gross_pips - .8) / tr.risk_pips).mean().round(3))
g = tr.groupby(pd.cut(tr.spread_pips, [-1, 0.2, 0.3, 9])); print(pd.DataFrame({"n": g.size(), "win%": g.R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.R.mean(), "gross pips": g.gross_pips.mean(), "R22": g.apply(lambda x: x.R[x.year == 2022].mean()), "R23": g.apply(lambda x: x.R[x.year == 2023].mean()), "median stop": g.risk_pips.median(), "median asia": g.asia_width_pips.median()}).round(3).to_string())

print("\n== (e) two-feature tables (wide bins)")
tr["asia_bin"] = pd.cut(tr.asia_width_pips, [0, 20, 25, 30, 40, 999]); tr["asia2"] = np.where(tr.asia_width_pips <= 30, "asia<=30", "asia>30")
tr["sp2"] = np.where(tr.spread_pips <= 0.2, "spread<=0.2", "spread>0.2"); tr["wd"] = tr.entry_time.dt.weekday.map({1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri"})
tr["sigh"] = tr.signal_bar.dt.hour; tr["asiaatr_bin"] = pd.cut(tr.asia_width_pips / tr.atr14_pips, [0, 2, 2.5, 99]); tr["asiapr_bin"] = pd.cut(tr.asia_width_pips / tr.prev_range_pips, [0, 0.25, 0.4, 99])
tr["brk_bin"] = pd.cut(tr.pierce_pips, [0, 5, 10, 20, 999]); tr["d1flat"] = np.where(tr.d1_sma20_slope.isna(), "na", np.where(tr.d1_sma20_slope.abs() <= 18, "D1 flat", "D1 sloped"))
tr["body_bin"] = pd.cut(tr.sig_body_frac, [0, 0.5, 0.75, 1]); tr["ext_bin"] = pd.cut(tr.pierce_pips / tr.asia_width_pips, [0, 0.25, 0.5, 1, 99])
def tab(keys):
    g = tr.groupby(keys, observed=True)
    print(pd.DataFrame({"n": g.size(), "win%": g.R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.R.mean(), "sumR": g.R.sum(), "R22": g.apply(lambda x: x.R[x.year == 2022].mean()), "R23": g.apply(lambda x: x.R[x.year == 2023].mean())}).round(3).to_string()); print()
for keys in (["asia_bin"], ["asiaatr_bin"], ["asiapr_bin"], ["sp2"], ["wd"], ["sigh"], ["brk_bin"], ["ext_bin"], ["body_bin"], ["d1flat"], ["asia2", "sp2"], ["asia2", "wd"], ["asia2", "side_name"], ["sp2", "sigh"], ["asia2", "sigh"], ["asia2", "d1flat"]): tab(keys)

print("\n== (f) FULL-RULE variants (signals regenerated)")
def orb(depth=0.5, tr_=1.0, clock=16, days=(1, 2, 3, 4), last_hour=10, need_pdir=1, max_asia=None, min_asia=None, max_ext=None, bar="1h", second=False):
    win = h1[(h1.index.hour >= 7) & (h1.index.hour <= last_hour)]; out = []
    for date, bars in win.groupby(win.index.normalize()):
        if date not in ctx.asia.index or date not in ctx.prev.index or ctx.asia.at[date, "bars"] < 5 or date.weekday() not in days: continue
        hi, lo = ctx.asia.at[date, "hi"], ctx.asia.at[date, "lo"]; w = (hi - lo) / PIP
        brk = bars[(bars.bc > hi + 1e-9) | (bars.bc < lo - 1e-9)]
        if not len(brk): continue
        t, b = brk.index[0], brk.iloc[0]; side = 1 if b.bc > hi else -1; pdir = ctx.prev.at[date, "pdir"]
        if need_pdir and pdir * side != need_pdir: continue
        if not need_pdir and not (pdir == 1 or pdir == -1): continue
        if max_asia and w > max_asia + 1e-9: continue
        if min_asia and w < min_asia: continue
        edge = hi if side > 0 else lo
        if max_ext and side * (b.bc - edge) / PIP > max_ext * w: continue
        out.append({"signal_close": t + H, "side": side, "stop": edge - side * depth * (hi - lo), "target_r": tr_, "deadline": date + clock * H,
                    "meta": {"method": "ORB", "signal_bar": t, "day": date, "level": edge, "asia": w, "agree": pdir * side}})
    x = simulate(mkt, out)[0]; return x[x.entry_time < TRAIN_END].reset_index(drop=True)
def S(x, label):
    s = st(x.R, x.entry_time, label); s["c0.8"] = ((x.gross_pips - .8) / x.risk_pips).mean(); s["med_stop"] = x.risk_pips.median(); return s
cur = orb(); assert len(cur) == len(tr) and np.allclose(cur.R.values, tr.R.values)
rows = [S(cur, "current (R1-O2 + R2-O1)")]
for m in (20, 25, 30, 35, 40, 50): rows.append(S(orb(max_asia=m), f"A  Asian range <= {m} pips"))
for m in (30, 40): rows.append(S(orb(min_asia=m), f"   (Asian range > {m} pips only)"))
for m in (25, 30, 35): rows.append(S(orb(max_asia=m, tr_=1.5), f"A {m} + target 1.5R"))
for m in (25, 30, 35): rows.append(S(orb(max_asia=m, last_hour=11), f"A {m} + 11:00 bar allowed again"))
for m in (30,): rows.append(S(orb(max_asia=m, days=(0, 1, 2, 3, 4)), f"A {m} + Monday allowed again"))
rows.append(S(orb(need_pdir=-1), "   (breaks AGAINST prev-day direction, Tue-Fri)"))
rows.append(S(orb(need_pdir=-1, max_asia=30), "   (against prev-day, Asian range <= 30)"))
rows.append(S(orb(need_pdir=0, max_asia=30), "B  no prev-day filter, Asian range <= 30"))
rows.append(S(orb(need_pdir=0, max_asia=25), "B  no prev-day filter, Asian range <= 25"))
for e in (0.25, 0.5): rows.append(S(orb(max_ext=e), f"C  skip if the signal close is > {e} x range beyond the edge"))
for d in ((1, 2), (1, 2, 3), (2, 3, 4)): rows.append(S(orb(days=d), f"   weekdays {d}"))
show(rows)
a = orb(max_asia=30); print("A30: long/short", a.groupby("side").R.agg(["size", "mean"]).round(3).values.tolist(), "exits", a.exit_reason.value_counts().to_dict())
print("A30 by quarter", a.groupby(a.entry_time.dt.to_period("Q")).R.agg(["size", "mean"]).round(2).values.tolist())
print("share of Tue-Fri trading days with Asian range <= 30 by half-year:"); cur["half"] = cur.entry_time.dt.year.astype(str) + "H" + ((cur.entry_time.dt.month > 6) + 1).astype(str)
print(cur.groupby("half").apply(lambda x: pd.Series({"n": len(x), "share<=30": (x.asia <= 30).mean(), "median asia": x.asia.median()})).round(2).to_string())
