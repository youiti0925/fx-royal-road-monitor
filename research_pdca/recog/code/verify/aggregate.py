"""Aggregate the checker results -> out/verify/verify.md (run after check_pair.py for all five pairs)."""
import pickle
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import run  # noqa: E402
from run import OUT, PAIRS, PERIODS, data  # noqa: E402
from check_pair import canon  # noqa: E402

V = OUT / "verify"
CHK = {p: pickle.load(open(V / f"chk_{p}.pkl", "rb")) for p in PAIRS}
RES = {p: pickle.load(open(OUT / f"res_{p}.pkl", "rb")) for p in PAIRS}
TRIGS = ["LEVEL_REJECT", "LEVEL_BREAK_RETEST", "LINE_TOUCH", "LINE_BREAK_RETEST", "PATTERN_NECK"]
md = []


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


# 1 prefix
pre = pd.DataFrame([r for p in PAIRS for r in CHK[p]["prefix"]])
md += ["## 1. Prefix (truncation) test", "",
       table(["pair", "cut (H1 bar)", "cut time", "H1 frame identical", "triggers before cut (real / placebo)", "triggers identical",
              "lines", "lines identical", "patterns", "patterns identical", "alive levels identical"],
             [[r.pair, r.cut_bar, r.cut_ts, r.h1_frame_identical, f"{r.triggers_truncated} ({r.real} / {r.placebo})", r.triggers_identical,
               r.lines, r.lines_identical, r.patterns, r.patterns_identical, r.alive_levels_identical] for r in pre.itertuples()]), ""]
all_ok = bool(pre[["h1_frame_identical", "triggers_identical", "lines_identical", "patterns_identical", "alive_levels_identical"]].all().all()
              and (pre.triggers_full_before_cut == pre.triggers_truncated).all())
md += [f"ALL IDENTICAL: {all_ok}", ""]

# 2 definitions
tot = {}
for p in PAIRS:
    for k, (n, bad) in CHK[p]["defs"].items():
        a = tot.get(k, (0, 0))
        tot[k] = (a[0] + n, a[1] + bad)
md += ["## 2. Definition checks on every logged object and every real trigger (five pairs, incl. skipped >1 ATR)", "",
       table(["check", "objects checked", "violations"], [[k, n, bad] for k, (n, bad) in tot.items()]), ""]
for p in PAIRS:
    if CHK[p]["examples"]:
        md += [f"examples {p}: {CHK[p]['examples']}", ""]
body = pd.DataFrame([r for p in PAIRS for r in CHK[p]["body"]], columns=["tag", "any", "tol", "max_atr"])
b = body[body.tag == "LINE log: "]
md += [f"Lines logged: {len(b)}. Bodies beyond the line between first anchor and DETECTION: by any amount >=1 bar: {(b['any'] >= 1).mean() * 100:.1f}%, "
       f">=10 bars: {(b['any'] >= 10).mean() * 100:.1f}%; by >0.1 ATR: {(b.tol >= 1).mean() * 100:.1f}%; largest overshoot {b.max_atr.max():.3f} ATR.", ""]

# line body crossings up to the SIGNAL bar (entered real line trades)
TR = pd.concat([RES[p]["trades"] for p in PAIRS], ignore_index=True)
real1 = TR[(TR.group == 0) & (TR.tg == "1R")]
rows = []
for t in real1[real1.trigger.str.startswith("LINE")].itertuples():
    h1 = RES[t.pair]["h1"]
    g = t.geo
    end = t.bar if t.trigger == "LINE_TOUCH" else g["break_bar"] - 1
    x = np.arange(g["x1"], end + 1)
    v = g["p1"] + g["s"] * (x - g["x1"])
    o, c = h1.bo.values[x], h1.bc.values[x]
    bd = np.minimum(o, c) if g["d"] > 0 else np.maximum(o, c)
    over = g["d"] * (v - bd) / g["atr0"]
    rows.append((t.trigger, int((over > 1e-9).sum()), int((over > 0.1).sum()), float(over.max()), len(x)))
