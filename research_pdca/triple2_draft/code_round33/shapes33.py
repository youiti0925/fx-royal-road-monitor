"""round33: 旗・三角・くさび。round31 の shapes31.py の写し。変えたのは「所有者の線の決まり(M039)」の切り替え owner を足したことと、
線に当たった山谷の番号を返すことだけ。成績は計算しない。"""
import numpy as np

K, BRK, TOL, FLAT, PAR, GAP = 3, 0.3, 0.5, 0.5, (0.7, 1.3), 6
APART, MORE = 20, 2     # 所有者 M039: 両端は20本以上離れる / 両端を数えないでタッチ2回
NAMES = {"flag": "旗(フラッグ)", "tri_flat": "片側が平らな三角", "tri_sym": "両側がせばまる三角", "wedge": "くさび(ウェッジ)"}


def pivots(h, l, k=K):
    n = len(h)
    hi, lo = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(k, n - k):
        hi[i] = h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max()
        lo[i] = l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min()
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def classify(du, dl, ratio):
    if du < -FLAT and dl < -FLAT:
        if ratio < PAR[0]:
            return "wedge"
        return "flag" if ratio <= PAR[1] else None
    if ratio < PAR[0] and dl > FLAT:
        if du < -FLAT:
            return "tri_sym"
        if du <= FLAT:
            return "tri_flat"
    return None                 # 下が平らな三角・上向きの平行・横ばいの箱は数えない


def detect(h, l, c, a, sh, sl, t, e5, minlen, maxlen, early_until=None, owner=False):
    """owner=False: 今の「3点以上」(両端を含めて1本の線に3点)。owner=True: M039(両端20本以上 + 両端のほかに2回)。"""
    need = 4 if owner else 3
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
        if len(hs) < need or len(ls) < need:
            continue
        b, c1, c2 = int(hs[-1]), int(ls[0]), int(ls[-1])
        s = int(s)
        if b - s < (APART if owner else GAP) or c2 - c1 < (APART if owner else GAP):
            continue
        su, sdn = (h[b] - h[s]) / (b - s), (l[c2] - l[c1]) / (c2 - c1)
        U = lambda i: h[s] + su * (i - s)
        D = lambda i: l[c1] + sdn * (i - c1)
        if (h[hs] > U(hs) + TOL * a[hs]).any() or (l[ls] < D(ls) - TOL * a[ls]).any():
            continue
        tu = hs[np.abs(h[hs] - U(hs)) <= TOL * a[hs]]
        tl = ls[np.abs(l[ls] - D(ls)) <= TOL * a[ls]]
        if owner:
            if sum(1 for i in tu if i not in (s, b)) < MORE or sum(1 for i in tl if i not in (c1, c2)) < MORE:
                continue
        elif len(tu) < 3 or len(tl) < 3:
            continue
        xs = np.arange(s, t)
        over = np.nonzero(c[s:t] > U(xs) + BRK * a[s:t])[0] + s
        if len(over):
            if early_until is None or over.max() >= early_until or c[t - 1] > U(t - 1):
                continue
        ys = np.arange(c1, t + 1)
        if (c[c1:t + 1] < D(ys) - BRK * a[c1:t + 1]).any() or not U(t) > D(t):
            continue
        x1 = max(b, c2)
        w0, w1 = U(s) - D(s), U(x1) - D(x1)
        if not (w0 > 0 and w1 > 0):
            continue
        kind = classify((U(x1) - U(s)) / at, (D(x1) - D(s)) / at, w1 / w0)
        if kind is None or not c[t] >= U(t) + BRK * at:
            continue
        low = s + int(np.argmin(l[s:t + 1]))
        return dict(shape=kind, s=s, b=b, c1=c1, c2=c2, low_bar=low,
                    tu=";".join(map(str, map(int, tu))), tl=";".join(map(str, map(int, tl))))
    return None
