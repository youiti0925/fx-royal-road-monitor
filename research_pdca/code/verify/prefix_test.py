"""Look-ahead prefix test on the operator's signals and non-post_ feature columns."""
import os, sys
assert "PDCA_OPEN_CONFIRM" not in os.environ
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import pandas as pd, numpy as np
import data, sim, methods, features

def build(m1):
    mk = sim.Market(m1); ctx = methods.Context(mk); fb = features.FeatureBuilder(ctx)
    res = {}
    for name, f in methods.METHODS.items():
        sig = f(ctx)
        tr, _ = sim.simulate(mk, sig)
        res[name] = (sig, fb.table(tr))
    return res

full_m1 = data.load_m1()
full = build(full_m1)
bad = 0
for cut in ("2022-09-14 10:37", "2023-06-07 13:00", "2024-10-23 08:15", "2025-03-28 14:59"):
    cut = pd.Timestamp(cut)
    part = build(full_m1[full_m1.index < cut])
    for name in full:
        key = lambda s: (s["signal_close"], s["side"], round(s["stop"], 7), round(s.get("target", 0), 7), s["deadline"])
        a = [key(s) for s in full[name][0] if s["signal_close"] <= cut]
        b = [key(s) for s in part[name][0] if s["signal_close"] <= cut]
        fa = full[name][1]; fa = fa[fa.entry_time < cut].reset_index(drop=True)
        fp = part[name][1]; fp = fp[fp.entry_time < cut].reset_index(drop=True)
        cols = [c for c in fa.columns if not c.startswith("post_")]
        diffs = []
        if len(fa) != len(fp):
            diffs.append(f"rowcount {len(fa)} vs {len(fp)}")
        else:
            for c in cols:
                x, y = fa[c], fp[c]
                if x.dtype.kind in "fi":
                    same = np.isclose(x.astype(float), y.astype(float), rtol=0, atol=1e-12, equal_nan=True).all()
                else:
                    same = (x.astype(str) == y.astype(str)).all()
                if not same:
                    diffs.append(c)
        ok = a == b and not diffs
        bad += not ok
        print(cut, name, "signals", len(a), len(b), "same" if a == b else "DIFF", "| feature rows", len(fa), "cols", len(cols), "diff:", diffs)
print("PREFIX", "OK" if not bad else "FAILED")