lb = pd.DataFrame(rows, columns=["trigger", "any", "tol", "mx", "len"])
md += ["Bodies beyond the line between first anchor and the SIGNAL bar (touch) / the bar before the break (retest), entered real line trades:", "",
       table(["trigger", "n", ">=1 body beyond (any amount)", ">=10 such bars", ">=1 body beyond by >0.1 ATR", ">=1 by >0.25 ATR", "largest (ATR)"],
             [[k, len(x), f"{(x['any'] >= 1).mean() * 100:.1f}%", f"{(x['any'] >= 10).mean() * 100:.1f}%", f"{(x.tol >= 1).mean() * 100:.1f}%",
               f"{(x.mx > 0.25).mean() * 100:.1f}%", f"{x.mx.max():.2f}"] for k, x in lb.groupby("trigger")]), ""]

# 3 own simulator vs builder
own = pd.concat([CHK[p]["trades"] for p in PAIRS], ignore_index=True)
osk = pd.concat([CHK[p]["skips"] for p in PAIRS], ignore_index=True)
key = ["pair", "group", "trigger", "bar", "side", "tg"]
bld = TR[TR.tg.isin(["1R", "2R"])]
m = own.merge(bld[key + ["R", "entry", "stop", "exit_price", "exit_reason", "period"]], on=key, how="outer", suffixes=("", "_b"), indicator=True)
both = m[m._merge == "both"]
md += ["## 3. Own bar-by-bar simulator vs builder (all five triggers, 1R and 2R, real + placebo)", "",
       f"- trades: own {len(own)}, builder {len(bld)}, matched {len(both)}, only own {(m._merge == 'left_only').sum()}, only builder {(m._merge == 'right_only').sum()}",
       f"- max |R difference| {np.abs(both.R - both.R_b).max():.2e}; max |entry diff| {np.abs(both.entry - both.entry_b).max():.2e}; "
       f"max |stop diff| {np.abs(both.stop - both.stop_b).max():.2e}; exit reason differs in {(both.exit_reason != both.exit_reason_b).sum()} trades",
       f"- skips (real): own far {((osk.group == 0) & (osk.why == 'far')).sum()}, other {((osk.group == 0) & (osk.why != 'far')).sum()}", ""]

MONTHS = {}
idx = RES["EURUSD"]["h1"].index
for p in PAIRS[1:]:
    idx = idx.union(RES[p]["h1"].index)
for k, (a, b_) in PERIODS.items():
    i = idx[(idx >= a) & (idx < b_)]
    MONTHS[k] = pd.PeriodIndex(sorted(set(i.to_period("M"))), freq="M")


def boot(real, fake, months, n=4000, seed=7):
    """Own month-block bootstrap (different seed and draw count than the builder)."""
    def agg(t):
        g = t.groupby(t.entry_time.dt.to_period("M")).R
        return g.sum().reindex(months, fill_value=0).values, g.size().reindex(months, fill_value=0).values
    s1, c1 = agg(real)
    i = np.random.default_rng(seed).integers(0, len(months), (n, len(months)))
    ok = c1[i].sum(1) > 0
    ci = np.percentile(s1[i].sum(1)[ok] / c1[i].sum(1)[ok], [2.5, 97.5])
    if fake is None or not len(fake):
        return ci, None
    s2, c2 = agg(fake)
    ok &= c2[i].sum(1) > 0
    d = s1[i].sum(1)[ok] / c1[i].sum(1)[ok] - s2[i].sum(1)[ok] / c2[i].sum(1)[ok]
    return ci, np.percentile(d, [2.5, 97.5])


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


builder_txt = (OUT / "tables_pooled.md").read_text().splitlines()[2:]
bt = {}
for ln in builder_txt:
    c = [x.strip() for x in ln.strip("|").split("|")]
    bt[(c[0], c[1], c[2])] = c
rows, maxdiff = [], 0.0
for trig in TRIGS:
    for tg in ("1R", "2R"):
        for per in PERIODS:
            x = own[(own.trigger == trig) & (own.tg == tg) & (own.period == per)]
            real, fake = x[x.group == 0], x[x.group > 0]
            n = len(real)
            win = real.pips > 0
            aw, al = real.R[win].mean(), -real.R[~win].mean()
            lo, hi = wilson(int(win.sum()), n)
            ci, d = boot(real, fake, MONTHS[per])
            c = bt[(trig, tg, per)]
            maxdiff = max(maxdiff, abs(float(c[7].split()[0]) - real.R.mean()), abs(int(c[3]) - n))
            rows.append([trig, tg, per, n, f"{n / len(MONTHS[per]):.1f}", f"{win.mean() * 100:.1f} [{lo * 100:.1f}, {hi * 100:.1f}]", f"{al / (aw + al) * 100:.1f}",
                         f"{real.R.mean():+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]", f"{real.R8.mean():+.3f}",
                         "-" if d is None else round(len(fake) / 5), "-" if d is None else f"{fake.R.mean():+.3f}",
                         "-" if d is None else f"{real.R.mean() - fake.R.mean():+.3f} [{d[0]:+.3f}, {d[1]:+.3f}]",
                         f"{c[3]} / {c[5].split()[0]} / {c[7].split()[0]}"])
