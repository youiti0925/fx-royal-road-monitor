"""big_wave/code/finder.py の pattern_rows の写し。形(三尊・逆三尊)の見つけ方だけを直した版。元のファイルは変えない。
資料(docs/doctrine_v7.md 376行)「中央の高値(ヘッド)が左右の高値(ショルダー)より高い、3山の反転候補形。ネックラインは2つの押し安値を結ぶ。」
FIX に入れた直しだけが効く。空なら元と同じ行になる(確かめた)。
 alt   : 山と谷を交互に並べてから、頭の両どなりの山を肩にする(仮定の一覧 C05「山と谷を交互にし、同じ種類が続けば端の物を残す」を、元の
         pattern_rows は使っていなかった)。左の肩と頭の間・頭と右の肩の間に、押し安値が1つずつ要る(元は、両方あわせて1つでもよい)
 line  : ネックは、その2つを結ぶ線(元は、全部の中で一番端の1点を通る水平の線)
 right : (別に数えるだけ) 右の肩は、頭の後の山の中で一番高い山(元は、一番新しい山)
二番底・3回は変えない。成績は計算しない。"""
import numpy as np
import pandas as pd

import finder as F
from common import pivot_flags
from finder import AWAY, BRK, GAP, MAXLEN, MINLEN, NEAR, PIVOT, SAME, STOP, TOUCH, WAIT, build_index

ALL = ("alt", "line")
FIX = ALL


def shoulders(l, sh, sl, s0, c0, c1, last, right):
    """頭のかたまり c0〜c1 の両どなりの肩(交互に並べた時の、となりの谷)。無ければ None。"""
    H, Lw = sh[np.searchsorted(sh, s0 + 1):np.searchsorted(sh, last, side="right")], sl[np.searchsorted(sl, s0 + 1):np.searchsorted(sl, last, side="right")]
    a, b = H[H < c0], H[H > c1]
    if not len(a) or not len(b):
        return None
    lo = Lw[Lw < a[-1]]
    ro = Lw[Lw > b[0]]
    if not len(lo) or not len(ro):
        return None
    deepest = lambda run: int(run[np.argmin(l[run])])
    p = a[a < lo[-1]]                                      # 左: 頭の前の最後の山より前の、最後の谷(続いた谷は一番深い物)
    p1 = deepest(lo[lo > p[-1]] if len(p) else lo)
    if right:
        return p1, deepest(ro)
    q = b[b < ro[-1]]
    return p1, deepest(ro[ro > q[-1]])


def find_shape(h, l, a, sh, sl, t, A, s0, fix, K=PIVOT):
    """形の中心 A。t までに確定した山谷だけ。戻り値: (首の線の関数, 2つ目の首の足, 最後の谷, 最初の谷, 形, 1つ目の首の足)。"""
    last = t - K
    if last < A:
        return None
    lows = sl[np.searchsorted(sl, s0 + 1):np.searchsorted(sl, last, side="right")]
    near = sorted({int(i) for i in lows if l[i] - l[A] <= SAME * a[A]} | {A})     # CORE K34
    if near[-1] - near[0] >= GAP:
        p1, p2, form = near[0], near[-1], "double"
    else:
        form = "hs"
        if "alt" in fix:
            two = shoulders(l, sh, sl, s0, near[0], near[-1], last, "right" in fix)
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
    flat = lambda x: h[nb] + 0.0 * x
    if form == "double" or "alt" not in fix:
        return flat, nb, p2, p1, form, nb
    n1, n2 = top(highs[highs < near[0]]), top(highs[highs > near[-1]])
    if "line" not in fix:
        return flat, nb, p2, p1, form, n1
    m = (h[n2] - h[n1]) / (n2 - n1)
    return (lambda x: h[n1] + m * (x - n1)), n2, p2, p1, form, n1


def pattern_rows(P, bars, ctx, fix=None, K=PIVOT):  # CORE K33, K38, K34
    """二番底(天井)・3回・三尊(逆三尊)。首を終値で抜けた足(kind A)と、戻って反発した足(kind B)。"""
    fix = FIX if fix is None else fix
    ix = build_index(bars, ctx[1])
    ends = bars["E"].end.values
    events = []
    for sign in (1, -1):
        X = F._Side(P, bars, ctx, ix, sign)
        h, l, c, a = X.h, X.l, X.c, X.a
        hi, lo = pivot_flags(h, l, K)
        sh, sl = np.nonzero(hi)[0], np.nonzero(lo)[0]
        piv4 = np.nonzero(pivot_flags(X.H4h, X.H4l, P.k_h4)[0])[0]
        cm = c - BRK * a

        shape = lambda t, A, s0: find_shape(h, l, a, sh, sl, t, A, s0, fix, K)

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
                    brk_i=brk["m"], test1_i=brk["p1"], right_i=brk["q"], anchor_i=brk["anchor"], form=brk["form"], neck1_i=brk["n1"],
                    retrace=round(float(ret), 4), daily_bad=bool(X.daily[w.jd] == "down"),   # CORE K11: 日足がはっきり逆の時だけ
                    gap_bad=bool(X.adj[[L, nb, q]].any()), same_bar=bool(w.i0 >= w.e4), one_bar=X.one_bar(w, t),
                    wave_start_h4=w.i0, wave_end_h4=w.e4, wave_start=X.rv(w.start), wave_end=X.rv(w.end),
                    low=X.rv(l[L]), neck=X.rv(neck), entry=X.rv(entry), stop=X.rv(stop), stop3=X.rv(stop3),
                    g1=X.rv(w.end), g2=X.rv(min(cands) if cands else w.end), returns=int(brk["n"]),
                    hours=round(float((ends[t] - bars["E"].t.values[L]) / np.timedelta64(1, "h")), 2)))

            if brk is not None:                              # 直し2: 損切りの値段に触れた形は終わり
                sb = brk["q"] if brk["form"] == "hs" else brk["anchor"]
                if l[sb + 1:t + 1].min() <= l[sb] - STOP * a[t]:
                    brk = None
            if brk is None:
                found = shape(t, L, w.e5)
                if found is None:
                    continue
                line, nb, q, p1, form, n1 = found
                neck = line(t)
                if not (c[t] >= neck + BRK * a[t] and MINLEN <= t - p1 <= MAXLEN):   # CORE K33: 首を終値で抜けた足だけ
                    continue
                b0 = (q if form == "hs" and "line" in fix else nb) + 1                # 斜めの線は、右の肩ができた後の抜けから見る(2回目と同じ)
                if np.nanmax(np.r_[cm[b0:t] - line(np.arange(b0, t)), -np.inf]) >= 0:   # 最初の抜けだけ(E02)
                    continue
                brk = dict(m=t, line=line, n1=n1, nb=nb, q=q, p1=p1, form=form, anchor=L, n=0, on=False, done=False, away=False)
                record("A", neck, nb, q)
            elif not brk["done"]:                            # 戻って反発してから
                if t - brk["m"] > WAIT:
                    brk["done"] = True
                    continue
                neck = brk["line"](t)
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
