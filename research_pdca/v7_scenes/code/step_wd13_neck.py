"""実験。観測専用。首の線の場面(c['N'])で、場面の首の型と違う型を見ている行を出し、首の型が抜け・形の決まりを通るかを調べ直す(決め 53)。
code/ で python3 -B - < step_wd13_neck.py。step_fs12 の控え(run*.pkl)を読む。勝ち負けは読まない。"""
import sys, collections
sys.dont_write_bytecode = True; sys.path.insert(0, ".")
import pandas as pd
import step_fs12 as G

c, old, Y, d, d2, X, T3, base = G.context(); done = G.load_run(); out = []
M = c["M"]; rows = {x["id"]: x for x in (M.to_dict("records") if hasattr(M, "to_dict") and "id" in M else [dict(M[k], id=k) for k in M])}
for i in c["N"]:
    r = rows[i]
    q = c["Q"][i]; e = done.get(i)
    if e is None: continue
    name, why = e["new"]["name"], e["new"]["why"]
    seen = [n for n in (name if isinstance(name, str) else name.get("K38", ""),)]
    if not seen[0] or seen[0] == q["name"]: continue
    F = G.F; F.patch(True)
    c1 = G.fix_scene(d, r, c); t = [x for x in G.cands(d, r, c1) if x["kind"] == "首" and x["name"] == q["name"]]
    if t:
        a, b = G.S4.state3(d, r, t[0]), G.S4.k38(d, r, t[0])
        out.append(dict(id=i, 首の型=q["name"], 見る型=seen[0], 抜け=a[0], 抜けの理由=a[1], 形=b[0], 形の理由=b[1] if len(b) > 1 else ""))
    else: out.append(dict(id=i, 首の型=q["name"], 見る型=seen[0], 抜け="", 抜けの理由="候補に無い", 形="", 形の理由=""))
o = pd.DataFrame(out); o.to_csv("../tables/step_wd13_neck.csv", index=False)
print("控え", len(done), "首の場面", len(c["N"]), "違う型", len(o))
if len(o): print(o.groupby(["抜け", "形"]).size().to_dict()); print(o[["id", "首の型", "見る型", "抜け", "形"]].to_string(index=False))