md += [table(["trigger", "target", "period", "n", "/month", "win % [Wilson95]", "break-even %", "mean R [own month boot 95]", "R @0.8",
              "placebo n (per seed)", "placebo R", "real-placebo [own boot 95]", "builder: n / win % / mean R"], rows), "",
       f"largest |own - builder| over n and mean R (builder rounded to 3 dp): {maxdiff:.4f}", ""]
pooled_rows = rows

# all periods pooled, per trigger (1R, 2R)
allm = pd.PeriodIndex(sorted(set(idx.to_period("M"))), freq="M")
rows = []
for trig in TRIGS:
    for tg in ("1R", "2R"):
        x = own[(own.trigger == trig) & (own.tg == tg)]
        real, fake = x[x.group == 0], x[x.group > 0]
        n = len(real)
        win = real.pips > 0
        aw, al = real.R[win].mean(), -real.R[~win].mean()
        lo, hi = wilson(int(win.sum()), n)
        ci, d = boot(real, fake, allm)
        rows.append([trig, tg, n, f"{n / len(allm):.1f}", f"{n / len(allm) / 5:.1f}", f"{win.mean() * 100:.1f} [{lo * 100:.1f}, {hi * 100:.1f}]", f"{al / (aw + al) * 100:.1f}",
                     f"{real.R.mean():+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]", f"{real.R8.mean():+.3f}",
                     "-" if d is None else f"{fake.R.mean():+.3f}", "-" if d is None else f"{real.R.mean() - fake.R.mean():+.3f} [{d[0]:+.3f}, {d[1]:+.3f}]"])
md += ["### All periods together (2022-01 .. end), five pairs, own simulator", "",
       table(["trigger", "target", "n", "/month (5 pairs)", "/month per pair", "win % [Wilson95]", "break-even %", "mean R [month boot 95]", "R @0.8", "placebo R", "real-placebo [95]"], rows), "",
       f"months with data: {len(allm)} (TRAIN {len(MONTHS['TRAIN'])}, TEST {len(MONTHS['TEST'])}, LATE {len(MONTHS['LATE'])})", ""]

# by level source (1R)
rows = []
for trig in ("LEVEL_REJECT", "LEVEL_BREAK_RETEST"):
    for nm, f in (("respected swing band (>=2 reversals)", lambda x: x.src == "respected"), ("prev day/week high-low", lambda x: x.src != "respected")):
        for per in list(PERIODS) + ["ALL"]:
            x = own[(own.trigger == trig) & (own.tg == "1R") & (own.group == 0) & f(own)]
            x = x if per == "ALL" else x[x.period == per]
            n = len(x)
            win = x.pips > 0
            aw, al = x.R[win].mean(), -x.R[~win].mean()
            lo, hi = wilson(int(win.sum()), n)
            ci, _ = boot(x, None, allm if per == "ALL" else MONTHS[per])
            rows.append([trig, nm, per, n, f"{win.mean() * 100:.1f} [{lo * 100:.1f}, {hi * 100:.1f}]", f"{al / (aw + al) * 100:.1f}", f"{x.R.mean():+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]"])
md += ["### Level signals by kind of level (1R target, real only)", "", table(["trigger", "level kind", "period", "n", "win % [Wilson95]", "break-even %", "mean R [month boot 95]"], rows), ""]

