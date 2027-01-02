"""checker: 合図の足でデータを切り、同じ関数で図形を作り直して、図に使った数値と一致するか。"""
import pickle, sys, time, numpy as np
sys.path.insert(0, "/tmp/claude-0/s/297670254253/scratchpad/visual_check")
from build import *
from fx_monitor.market.bars import completed_upto
B = pickle.load(open(SCR / "bundle.pkl", "rb")); s = B["samples"]
def same(a, b):
    if isinstance(a, dict): return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        if a is None or b is None: return a is b
        return abs(a - b) < 1e-9 or (a != a and b != b)
    return a == b
ok = bad = 0
for (ds, kind), g in s.groupby(["dataset", "kind"], sort=True):
    n = len(g)
    for pos in sorted({0, n // 2, n - 1}):
        r = g.iloc[pos].to_dict(); tf = r["tf"]; t = int(r["t_close_k"]); t0 = time.time()
        m5, h1 = load(ds)
        h1 = h1.slice(0, completed_upto(h1, t))
        if m5 is not None: m5 = m5.slice(0, completed_upto(m5, t))
        ctx, prof = make_ctx(ds, m5, h1)
        b = ctx.store.tfs[tf].bars
        assert len(b.t) == int(r["k"]) + 1, (len(b.t), r["k"])   # 合図の足が最後の足
        try:
            g2 = geometry(ds, ctx, prof, tf, [r])[r["id"]]
            eq = same(B["geo"][(ds, r["id"])], g2)
        except Exception as e:
            eq = False; g2 = repr(e)
        ok += eq; bad += not eq
        print(ds, kind, tf, "OK" if eq else f"MISMATCH {r['id']}\n  full={B['geo'][(ds, r['id'])]}\n  cut={g2}", round(time.time() - t0, 1), flush=True)
print("ok", ok, "mismatch", bad)
