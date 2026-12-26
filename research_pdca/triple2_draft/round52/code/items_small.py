"""点検(52回目 B): 小さい波の項目をデータで確かめる。成績は計算しない。"""
import sys
from pathlib import Path
from multiprocessing import get_context
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; OUT = HERE.parent
sys.path.insert(0, str(HERE.parents[2] / "small_wave/code"))
import numpy as np, pandas as pd
import candidates as C, data, rules, run, values as V


def one(name):
    bars = data.load_bars(); ctx, pairs = rules.Ctx(bars), {}
    got, _ = run.evaluate(bars, ctx, name, pairs); P = pairs[name]; out = []
    for tg, rr in got.items():
        for r in rr:
            D, s, t, T = P.D[r["s"]], r["s"], r["i"], np.datetime64(pd.Timestamp(r["time"]))
            x = dict(target=tg, ladder=name, time=r["time"], side=r["side"], etype=r["etype"], form=r["form"], axis_b=rules.axis_b(D, r))
            wrong = better = 0
            for tf in V.words("A64"):
                q = ctx.lines(s, tf, T); cands = rules.slanted_all(q["h"], q["l"], q["a"], q["hs"], q["ls"], "support")
                val = lambda c: c["ya"] + c["slope"] * (len(q["h"]) - 1 - c["a"]); best = rules.steepest(cands)
                if best and val(best) > D.c[t]:
                    wrong += 1; better += any(val(c) <= D.c[t] for c in cands)
            x.update(steep_wrong_side=wrong, dropped_line_right_side=better)
            if r["form"] in ("C2", "C3") and x["axis_b"]:
                a, b = (rules.second_bottom(D, r), r["low_i"]) if r["form"] == "C2" else (r["low_i"], r["low3_i"])
                top = D.h[a:b + 1].max(); x.update(neck_not_top=bool(top > D.h[r["a1"]] + 1e-9), close_under_true_neck=bool(D.c[t] <= top))
            if r["form"] == "SH":
                hs = np.array([k for k in C.shapes.swing_pivots(D.h[r["s_i"]:r["b_i"] + 4], D.l[r["s_i"]:r["b_i"] + 4])[0]]) + r["s_i"]
                sl = (D.h[r["b_i"]] - D.h[r["s_i"]]) / (r["b_i"] - r["s_i"])
                inner = [k for k in hs if r["s_i"] < k < r["b_i"] and abs(D.h[k] - D.h[r["s_i"]] - sl * (k - r["s_i"])) <= V.num("A58") * D.a[t]]
                x.update(sh_span=int(r["b_i"] - r["s_i"]), sh_inner=len(inner), sh_owner_rule=bool(r["b_i"] - r["s_i"] >= 20 and len(inner) >= 2))
            if r["etype"] == "戻り":
                b = r["break_i"]; low = D.l[b + 1:t + 1].min(); pk = D.h[b:t + 1].max()
                x.update(depth_code=r["depth_atr"], depth_from_break_close=round(float((D.c[b] - low) / D.a[t]), 2), depth_inside_neck=round(float((s * r["level"] - low) / D.a[t]), 2),
                         wait_bars=int(t - b), next_color=bool(D.c[b + 1] > D.o[b + 1]))
            rev = rules.reversal_bar(D, r); x["rev_age"] = int(t - rev[0])
            out.append(x)
    return out


if __name__ == "__main__":
    with get_context("fork").Pool(2) as p:
        d = pd.DataFrame([x for o in p.map(one, ["P05", "S3", "S4", "P15", "S2", "S1", "S6"], chunksize=1) for x in o])
    pool = pd.read_csv(HERE.parents[2] / "small_wave/data/pool.csv", encoding="utf-8-sig")
    K = ["target", "ladder", "time", "side", "etype", "form"]; d = pool[K].merge(d, on=K); assert len(d) == len(pool)
    d.to_csv(OUT / "items_small.csv", index=False, encoding="utf-8-sig")
    for tg, g in d.groupby("target"):
        sh, r, c = g[g.form == "SH"], g[g.etype == "戻り"], g[g.neck_not_top.notna()]
        print(tg, len(g), dict(急な線が逆側=int((g.steep_wrong_side > 0).sum()), 落とした線に逆側でない物=int((g.dropped_line_right_side > 0).sum()),
              底の形=len(c), 首が一番高い山でない=int(c.neck_not_top.astype(bool).sum()), 本当の首を抜けていない=int(c.close_under_true_neck.astype(bool).sum()),
              旗三角=len(sh), うち所有者の線の決まりに合う=int(sh.sh_owner_rule.astype(bool).sum()),
              戻り=len(r), 深さ理想_今=int(r.depth_code.between(.3, 1).sum()), 深さ理想_抜けた足の終値から=int(r.depth_from_break_close.between(.3, 1).sum()), 首の内側へ03から1=int(r.depth_inside_neck.between(.3, 1).sum()),
              反転の足の古さ中央値=float(g.rev_age.median()), 反転の足が20本より前=int((g.rev_age > 20).sum())))
