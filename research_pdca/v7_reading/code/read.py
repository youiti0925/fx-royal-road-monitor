"""実験。観測専用 / READY通知不可 / 売買未使用。
v7: チャートの読み read(c, T)。向き・入り方・大きさは渡さない。T までに閉じた足だけを使う。勝ち負けは計算しない。
決まりは ../READING_SPEC.md、資料に無い数字は ../assumptions.csv。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "v6" / "code"))
import v6h                                                   # noqa: E402  (斜めの線と型の呼び名だけを借りる)
import v6f                                                   # noqa: E402  (4時間足の向きの決まりだけを借りる)
from v6h import v5, np, pd                                   # noqa: E402
v6c = v6h.v6c
upper = v5.v4.upper
JST = np.timedelta64(9, "h")
EPS = 1e-9

TFS = ("W", "D", "H4", "H1", "M15", "M5")
WING = dict(W=5, D=5, H4=5, H1=5, M15=2, M5=2)  # K16
LEVEL_LOOK = dict(H4=60, H1=240, M15=960)                    # 水平の線を拾う範囲(本)
# K26: 次の行の BREAK_ATR(抜けとみなす幅)
STRONG, BREAK_ATR, BROKE_BACK, Z, TOUCH = 1.0, 0.3, 0.10, 0.03, 0.01
LINE_BACK, DOUBLE_ATR = 24, 0.5
DEEP = .618                                                  # これより深く終値で戻したら様子見(M447。AI の仮定)


class D:
    """読みに使うデータ(足の配列だけ)。line_of_side が使う形(arr, X['atr'], m)を持つ。"""
    def __init__(self, arr, end, atr):
        self.arr, self.end, self.X, self.memo = arr, end, dict(atr=atr), {}

    def m(self, key, fn):
        if key not in self.memo: self.memo[key] = fn()
        return self.memo[key]

    def n_at(self, tf, T):
        return int(np.searchsorted(self.end[tf], T, "right"))

    def mirror(self):
        return D({t: (-o, -l, -h, -c) for t, (o, h, l, c) in self.arr.items()}, self.end, self.X["atr"])


def prep(c):
    def f():
        arr, end = {}, {}
        for tf in TFS:
            if tf in ("W", "D"): x, e = c.wbars[tf], c.wend[tf]
            elif tf in ("H4", "H1"): x, e = v6c.full(c, tf)
            else: x, e = c.X[tf], c.ends[tf]
            arr[tf] = tuple(np.asarray(x[k].values, float) for k in "ohlc"); end[tf] = np.asarray(e, "datetime64[ns]")
        m = c.d.m                                              # 1分足(1本の中の高値と安値の順番だけに使う)
        arr["M1"] = tuple(np.asarray(m[k], float) for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
        end["M1"] = np.asarray(c.d.t, "datetime64[ns]") + np.timedelta64(1, "m")
        atr = {tf: np.asarray(c.X["atr"][tf], float) for tf in ("H4", "H1", "M15", "M5")}
        d = D(arr, end, atr)
        d.off = {tf: len(arr[tf][0]) - len(atr[tf]) for tf in ("H4", "H1")}   # 前の足を足した分
        return d
    return c.m(("v7prep",), f)


# ---------------- 山谷と流れ ----------------
def pivots(d, tf):  # K16
    """(山の足の集合, 谷の足の集合)。足 j は j+WING が閉じて確定。"""
    def f():
        k = WING[tf]; _, h, l, _ = d.arr[tf]
        if tf in ("M15", "M5"):                                       # 今の線の引き方の山谷(v6h.local。同じ値は両方)
            return set(map(int, v6h.local(d, tf, True))), set(map(int, v6h.local(d, tf, False)))
        def side(a):
            s = pd.Series(a)
            left = s.rolling(k).max().shift(1).values; right = s[::-1].rolling(k).max().shift(1).values[::-1]
            return set(map(int, np.flatnonzero((a > left) & (a >= right))))
        return side(h), side(-l)
    return d.m(("v7piv", tf), f)


def flow_series(d, tf):
    """足ごとの流れ(M166 の作り方)。-> (state, origin)。zone_scenes/dow.direction と同じ手順を、足ごとの山谷の本数で。"""
    def f():
        k = WING[tf]; _, h, l, c = d.arr[tf]; n = len(c); T, L = pivots(d, tf)
        z = []; st, e, org = 0, -1, -1; S = np.zeros(n, int); G = np.full(n, -1)
        o = d.arr[tf][0]
        for i in range(n):
            j = i - k
            sides = ((1, T, h), (-1, L, -l))
            if j in T and j in L:                              # 山と谷を同じ足で付けた時は、陽線なら谷→山、陰線なら山→谷。寄り引け同じなら数えない
                sides = sides[::-1] if c[j] > o[j] else sides if c[j] < o[j] else ()
            for kind, P, p in sides:
                if j in P:
                    if z and z[-1][0] == kind:
                        if p[j] > p[z[-1][1]]: z[-1] = (kind, j)
                    else: z.append((kind, j))
            if st == 0:
                H = next((q for t, q in reversed(z) if t == 1), None); Lo = next((q for t, q in reversed(z) if t == -1), None)
                if H is not None and c[i] > h[H]: st, e, org = 1, i, int(np.argmin(l[:i + 1]))
                elif Lo is not None and c[i] < l[Lo]: st, e, org = -1, i, int(np.argmax(h[:i + 1]))
            else:
                if (h[i] > h[e]) if st == 1 else (l[i] < l[e]): e = i
                q = next((q for t, q in reversed(z) if t == -st and q < e), None)
                if q is not None and (c[i] < l[q] if st == 1 else c[i] > h[q]):
                    org = e
                    e += int(np.argmin(l[e:i + 1]) if st == 1 else np.argmax(h[e:i + 1])); st = -st
            S[i] = st; G[i] = org
        return S, G
    return d.m(("v7flow", tf), f)


def h4_held(d):
    """v6f の決まり(日足と同じ向きの側は61.8%戻すまで反対へ切り替えない)。始点は、今の向きに切り替わった時の始点。"""
    def f():
        def frame(tf):
            o, h, l, c = d.arr[tf]; return pd.DataFrame(dict(h=h, l=l, c=c))
        x, dd = frame("H4"), frame("D")
        s = v6f.held_h4(x, d.end["H4"], dd, d.end["D"])
        raw, org = flow_series(d, "H4"); G = np.full(len(s), -1); cur = -1
        for i in range(len(s)):
            if i == 0 or s[i] != s[i - 1]: cur = org[i] if raw[i] == s[i] else -1
            G[i] = cur
        return s, G
    return d.m(("v7held",), f)


# ---------------- 読みの流れ(深く戻したら様子見) ----------------
def step(a, b):
    """山(谷)の値段 a→b。+1=切り上げ、-1=切り下げ、0=同じ高さ(差が TOUCH=1pip 以下。AI の仮定)。"""
    x = b - a
    return 1 if x > TOUCH + EPS else -1 if x < -TOUCH - EPS else 0


def view_series(d, tf, series):
    """足ごとの (読みの流れ, 深く戻した事があるか, 端の後に終値で一番深く戻した割合, 様子見が終わって元の向きに戻ったか)。
    端(今の向きの一番先。ひげ)の足から後の終値が、始点→端の 61.8% より深ければ様子見。端の更新か向き・始点の変化で数え直す。
    深く戻した事があっても、(a) 一番深く戻した足(含む)から後に確定した最後の山2つ・谷2つが元の向きに並び (b) その足の終値の戻りが 61.8% 以下、の足は元の向き。
    そろわない足は様子見(足ごとに見る)。その足までに確定した山谷だけを使う。"""
    def f():
        o, h, l, c = d.arr[tf]; S, G = series; n = len(c)
        V, deep, pct, back = S.astype(int).copy(), np.zeros(n, int), np.zeros(n), np.zeros(n, int)
        H, L = (np.array(sorted(x), int) for x in pivots(d, tf))
        def aligned(sg, k, i):
            for P, p in ((H, h), (L, l)):
                q = P[np.searchsorted(P, k):np.searchsorted(P, i - WING[tf], "right")][-2:]
                if len(q) < 2 or step(p[q[0]], p[q[1]]) != sg: return False
            return True
        key, E, st, worst, deepest = None, 0.0, 0.0, 0.0, -1
        for i in range(n):
            sg, org = int(S[i]), int(G[i])
            if sg == 0 or org < 0: key = None; continue
            far, near = (h, l) if sg > 0 else (l, h)
            new = key != (sg, org)
            if new or sg * far[i] > sg * E:                  # 新しい波、または端の更新。端の足から数え直す
                key = (sg, org)
                j = org + int(np.argmax(sg * far[org:i + 1])) if new else i
                E = float(far[j]); st = sg * float(np.min(sg * near[org:j + 1])); worst, deepest = 0.0, -1; a = j
            else:
                a = i
            size = sg * (E - st)
            if size > 0:
                r = sg * (E - c[a:i + 1]) / size; k = int(np.argmax(r))
                if r[k] > worst: worst, deepest = float(r[k]), a + k
            pct[i] = worst
            if worst > DEEP + EPS:                               # 深く戻した事がある。終わるかは足ごとに見る
                deep[i] = 1
                back[i] = int(sg * (E - c[i]) / size <= DEEP + EPS and aligned(sg, deepest, i))
                if not back[i]: V[i] = 0
        return V, deep, pct, back
    return d.m(("v7view", tf, id(series[0])), f)


def conflict_h4(d, T, R):
    """4時間足だけの様子見(大きい波と今の波が逆)。(a) 止めた向きと M166 の向きが逆 (b) 形が M166 と同じ (c) M166 の波が深く戻していない。
    反対の向きには切り替えない(M450)。深い戻りの様子見(view_deep)とは別の理由。"""
    i = d.n_at("H4", T) - 1; raw = flow_series(d, "H4"); m = int(raw[0][i])
    return int(m != 0 and R["flow_h4_held"] == -m and R["shape"]["H4"] == m and not view_series(d, "H4", raw)[1][i])


# ---------------- 添字が負になる所(5分足・ATR が無い昔) ----------------
def prev5(d, i):
    """5分足 i の1本前が閉じた時刻。i=0(最初の5分足)は、その足が始まった時刻(d.end["M5"][-1] は一番後の足なので使わない)。"""
    return d.end["M5"][i - 1] if i > 0 else d.end["M5"][0] - np.timedelta64(5, "m")


def atr_i(d, tf, i):
    """ATR の i 番目。i が負(まだ無い)なら nan(負の添字は一番後の足の値になるので使わない)。"""
    return float(d.X["atr"][tf][i]) if i >= 0 else float("nan")


# ---------------- 今の波 ----------------
def wave(d, tf, T, series):
    n = d.n_at(tf, T); S, G = series
    st, org = int(S[n - 1]), int(G[n - 1])
    if st == 0 or org < 0: return dict(dir=st, ok=0)
    o, h, l, c = d.arr[tf]
    n5 = d.n_at("M5", T); a5 = d.n_at("M5", d.end[tf][org - 1]) if org else 0       # 始点の足の最初の5分足
    _, h5, l5, c5 = d.arr["M5"]
    _, h5, l5, c5 = d.arr["M5"]
    far, near = (h, l) if st > 0 else (l, h)
    far5, near5 = (h5, l5) if st > 0 else (l5, h5)
    start0 = float(near[org]); t0 = d.end[tf][org]
    s5 = a5 + int(np.argmax(st * far5[a5:n5]))                                       # 端。5分足で見る
    F = float(far5[s5]); Ft = d.end["M5"][s5]
    j5 = a5 + int(np.argmin(st * near5[a5:s5 + 1]))                                  # 始点から端までで一番安い(売りは高い)所
    low = float(near5[j5])
    b5 = d.n_at("M5", d.end[tf][org])                                                # 始点の足の次の5分足
    moved = st * low < st * start0 - EPS
    if not moved and st * low > st * start0 + EPS:                                   # 元の始点の値段が端より後にある
        return dict(dir=st, ok=0, one_bar=1)
    start = low if moved else start0
    size = st * (F - start)
    if size <= 0: return dict(dir=st, ok=0)
    if j5 == s5:                                                                     # 始点と端が同じ5分足
        i0 = d.n_at("M1", prev5(d, s5)); i1 = d.n_at("M1", d.end["M5"][s5])
        _, h1, l1, _ = d.arr["M1"]
        if i1 - i0 < 2: return dict(dir=st, ok=0, one_bar=1)
        hi_at, lo_at = int(np.argmax(h1[i0:i1])), int(np.argmin(l1[i0:i1]))
        if not (lo_at < hi_at if st > 0 else hi_at < lo_at): return dict(dir=st, ok=0, one_bar=1)
    St = d.end["M5"][j5]; k_st = d.n_at(tf, St - np.timedelta64(1, "m")); k_en = d.n_at(tf, Ft - np.timedelta64(1, "m"))
    pb = float(c5[s5])                                                               # 端の足の終値と、その後の足で一番深い所
    if s5 + 1 < n5: pb = float(min(pb, near5[s5 + 1:n5].min()) if st > 0 else max(pb, near5[s5 + 1:n5].max()))
    band = sorted([F - st * .5 * size, F - st * .618 * size])
    now = float(c5[n5 - 1])
    return dict(dir=st, ok=1, one_bar=int(k_st == k_en), moved=int(moved), start0_px=start0, start0_t=str(t0)[:16], start_px=start, start_t=str(St)[:16],
                end_px=F, end_t=str(Ft)[:16], bars=int(n - 1 - org), pips=round(100 * size, 1),
                now_ret=round(float(st * (F - now) / size), 3), depth=round(float(st * (F - pb) / size), 3),
                band_lo_px=band[0], band_hi_px=band[1], in_band=int(band[0] - EPS <= now <= band[1] + EPS))


# ---------------- 大きい波 B(所有者が ○ を付けた絵 M169 の決まり。向きの読みには使わない) ----------------
BIG_LOOK = 250                              # 始点を探す本数。○ の絵を作った時の数(数字は AI の案)


WIDE_LOOK = (500, 1000)                     # D39: 始点を探す範囲を広げて比べる本数(指示の数)


def wave_big(d, tf, T, look=BIG_LOOK):  # K31 K32
    """向き=M166 の流れそのまま(h4_held ではない)。端=その向きになってからの一番先。始点=端の足から前へ 250 本の中の
    一番低い所(下げは高い所)。triple2_draft/code_round2/draw_round2.py の waves() と同じ。値段と時刻は5分足で細かくする
    (5分足が無い昔の足は上の足の値と閉じた時刻)。"""
    n = d.n_at(tf, T); S, G = flow_series(d, tf)
    st, org = int(S[n - 1]), int(G[n - 1])
    if st == 0 or org < 0: return dict(dir=st, ok=0)
    _, h, l, c = d.arr[tf]; end = d.end[tf]
    n5 = d.n_at("M5", T); _, h5, l5, c5 = d.arr["M5"]; e5 = d.end["M5"]
    far, near, far5, near5 = (h, l, h5, l5) if st > 0 else (l, h, l5, h5)
    rng = lambda j: (d.n_at("M5", end[j - 1]) if j else 0, d.n_at("M5", end[j]) if j < n else n5)     # 足 j の中の5分足。j=n は作りかけ
    e = org + int(np.argmax(st * far[org:n])); F = float(far[e])
    m0 = rng(n)[0]
    if m0 < n5 and float((st * far5[m0:n5]).max()) > st * F + EPS: e = n
    ea, ez = rng(e); s5 = None
    if ez > ea:
        s5 = ea + int(np.argmax(st * far5[ea:ez])); F, Ft = float(far5[s5]), e5[s5]
    else: Ft = end[e]
    a = max(0, e - look + 1); cand = []                                          # (値段, 上の足, 5分足か None)
    if e > a:
        j = a + int(np.argmin(st * near[a:e])); cand.append((float(near[j]), j, None))
    if s5 is not None:
        k = ea + int(np.argmin(st * near5[ea:s5 + 1])); cand.append((float(near5[k]), e, k))
    else: cand.append((float(near[e]), e, None))
    start, js, j5 = min(cand, key=lambda q: st * q[0])                               # 同じ値段なら古い方
    if j5 is None:
        a1, z1 = rng(js)
        k = a1 + int(np.argmin(st * near5[a1:z1])) if z1 > a1 else None
        if k is not None and abs(float(near5[k]) - start) <= EPS: j5 = k
    St = e5[j5] if j5 is not None else end[js]
    size = st * (F - start)
    if size <= 0: return dict(dir=st, ok=0)
    if s5 is not None and j5 == s5:                                                  # 始点と端が同じ5分足
        i0 = d.n_at("M1", prev5(d, s5)); i1 = d.n_at("M1", e5[s5])
        _, h1, l1, _ = d.arr["M1"]
        if i1 - i0 < 2: return dict(dir=st, ok=0, one_bar=1)
        hi_at, lo_at = int(np.argmax(h1[i0:i1])), int(np.argmin(l1[i0:i1]))
        if not (lo_at < hi_at if st > 0 else hi_at < lo_at): return dict(dir=st, ok=0, one_bar=1)
    if s5 is not None:
        pb = float(c5[s5]); after = near5[s5 + 1:n5]
    else:
        pb = float(c[e]); after = near[e + 1:n]
    if len(after): pb = float(min(pb, after.min()) if st > 0 else max(pb, after.max()))
    band = sorted([F - st * .5 * size, F - st * .618 * size])
    now = float(c5[n5 - 1])
    return dict(dir=st, ok=1, one_bar=int(js == e), moved=0, start0_px=start, start0_t=str(end[js])[:16], start_px=start, start_t=str(St)[:16],
                end_px=F, end_t=str(Ft)[:16], bars=int(n - 1 - js), edge=int(js == a), have=int(e + 1), pips=round(100 * size, 1),
                now_ret=round(float(st * (F - now) / size), 3), depth=round(float(st * (F - pb) / size), 3),
                band_lo_px=band[0], band_hi_px=band[1], in_band=int(band[0] - EPS <= now <= band[1] + EPS))


# ---------------- 直近の押し安値・戻り高値(5分足) ----------------
def pull(d, T, sg):
    """sg=+1: 押し安値。前の山を超えた一番新しい山と、その前の山の「間」の一番安い所(山の足は除く)。-1 は戻り高値。"""
    n = d.n_at("M5", T); o, h, l, c = d.arr["M5"]
    hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = sorted(q for q in pivots(d, "M5")[0 if sg > 0 else 1] if q + WING["M5"] <= n - 1 and q >= n - 500)
    def inside(j, first):
        """山の足 j の中の安値を数えるか。1分足で、安値が高値より前(first)/後に付いた時だけ。1分足が無い・同じ1分なら数えない。"""
        a = d.n_at("M1", d.end["M5"][j] - np.timedelta64(5, "m")); z = d.n_at("M1", d.end["M5"][j])
        if z - a < 2: return False
        _, h1, l1, _ = d.arr["M1"]
        i_hi, i_lo = (int(np.argmax(h1[a:z])), int(np.argmin(l1[a:z]))) if sg > 0 else (int(np.argmin(l1[a:z])), int(np.argmax(h1[a:z])))
        return i_lo < i_hi if first else i_lo > i_hi

    def lowest(p, t):
        """山 p と山 t の間の一番安い足。p の足の中は山より後、t の足の中は山より前の安値も数える。"""
        J = ([p] if inside(p, False) else []) + list(range(p + 1, t)) + ([t] if inside(t, True) else [])
        return min(J, key=lambda j: lo[j])

    def got(j, t):
        v = float(lo[j])
        return dict(found=1, px=sg * v, t=str(d.end["M5"][j])[:16], bars=int(n - 1 - j), broken=int((cl[t + 1:n] < v - EPS).any()))
    if P and n - 1 - P[-1] >= 2 and cl[n - 1] > hi[P[-1]] + EPS:           # 今の足が前の山を終値で越えた → 今の足が新しい山
        q = P[-1]
        return got(lowest(q, n - 1), n - 1)
    for i in range(len(P) - 1, 0, -1):
        p, t = P[i - 1], P[i]
        if hi[t] > hi[p] + EPS and t - p >= 2:
            return got(lowest(p, t), t)
    return dict(found=0)


# ---------------- 水平の線 ----------------
def upper_swings(d, T, tf):
    """K23 条件1「上の足で引けるか」に使う値段と幅。H1・M15 の線は4時間足の山谷(左右2本、直近600本。今までの数え方)、H4 の線は日足の山谷。"""
    n4 = d.n_at("H4", T); A = atr_i(d, "H4", n4 - 1 - d.off.get("H4", 0))
    utf, k, last = ("D", 5, 800) if tf == "H4" else ("H4", 2, 600)
    n = d.n_at(utf, T); o, h, l, c = (x[max(0, n - last):n] for x in d.arr[utf])
    return np.array([p for p, _ in upper.pivots_k(pd.DataFrame(dict(o=o, h=h, l=l, c=c)), k)]), .25 * A


def returned(o, h, l, c, atr, L, up, a, z):
    """足 a..z-1 で、新しい側から帯に触れて返した最初の足(返し終わった足)。無ければ -1。決まりは touch_events と同じ。"""
    if a >= z: return -1
    got, _ = v5.touch_events(o, h, l, c, atr, L, a, z)
    for k, s in got:
        if s == up and k >= a:
            return next(j for j in range(k, z) if s * (c[j] - L) >= v5.TOUCH_OUT * atr[j] - EPS and s * (c[j] - L) > Z)
    return -1


def levels(d, T, raw=False):
    """raw=True は ±3pips でまとめる前の線。"""
    out = []; n5 = d.n_at("M5", T)
    o5, h5, l5, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]; now = float(c5[n5 - 1])
    for tf in ("H4", "H1", "M15"):
        off = d.off.get(tf, 0); n = d.n_at(tf, T)
        o, h, l, c = (x[off:n] for x in d.arr[tf]); atr = d.X["atr"][tf][:n - off]; m = len(c)
        a = max(0, m - LEVEL_LOOK[tf])
        T_, L_ = pivots(d, tf)
        UP, UPW = upper_swings(d, T, tf)
        for kind, P, px in ((1, T_, h), (-1, L_, l)):
            for q in sorted(P):
                i = q - off
                if not (a <= i and i + WING[tf] <= m - 1): continue
                L = float(px[i])
                got, passes = v5.touch_events(o, h, l, c, atr, L, a, m)
                side = np.where(c[a:] > L + Z, 1, np.where(c[a:] < L - Z, -1, 0)); side = side[side != 0]
                z0 = d.n_at("M5", d.end[tf][off + a]); cc = c5[z0:n5]
                s5 = np.where(cc > L + Z, 1, np.where(cc < L - Z, -1, 0)); s5 = s5[s5 != 0]
                marks = [k for k, _ in got] + [i]
                r = dict(tf=tf, px=L, from_kind=kind, bar_t=str(d.end[tf][off + i])[:16],
                         stops=len(got), stops_from_above=sum(s == 1 for _, s in got), stops_from_below=sum(s == -1 for _, s in got),
                         breaks=int((np.diff(side) != 0).sum()), m5_cross=int((np.diff(s5) != 0).sum()), since=int(m - 1 - max(marks)),
                         round_pips=round(100 * abs(L - np.round(L)), 1), dist_pips=round(100 * abs(now - L), 1), role=0, role_brk_t="", role_marks=[], role_state="", conf_t="", beyond_pips=0.0,
                         f1_upper=int(bool((np.abs(UP - L) <= UPW + EPS).any())), f2_touch3=int(len(got) >= 3), f3_round=int(abs(L - np.round(L)) <= .20 + EPS))
                r["f4_breaks_lt3"] = int(r["breaks"] < 3)
                known = d.n_at("M5", d.end[tf][off + i + WING[tf]]) - 1
                best = None
                for up in (1, -1):                                        # 強く抜けた所(一番新しい物)
                    a0 = max(known + 1, 1)
                    if a0 >= n5 - 1: continue
                    op, cl = up * o5, up * c5; thr = up * L + BREAK_ATR * a5[a0:n5 - 1]
                    hit = np.flatnonzero((cl[a0:n5 - 1] >= thr) & (cl[a0:n5 - 1] > op[a0:n5 - 1]) & (cl[a0 + 1:n5] > cl[a0:n5 - 1]) & (cl[a0 - 1:n5 - 2] < thr))
                    for z in hit[::-1]:
                        z = a0 + int(z)
                        if ((up * (c5[z:z + 2] - o5[z:z + 2])) >= STRONG * a5[z:z + 2] - EPS).any():
                            if best is None or z > best[0]: best = (z, up)
                            break
                if best is not None:
                    z, up = best
                    mz = d.n_at(tf, d.end["M5"][z - 1]) - off
                    before = [k for k, s in got if k < mz and s == -up]
                    if r["breaks"] < 3 and len(before) >= 2 and not (up * c5[z:n5] < up * L - BROKE_BACK - EPS).any() and up * (now - L) >= -BROKE_BACK - EPS:
                        t3 = returned(o, h, l, c, atr, L, up, mz + 1, m)          # K36 の3つ目: 抜けた後に帯へ戻って返したか
                        r.update(role=up, role_brk_t=str(d.end["M5"][z])[:16], role_marks=[str(d.end[tf][off + k])[:16] for k in before],
                                 role_state="成立" if t3 >= 0 else "候補", conf_t=str(d.end[tf][off + t3])[:16] if t3 >= 0 else "",
                                 beyond_pips=round(100 * float(max(0.0, up * (L - now))), 1))     # 終値が線の反対側に出ている分
                r["expired"] = int(r["breaks"] >= 3)                    # 賞味期限切れ(抜け3回以上)
                out.append(r)
    return out if raw else merge(out)


def merge(lines):
    """帯(±3pips)の中で重なる線は1本に。役割の線(まとめる前に決めた物)があればそれを残す。あとは 抜け3回未満 → 上の足で引ける → 止めた回数 → 新しい。"""
    rank = {"H4": 0, "H1": 1, "M15": 2}
    q = sorted(lines, key=lambda x: (x["role"] == 0, x["breaks"] >= 3, -x["f1_upper"], -x["stops"], -np.datetime64(x["bar_t"], "m").astype(int), rank[x["tf"]], x["dist_pips"]))
    out = []; used = [False] * len(q)
    for i, x in enumerate(q):
        if used[i]: continue
        n = 1
        for j in range(i + 1, len(q)):
            if not used[j] and abs(q[j]["px"] - x["px"]) <= Z + EPS: used[j] = True; n += 1
        out.append(dict(x, merged_n=n))
    return out


# ---------------- 斜めの線・型・抜けの状態 ----------------
def state_of(d, T, tf, ln, sg, born):  # K26
    """線(tf の足で持つ)を、引けた時より後の5分足で読む。sg=+1: 上の線の上抜け、-1: 下の線の下抜け。"""
    n5 = d.n_at("M5", T); o, h, l, c = d.arr["M5"]; a5 = d.X["atr"]["M5"]
    z0 = d.n_at("M5", d.end[tf][born - 1])
    none = dict(brk_t="", touch_t="", back_t="", dec_t="", reached=0)      # dec_t = 状態を決めた足(0.3ATRに届いた足。無ければ線の外の最後の足)
    if z0 >= n5: return dict(none, state="抜けていない", brk_no=0)
    idx = np.arange(z0, n5); m = np.array([d.n_at(tf, prev5(d, i)) for i in idx]); line = v6h.at(ln, m)
    dist = sg * (c[idx] - line); N = len(idx)
    near = l if sg > 0 else h
    last = dict(none, state="抜けていない", brk_no=0); i = 0; no = 0
    while i < N:
        if not dist[i] > 0: i += 1; continue                       # 線の内側
        no += 1; got = dict(none, brk_t=str(d.end["M5"][idx[i]])[:16], brk_no=no)
        conf = None; wait = False; reach = None
        while i < N and dist[i] > 0:
            if dist[i] >= BREAK_ATR * a5[idx[i]] - EPS:
                reach = i
                if i + 1 >= N: wait = True
                elif sg * (c[idx[i + 1]] - c[idx[i]]) > EPS: conf = i + 1; break
            i += 1
        got.update(dec_t=str(d.end["M5"][idx[reach if reach is not None else i - 1]])[:16], reached=int(reach is not None))
        if conf is None:
            if wait: return dict(got, state="次の足待ち")
            if i >= N: return dict(got, state="終値で抜けた")
            last = dict(got, state="抜け失敗"); continue               # 内側に戻った。次の抜けを初めから読む
        touched = False; res = "はっきり抜けた"; failed = False
        for i in range(conf + 1, N):
            j = idx[i]
            if dist[i] <= -BREAK_ATR * a5[j] + EPS: failed = True; break
            if not touched:
                if sg * (near[j] - line[i]) <= TOUCH + EPS: touched, res = True, "抜けた後に線へ戻った"; got["touch_t"] = str(d.end["M5"][j])[:16]
            elif not got["back_t"] and sg * c[j] > sg * (h if sg > 0 else l)[j - 1] + EPS: res = "戻って返した"; got["back_t"] = str(d.end["M5"][j])[:16]
        if not failed: return dict(got, state=res)
        last = dict(got, state="抜け失敗")
    return last


def slant_entry(d, T, tf, ln, up, sg, born, N):
    n = d.n_at(tf, T); o, h, l, c = d.arr[tf]; a, b, touches = int(ln[0]), int(ln[2]), list(ln[4])
    xs = np.arange(a, born); px = h if up else l
    poke = float(max(0.0, (sg * (px[a:born] - v6h.at(ln, xs))).max()))
    return dict(alive_now=int(born == n), born=int(born), N=N, a_t=str(d.end[tf][a])[:16], b_t=str(d.end[tf][b])[:16],
                a_px=float(px[a]), b_px=float(px[b]), now_px=float(v6h.at(ln, n)), touches=len(touches),
                since=int(n - 1 - max([b, a] + touches)), poke_pips=round(100 * poke, 1), ln=ln, pat=0,
                dist_atr=round(float(abs(v6h.at(ln, n) - c[n - 1]) / d.X["atr"][tf][n - 1]), 2),
                **state_of(d, T, tf, ln, sg, b + WING[tf] + 1))                 # 2つ目の端が確定した足から読む(同じ線の前の抜けを忘れない)


def slants(d, T, tf):
    """今の足から LINE_BACK 本前までの間に引けていた線(上下)。新しく引けた順に、同じ端の線は1本。"""
    n = d.n_at(tf, T); o, h, l, c = d.arr[tf]; out = dict(upper=[], lower=[])
    for key, up, sg in (("upper", True, 1), ("lower", False, -1)):
        seen = set()
        for born in range(n, max(n - LINE_BACK, 60), -1):
            for N in v6h.WINDOWS:
                if born < N: continue
                ln = v6h.line_of_side(d, tf, up, born, N, True)
                if ln is not None: break
            else: continue
            if (ln[0], ln[2]) in seen: continue
            seen.add((ln[0], ln[2]))
            out[key].append(slant_entry(d, T, tf, ln, up, sg, born, N))
    return out


def add_pattern_lines(d, T, tf, S, q):
    """型を作っている2本に、斜めの線と同じ状態を当てて一覧に入れる(同じ端の線があれば置き換える)。"""
    if q["name"] == "なし": return
    born = d.n_at(tf, T) - q["ago"]
    for key, up, sg, ln in (("upper", True, 1, q["U"]), ("lower", False, -1, q["Dn"])):
        N = next(N for N in v6h.WINDOWS if born >= N and v6h.line_of_side(d, tf, up, born, N, True) == ln)
        x = dict(slant_entry(d, T, tf, ln, up, sg, born, N), pat=1)
        same = [i for i, y in enumerate(S[key]) if (y["ln"][0], y["ln"][2]) == (ln[0], ln[2])]
        if same: S[key][same[0]] = x
        else: S[key].append(x)
        S[key].sort(key=lambda y: -y["born"])


def overlap(U, Dn):
    """型の2本が重なる長さ ÷ 長い方の線の長さ(端から端まで)。"""
    both = max(0, min(U[2], Dn[2]) - max(U[0], Dn[0]))
    return round(float(both / max(U[2] - U[0], Dn[2] - Dn[0])), 3)


NO_NAME = "線の抜けだけ(型なし)"


def pattern_first(d, T, tf):
    """今までの決め方(v6h.pattern_at。窓ごとに上下を同じ窓で)。名前は pattern_old に残す。"""
    n = d.n_at(tf, T)
    for born in range(n, max(n - LINE_BACK, 60), -1):
        name, det = v6h.pattern_at(d, tf, born)
        if det is not None: return dict(name=name, born=born, U=det["U"], Dn=det["D"])
    return None


def shared(ln, left):
    """左端から後(左端を含む)の触れの数。線の触れ = 端2つ + 間の触れ。"""
    return sum(int(k) >= left for k in (ln[0], ln[2], *ln[4]))


def pattern_pairs(d, T, tf):
    """名前の付く線の組を pattern_first と同じ順(新しい時点から、窓の順)で全部出す。1つ目が pattern_first の組。"""
    n = d.n_at(tf, T)
    for born in range(n, max(n - LINE_BACK, 60), -1):
        for N in v6h.WINDOWS:
            if born < N: continue
            U, Dn = v6h.line_of_side(d, tf, True, born, N, True), v6h.line_of_side(d, tf, False, born, N, True)
            if U is None or Dn is None: continue
            name, det = v6h.classify(d, tf, U, Dn, born)
            if name != "なし": yield dict(name=name, born=born, U=det["U"], Dn=det["D"])


def pattern(d, T, tf):
    """型と呼ぶのは、左端(2本の始まりの遅い方)から後で上も下も1回以上触れる組。pattern_first の順で最初に当てはまる組を使う。
    どれも当てはまらなければ名前を付けず、最初の組の線を残す。pick は何組目で決まったか(名前の付く組を順に数える)。"""
    n = d.n_at(tf, T); first = pattern_first(d, T, tf)
    if first is None: return dict(name="なし", ago=-1, overlap=None, touch_u_shared=None, touch_d_shared=None, old="なし", pick=0)
    def touches(q):
        left = max(q["U"][0], q["Dn"][0]); return shared(q["U"], left), shared(q["Dn"], left)
    q, pick, name = first, 1, NO_NAME
    for k, x in enumerate(pattern_pairs(d, T, tf), 1):
        if min(touches(x)) >= 1: q, pick, name = x, k, x["name"]; break
    u, v = touches(q)
    return dict(name=name, ago=int(n - q["born"]), U=q["U"], Dn=q["Dn"], overlap=overlap(q["U"], q["Dn"]),
                touch_u_shared=u, touch_d_shared=v, old=first["name"], pick=pick)


def necks(d, T, tf):  # K35
    """二つの山(底)・三尊(逆三尊)。一番新しい確定した山(谷)2つ・3つから。首 = 間の一番安い(高い)所。
    D30: 首を終値で抜ける前に、終値が一番高い山(低い底)を1pip超えて越えたら取り消す。首を抜けた後に越えたら「抜け失敗」扱いで名前に出す。"""
    n = d.n_at(tf, T); o, h, l, c = d.arr[tf]; A = float(d.X["atr"][tf][n - 1]); out = {}
    for key, sg in (("tops", 1), ("bottoms", -1)):
        hi, lo, cl = (h, l, c) if sg > 0 else (-l, -h, -c)
        P = sorted(q for q in pivots(d, tf)[0 if sg > 0 else 1] if q + WING[tf] <= n - 1 and q >= n - 210)
        got = dict(name="なし")
        if len(P) >= 3:
            a, b, e = P[-3:]
            if e - b >= 2 and b - a >= 2 and hi[b] > hi[a] and hi[b] > hi[e] and abs(hi[a] - hi[e]) <= DOUBLE_ATR * A + EPS:
                got = dict(name="三尊" if sg > 0 else "逆三尊", a=a, b=e, ext=float(hi[b]), neck=float(min(lo[a + 1:b].min(), lo[b + 1:e].min())))
        if got["name"] == "なし" and len(P) >= 2:
            a, e = P[-2:]
            if e - a >= 4 and abs(hi[a] - hi[e]) <= DOUBLE_ATR * A + EPS:
                got = dict(name="二つの山" if sg > 0 else "二つの底", a=a, b=e, ext=float(max(hi[a], hi[e])), neck=float(lo[a + 1:e].min()))
        broke = 0
        if got["name"] != "なし":
            after = cl[got["b"] + 1:n]; over = np.flatnonzero(after > got["ext"] + TOUCH + EPS); thru = np.flatnonzero(after < got["neck"] - EPS)
            if len(over):
                if not len(thru) or over[0] < thru[0]: got = dict(name="なし")        # D30: 候補を取り消す
                else: broke = 1
        if got["name"] != "なし":
            a, b = got["a"], got["b"]
            st = state_of(d, T, tf, (a, sg * got["neck"], b, 0.0, []), -sg, b + WING[tf] + 1)    # 斜めの線と同じ読み方。山の首は下へ、底の首は上へ
            done = bool((cl[b + 1:n] < got["neck"] - EPS).any())      # K33: 首を実体の終値で抜けるまで候補
            out[key] = dict(name=got["name"], kind="成立" if done else "候補", a_t=str(d.end[tf][got["a"]])[:16], b_t=str(d.end[tf][got["b"]])[:16], neck_px=sg * got["neck"],
                            a_px=float(sg * hi[a]), b_px=float(sg * hi[b]), broke=broke, **st)
            if broke: out[key].update(name=got["name"] + ("(山を超えた)" if sg > 0 else "(底を割った)"), state="抜け失敗")
        else: out[key] = dict(name="なし")
    return out


# ---------------- 壁 ----------------
def walls(d, T):
    n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1]); got = []
    nd = d.n_at("D", T)
    for tf, name, k, last in (("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)):
        n = d.n_at(tf, T); o, h, l, c = (x[max(0, n - last):n] for x in d.arr[tf])
        got += [(float(p), name) for p, _ in upper.pivots_k(pd.DataFrame(dict(o=o, h=h, l=l, c=c)), k)]
    got += [(float(d.arr["D"][1][nd - 5:nd].max()), "直近5日の高値"), (float(d.arr["D"][2][nd - 5:nd].min()), "直近5日の安値")]
    out = {}
    for key, sg in (("above", 1), ("below", -1)):
        q = [(sg * (p - now), p, nm) for p, nm in got if sg * (p - now) > 0]
        yen = float(np.floor(now) + 1 if sg > 0 else np.ceil(now) - 1)
        q.append((sg * (yen - now), yen, "1円のキリ番"))
        dist, p, nm = min(q, key=lambda t: (t[0], t[2]))
        out[key] = dict(px=p, what=nm, pips=round(100 * dist, 1))
    return out


# ---------------- 形の呼び名(流れとは別) ----------------
def shape_info(d, T, tf):  # K13
    """確定した最後の2つの山と2つの谷。両方切り上げ=+1、両方切り下げ=-1、それ以外=0(レンジ)。
    崩れ(D37。AI の仮定): 上(+1)は最後の確定した谷より後の閉じた足の終値がその谷を1pipより大きく下回ったら 0、下(-1)は最後の確定した山を
    終値で1pipより大きく上回ったら 0。ひげは数えない。反対の形へは返さない。-> (形, 崩れ dict(px=割った山谷の値段, t=最初に割った足) か None)"""
    n = d.n_at(tf, T); _, h, l, c = d.arr[tf]; H, L = pivots(d, tf)
    H = sorted(q for q in H if q + WING[tf] <= n - 1)[-2:]; L = sorted(q for q in L if q + WING[tf] <= n - 1)[-2:]
    if len(H) < 2 or len(L) < 2: return 0, None
    a, b = step(h[H[0]], h[H[1]]), step(l[L[0]], l[L[1]])
    if a != b or a == 0: return 0, None
    j, px = (L[1], float(l[L[1]])) if a > 0 else (H[1], float(h[H[1]]))
    over = np.flatnonzero(a * (px - c[j + 1:n]) > TOUCH + EPS)
    if len(over): return 0, dict(px=px, dir=a, t=str(d.end[tf][j + 1 + int(over[0])])[:16])
    return a, None


def shape(d, T, tf):
    return shape_info(d, T, tf)[0]


# ---------------- 読み ----------------
def read_data(d, T):
    T = np.datetime64(T, "ns"); n5 = d.n_at("M5", T)
    R = dict(T=str(T)[:19], close_px=float(d.arr["M5"][3][n5 - 1]))
    R["flow"] = {tf: int(flow_series(d, tf)[0][d.n_at(tf, T) - 1]) for tf in TFS}          # M166 だけで読んだ向き
    got_shape = {tf: shape_info(d, T, tf) for tf in TFS}
    R["shape"] = {tf: got_shape[tf][0] for tf in TFS}
    R["shape_broken"] = {tf: got_shape[tf][1] for tf in TFS}
    R["flow_h4_held"] = int(h4_held(d)[0][d.n_at("H4", T) - 1])
    got = {tf: view_series(d, tf, h4_held(d) if tf == "H4" else flow_series(d, tf)) for tf in TFS}     # 読みの流れ(表示と列だけ)
    at = {tf: d.n_at(tf, T) - 1 for tf in TFS}
    R["view"] = {tf: int(got[tf][0][at[tf]]) for tf in TFS}
    R["view_deep"] = {tf: int(got[tf][1][at[tf]]) for tf in TFS}
    R["view_deep_pct"] = {tf: round(float(got[tf][2][at[tf]]), 3) for tf in TFS}
    R["view_back"] = {tf: int(got[tf][3][at[tf]]) for tf in TFS}
    R["view_conflict"] = dict(H4=conflict_h4(d, T, R))
    if R["view_conflict"]["H4"]: R["view"]["H4"] = 0
    R["wave"] = dict(H4=wave_big(d, "H4", T), **{tf: wave(d, tf, T, flow_series(d, tf)) for tf in ("H1", "M15", "M5")}, D=wave_big(d, "D", T))   # どれを使うかは決めない
    R["wave_wide"] = {tf: {k: wave_big(d, tf, T, k) for k in WIDE_LOOK} for tf in ("H4", "D")}   # D39: 記録だけ。答えには使わない
    R["wave_old"] = wave(d, "H4", T, h4_held(d))                                     # 前の4時間足の波(保つ向き)。比べるだけ
    w = R["wave"]["H4"]["dir"]; R["wave_vs_flow"] = "逆" if w and R["flow_h4_held"] and w != R["flow_h4_held"] else ""   # 記録。止めない
    R["pull_low"], R["rally_high"] = pull(d, T, 1), pull(d, T, -1)
    R["levels_raw"] = levels(d, T, raw=True)                                        # K23 はまとめる前の線も見る
    R["levels"] = merge(R["levels_raw"])
    R["slant"] = {tf: slants(d, T, tf) for tf in ("M15", "M5")}
    R["pattern"] = {tf: pattern(d, T, tf) for tf in ("M15", "M5")}
    for tf in ("M15", "M5"): add_pattern_lines(d, T, tf, R["slant"][tf], R["pattern"][tf])
    R["neck"] = {tf: necks(d, T, tf) for tf in ("M15", "M5")}
    R["walls"] = walls(d, T)
    return R


def wave_cut(R, tf):
    """広げると始点が1pipより大きく変わるなら1。"""
    w = R["wave"][tf]
    if not w.get("ok"): return 0
    return int(any(x.get("ok") and abs(x["start_px"] - w["start_px"]) > TOUCH + EPS for x in R["wave_wide"][tf].values()))


def read(c, T):
    return read_data(prep(c), T)


def row(R):
    """読みを、点検と一覧に使う平らな列にする。"""
    o = dict(close_px=R["close_px"], flow_h4_held=R["flow_h4_held"])
    o.update({f"flow_{k}": v for k, v in R["flow"].items()})
    for a in ("view", "view_deep", "view_deep_pct", "view_back", "view_conflict"): o.update({f"{a}_{k}": v for k, v in R[a].items()})
    o.update({f"shape_{k}": v for k, v in R["shape"].items()})
    o.update({f"shape_broken_{k}": int(v is not None) for k, v in R["shape_broken"].items()})
    for tf, head in (("H4", "wave_start"), ("D", "wave_D_start")):
        o.update({f"{head}_{k}_{a}": R["wave_wide"][tf][k].get("start_" + a) for k in WIDE_LOOK for a in ("px", "t")})
        o[f"{head}_cut"] = wave_cut(R, tf)
    o["wave_vs_flow"] = R["wave_vs_flow"]
    for tf, w in {**R["wave"], "H4old": R["wave_old"]}.items():
        o.update({f"wave_{tf}_{k}": w.get(k) for k in "dir ok one_bar moved start0_px start0_t start_px start_t end_px end_t bars pips now_ret depth band_lo_px band_hi_px in_band".split()})
    for k in ("pull_low", "rally_high"):
        o.update({f"{k}_{a}": R[k].get(a) for a in "found px t bars broken".split()})
    L = R["levels"]; now = R["close_px"]
    o["levels_n"] = len(L); o["role_n"] = sum(x["role"] != 0 for x in L); o["expired_n"] = sum(x["expired"] for x in L)
    for name, pool in (("above", [x for x in L if x["px"] > now]), ("below", [x for x in L if x["px"] < now]), ("role", [x for x in L if x["role"]])):
        x = min(pool, key=lambda x: (x["dist_pips"], x["tf"], x["bar_t"])) if pool else {}
        o.update({f"{name}_{a}": x.get(a) for a in "tf px stops stops_from_above stops_from_below breaks m5_cross since round_pips dist_pips role f1_upper f2_touch3 f3_round f4_breaks_lt3 expired merged_n role_state conf_t beyond_pips".split()})
    for tf in ("M15", "M5"):
        for side in ("upper", "lower"):
            S = R["slant"][tf][side]; o[f"{tf}_{side}_lines"] = len(S)
            x = S[0] if S else {}
            o.update({f"{tf}_{side}_{a}": x.get(a) for a in "alive_now a_px b_px now_px touches since poke_pips dist_atr pat state brk_no brk_t touch_t back_t".split()})
        for side in ("upper", "lower"):
            x = next((y for y in R["slant"][tf][side] if y["pat"]), {})
            o.update({f"{tf}_pat_{side}_{a}": x.get(a) for a in "state brk_no brk_t now_px".split()})
        o[f"{tf}_pattern"] = R["pattern"][tf]["name"]; o[f"{tf}_pattern_ago"] = R["pattern"][tf]["ago"]; o[f"{tf}_pattern_overlap"] = R["pattern"][tf]["overlap"]; o[f"{tf}_pattern_old"] = R["pattern"][tf]["old"]; o[f"{tf}_pattern_pick"] = R["pattern"][tf]["pick"]
        o.update({f"{tf}_{a}": R["pattern"][tf][a] for a in ("touch_u_shared", "touch_d_shared")})
        for k in ("tops", "bottoms"):
            x = R["neck"][tf][k]
            o.update({f"{tf}_{k}_{a}": x.get(a) for a in "name kind neck_px state brk_no".split()})
    for k in ("above", "below"):
        o.update({f"wall_{k}_{a}": R["walls"][k][a] for a in "px what pips".split()})
    return o
