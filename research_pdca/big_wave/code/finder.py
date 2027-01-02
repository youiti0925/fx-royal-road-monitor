"""候補の行を作る。4時間足の大きい波 → 入る足の形(二番底・三尊、旗・三角・くさび)。
ここは候補を作るだけで、資料の決まりで残すのは rules.py。
どの値も判断の足(入る足。今は5分足)が閉じた時までで決まる。その後の値動きは見ない。成績は計算しない。
買いの向きで書く。売りは値段の符号を反対にした足に同じ決まりを当てる(W15)。

直し(33回目の点検で確かめた物):
 1) 波の端は、始まりから判断の足までの本当の一番端(true_end)。
 2) 損切りの値段に一度触れた二番底・三尊の形は終わり(walk の中と rules.dead)。

直し(2026-12-26、三尊・逆三尊の見つけ方。切り替え FIX。load(fix=()) で前の作り):
 alt : 山と谷を交互に並べ、頭の両どなりを肩にする(C05)。左の肩と頭の間・頭と右の肩の間に押し安値が1つずつ要る
 line: ネックは、その2つを結ぶ線(前は、全部の中で一番端の1点を通る水平の線)
 資料 docs/doctrine_v7.md「ネックラインは2つの押し安値を結ぶ」(376行)「水平または緩斜の線」(392行)。
 傾きの上限(「緩」がどこまでか)は入れていない。二番底・3回は変えない。"""
from types import SimpleNamespace

import numpy as np
import pandas as pd

import shapes as S
import values as V
from lines import goes_on, valid_breaks
from common import DIGITS, PAIR, Params, dow_states, load_bars, mirror, pivot_flags

FLIP = {"up": "down", "down": "up", "range": "range", "unknown": "unknown"}
ZONE = V.pct("Z01", r"([\d.]+)% から ([\d.]+)%")
BRK = V.num("E01", r"ATR×([\d.]+)")
SAME = V.num("P06", r"ATR×([\d.]+)")
STOP = V.num("S01", r"ATR×([\d.]+)")          # K55: 型の端の「少し外」の幅(所有者 M164)
WAIT = V.whole("E07", r"(\d+) 本まで")
TOUCH = V.whole("E11", r"(\d+)回まで")
NEAR = V.num("E10", r"ATR×([\d.]+)")
AWAY = V.num("E09", r"ATR×([\d.]+)")
PIVOT = V.whole("P02", r"左右(\d+)本")
FIX = ("alt", "line")                         # P07・P12: 三尊の直し。() にすると前の作り
K28_ALL = V.on("N50")                         # 次の足が続かなかった抜けは、抜けと数えない(off で前の作り)
K28_EXTRA = K28_ALL and V.on("N53")           # 旗の反対の線の割れにも同じ数え方
CROSS = V.ROWS["N60"]                         # 抜けの足は線を越えた足だけ(margin / inside / off)
assert CROSS in ("margin", "inside", "off")
NECK_REAL = V.on("N61")                       # 二番底・3回の首は、2つの底の間の本当の一番高い足
NECK_FROM = V.on("N62")                       # 斜めの首も、線ができた所(首の2つ目の点)から前の抜けを見る
SHOULDER = V.on("N63")                        # 三尊の右肩を終値で割ったら終わり
BACK_NECK = V.on("N64")                       # 戻りで首の内側へ終値で戻ったら終わり
BACK_OTHER = V.on("N65")                      # 旗などの戻り待ちで反対側の線の外へ出たら終わり
GAP = V.whole("P03")
MINLEN = V.whole("P04", r"(\d+)本")
MAXLEN = V.whole("P05")
EXTEND = tuple(int(x) for x in V.nums("W10", r"(\d+)・(\d+)・(\d+)本"))
MARGIN = V.whole("W10", r"(\d+)本以内")
HOLE = np.timedelta64(V.whole("C03"), "h")


