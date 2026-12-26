"""Pooled / per-pair result tables, counts and recognition-quality table -> out/*.md, *.csv"""
import pickle

import numpy as np
import pandas as pd

from run import OUT, PAIRS, PERIODS, TARGETS, N_RAND, xlib
import run_base

TRIGS = ["LEVEL_REJECT", "LEVEL_BREAK_RETEST", "LINE_TOUCH", "LINE_BREAK_RETEST", "PATTERN_NECK"]
RES = {p: pickle.load(open(OUT / f"res_{p}.pkl", "rb")) for p in PAIRS}
TR = pd.concat([RES[p]["trades"] for p in PAIRS], ignore_index=True)
SK = pd.concat([RES[p]["skips"] for p in PAIRS], ignore_index=True)
MONTHS = {}
for k, (a, b) in PERIODS.items():
    idx = RES["EURUSD"]["h1"].index
    for p in PAIRS[1:]:
        idx = idx.union(RES[p]["h1"].index)
    idx = idx[(idx >= a) & (idx < b)]
    MONTHS[k] = pd.PeriodIndex(sorted(set(idx.to_period("M"))), freq="M")


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def diff_boot(real, fake, months, n=2000):
    def agg(t):
        g = t.groupby(t.entry_time.dt.to_period("M")).R
        return (g.sum().reindex(months, fill_value=0).values, g.size().reindex(months, fill_value=0).values)
    (s1, c1), (s2, c2) = agg(real), agg(fake)
    i = np.random.default_rng(20261223).integers(0, len(months), (n, len(months)))
    ok = (c1[i].sum(1) > 0) & (c2[i].sum(1) > 0)
    d = s1[i].sum(1)[ok] / c1[i].sum(1)[ok] - s2[i].sum(1)[ok] / c2[i].sum(1)[ok]
    return np.percentile(d, [2.5, 97.5])


HEAD = ["trigger", "target", "period", "n", "/month", "win % [Wilson95]", "break-even %", "mean R [month boot 95]",
        "R @0.8", "random: meanR / pctile", "placebo n", "placebo R", "real-placebo [95]"]


def row(trig, tg, per, pairs):
    x = TR[(TR.trigger == trig) & (TR.tg == tg) & (TR.period == per) & TR.pair.isin(pairs)]
    real, fake = x[x.group == 0], x[x.group > 0]
    n = len(real)
    if not n:
        return [trig, tg, per, 0] + ["-"] * 9
    months = MONTHS[per]
    win = real.pips > 0
    lo, hi = run_base.wilson(int(win.sum()), n)
    aw = real.R[win].mean() if win.any() else 0
    al = -real.R[~win].mean() if (~win).any() else 0
    ci = run_base.month_boot(real, "R", months)
    draws = sum(RES[p]["draws"].get((trig, tg, per), 0) for p in pairs) / n
    pct = (draws < real.R.mean()).mean() * 100
    if len(fake):
        d = diff_boot(real, fake, months)
        pl = [round(len(fake) / 5), f"{fake.R.mean():+.3f}",
              f"{real.R.mean() - fake.R.mean():+.3f} [{d[0]:+.3f}, {d[1]:+.3f}]"]
    else:
        pl = ["-", "-", "-"]
    return [trig, tg, per, n, f"{n / len(months):.1f}", f"{win.mean() * 100:.1f} [{lo * 100:.1f}, {hi * 100:.1f}]",
            f"{al / (aw + al) * 100:.1f}" if aw + al else "-", f"{real.R.mean():+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]",
            f"{real.R8.mean():+.3f}", f"{draws.mean():+.3f} / {pct:.0f}"] + pl


def block(pairs):
    return table(HEAD, [row(t, g, p, pairs) for t in TRIGS for g in TARGETS for p in PERIODS])


pooled = block(PAIRS)
(OUT / "tables_pooled.md").write_text(pooled + "\n")
(OUT / "tables_per_pair.md").write_text("\n\n".join(f"### {p}\n\n" + block([p]) for p in PAIRS) + "\n")

# counts: one row per trigger event (the 1R variant = every entered signal)
one = TR[(TR.tg == "1R")]
real = one[one.group == 0]
cnt = [[t] + [int(((real.trigger == t) & (real.pair == p)).sum()) for p in PAIRS]
       + [int((real.trigger == t).sum()), int(((SK.group == 0) & (SK.trigger == t) & (SK.why == "far")).sum()),
          int(((SK.group == 0) & (SK.trigger == t) & (SK.why != "far")).sum()),
          round(((one.group > 0) & (one.trigger == t)).sum() / 5)] for t in TRIGS]
counts = table(["trigger", *PAIRS, "total", "skipped >1ATR", "skipped week-edge/no-bar", "placebo entries (mean of 5 seeds)"], cnt)


