"""旗・三角・くさび(所有者 Q4「フラッグ等も数える」)。15分足の山と谷を結んだ2本の線を、終値で抜けた足。
買いの向きで書く。判断の足 t までに確定した山谷だけを使う。成績は計算しない。
数えない形: 下が平らな三角・上向きの平行・横ばいの箱。"""
import numpy as np

import values as V

K = V.whole("SH1", r"左右(\d+)本")
BRK = V.num("E01", r"ATR×([\d.]+)")
TOL = V.num("SH2", r"ATR×([\d.]+)")
FLAT = V.num("SH3", r"ATR×([\d.]+)")
PAR = V.nums("SH4", r"([\d.]+) から ([\d.]+)")
GAP = V.whole("SH5", r"(\d+)本以上")
POINTS = V.whole("SH6", r"(\d+)点以上")
NAMES = {"flag": "旗(フラッグ)", "tri_flat": "片側が平らな三角", "tri_sym": "両側がせばまる三角", "wedge": "くさび(ウェッジ)"}


def pivots(h, l, k=K):
    n = len(h)
    hi, lo = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(k, n - k):
        hi[i] = h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max()
        lo[i] = l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min()
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def classify(du, dl, ratio):  # CORE K38
    """線の上下の動き(ATR の倍数)と、幅の比から形の名前を付ける。"""
    if du < -FLAT and dl < -FLAT:
        if ratio < PAR[0]:
            return "wedge"
        return "flag" if ratio <= PAR[1] else None
    if ratio < PAR[0] and dl > FLAT:
        if du < -FLAT:
            return "tri_sym"
        if du <= FLAT:
            return "tri_flat"
    return None


def detect(h, l, c, a, sh, sl, t, e5, minlen, maxlen, early_until=None, valid=lambda idx, down=False: idx, cross="off"):
    H = sh[np.searchsorted(sh, e5):np.searchsorted(sh, t - K, side="right")]
    Lw = sl[np.searchsorted(sl, e5 + 1):np.searchsorted(sl, t - K, side="right")]
    at = a[t]
    for x, s in enumerate(H):
        if t - s > maxlen:
            continue
        if t - s < minlen:
            break
        hs = H[x:]
        ls = Lw[np.searchsorted(Lw, s + 1):]
        if len(hs) < POINTS or len(ls) < POINTS:
            continue
        b, c1, c2 = int(hs[-1]), int(ls[0]), int(ls[-1])
        s = int(s)
        if b - s < GAP or c2 - c1 < GAP:
            continue
        su, sdn = (h[b] - h[s]) / (b - s), (l[c2] - l[c1]) / (c2 - c1)
        U = lambda i: h[s] + su * (i - s)
        D = lambda i: l[c1] + sdn * (i - c1)
        if (h[hs] > U(hs) + TOL * a[hs]).any() or (l[ls] < D(ls) - TOL * a[ls]).any():
            continue
        tu = hs[np.abs(h[hs] - U(hs)) <= TOL * a[hs]]
        tl = ls[np.abs(l[ls] - D(ls)) <= TOL * a[ls]]
        if len(tu) < POINTS or len(tl) < POINTS:
            continue
        xs = np.arange(s, t)
        over = np.asarray(valid(np.nonzero(c[s:t] > U(xs) + BRK * a[s:t])[0] + s), int)
        if len(over):
            if early_until is None or over.max() >= early_until or c[t - 1] > U(t - 1):
                continue
        ys = np.arange(c1, t + 1)
        if len(valid(c1 + np.nonzero(c[c1:t + 1] < D(ys) - BRK * a[c1:t + 1])[0], True)) or not U(t) > D(t):
            continue
        x1 = max(b, c2)
        w0, w1 = U(s) - D(s), U(x1) - D(x1)
        if not (w0 > 0 and w1 > 0):
            continue
        kind = classify((U(x1) - U(s)) / at, (D(x1) - D(s)) / at, w1 / w0)
        if kind is None or not c[t] >= U(t) + BRK * at:
            continue
        if cross != "off" and not c[t - 1] < U(t - 1) + (BRK * a[t - 1] if cross == "margin" else 0.0):   # 線を越えた足だけ
            continue
        low = s + int(np.argmin(l[s:t + 1]))
        return dict(shape=kind, s=s, b=b, c1=c1, c2=c2, low_bar=low,
                    tu=";".join(map(str, map(int, tu))), tl=";".join(map(str, map(int, tl))))
    return None
