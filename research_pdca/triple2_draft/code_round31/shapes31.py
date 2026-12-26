"""round31: コミット 0ebe772 の shapes28.py の写し。変えたのは切り替え3つ(AI の絞り: 幅の下限・幅の上限・線を伸ばす長さ)だけ。
round28: 旗・三角・くさびの見分け方(買いの向きの配列。売りは上下を逆にして渡す)。
判断の足 t までの足と、t までに確定した山谷だけを使う。成績は計算しない。
数字の出どころ: 資料 / 所有者 / 調べて決めた(前の回の読み) / AIの仮定。"""
import numpy as np

K = 3            # 線を引く山谷は左右3本(AIの仮定。前の回と同じ)
BRK = 0.3        # 線を終値で ATR×0.3 以上抜けたら抜け(資料 K28)。反対側の線が割れたかも同じ幅
TOL = 0.5        # 途中の山(谷)は線から ATR×0.5 まで出てよい(AIの仮定)
FLAT = 0.5       # 線の上下が ATR×0.5 以内なら水平(資料 K34「ほぼ同じ高さ=ATR0.5倍以内」を線に当てたのは AIの仮定)
PAR = (0.7, 1.3)  # 幅が 0.7〜1.3 倍 = 平行(旗)、0.7 倍未満 = せばまる(三角・くさび)(AIの仮定)
MINW = 1.0       # 形の始まりの幅は ATR×1.0 以上(AIの仮定。前の設計案の数字)
MAXW = 0.5       # 形の始まりの幅は大きい波の高さの半分以下(資料「小幅レンジ」を数にしたのは AIの仮定)
GAP = 6          # 同じ線の2点は6本以上離れる(AIの仮定。前の回の二番底と同じ)
NPTS = 2         # 1本の線の点の数(AIの仮定。資料の斜め線は3点以上。3点は別に数える)
NAMES = {"flag": "旗(フラッグ)", "tri_flat": "上が平らな三角", "tri_sym": "両側がせばまる三角", "wedge": "くさび(ウェッジ)"}


def pivots(h, l, k=K):
    n = len(h)
    hi, lo = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(k, n - k):
        hi[i] = h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max()
        lo[i] = l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min()
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def classify(du, dl, ratio):
    """du, dl: 形の中で上の線・下の線が動いた幅(ATR 単位)。ratio: 終わりの幅÷始まりの幅。"""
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


def detect(h, l, c, a, sh, sl, t, e5, wave_height, minlen, maxlen, early_until=None, npts=NPTS, filters=False):
    """戻り値: (進んだ段 1〜4, 抜けた形 または None)。
    段 1=点が足りない 2=線はある(値段がはみ出す) 3=線が値段を抑えている(形の名前が付かない) 4=形(まだ抜けていない) / 抜けたら 5。
    始まりの点が早い(大きい)形を先に見る。"""
    H = sh[np.searchsorted(sh, e5):np.searchsorted(sh, t - K, side="right")]
    Lw = sl[np.searchsorted(sl, e5 + 1):np.searchsorted(sl, t - K, side="right")]
    stage, at = 1, a[t]
    for x, s in enumerate(H):
        if t - s > maxlen:
            continue
        if t - s < minlen:
            break
        hs = H[x:]
        ls = Lw[np.searchsorted(Lw, s + 1):]
        if len(hs) < npts or len(ls) < npts:
            continue
        b, c1, c2 = int(hs[-1]), int(ls[0]), int(ls[-1])
        s = int(s)
        if b - s < GAP or c2 - c1 < GAP or (filters and t - max(b, c2) > max(b, c2) - s):    # 線を形の長さより先へ伸ばさない(AIの仮定)
            continue
        su, sdn = (h[b] - h[s]) / (b - s), (l[c2] - l[c1]) / (c2 - c1)
        U = lambda i: h[s] + su * (i - s)
        D = lambda i: l[c1] + sdn * (i - c1)
        stage = max(stage, 2)
        if (h[hs] > U(hs) + TOL * a[hs]).any() or (l[ls] < D(ls) - TOL * a[ls]).any():
            continue
        if npts > 2 and ((np.abs(h[hs] - U(hs)) <= TOL * a[hs]).sum() < npts or (np.abs(l[ls] - D(ls)) <= TOL * a[ls]).sum() < npts):
            continue
        xs = np.arange(s, t)
        over = np.nonzero(c[s:t] > U(xs) + BRK * a[s:t])[0] + s
        if len(over):
            if early_until is None or over.max() >= early_until or c[t - 1] > U(t - 1):
                continue
        ys = np.arange(c1, t + 1)
        if (c[c1:t + 1] < D(ys) - BRK * a[c1:t + 1]).any() or not U(t) > D(t):
            continue
        stage = max(stage, 3)
        x1 = max(b, c2)
        w0, w1 = U(s) - D(s), U(x1) - D(x1)
        if not (w0 > 0 and w1 > 0) or (filters and not (w0 >= MINW * at and w0 <= MAXW * wave_height)):
            continue
        kind = classify((U(x1) - U(s)) / at, (D(x1) - D(s)) / at, w1 / w0)
        if kind is None:
            continue
        stage = max(stage, 4)
        if not c[t] >= U(t) + BRK * at:
            continue
        low = s + int(np.argmin(l[s:t + 1]))
        return 5, dict(shape=kind, s=s, b=b, c1=c1, c2=c2, low_bar=low, early_breaks=len(over))
    return stage, None
