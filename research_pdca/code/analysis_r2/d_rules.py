"""Round 2: full-rule re-simulation of candidate countermeasures on TRAIN only (signals regenerated)."""
from common2 import *
from data import resample
mkt = train_market(); ctx = Context(mkt); h1 = ctx.h1
def st(tr, label, R=None):
    tr = tr[tr.entry_time < TRAIN_END].sort_values("entry_time")
    R = tr.R.values if R is None else R
    s = summ(R, R * tr.risk_pips.values, tr.entry_time.dt.year.values, label)
    q = pd.Series(R).groupby(tr.entry_time.dt.to_period("Q").values).mean(); s["q_pos"] = f"{(q > 0).sum()}/{len(q)}"
    w = R > 0; b = c = 0
    for x in w: c = 0 if x else c + 1; b = max(b, c)
    s["maxLS"] = b; s["c0"] = ((tr.gross_pips.values if R is tr.R.values else R * tr.risk_pips.values + .3) / tr.risk_pips.values).mean()
    return s
def sweep(min_stop=12.0, hours=(7, 15), pd_align=None, all_events=False, sig_from=None, max_cb=None, pierce=1.2):
    win = h1[(h1.index.hour >= hours[0]) & (h1.index.hour <= hours[1])]; out = []
    for day, bars in win.groupby("day"):
        if day not in ctx.prev.index or not np.isfinite(ctx.prev.at[day, "ph"]): continue
        ph, pl, pdir = ctx.prev.at[day, "ph"], ctx.prev.at[day, "pl"], ctx.prev.at[day, "pdir"]
        for side, level in ((-1, ph), (1, pl)):
            m = (bars.bh >= level + pierce * PIP - 1e-9) & (bars.bc < level - 1e-9) if side < 0 else (bars.bl <= level - pierce * PIP + 1e-9) & (bars.bc > level + 1e-9)
            if not m.any(): continue
            for t in (m.index[m] if all_events else [m.idxmax()]):
                if pd_align is not None and not (pdir * side == pd_align): continue
                if sig_from is not None and t.hour < sig_from: continue
                b = bars.loc[t]
                if max_cb is not None and abs(b.bc - level) / PIP > max_cb: continue
                stop = b.bh + 2 * PIP if side < 0 else b.bl - 2 * PIP
                out.append({"signal_close": t + H, "side": side, "stop": stop, "target": (ph + pl) / 2, "min_rr": 0.5, "min_risk_pips": min_stop, "timeout_h": 24, "deadline": t + 26 * H,
                            "meta": {"method": "SWEEP", "signal_bar": t, "day": day, "level": level}})
    tr, sk = simulate(mkt, sorted(out, key=lambda s: s["signal_close"]))
    if all_events:  # one open trade per level: drop a signal whose predecessor on the same level/day is still open
        keep, last = [], {}
        for r in tr.itertuples():
            k = (r.day, r.side)
            if k in last and r.entry_time <= last[k]: continue
            last[k] = r.exit_time; keep.append(r.Index)
        tr = tr.loc[keep]
    tr = tr[tr.entry_time < TRAIN_END].reset_index(drop=True); tr["deadline"] = tr.entry_time + 24 * H
    return tr
def cap(tr, k):
    res = [managed(mkt, t, target=t.entry + t.side * min(abs(t.target - t.entry), k * t.risk_pips * PIP)) for t in tr.itertuples(index=False)]
    return np.array([r[0] for r in res]) / tr.risk_pips.values
print("== SWEEP full rules (TRAIN, cost 0.3).  'current' = baseline + R1-S1 (stop >= 12 pips)")
rows = []
cur = sweep(); rows.append(st(cur, "current"))
al = sweep(pd_align=1); rows.append(st(al, "A  only WITH prev-day direction"))
rows.append(st(sweep(pd_align=-1), "   (only AGAINST prev-day direction)"))
rows.append(st(sweep(pd_align=1, min_stop=0), "A without R1-S1"))
rows.append(st(sweep(pd_align=1, min_stop=10), "A with stop>=10"))
rows.append(st(sweep(pd_align=1, hours=(7, 19)), "A, signal bars 07-19"))
rows.append(st(sweep(pd_align=1, hours=(1, 19)), "A, signal bars 01-19"))
rows.append(st(sweep(pd_align=1, all_events=True), "A, every failed-break bar (one open trade per level)"))
rows.append(st(sweep(pd_align=1, all_events=True, hours=(7, 19)), "A, every failed-break bar, 07-19"))
rows.append(st(sweep(sig_from=12), "B  signal bars 12-15 only"))
rows.append(st(sweep(sig_from=11), "   signal bars 11-15 only"))
rows.append(st(sweep(sig_from=13), "   signal bars 13-15 only"))
rows.append(st(sweep(max_cb=10), "C  skip if close is > 10 pips back inside"))
rows.append(st(sweep(max_cb=8), "   skip if close > 8 pips inside"))
rows.append(st(sweep(max_cb=12), "   skip if close > 12 pips inside"))
rows.append(st(sweep(max_cb=15), "   skip if close > 15 pips inside"))
for k in (1.0, 1.5): rows.append(st(cur, f"D  current + target = nearer of midpoint and {k}R", cap(cur, k)))
for k in (1.0, 1.5): rows.append(st(al, f"A + target = nearer of midpoint and {k}R", cap(al, k)))
x = sweep(pd_align=1, max_cb=10); rows.append(st(x, "A + C(10)"))
x = sweep(pd_align=1, sig_from=12); rows.append(st(x, "A + B"))
x = sweep(sig_from=12, max_cb=10); rows.append(st(x, "B + C(10)"))
a = sweep(pd_align=1); b = sweep(pd_align=-1, sig_from=12); x = pd.concat([a, b]).sort_values("entry_time"); rows.append(st(x, "A, plus against-prev-day only from the 12:00 bar"))
show(rows)
print("A: long/short", al.groupby("side").R.agg(["size", "mean"]).round(3).values.tolist(), "exits", al.exit_reason.value_counts().to_dict(), "median stop", al.risk_pips.median(),
      "cost0.8", ((al.gross_pips - .8) / al.risk_pips).mean().round(3))
