"""継続の型(押しの終わりの旗・三角 = cont_pull)の段ごとの数。scan.py continuation() を同じ順に書き直し、結果が同じことを assert。
使い方: python cont_funnel.py H1|M15"""
import sys

from base import *
import numpy as np

CONT = [("山2つ・谷2つ(左右3本)がある", "AI kp"), ("山・谷・山・谷の順", "AI(作り)"),
        ("線の幅がある", "AI(作り)"), ("上が平らな三角 か 平行の旗(tol 0.5・幅の比0.7〜1.3)", "AI"),
        ("形の後、形の幅の1.0倍以内に抜ける(ext)", "AI ext"), ("終値が線を ATR×0.3 以上抜ける", "資料 K28"),
        ("その線の最初の抜け(first)", "AI first"), ("形の間、足が線の内側(tol・margin)", "AI")]


def rank(sh, t, top):
    L, p, kp = sh.L, sh.p, sh.p["kp"]
    hs = sh.ph[np.searchsorted(sh.ph, top):np.searchsorted(sh.ph, t - kp, side="right")]
    ls = sh.pl[np.searchsorted(sh.pl, top, side="right"):np.searchsorted(sh.pl, t - kp, side="right")]
    hs = np.unique(np.r_[top, hs]) if top < t - kp else hs
    if len(hs) < 2 or len(ls) < 2:
        return 0
    x1, x2, y2 = int(hs[-2]), int(hs[-1]), int(ls[-1])
    before = ls[ls < x2]
    if not len(before):
        return 1
    y1 = int(before[-1])
    if not (x1 < y1 < x2 < y2):
        return 1
    tol = p["tol"] * L.a[t]
    up, dn = (L.h[x2] - L.h[x1]) / (x2 - x1), (L.l[y2] - L.l[y1]) / (y2 - y1)
    line = lambda i: L.h[x1] + up * (i - x1)
    under = lambda i: L.l[y1] + dn * (i - y1)
    dhi, dlo = L.h[x2] - L.h[x1], L.l[y2] - L.l[y1]
    w0, w1 = line(x1) - under(x1), line(y2) - under(y2)
    if w0 <= 0 or w1 <= 0:
        return 2
    if not ((abs(dhi) <= tol and dlo > tol) or (dhi < -tol and dlo < -tol and 0.7 <= w1 / w0 <= 1.3)):
        return 3
    if t - y2 > p["ext"] * (y2 - x1):
        return 4
    if not sh.breaks_at(t, line):
        return 5
    span = np.arange(x1, t)
    if (L.c[span] > line(span) + p["margin"] * L.a[span]).any() and sh.broke_before(x2, t, line):
        return 6
    if (L.h[x1:y2 + 1] > line(np.arange(x1, y2 + 1)) + tol).any() or \
       (L.c[y1:t + 1] < under(np.arange(y1, t + 1)) - p["margin"] * L.a[y1:t + 1]).any():
        return 7
    return 8


def main(htf):
    mk, news = market(), F.News("USDJPY")
    ev = []
    for s in (1, -1):
        sh = S.Shapes(mk, htf, "M5", s, dict(S.P), news)
        L = sh.L
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        for t in range(max(first, 1), len(L.c) - 1):
            top, low = int(sh.top[t]), int(sh.low[t])
            if top < 0 or low < 0 or not sh.ok[sh.j[t + 1]] or not sh.cont(t):
                continue
            k = rank(sh, t, top)
            hit = sh.continuation(t, top, low)
            assert (hit is not None) == (k == len(CONT)), (t, k)
            if k:
                ev.append(dict(side=s, t=t, top=top, k=k))
    pd.to_pickle(pd.DataFrame(ev), CACHE / f"cont_{htf}.pkl")


if __name__ == "__main__":
    main(sys.argv[1])
