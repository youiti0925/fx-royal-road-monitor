"""作り物の足と、絵から読んだ場面で決まりを確かめる。本物の値段の成績は計算しない。
使い方: python check_rules.py   全部通れば終了 0"""
import sys

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import finder as F
import lines as L
import record as Rc
import report
import rules as Q
from common import atr


def bars(path):
    """値段の並びから足を作る(始値 = 前の終値)。"""
    c = np.asarray(path, float)
    o = np.r_[c[0], c[:-1]]
    d = pd.DataFrame(dict(o=o, h=np.maximum(o, c) + 0.01, l=np.minimum(o, c) - 0.01, c=c))
    d["atr"] = pd.Series(atr(d, 14)).bfill()
    return d


def walk(points, noise=0.0):
    """(足の番号, 値段) の折れ線を1本ずつの値段にする。"""
    n = np.arange(points[-1][0] + 1)
    return np.interp(n, [p[0] for p in points], [p[1] for p in points])


def wick_only():  # CORE K14
    """押し安値をひげだけで割っても向きは上のまま、終値で割れば下。"""
    d = bars(walk([(0, 100), (10, 104), (20, 102), (32, 108), (44, 104), (52, 106)]))
    low = float(d.l[16:25].min())
    out = {}
    for name, column in (("ひげだけ", "l"), ("終値", "c")):
        e = d.copy()
        e.loc[len(e)] = dict(o=105.5, h=105.6, l=low - 0.5, c=(low - 0.4 if column == "c" else 105.0), atr=e.atr.iat[-1])
        out[name] = F.push_states(e, 5)[0][-1]
    return out == {"ひげだけ": "up", "終値": "down"}, out


# 所有者の絵 research_pdca/materials/owner_images/line896_2.jpeg(ユーロドル5分足)の下の段の山谷を、目で読んだ値。
# 値段は、絵の字(利確 1.17220、入る 1.17000)と点の高さから出したおよその値。日付が無いので本物の足では試せない。
SCENE = [(17, 1.16915), (19, 1.16917), (20, 1.16864), (21, 1.16917), (24, 1.16797), (27, 1.16780), (31, 1.16972), (35, 1.17001), (36, 1.17001), (39, 1.16932),
         (40, 1.16932), (43, 1.17137), (46, 1.17057), (49, 1.17205), (51, 1.17068), (54, 1.17220), (55, 1.17137), (56, 1.17220), (59, 1.17096)]


def owner_scene():
    """所有者が「この状態を買うなんてありえない」と言った場面を、収束の中と見分けるか。
    今は見分けられない: 抑えの線は「期間の一番高い足から20本以上先」に引く決まりなので、上へ向かってせばまる形では引けない。"""
    d = bars(walk([(a - 17, 100 * b) for a, b in SCENE]))
    sl = L.slanted(d)
    return Rc.inside_converging(d, sl, float(d.c.iat[-1])), {k: v["by_owner_rule"] for k, v in sl.items()}


def converging_blocked():  # CORE K25
    """作り物のせばまる形の中は見送り、上の線を抜けた後は見送らない。"""
    pts, k = [(0, 100.0)], 0
    for i in range(6, 90, 6):
        k += 1
        pts.append((i, 110 - 0.02 * i if k % 2 else 100 + 0.03 * i))
    d = bars(walk(pts))
    inside = Rc.inside_converging(d, L.slanted(d), 105.5)
    outside = Rc.inside_converging(d, L.slanted(d), 111.0)
    rule = Q.k25(None, dict(converging=True), True)
    return inside and not outside and not rule, dict(中=inside, 抜けた後=outside)


def win_rows():  # CORE K65
    """作り物の結果で、勝率のある表に必ず損益がゼロになる勝率が並ぶか。"""
    t = pd.DataFrame(dict(全部="全部", result=["win", "loss", "loss", "open"], rr=[2.0, 2.0, 2.0, 3.0], r0=[2, -1, -1, None], r1=[1.9, -1.1, -1.1, None]))
    a = report.win_table(t, "全部")
    b = report.compare_line("作り物", [(3, 33.3, 33.3, 0.0, -0.1)], 0.0)
    ok = a["勝率%"].iat[0] == a["損益がゼロになる勝率%"].iat[0] == 33.3 and "損益がゼロになる勝率%" in b
    return ok, b


def triangle_stops():
    """旗・三角・くさびの損切りは、形の一番端と、反対側の線(判断の足の所)の両方より ATR×0.5 以上外か。残った入りで見る。"""
    judge = Q.load()
    rows, bad = 0, []
    for r in judge.choose(False).itertuples():
        if r.kind != "S":
            continue
        s = 1 if r.side == "long" else -1
        m15 = judge.book.side[s]["M15"]
        rows += 1
        edge = m15.l.values[int(r.s):int(r.i) + 1].min()
        first = int(r.tl.split(";")[0])                       # lo0 は線の最初の点、lo1 は抜けの足(brk_i)での線の値段
        line = s * (r.lo0 + (r.lo1 - r.lo0) * (r.i - first) / (r.brk_i - first))
        edge = min(edge, line)
        if s * r.stop3 > edge - F.STOP * m15.atr.iat[int(r.i)] + 0.002:
            bad.append((r.time, "ATR の何倍外か", round(float((edge - s * r.stop3) / m15.atr.iat[int(r.i)]), 2)))
    return not bad, dict(旗三角くさび=rows, だめ=bad)


if __name__ == "__main__":
    fail = 0
    print("まだ見分けられない(K25 は未実装のまま)" if not owner_scene()[0] else "所有者の場面を見分けた", owner_scene())
    ok, seen = triangle_stops()
    print("旗・三角・くさびの損切りは全部 ATR×0.5 以上外" if ok else "ATR×0.5 に足りない損切りがある(K53 は未実装のまま。切り替え K53_線の外 で直る)", seen)
    for f in (wick_only, converging_blocked, win_rows):
        ok, seen = f()
        fail += not ok
        print("通った" if ok else "だめ", f.__name__, seen)
    sys.exit(1 if fail else 0)
