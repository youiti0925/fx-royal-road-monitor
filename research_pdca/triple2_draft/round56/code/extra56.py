"""56回目 点検役: (1) 点検コードがわざと入れた間違いを見つけるか (2) 同じ首の線が、足の細かさ違いで2回使われていないか。成績は計算しない。
    python extra56.py <base の pickle のフォルダ>"""
import pickle, sys
from pathlib import Path
import pandas as pd
import check56 as K

m = K.raw(); B = {f"M{k}": K.frame(m, k) for k in (1, 5, 15)}
pool = pickle.loads((Path(sys.argv[1]) / "small_base.pkl").read_bytes())[0]
bad = lambda f: {k for k, b in K.FAIL.items() if k in f and f[k] == f[k] and (float(f[k]) > 0 if b else not f[k])}
rows = pool["far"].to_dict("records")
tests = dict(抜けの足を1本前にする=lambda x: x.update(tb=x["tb"] - 1), 抜けの足を1本後にする=lambda x: x.update(tb=min(x["tb"] + 1, x["t"] - 1)),
             損切りを入る値段の近くにする=lambda x: x.update(stop=x["entry"] - (x["entry"] - x["stop"]) * 0.1), 押しの底を3本後にする=lambda x: x.update(low=x["low"] + 3))
for name, fn in tests.items():
    n = 0
    for r in rows:
        x = K.small_x(r, B[r["bar_tf"]]); fn(x)
        n += bool(bad(K.look(B[r["bar_tf"]], int(r["bar_tf"][1:]), x)))
    print(name, "見つけた", n, "/", len(rows))
t = pd.read_csv(K.HERE.parent / "checks.csv", encoding="utf-8-sig")
for li in ("far", "near"):
    z = t[(t.wave == "small") & (t.list == li)].copy()
    lv = []
    for r in pool[li].to_dict("records"):
        s, d = r["s"], B[r["bar_tf"]]
        x = K.small_x(r, d); p = x["p"]; px = d.h.values[p] if s > 0 else d.l.values[p]
        q = x["q"]; lv.append((round(px, 3), None if q is None else round(d.h.values[q] if s > 0 else d.l.values[q], 3)))
    z["lv"] = lv; z["nt"] = pd.to_datetime(z.neck_time)
    dup = z[z.duplicated(["side", "type", "lv"], keep=False)].sort_values(["side", "type", "nt"])
    k = dup.groupby(["side", "type", "lv"]).filter(lambda g: (g.nt.max() - g.nt.min()) < pd.Timedelta("1h"))
    print(li, "同じ値段・同じ時刻(1時間以内)の首が2回以上:", len(k), "入り / 線", k.groupby(["side", "type", "lv"]).ngroups if len(k) else 0)
    print(k[["ladder", "side", "type", "form", "time", "neck_time", "lv"]].to_string())
    print(li, "型ごと 前の終値がもう線の外:", z[~z.cross_prev_close_inside.astype(bool)].groupby("form").size().to_dict(), "足ぜんぶが線の外:", z[~z.cross_range.astype(bool)].groupby("form").size().to_dict(), "全部", z.groupby("form").size().to_dict())