def low_first(d, m1, k):
    """C04: 山でも谷でもある足のうち、1分足で安値が先に付いた足の番号。同じ1分足なら陽線は安値が先。"""
    hi, lo = pivot_flags(d.h.values, d.l.values, k)
    t1 = m1.t.values
    out = set()
    for j in np.nonzero(hi & lo)[0]:
        a, b = np.searchsorted(t1, [d.t.values[j], d.end.values[j]])
        part = m1.iloc[a:b]
        ih, il = int(np.argmax(part.h.values)), int(np.argmin(part.l.values))
        if il < ih or (il == ih and part.c.iloc[il] >= part.o.iloc[il]):
            out.add(int(j))
    return out


def push_states(d, k, lowfirst=frozenset()):
    """所有者 M166: 押し安値(戻り高値)を終値で割るまで同じ向き。戻り値: 向き、今の向きの一番端の足。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    snaps = dow_states(d, k, lowfirst)[1]
    st, ext = "unknown", -1
    out, exts = [], np.full(len(d), -1)
    for i in range(len(d)):
        highs = [p[1] for p in snaps[i] if p[0] == "H"]
        lows = [p[1] for p in snaps[i] if p[0] == "L"]
        if st == "unknown":
            up = highs and c[i] > h[highs[-1]]
            dn = lows and c[i] < l[lows[-1]]
            if up or dn:
                st, ext = ("up" if up else "down"), i
        elif st == "up":
            if h[i] > h[ext]:
                ext = i
            p = next((x for x in reversed(lows) if x < ext), None)
            if p is not None and c[i] < l[p]:   # CORE K14: 終値で割るまで同じ向き
                st, ext = "down", ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((x for x in reversed(highs) if x < ext), None)
            if p is not None and c[i] > h[p]:
                st, ext = "up", ext + int(np.argmax(h[ext:i + 1]))
        out.append(st)
        if st != "unknown":
            exts[i] = ext
    return np.array(out), exts


def context(P, bars):
    """4時間足の向き(M166)と日足の向き。"""
    st, ext = push_states(bars["H4"], P.k_h4, low_first(bars["H4"], bars["M1"], P.k_h4))
    daily = dow_states(bars["D"], P.k_htf, low_first(bars["D"], bars["M1"], P.k_htf))[0]
    return st, ext, daily


def build_index(bars, ext):
    """入る足の番号から、その時までに閉じた上の足の番号を引く表。"""
    m15, h4 = bars["E"], bars["H4"]
    T, close = m15.t.values, m15.end.values
    ix = {tf: np.searchsorted(bars[tf].end.values, close, side="right") - 1 for tf in ("H4", "D")}
    a = np.searchsorted(T, h4.t.values, side="left")
    b = np.searchsorted(close, h4.end.values, side="right")
    h, l = m15.h.values, m15.l.values
    ix["last_of_h4"] = b - 1
    ix["hi_bar"] = {"long": np.array([x + int(np.argmax(h[x:y])) if y > x else x for x, y in zip(a, b)]),
                    "short": np.array([x + int(np.argmin(l[x:y])) if y > x else x for x, y in zip(a, b)])}
    ix["ext"] = ext
    return ix


def start_index(low, e, lookback):
    """大きい波の始まり(W09/W10): 端から前の lookback 本の一番安い足。左端に近ければ窓を広げる。"""
    n = lookback
    first = max(0, e - n + 1)
    i0 = first + int(np.argmin(low[first:e + 1]))
    for w in EXTEND:
        if i0 - first >= MARGIN or first == 0:
            break
        n, first = w, max(0, e - w + 1)
        i0 = first + int(np.argmin(low[first:e + 1]))
    return i0, n


def held_end(P, H4h, H4l, H4c, state, ext):
    """4時間足ごとの、続いている波の端(W06・W14)。終値が W11 の線を超えるまで持ち続ける。"""
    out = np.full(len(H4c), -1)
    e = -1
    for j in range(len(H4c)):
        up = state[j] == "up"
        x = int(ext[j])
        if e < 0:
            e = x if up else -1
        else:
            k = e + 1 + int(np.argmax(H4h[e + 1:j + 1])) if j > e else e
            if H4h[k] > H4h[e]:
                e = k
        if e >= 0:
            start = H4l[start_index(H4l, e, P.lookback)[0]]
            if (H4c[e + 1:j + 1] < H4h[e] - P.fib_end * (H4h[e] - start)).any():
                e = x if (up and x != e) else -1
        out[j] = e
    return out


def true_end(P, H4h, H4l, H4c, hi_bar, h, last_of_h4, j, t, i0):
    """直し1: 端 = 始まりから判断の足 t までの一番高い所(閉じた4時間足 j まで + できかけの入る足)。
    端が動いたら始まりを取り直す。端の後に4時間足の終値が W11 の線を超えていたら、波は終わり(None)。"""
    s = last_of_h4[j] + 1
    tail = h[s:t + 1].max() if s <= t else -np.inf
    for _ in range(20):
        k = i0 + int(np.argmax(H4h[i0:j + 1]))
        e4, end, e5 = k, H4h[k], int(hi_bar[k])
        if tail > end:
            e4, end, e5 = j + 1, tail, s + int(np.argmax(h[s:t + 1]))
        n0, window = start_index(H4l, min(e4, j), P.lookback)
        if n0 == i0:
            break
        i0 = n0
    else:
        raise AssertionError("始まりが決まらない")
    start = H4l[i0]
    if (H4c[e4 + 1:j + 1] < end - P.fib_end * (end - start)).any():
        return None
    return i0, e4, e5, start, end


class _Side:
    """片方の向き(sign=+1 買い / -1 売り)の足と、波。"""

    def __init__(self, P, bars, ctx, ix, sign):
        st, _, daily = ctx
        self.P, self.sign, self.ix = P, sign, ix
        self.side = "long" if sign > 0 else "short"
        self.m15 = bars["E"] if sign > 0 else mirror(bars["E"])
        h4 = bars["H4"] if sign > 0 else mirror(bars["H4"])
        self.o, self.h, self.l, self.c, self.a = (self.m15[x].values for x in ("o", "h", "l", "c", "atr"))
        self.H4h, self.H4l, self.H4c = h4.h.values, h4.l.values, h4.c.values
        self.state = st if sign > 0 else np.array([FLIP[x] for x in st])
        self.daily = daily if sign > 0 else np.array([FLIP[x] for x in daily])
        self.held = held_end(P, self.H4h, self.H4l, self.H4c, self.state, ix["ext"])
        self.hi_bar, self.last = ix["hi_bar"][self.side], ix["last_of_h4"]
        times = bars["E"].t.values
        gap = np.r_[False, np.diff(times) > HOLE]
        self.adj = gap | np.r_[gap[1:], False]                    # 値段の穴の隣の足(記録だけ)

    def wave(self, t):
        """判断の足 t の時の大きい波。無ければ None。"""
        j, jd = self.ix["H4"][t], self.ix["D"][t]
        if j < 0 or jd < 0 or not np.isfinite(self.a[t]) or self.held[j] < 0:
            return None
        e4 = int(self.held[j])
        i0 = start_index(self.H4l, e4, self.P.lookback)[0]        # CORE K32: 波の始まりから端まで全部
        fixed = true_end(self.P, self.H4h, self.H4l, self.H4c, self.hi_bar, self.h, self.last, j, t, i0)
        if fixed is None:
            return None
        i0, e4, e5, start, end = fixed
        if end <= start or e5 >= t:
            return None
        return SimpleNamespace(i0=i0, e4=e4, e5=e5, start=start, end=end, j=int(j), jd=int(jd))

    def rv(self, v):
        return round(float(self.sign * v), DIGITS)

    def one_bar(self, w, t):
        """4時間足1本が作った、波の一番大きい割合(記録だけ)。"""
        wl, wh = self.H4l[w.i0:min(w.e4, w.j) + 1], self.H4h[w.i0:min(w.e4, w.j) + 1]
        part = np.minimum(wh, w.end) - np.maximum(wl, w.start)
        s = self.last[w.j] + 1
        if w.e4 > w.j:
            part = np.r_[part, min(self.h[s:t + 1].max(), w.end) - max(self.l[s:t + 1].min(), w.start)]
        return round(float(part.max() / (w.end - w.start)), 4)


def shoulders(l, sh, sl, s0, c0, c1, last):
    """頭のかたまり c0〜c1 の両どなりの肩(山と谷を交互に並べた時の、となりの谷)。無ければ None。last までに確定した山谷だけ。"""
    between = lambda x: x[np.searchsorted(x, s0 + 1):np.searchsorted(x, last, side="right")]
    H, Lw = between(sh), between(sl)
    a, b = H[H < c0], H[H > c1]
    if not len(a) or not len(b):
        return None
    lo, ro = Lw[Lw < a[-1]], Lw[Lw > b[0]]
    if not len(lo) or not len(ro):
        return None
    deepest = lambda run: int(run[np.argmin(l[run])])
    p, q = a[a < lo[-1]], b[b < ro[-1]]                # 同じ種類が続いた分は、一番深い谷を残す
    return deepest(lo[lo > p[-1]] if len(p) else lo), deepest(ro[ro > q[-1]] if len(q) else ro)


def find_shape(h, l, a, sh, sl, t, A, s0, fix):
    """二番底・3回・三尊。形の中心 A(押しの一番深い足)。t までに確定した山谷だけ。
    戻り値: (首の線の関数, 首の線の2つ目の足, 最後の谷, 最初の谷, 形, 首の線の1つ目の足) か None。"""
    last = t - PIVOT
    if last < A:
        return None
    lows = sl[np.searchsorted(sl, s0 + 1):np.searchsorted(sl, last, side="right")]
    near = sorted({int(i) for i in lows if l[i] - l[A] <= SAME * a[A]} | {A})     # CORE K34: 同じ高さ = ATR×SAME 以内
    if near[-1] - near[0] >= GAP:
        p1, p2, form = near[0], near[-1], "double"
    else:
        form = "hs"
        if "alt" in fix:
            two = shoulders(l, sh, sl, s0, near[0], near[-1], last)
            if two is None:
                return None
            p1, p2 = two
        else:
            left = [int(i) for i in lows if i < A and l[i] - l[A] > SAME * a[A]]
            right = [int(i) for i in lows if i > A and l[i] - l[A] > SAME * a[A]]
            if not (left and right):
                return None
            p1, p2 = left[-1], right[-1]
        if p2 - p1 < GAP:
            return None
    highs = sh[np.searchsorted(sh, p1 + 1):np.searchsorted(sh, p2)]
    highs = highs[highs <= last]
    if not len(highs):
        return None
    top = lambda x: int(x[np.argmax(h[x])])
    nb = top(highs)
    if form == "double" and NECK_REAL:
        nb = p1 + 1 + int(np.argmax(h[p1 + 1:p2]))
    flat = lambda x: h[nb] + 0.0 * x
    if form == "double" or "alt" not in fix:
        return flat, nb, p2, p1, form, nb
    n1, n2 = top(highs[highs < near[0]]), top(highs[highs > near[-1]])
    if "line" not in fix:
        return flat, nb, p2, p1, form, n1
    m = (h[n2] - h[n1]) / (n2 - n1)
    return (lambda x: h[n1] + m * (x - n1)), n2, p2, p1, form, n1


def pattern_rows(P, bars, ctx, fix=None):  # CORE K33, K38, K34
    """二番底(天井)・3回・三尊(逆三尊)。首を終値で抜けた足(kind A)と、戻って反発した足(kind B)。"""
    fix = FIX if fix is None else fix
    ix = build_index(bars, ctx[1])
    ends = bars["E"].end.values
    events = []
    for sign in (1, -1):
        X = _Side(P, bars, ctx, ix, sign)
        h, l, c, a = X.h, X.l, X.c, X.a
        hi, lo = pivot_flags(h, l, PIVOT)
        sh, sl = np.nonzero(hi)[0], np.nonzero(lo)[0]
        piv4 = np.nonzero(pivot_flags(X.H4h, X.H4l, P.k_h4)[0])[0]
        cm = c - BRK * a

        key, L, brk = None, -1, None
        for t in range(1, len(h)):
            w = X.wave(t)
            if w is None:
                key, brk = None, None
                continue
            if (w.i0, w.e5) != key:
                key, L, brk = (w.i0, w.e5), w.e5 + 1 + int(np.argmin(l[w.e5 + 1:t + 1])), None
            elif l[t] < l[L]:
                L, brk = t, None
            ret = (w.end - l[L]) / (w.end - w.start)
            if t <= L:
                continue

            def record(kind, neck, nb, q):  # CORE K52, K53, K54
                """入る値段・損切り・利確を判断の足で記録する。
                損切りは型の端の外(三尊は右肩、二番底は端)。幅は ATR×STOP(K55 の決定 M164)。"""
                entry, stop = c[t], l[L] - STOP * a[t]
                stop3 = (l[brk["q"]] if brk["form"] == "hs" else l[brk["anchor"]]) - STOP * a[t]
                s = X.last[w.j] + 1
                tail = h[s:t + 1].max() if s <= t else -np.inf
                cands = [X.H4h[i] for i in piv4[piv4 <= w.j - P.k_h4]
                         if X.H4h[i] > entry and X.H4h[i] >= tail and not (X.H4h[i + 1:w.j + 1] > X.H4h[i]).any()]
                events.append(dict(
                    kind=kind, side=X.side, i=t, time=str(pd.Timestamp(ends[t])), end_i=w.e5, low_i=L, low2_i=q, neck_i=nb,
                    brk_i=brk["m"], neck1_i=brk["n1"], test1_i=brk["p1"], right_i=brk["q"], anchor_i=brk["anchor"], form=brk["form"],
                    retrace=round(float(ret), 4), daily_bad=bool(X.daily[w.jd] == "down"),   # CORE K11: 日足がはっきり逆の時だけ
                    gap_bad=bool(X.adj[[L, nb, q]].any()), same_bar=bool(w.i0 >= w.e4), one_bar=X.one_bar(w, t),
                    wave_start_h4=w.i0, wave_end_h4=w.e4, wave_start=X.rv(w.start), wave_end=X.rv(w.end),
                    low=X.rv(l[L]), neck=X.rv(neck), entry=X.rv(entry), stop=X.rv(stop), stop3=X.rv(stop3),
                    g1=X.rv(w.end), g2=X.rv(min(cands) if cands else w.end), returns=int(brk["n"]),
                    hours=round(float((ends[t] - bars["E"].t.values[L]) / np.timedelta64(1, "h")), 2)))

            if K28_ALL and brk is not None and t == brk["m"] + 1 and not goes_on(X.o, c, brk["m"]):
                brk = None                                   # K28: 次の足が続かなかったので、まだ抜けていない
            if brk is not None:                              # 直し2: 損切りの値段に触れた形は終わり
                sb = brk["q"] if brk["form"] == "hs" else brk["anchor"]
                if l[sb + 1:t + 1].min() <= l[sb] - STOP * a[t]:
                    brk = None
                elif SHOULDER and brk["form"] == "hs" and c[t] < l[sb]:
                    brk = None
            if brk is None:
                found = find_shape(h, l, a, sh, sl, t, L, w.e5, fix)
                if found is None:
                    continue
                line, nb, q, p1, form, n1 = found
                neck = line(t)
                if not (c[t] >= neck + BRK * a[t] and MINLEN <= t - p1 <= MAXLEN):   # CORE K33: 首を終値で抜けた足だけ
                    continue
                if CROSS != "off" and not c[t - 1] < line(t - 1) + (BRK * a[t - 1] if CROSS == "margin" else 0.0):   # 線を越えた足だけ
                    continue
                if SHOULDER and form == "hs" and (c[q + 1:t + 1] < l[q]).any():
                    continue
                b0 = (q if form == "hs" and "line" in fix and not NECK_FROM else nb) + 1
                over = b0 + np.nonzero(cm[b0:t] - line(np.arange(b0, t)) >= 0)[0]
                if len(valid_breaks(X.o, c, over, on=K28_ALL)):      # 最初の抜けだけ(E02)
                    continue
                sb = q if form == "hs" else L                        # 抜けを待つ間に、損切りの値段に触れた形は終わり
                if K28_ALL and (l[sb + 1:t + 1] <= l[sb] - STOP * a[sb + 1:t + 1]).any():
                    continue
                brk = dict(m=t, line=line, n1=n1, nb=nb, q=q, p1=p1, form=form, anchor=L, n=0, on=False, done=False, away=False)
                record("A", neck, nb, q)
            elif not brk["done"]:                            # 戻って反発してから
                if t - brk["m"] > WAIT:
                    brk["done"] = True
                    continue
                neck = brk["line"](t)
                if BACK_NECK and c[t] < neck - BRK * a[t]:    # 首の内側へ戻った戻りは終わり
                    brk["done"] = True
                    continue
                if not brk["away"]:
                    brk["away"] = bool(h[t] >= c[brk["m"]] + AWAY * a[t])
                    continue
                if l[t] <= neck + NEAR * a[t]:
                    if not brk["on"]:
                        brk["n"] += 1
                        brk["on"] = True
                else:
                    brk["on"] = False
                if brk["n"] > TOUCH:
                    brk["done"] = True
                elif brk["n"] and c[t] > h[t - 1] and c[t] > neck:
                    brk["done"] = True
                    record("B", neck, brk["nb"], brk["q"])
    return pd.DataFrame(events).sort_values(["i", "side", "kind"]).reset_index(drop=True)


def shape_rows(P, bars, ctx):  # CORE K38
    """旗・三角・くさび(線を終値で抜けた足、kind S)。線は3点以上(shapes.py)。"""
    ix = build_index(bars, ctx[1])
    ends = bars["E"].end.values
    rows = []
    for sign in (1, -1):
        X = _Side(P, bars, ctx, ix, sign)
        h, l, c, a = X.h, X.l, X.c, X.a
        sh, sl = S.pivots(h, l)
        key, L, wait = None, -1, None
        for t in range(1, len(h)):
            w = X.wave(t)
            if w is None:
                key, wait = None, None
                continue
            if (w.i0, w.e5) != key:
                key, L, wait = (w.i0, w.e5), w.e5 + 1 + int(np.argmin(l[w.e5 + 1:t + 1])), None
            elif l[t] < l[L]:
                L = t
            ret = (w.end - l[L]) / (w.end - w.start)
            if X.daily[w.jd] == "down" or t <= L or not 0 < ret <= 1:
                continue
            if K28_ALL and wait is not None and t == wait["m"] + 1 and not goes_on(X.o, c, wait["m"]):
                wait = None                                  # K28: まだ抜けていない
            if wait is not None:                             # 抜けた上の線まで戻って反発(所有者 M162 の Q5 を旗などにも)
                again = shape_return(X, wait, t)
                if again:
                    rows.append(dict(again, retrace=round(float(ret), 4), one_bar=X.one_bar(w, t), same_bar=bool(w.i0 >= w.e4),
                                     wave_start_h4=w.i0, wave_end_h4=w.e4, wave_start=X.rv(w.start), wave_end=X.rv(w.end),
                                     i=t, time=str(pd.Timestamp(ends[t])), g1=X.rv(w.end), g2=X.rv(w.end)))
            hit = S.detect(h, l, c, a, sh, sl, t, w.e5, MINLEN, MAXLEN, early_until=L,
                           valid=lambda idx, down=False: valid_breaks(X.o, c, idx, down, on=K28_EXTRA if down else K28_ALL), cross=CROSS)
            if not hit:
                continue
            s_, b_, c1, c2, low = hit["s"], hit["b"], hit["c1"], hit["c2"], hit["low_bar"]
            su, sdn = (h[b_] - h[s_]) / (b_ - s_), (l[c2] - l[c1]) / (c2 - c1)
            neck = h[s_] + su * (t - s_)
            rows.append(dict(
                kind="S", side=X.side, i=t, time=str(pd.Timestamp(ends[t])), end_i=w.e5, low_i=low, low2_i=c2, neck_i=b_,
                brk_i=t, test1_i=c1, form="", retrace=round(float(ret), 4), daily_bad=False,
                gap_bad=bool(X.adj[[L, s_, b_, c1, c2]].any()), same_bar=bool(w.i0 >= w.e4), one_bar=X.one_bar(w, t),
                wave_start_h4=w.i0, wave_end_h4=w.e4, wave_start=X.rv(w.start), wave_end=X.rv(w.end),
                low=X.rv(l[low]), neck=X.rv(neck), entry=X.rv(c[t]), stop=X.rv(l[low] - STOP * a[t]),
                stop3=X.rv(l[low] - STOP * a[t]), g1=X.rv(w.end), g2=X.rv(w.end), returns=0,
                shape=hit["shape"], s=s_, b=b_, c1=c1, c2=c2, tu=hit["tu"], tl=hit["tl"],
                up0=X.rv(h[s_]), up1=X.rv(neck), lo0=X.rv(l[c1]), lo1=X.rv(l[c1] + sdn * (t - c1))))
            if wait is None or (wait["done"] and wait["row"]["s"] != s_):
                wait = dict(row=rows[-1], m=t, low=low, s=s_, su=su, c1=c1, sdn=sdn, n=0, on=False, away=False, done=False)
    return pd.DataFrame(rows)


def shape_return(X, w, t):
    """旗・三角・くさびの抜けた線まで戻って反発した足。待つ本数・離れる幅・近さ・回数・確認の足は、二番底の戻り(E07〜E12)と同じ値。"""
    h, l, c, a = X.h, X.l, X.c, X.a
    if w["done"] or t <= w["m"]:
        return None
    if t - w["m"] > WAIT or l[w["low"] + 1:t + 1].min() <= l[w["low"]] - STOP * a[t]:
        w["done"] = True
        return None
    line = h[w["s"]] + w["su"] * (t - w["s"])
    if (BACK_NECK and c[t] < line - BRK * a[t]) or (BACK_OTHER and c[t] < l[w["c1"]] + w["sdn"] * (t - w["c1"]) - BRK * a[t]):
        w["done"] = True
        return None
    if not w["away"]:
        w["away"] = bool(h[t] >= c[w["m"]] + AWAY * a[t])
        return None
    if l[t] <= line + NEAR * a[t]:
        if not w["on"]:
            w["n"] += 1
            w["on"] = True
    else:
        w["on"] = False
    if w["n"] > TOUCH:
        w["done"] = True
    elif w["n"] and c[t] > h[t - 1] and c[t] > line:
        w["done"] = True
        stop = X.rv(l[w["low"]] - STOP * a[t])
        return dict(w["row"], kind="T", neck=X.rv(line), entry=X.rv(c[t]), stop=stop, stop3=stop, returns=int(w["n"]))
    return None


def load(end=None, entry=None, fix=None):
    """1分足から足を作り、向きと候補の行を作る。end を渡すと、その時刻より前の1分足だけで作る。"""
    P = Params(end, entry)
    bars = load_bars(P)
    ctx = context(P, bars)
    rows = pd.concat([pattern_rows(P, bars, ctx, fix), shape_rows(P, bars, ctx)], ignore_index=True)
    return P, bars, ctx, rows
