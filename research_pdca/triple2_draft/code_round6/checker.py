"""点検役が自分で書いた確かめ(6回目)。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python checker.py wave   1分足から4時間足を作り直し、自分の式で「続いている波」を出して scenes.csv と照らす
        python checker.py cut    1分足から足を作り直し、判断の足でデータを切って走らせ、行が同じかを見る(買い3・売り3)
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/chk6")
SCRATCH.mkdir(parents=True, exist_ok=True)

import numpy as np
import pandas as pd

OUT = HERE.parents[0] / "round6"
LOOK, END = 250, 0.786


def wave():
    sys.path.insert(0, str(HERE.parents[0] / "code_round5"))
    import checker_waves as cw          # 5回目に点検役が書いた物(1分足→4時間足→向き)
    cw.CACHE = SCRATCH
    b = cw.h4bars(cw.m1())
    sc = pd.read_csv(OUT / "scenes.csv")
    sc = sc[sc.variant == "B"].reset_index(drop=True)
    bad = 0
    for side, sgn in (("long", 1), ("short", -1)):
        if sgn > 0:
            h, l, c = b.h.values, b.l.values, b.c.values
        else:
            h, l, c = -b.l.values, -b.h.values, -b.c.values
        st, ext, _ = cw.direction(h, l, c, 5)
        n = len(h)
        end = np.full(n, -1)
        e = -1
        alive_not_up = 0
        for j in range(n):
            up = st[j] == "up"
            if e < 0:
                if up:
                    e = int(ext[j])                 # 波は、その向きになった時に始まる
            elif h[j] > h[e]:
                e = j                               # 端は、高値を超えたら更新
            if e >= 0:
                start = l[max(0, e - LOOK + 1):e + 1].min()
                if (c[e + 1:j + 1] < h[e] - END * (h[e] - start)).any():      # 終値が 78.6% を越えたら終わり
                    e = int(ext[j]) if (up and int(ext[j]) != e) else -1
            end[j] = e
            alive_not_up += (e >= 0 and not up)
        print(side, "波が続いている4時間足", int((end >= 0).sum()), "/ そのうち向きが逆", alive_not_up, "/ 全部", n)
        for r in sc[sc.side == side].itertuples():
            j = int(r.h4_j)
            assert str(b.t0.iloc[j])[:13] <= r.decision_open_utc[:13]
            e = int(end[j])
            ok = e >= 0
            if ok:
                a = max(0, e - LOOK + 1)
                i0 = a + int(np.argmin(l[a:e + 1]))
                s_ok = abs(sgn * l[i0] - r.fib_start) < 0.0015 and i0 == int(r.fib_start_h4)
                # 端は、できかけの4時間足の5分足が超えていれば、そちら(元からの作り)
                e_ok = (int(r.fib_end_h4) == e and abs(sgn * h[e] - r.fib_end) < 0.0015) or \
                       (int(r.fib_end_h4) == j + 1 and sgn * r.fib_end > sgn * (sgn * h[e]))
                l786 = h[e] - END * (h[e] - l[i0])
                alive = not (c[e + 1:j + 1] < l786).any()
                ok = s_ok and e_ok and alive
            if not ok:
                bad += 1
                print("  違う", r.decision_close_utc, side, "自分の端", e, "表", r.fib_end_h4, r.fib_start_h4)
    print("照らした場面", len(sc), "違い", bad)


def cut():
    os.environ["TRIPLE2_CACHE"] = str(SCRATCH / "bars")       # 足を1分足から作り直す
    (SCRATCH / "bars").mkdir(exist_ok=True)
    sys.path.insert(0, str(HERE))
    from find_scenes import find, prepare
    from rules_off import AI_OFF
    from run import make
    P = make({**AI_OFF, "keep_sides": ("long", "short")})
    full, _ = find(P, *prepare(P), streams=("big",))
    saved = pd.read_csv(OUT / "scenes.csv")
    saved = saved[saved.variant == "B"]
    ent = full[full.enter]
    print("作り直した足で通る場面", len(ent), "表", len(saved),
          "同じ" if set(zip(ent.side, ent.decision_i, ent.entry, ent.stop)) == set(zip(saved.side, saved.decision_i, saved.entry, saved.stop)) else "違う")
    picks = ["2023-04-14 04:55:00", "2024-05-03 06:10:00", "2024-05-23 20:10:00",     # 買い
             "2023-02-22 23:15:00", "2023-03-28 12:05:00", "2025-05-12 00:15:00"]     # 売り
    cols = [x for x in full.columns if x != "scene_id"]
    for u in picks:
        part, _ = find(P, *prepare(P, u), streams=("big",))
        want = full[full.decision_close_utc <= u][cols].reset_index(drop=True)
        got = part[cols].reset_index(drop=True)
        same = want.astype(str).equals(got.astype(str))
        last = got[got.decision_close_utc == u]
        print(u, list(last.side), "行数", len(want), len(got), "同じ" if same else "違う",
              "切った最後で通る:", bool(last.enter.any()), "切ったデータの最後の足:", str(part.decision_close_utc.max()))


if __name__ == "__main__":
    {"wave": wave, "cut": cut}[sys.argv[1]]()