# recognition quality (real objects, entered signals, all periods)
def quality():
    viol = {"after_det": 0, "n_line": 0}
    ext_ok, npat = 0, 0
    for t in real.itertuples():
        h1 = RES[t.pair]["h1"]
        g = t.geo
        if t.trigger in ("LINE_TOUCH", "LINE_BREAK_RETEST"):
            end = t.bar if t.trigger == "LINE_TOUCH" else g["break_bar"] - 1
            x = np.arange(g["det"], end + 1)
            v = g["p1"] + g["s"] * (x - g["x1"])
            viol["n_line"] += 1
            viol["after_det"] += int((g["d"] * (v - h1.bc.values[x]) > 0.25 * g["atr0"] + 1e-12).any())
        if t.trigger == "PATTERN_NECK":
            x1 = g["points"][0][0]
            top = g["pattern"] in ("double top", "H&S")
            seg = h1.iloc[x1 - 100:t.bar]
            peaks = [p for _, p in g["points"][0::2]]
            ext_ok += (max(peaks) >= seg.bh.max() - 1e-12) if top else (min(peaks) <= seg.bl.min() + 1e-12)
            npat += 1
    lines = pd.DataFrame([x for p in PAIRS for x in RES[p]["meta"]["lines_log"]])
    pats = pd.DataFrame([x for p in PAIRS for x in RES[p]["meta"]["pattern_log"]])
    lv = real[real.trigger.isin(["LEVEL_REJECT", "LEVEL_BREAK_RETEST"])]
    rej = lv[lv.trigger == "LEVEL_REJECT"]
    brk = lv[lv.trigger == "LEVEL_BREAK_RETEST"]
    allsk = SK[(SK.group == 0) & (SK.why == "far")]
    d = real.dist_atr

    def pc(a):
        return f"{np.mean(a) * 100:.1f}%"
    dist = lambda x: " / ".join(f"{k}: {pc(x.touches.clip(upper=4) == v)}" for k, v in (("1", 1), ("2", 2), ("3", 3), ("4+", 4)))
    rows = [
        ["lines with >=1 candle body beyond the line when first selected as a top-2 line (any amount; at detection itself: 18.7%, checker)", "73-83%", f"{pc(lines.body_any >= 1)} (n={len(lines)} lines)"],
        ["lines with >=10 such bars", "40-49%", pc(lines.body_any >= 10)],
        ["lines with a body beyond by >0.1 ATR when first selected (at detection itself: 0.0%, checker)", "(not measured)", pc(lines.body_tol >= 1)],
        ["line signals after an earlier close beyond by >0.25 ATR (reuse of a broken line)", "26-27%", f"{viol['after_det'] / max(viol['n_line'], 1) * 100:.1f}% of {viol['n_line']}"],
        ["line slope < 0.01 ATR/bar ; > 0.2 ATR/bar", "4-6% ; 4-14%", f"{pc(lines.slope_atr < 0.01 - 1e-12)} ; {pc(lines.slope_atr > 0.2 + 1e-12)}"],
        ["patterns NOT at the extreme of the preceding 100 bars (triggers, re-checked from H1)", "78-81%", f"{(1 - ext_ok / max(npat, 1)) * 100:.1f}% of {npat}"],
        ["patterns without a prior trend >= 3x height", "not required", f"{pc(pats.trend_multiple < 3)} (n={len(pats)} patterns)"],
        ["pattern width < 8 bars", "35-37%", f"{pc(pats.width < 8)} (median {pats.width.median():.0f} bars)"],
        ["pattern height < 3 ATR", "55-59%", f"{pc(pats.height_atr < 3 - 1e-9)} (median {pats.height_atr.median():.1f} ATR)"],
        ["level-touch signals on a first touch", "82% (first code-counted touch)", f"{pc(rej.touches < 1)} with no earlier reversal; named level with only its own extreme: {pc(rej.touches == 1)}"],
        ["LEVEL_REJECT by number of earlier reversals", "-", dist(rej)],
        ["LEVEL_BREAK_RETEST by number of earlier reversals", "-", dist(brk)],
        ["breaks of a level never touched", "26-35%", f"{pc(brk.touches < 1)}; named level with only its own extreme: {pc(brk.touches == 1)}"],
        ["level signals from respected swing levels / prev day-week high-low", "16-43% / 6-16%", f"{pc(lv.src == 'respected')} / {pc(lv.src != 'respected')}"],
        ["level signals from formula-only levels (pivot, Fibonacci, 00/50)", "51-69%", "0.0% (by construction)"],
        ["entered signals with close >1 ATR beyond the object", "62-85% (break-confirmed); 13-51% other signal types",
         f"{pc(d > 1.0)} entered; {len(allsk)} skipped = {len(allsk) / (len(allsk) + len(real)) * 100:.1f}% of triggers"],
        ["entered signals: distance median ; share >0.5 ATR", "-", f"{d.median():.2f} ATR ; {pc(d > 0.5)}"],
    ]
    return table(["recognition quality", "BEFORE (old recogniser, README)", "AFTER (new)"], rows)


q = quality()
(OUT / "quality.md").write_text(q + "\n")
(OUT / "counts.md").write_text(counts + "\n")
TR[TR.group == 0].assign(geo=lambda x: x.geo.astype(str)).drop(columns=["i_entry", "i_exit"]).to_csv(OUT / "trades_real.csv.gz", index=False)
print(counts, q, pooled, sep="\n\n")
print("coincident share", (real.coincident > 1).groupby(real.trigger).mean())