# 4 placebo matching
o1 = own[own.tg == "1R"]
rows = []
for trig in TRIGS:
    r, f = o1[(o1.trigger == trig) & (o1.group == 0)], o1[(o1.trigger == trig) & (o1.group > 0)]
    if not len(f):
        rows.append([trig, len(r), "0 (no placebo exists)"] + ["-"] * 8)
        continue
    per = lambda x: " / ".join(f"{(x.period == k).mean() * 100:.0f}" for k in PERIODS)
    hr = lambda x: x.signal_close.dt.hour.value_counts(normalize=True).reindex(range(24), fill_value=0)
    seeds = f.groupby("group").size()
    rows.append([trig, len(r), " ".join(map(str, seeds.values)), f"{(r.side > 0).mean() * 100:.1f} / {(f.side > 0).mean() * 100:.1f}",
                 per(r) + "  vs  " + per(f), f"{np.abs(hr(r) - hr(f)).sum() / 2 * 100:.1f}%",
                 f"{r.risk_pips.median():.1f} / {f.risk_pips.median():.1f}", f"{r.dist_atr.median():.2f} / {f.dist_atr.median():.2f}",
                 f"{(r.exit_reason == 'time').mean() * 100:.1f} / {(f.exit_reason == 'time').mean() * 100:.1f}",
                 f"{(r.src == 'respected').mean() * 100:.1f} / {(f.src == 'respected').mean() * 100:.1f}" if trig.startswith("LEVEL") else "-",
                 ""])
ov = np.array([CHK[p]["overlap"] for p in PAIRS]).sum(0)
md += ["## 4. Placebo: matched and seeded?", "",
       table(["trigger", "real n", "placebo n per seed (1..5)", "long % real / placebo", "TRAIN/TEST/LATE % real vs placebo", "hour-of-day distribution distance",
              "median risk pips real / placebo", "median distance ATR real / placebo", "time-exit % real / placebo", "from respected-level parent % real / placebo", ""], rows), "",
       f"Placebo level signals whose fake band overlaps a REAL alive level band at the previous bar: {ov[1]} of {ov[0]} = {ov[1] / ov[0] * 100:.1f}% (contamination: these fakes sit on a real level).",
       "Seed: rec.py SEED=20261223, one generator per (pair, placebo group); a second full run gave identical triggers (table 1, last row per pair).", ""]

# 5 charts
import charts  # noqa: E402  (does not render on import)
picked = charts.pick()
readme = (charts.DST / "README.md").read_text()
heads = re.findall(r"^### (\S+) (\d+): (\S+) (\d{4}-\d\d-\d\d \d\d:\d\d)（(勝ち|負け)）", readme, flags=re.M)
exp = []
ok_geo = 0
for trig, idxs in picked.items():
    for n, j in enumerate(idxs, 1):
        t = charts.TR.loc[j]
        exp.append((trig, str(n), t.pair, f"{t.signal_close:%Y-%m-%d %H:%M}", "勝ち" if t.pips > 0 else "負け"))
        ok_geo += CHK[t.pair]["geo0"].get((t.trigger, int(t.bar), int(t.side))) == canon(t.geo)
imgs = sorted(x.name for x in (charts.DST / "img").glob("*.png"))
pool = charts.TR
md += ["## 5. Charts", "",
       f"- README lists {len(heads)} charts; re-running the sampler (seed {charts.SEED}) gives the same {len(exp)} cases in the same order: {heads == exp}",
       f"- PNG files present: {len(imgs)}; every README case has its file: {all((charts.DST / 'img' / f'{a}_{b}_{c}.png').exists() for a, b, c, _, _ in heads)}",
       f"- geometry drawn = geometry recorded by the recogniser in my independent re-run (same dict): {ok_geo} of {len(exp)}",
       f"- sampled pairs: {pd.Series([e[2] for e in exp]).value_counts().to_dict()}; periods: {charts.TR.loc[[j for v in picked.values() for j in v]].period.value_counts().to_dict()}",
       "- sampling rule (charts.py pick): per trigger, 4 winners and 4 losers; for each outcome the pair order is a random permutation, one case drawn uniformly at random from each of the first 4 pairs. No sorting by result size or looks.", ""]
samp = charts.TR.loc[[j for v in picked.values() for j in v]]
rows = []
for trig in TRIGS:
    a, s = pool[pool.trigger == trig], samp[samp.trigger == trig]
    rows.append([trig, len(a), f"{a.dist_atr.median():.2f} / {s.dist_atr.median():.2f}", f"{a.touches.median()} / {s.touches.median()}",
                 f"{(a.src == 'respected').mean() * 100:.0f}% / {(s.src == 'respected').mean() * 100:.0f}%" if trig.startswith("LEVEL") else "-"])
md += [table(["trigger", "population n", "median distance ATR: all / sample", "median touches: all / sample", "respected share: all / sample"], rows), ""]

(V / "verify.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
