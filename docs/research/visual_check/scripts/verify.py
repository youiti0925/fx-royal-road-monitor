"""抽出の一部について、合図の足で切ったデータから同じ合図が再現するか確かめる。"""
import pickle
from build import *
from fx_monitor.market.bars import completed_upto
from fx_monitor.research.c2.triggers_c2 import level_triggers, line_triggers, pattern_triggers

B = pickle.load(open(SCR / "bundle.pkl", "rb")); s = B["samples"]
cat = {k: "level" for k in LEVEL} | {k: "line" for k in LINE + ["CV_BREAK"]} | {"PN_BREAK": "pattern", "LEGACY_VOTE": "vote"}
s["cat"] = s.kind.map(cat)
pick = s.groupby(["dataset", "tf", "cat"], sort=True).head(1)
ok = bad = 0
for r in pick.to_dict("records"):
    ds, tf, t = r["dataset"], r["tf"], int(r["t_close_k"])
    m5, h1 = load(ds)
    h1 = h1.slice(0, completed_upto(h1, t))
    if m5 is not None:
        m5 = m5.slice(0, completed_upto(m5, t))
    ctx, prof = make_ctx(ds, m5, h1)
    if ds == "c1":
        made = T1.find_triggers(ctx, tf)
    else:
        fn = {"level": level_triggers, "line": line_triggers, "pattern": pattern_triggers, "vote": legacy_triggers}[r["cat"]]
        made = fn(ctx, prof, tf)
    hit = [x for x in made if x.id == r["id"]]
    same = bool(hit) and abs(hit[0].level_price - r["level_price"]) < 1e-7 and abs(hit[0].stop - r["stop"]) < 1e-7
    ok += same; bad += not same
    print(ds, tf, r["cat"], "OK" if same else "MISMATCH " + r["id"], flush=True)
print("ok", ok, "mismatch", bad)
