"""旗・三角・くさびの見分け方(買いの向きの配列)。判断の足 t までの足と、t までに確定した山谷だけを使う。"""
import numpy as np

import values as V

NAMES = {"flag": "旗(フラッグ)", "tri_flat": "上が平らな三角", "tri_sym": "両側がせばまる三角", "wedge": "くさび(ウェッジ)"}


def swing_pivots(h, l):
    """線を引く山と谷(左右 A20 本)。"""
    k = V.whole("A20")
    n = len(h)
    hi, lo = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(k, n - k):
        hi[i] = h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max()
        lo[i] = l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min()
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def classify(du, dl, ratio):
    """du, dl: 形の中で上の線・下の線が動いた幅(ATR 単位)。ratio: 終わりの幅÷始まりの幅。"""
    flat = V.num("A24")
    par_lo, par_hi = V.nums("A25")
    if du < -flat and dl < -flat:
        if ratio < par_lo:
            return "wedge"
        return "flag" if ratio <= par_hi else None
    if ratio < par_lo and dl > flat:
        if du < -flat:
            return "tri_sym"
        if du <= flat:
            return "tri_flat"
    return None                 # 下が平らな三角・上向きの平行・横ばいの箱は数えない


class Detector:
    def __init__(self):
        self.k, self.brk, self.tol = V.whole("A20"), V.num("A17"), V.num("A23")
        self.minw, self.maxw = V.num("A26"), V.num("A27")
        self.gap, self.minlen, self.maxlen = V.whole("A28"), V.whole("A29"), V.whole("A30")
        self.npts = V.whole("A31")
        self.cross = V.text("A134")

    def __call__(self, h, l, c, a, sh, sl, t, e5, wave_height, valid=lambda idx, down=False: idx):
        """t の足で上の線を抜けた形(dict)。無ければ None。始まりの点が早い(大きい)形を先に見る。"""
        K, TOL, BRK, npts = self.k, self.tol, self.brk, self.npts
        H = sh[np.searchsorted(sh, e5):np.searchsorted(sh, t - K, side="right")]
        Lw = sl[np.searchsorted(sl, e5 + 1):np.searchsorted(sl, t - K, side="right")]
        at = a[t]
        for x, s in enumerate(H):
            if t - s > self.maxlen:
                continue
            if t - s < self.minlen:
                break
            hs = H[x:]
            ls = Lw[np.searchsorted(Lw, s + 1):]
            if len(hs) < npts or len(ls) < npts:
                continue
            b, c1, c2 = int(hs[-1]), int(ls[0]), int(ls[-1])
            s = int(s)
            if b - s < self.gap or c2 - c1 < self.gap or t - max(b, c2) > max(b, c2) - s:    # 線を形の長さより先へ伸ばさない
                continue
            su, sdn = (h[b] - h[s]) / (b - s), (l[c2] - l[c1]) / (c2 - c1)
            U = lambda i: h[s] + su * (i - s)
            D = lambda i: l[c1] + sdn * (i - c1)
            if (h[hs] > U(hs) + TOL * a[hs]).any() or (l[ls] < D(ls) - TOL * a[ls]).any():
                continue
            if npts > 2 and ((np.abs(h[hs] - U(hs)) <= TOL * a[hs]).sum() < npts or (np.abs(l[ls] - D(ls)) <= TOL * a[ls]).sum() < npts):
                continue
            xs = np.arange(s, t)
            if len(valid(s + np.nonzero(c[s:t] > U(xs) + BRK * a[s:t])[0])):      # 最初の抜けだけ(抜けの数え方は valid)
                continue
            ys = np.arange(c1, t + 1)
            if len(valid(c1 + np.nonzero(c[c1:t + 1] < D(ys) - BRK * a[c1:t + 1])[0], True)) or not U(t) > D(t):
                continue
            x1 = max(b, c2)
            w0, w1 = U(s) - D(s), U(x1) - D(x1)
            if not (w0 >= self.minw * at and w1 > 0 and w0 <= self.maxw * wave_height):
                continue
            kind = classify((U(x1) - U(s)) / at, (D(x1) - D(s)) / at, w1 / w0)
            if kind is None or not c[t] >= U(t) + BRK * at:
                continue
            if self.cross != "off" and not c[t - 1] <= U(t - 1) + (BRK * a[t - 1] if self.cross == "margin" else 0.0):   # 線を越えた足だけ
                continue
            return dict(shape=kind, s=s, b=b, c1=c1, c2=c2, low_bar=s + int(np.argmin(l[s:t + 1])))
        return None
