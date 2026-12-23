"""Full-rule re-simulation of candidate countermeasures on TRAIN only (signals regenerated, not post-filtered)."""
import numpy as np, pandas as pd
from common import *
from sim import simulate
mkt = train_market(); ctx = Context(mkt); H = pd.Timedelta(hours=1); h1 = ctx.h1
A, B = PERIODS["TRAIN"]
def stats(tr, label):
    tr = tr[(tr.entry_time >= A) & (tr.entry_time < B)].sort_values("entry_time")
    s = summ(tr.R.values, tr.pips.values, tr.entry_time.dt.year.values, label)
    q = tr.groupby(tr.entry_time.dt.to_period("Q")).R.mean(); s["q_pos"] = f"{(q > 0).sum()}/{len(q)}"
    w = (tr.pips > 0).values; st = b = 0
    for x in w: st = 0 if x else st + 1; b = max(b, st)
    s["maxLS"] = b; s["medStop"] = tr.risk_pips.median()
    return s, tr
def sweep(pierce=1.2, min_stop=0.0, hours=(7, 15), retrigger=True, target_cap=None):
    win = h1[(h1.index.hour >= hours[0]) & (h1.index.hour <= hours[1])]; out = []
    for day, bars in win.groupby("day"):
        if day not in ctx.prev.index or not np.isfinite(ctx.prev.at[day, "ph"]): continue
        ph, pl = ctx.prev.at[day, "ph"], ctx.prev.at[day, "pl"]
        for side, level in ((-1, ph), (1, pl)):
            base = (bars.bh >= level + 1.2 * PIP - 1e-9) & (bars.bc < level - 1e-9) if side < 0 else (bars.bl <= level - 1.2 * PIP + 1e-9) & (bars.bc > level + 1e-9)
            deep = (bars.bh >= level + pierce * PIP - 1e-9) & (bars.bc < level - 1e-9) if side < 0 else (bars.bl <= level - pierce * PIP + 1e-9) & (bars.bc > level + 1e-9)
            if not retrigger:  # only the FIRST 1.2-pip event counts; it must itself be deep
                if not base.any() or not deep[base.idxmax()]: continue
                t = base.idxmax()
            else:
                if not deep.any(): continue
                t = deep.idxmax()
            b = bars.loc[t]; stop = b.bh + 2 * PIP if side < 0 else b.bl - 2 * PIP
            out.append({"signal_close": t + H, "side": side, "stop": stop, "target": (ph + pl) / 2, "min_rr": 0.5, "timeout_h": 24, "deadline": t + 26 * H,
                        "meta": {"method": "SWEEP", "signal_bar": t, "day": day, "level": level}})
    tr, sk = simulate(mkt, sorted(out, key=lambda s: s["signal_close"]))
    if min_stop: tr = tr[tr.risk_pips >= min_stop - 1e-9]
    return tr
print("== SWEEP full rules (TRAIN)")
rows = []
for lab, kw in (("baseline", {}), ("S1 skip if stop distance < 12 pips", dict(min_stop=12)),
                ("S2 pierce>=7 (first event of the day must be deep)", dict(pierce=7, retrigger=False)),
                ("S2' pierce>=7 (first deep event, later bars allowed)", dict(pierce=7)),
                ("S2' pierce>=5", dict(pierce=5)), ("S2' pierce>=6", dict(pierce=6)), ("S2' pierce>=8", dict(pierce=8)), ("S2' pierce>=10", dict(pierce=10)),
                ("S1+S2' pierce>=7 & stop>=12", dict(pierce=7, min_stop=12)), ("S1+S2' pierce>=5 & stop>=12", dict(pierce=5, min_stop=12)),
                ("S1 with stop>=10", dict(min_stop=10)), ("S1 with stop>=14", dict(min_stop=14))):
    s, tr = stats(sweep(**kw), lab); rows.append(s)
    if lab.startswith("S1+S2' pierce>=7"): keep = tr