print("A by quarter", al.groupby(al.entry_time.dt.to_period("Q")).R.agg(["size", "mean"]).round(2).values.tolist())

def orb(depth=0.5, tr_=1.0, clock=16, days=(0, 1, 2, 3, 4), last_hour=10, need_pdir=1, bar="1h", max_stop=None):
    hb = h1 if bar == "1h" else resample(mkt.m1, bar); step = pd.Timedelta(bar)
    win = hb[(hb.index.hour >= 7) & (hb.index.hour <= last_hour)]; out = []
    for date, bars in win.groupby(win.index.normalize()):
        if date not in ctx.asia.index or date not in ctx.prev.index or ctx.asia.at[date, "bars"] < 5: continue
        hi, lo = ctx.asia.at[date, "hi"], ctx.asia.at[date, "lo"]
        brk = bars[(bars.bc > hi + 1e-9) | (bars.bc < lo - 1e-9)]
        if not len(brk): continue
        t, b = brk.index[0], brk.iloc[0]; side = 1 if b.bc > hi else -1
        pdir = ctx.prev.at[date, "pdir"]
        if need_pdir and pdir * side != need_pdir: continue
        if date.weekday() not in days: continue
        edge = hi if side > 0 else lo
        out.append({"signal_close": t + step, "side": side, "stop": edge - side * depth * (hi - lo), "target_r": tr_, "deadline": date + clock * H,
                    "meta": {"method": "ORB", "signal_bar": t, "day": date, "level": edge, "asia": (hi - lo) / PIP}})
    tr = simulate(mkt, out)[0]; tr = tr[tr.entry_time < TRAIN_END].reset_index(drop=True)
    if max_stop: tr = tr[tr.risk_pips <= max_stop]
    return tr
TF = (1, 2, 3, 4)
print("\n== ORB full rules (TRAIN, cost 0.3).  'current' = baseline + R1-O2 (signal bars 07-10)")
rows = [st(orb(), "current")]
rows.append(st(orb(days=TF), "M  no Monday"))
rows.append(st(orb(days=(0,)), "   (Monday only)"))
for d in TF: rows.append(st(orb(days=(d,)), f"   (weekday {d} only)"))
for t_ in (1.25, 1.5, 2.0, 3.0): rows.append(st(orb(tr_=t_), f"T  target {t_}R"))
for t_ in (0.75, 1.25, 1.5, 2.0, 3.0): rows.append(st(orb(tr_=t_, days=TF), f"M + target {t_}R"))
for cl in (18, 20): rows.append(st(orb(tr_=1.5, days=TF, clock=cl), f"M + target 1.5R, exit {cl}:00"))
for ms in (16, 20, 25): rows.append(st(orb(max_stop=ms), f"Q  only if stop <= {ms} pips"))
for ms in (16, 20, 25): rows.append(st(orb(max_stop=ms, days=TF), f"M + Q stop <= {ms}"))
for dp in (0.75, 1.0): rows.append(st(orb(depth=dp, days=TF), f"M + stop depth {dp}"))
for dp in (0.75, 1.0): rows.append(st(orb(depth=dp, days=TF, tr_=0.75 if dp == 1.0 else 1.0), f"M + stop depth {dp}, target {0.75 if dp == 1.0 else 1.0}R"))
for bar in ("15min", "30min"): rows.append(st(orb(bar=bar), f"E  trigger = first {bar} close beyond the range")); rows.append(st(orb(bar=bar, days=TF), f"M + E {bar}"))
show(rows)
print("\nIs Monday bad because Friday's direction is stale?  all first breaks (no prev-day filter), weekday x agreement with prev-day direction")
allb = pd.concat([orb(need_pdir=1).assign(agree="with"), orb(need_pdir=-1).assign(agree="against")])
g = allb.groupby([allb.entry_time.dt.weekday, "agree"]); print(pd.DataFrame({"n": g.size(), "win%": g.R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.R.mean()}).round(3).unstack().to_string())
print("Mon vs Tue-Fri by agreement:"); allb["mon"] = allb.entry_time.dt.weekday == 0; allb["year"] = allb.entry_time.dt.year
g = allb.groupby(["mon", "agree"]); print(pd.DataFrame({"n": g.size(), "win%": g.R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.R.mean(), "R22": g.apply(lambda x: x.R[x.year == 2022].mean()), "R23": g.apply(lambda x: x.R[x.year == 2023].mean())}).round(3).to_string())
m = orb(days=TF)
print("M: long/short", m.groupby("side").R.agg(["size", "mean"]).round(3).values.tolist(), "exits", m.exit_reason.value_counts().to_dict(), "cost0.8", ((m.gross_pips - .8) / m.risk_pips).mean().round(3))
print("\nstop size x target (Tue-Fri): is 1R the wrong target for one size group?")
rows = []
for t_ in (0.75, 1.0, 1.5, 2.0):
    x = orb(tr_=t_, days=TF)
    for lab, mk in (("stop<=16", x.risk_pips <= 16), ("stop 16-30", (x.risk_pips > 16) & (x.risk_pips <= 30)), ("stop>30", x.risk_pips > 30)):
        rows.append(st(x[mk], f"target {t_}R, {lab}"))
show(rows)