show(rows)
print("S1+S2'(7): long/short", keep.groupby("side").R.agg(["size", "mean"]).round(3).values.tolist(), " exits", keep.exit_reason.value_counts().to_dict())
print("by quarter", keep.groupby(keep.entry_time.dt.to_period("Q")).R.agg(["size", "mean"]).round(2).values.tolist())
for c in (0.0, 0.8):
    R = (keep.gross_pips - c) / keep.risk_pips; print(f"cost {c}: meanR {R.mean():+.3f}")

def orb(depth=0.5, tr_=1.0, clock=16, skip_monday=False, last_hour=11, bar="1h", need_pdir=True):
    hb = h1 if bar == "1h" else None
    win = h1[(h1.index.hour >= 7) & (h1.index.hour <= last_hour)]; out = []
    for date, bars in win.groupby(win.index.normalize()):
        if date not in ctx.asia.index or date not in ctx.prev.index or ctx.asia.at[date, "bars"] < 5: continue
        hi, lo = ctx.asia.at[date, "hi"], ctx.asia.at[date, "lo"]
        brk = bars[(bars.bc > hi + 1e-9) | (bars.bc < lo - 1e-9)]
        if not len(brk): continue
        t, b = brk.index[0], brk.iloc[0]; side = 1 if b.bc > hi else -1
        if need_pdir and ctx.prev.at[date, "pdir"] != side: continue
        if skip_monday and date.weekday() == 0: continue
        edge = hi if side > 0 else lo
        out.append({"signal_close": t + H, "side": side, "stop": edge - side * depth * (hi - lo), "target_r": tr_, "deadline": date + clock * H,
                    "meta": {"method": "ORB", "signal_bar": t, "day": date, "level": edge}})
    return simulate(mkt, out)[0]
print("\n== ORB full rules (TRAIN): stop depth into the range (0.5 = midpoint baseline, 1.0 = far side) x target x exit clock")
rows = []
for depth in (0.5, 0.75, 1.0, 1.25, 1.5):
    for t_ in (0.5, 0.75, 1.0, 1.5):
        rows.append(stats(orb(depth, t_), f"depth {depth}, target {t_}R, 16:00")[0])
show(rows)
rows = []
for depth, t_, cl in ((1.0, 1.0, 14), (1.0, 1.0, 18), (1.0, 1.0, 20), (1.0, 0.75, 20), (1.0, 0.5, 20), (0.5, 1.0, 20)):
    rows.append(stats(orb(depth, t_, cl), f"depth {depth}, target {t_}R, {cl}:00")[0])
show(rows)
print("\n== ORB stacking")
rows = []
for lab, kw in (("baseline", {}), ("O1 stop = far side", dict(depth=1.0)), ("O2 skip Monday (mid stop)", dict(skip_monday=True)), ("O3 no signal bar 11:00 (mid stop)", dict(last_hour=10)),
                ("O1+O2", dict(depth=1.0, skip_monday=True)), ("O1+O3", dict(depth=1.0, last_hour=10)), ("O1+O2+O3", dict(depth=1.0, skip_monday=True, last_hour=10)),
                ("O1+O2, target 0.75R", dict(depth=1.0, skip_monday=True, tr_=0.75)), ("O1+O2, target 0.5R", dict(depth=1.0, skip_monday=True, tr_=0.5)),
                ("O1 without prev-day filter", dict(depth=1.0, need_pdir=False)), ("baseline without prev-day filter", dict(need_pdir=False))):
    s, tr = stats(orb(**kw), lab); rows.append(s)
    if lab in ("O1 stop = far side", "O1+O2"):
        print(lab, "weekday meanR", tr.groupby(tr.entry_time.dt.weekday).R.agg(["size", "mean"]).round(2).values.tolist(), "long/short", tr.groupby("side").R.agg(["size","mean"]).round(3).values.tolist(),
              "exits", tr.exit_reason.value_counts().to_dict(), "cost0/0.8 meanR", ((tr.gross_pips) / tr.risk_pips).mean().round(3), ((tr.gross_pips - .8) / tr.risk_pips).mean().round(3))
        print("   by quarter", tr.groupby(tr.entry_time.dt.to_period("Q")).R.agg(["size", "mean"]).round(2).values.tolist())
        print("   signal hour", tr.groupby(tr.signal_bar.dt.hour).R.agg(["size", "mean"]).round(2).values.tolist())
show(rows)
