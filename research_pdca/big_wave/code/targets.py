"""利確の線(所有者 M162 の Q7「直近の主要な線」= 反対側の直近の高値・安値)。CORE K57。
所有者が選んだ B の絵(docs/research/owner_questions_img/q7_s1_B.png)は「直近の主要な線=4時間足の波の高値」を引いた物
(近い方の A は選ばれていない)。だから既定は大きい波の端。近い山などは切り替え(既定は切)で数える。
判断の足が閉じた時までの足だけで決める。届いたかどうかは見ない。"""
import numpy as np
import pandas as pd

import lines as L
import values as V
from common import DIGITS as F_DIGITS, pivot_flags

K_OTHER = V.whole("N35", r"左右(\d+)本")
K_ENTRY = V.whole("P02", r"左右(\d+)本")
NAMES = {"h4near": "4時間足の、まだ越えていない山(谷)で値段が一番近い物",
         "h4last": "4時間足の、時間が一番新しい山(谷)",
         "h4strong": "4時間足の、3回以上止まった値段で一番近い物",
         "dnear": "日足の、まだ越えていない山(谷)で一番近い物",
         "h1near": "1時間足の、まだ越えていない山(谷)で一番近い物",
         "enear": "入る足の、まだ越えていない山(谷)で一番近い物",
         "figwave": "Q7 の絵の波(値段を挟む直近の4時間足の上げ)の高値",
         "wave": "大きい波の端"}
DEFAULT = "wave"


def find(book, r, reading=DEFAULT):  # CORE K57
    """(利確の値段(実際の値段), その山がある足, その足の番号)。買いの向きで探す。当てはまる線が無ければ波の端。"""
    s = 1 if r.side == "long" else -1
    T = np.datetime64(pd.Timestamp(r.time))
    entry, end = s * r.entry, s * r.wave_end
    wave = (r.wave_end, "H4", int(r.wave_end_h4))
    if reading == "wave":
        return wave
    if reading == "figwave":
        i = figure_wave(book, r)
        return wave if i is None else (float(round(s * book.side[s]["H4"].h.values[i], F_DIGITS)), "H4", i)
    tf = {"dnear": "D", "h1near": "H1", "enear": "E"}.get(reading, "H4")
    k = {"D": book.P.k_htf, "H4": book.P.k_h4, "H1": K_OTHER, "E": K_ENTRY}[tf]
    d = book.side[s][tf]
    n = book.closed(tf, T)
    lo = max(0, n - 3000) if tf == "E" else 0
    h = d.h.values[lo:n]
    high = pivot_flags(h, d.l.values[lo:n], k)[0]
    ids = np.nonzero(high)[0]
    # 上の足がまだ閉じていない所の高値(入る足で見る)
    ebar = book.side[s]["E"]
    start = int(np.searchsorted(ebar.t.values, d.end.values[n - 1]))
    tail = ebar.h.values[start:int(r.i) + 1].max() if start <= int(r.i) else -np.inf
    after = np.maximum.accumulate(np.r_[h, tail][::-1])[::-1]          # after[i] = i 以後の一番高い値
    open_ = [int(i) for i in ids if h[i] > entry and h[i] >= after[i + 1]]
    cand = [(float(h[i]), tf, lo + i) for i in open_]
    if reading == "h4last":
        newer = [int(i) for i in ids if h[i] > entry]
        if not newer or lo + newer[-1] < int(r.wave_end_h4):
            return wave
        return (round(float(s * h[newer[-1]]), F_DIGITS), tf, lo + newer[-1])
    if reading == "h4strong":
        prices = d.h.values[:n]
        cand = [c for c in cand if L.four_filters(d.iloc[max(0, n - L.PERIOD - 1):n], [], c[0])["strong"]]
    if tf == "H4" and end > entry:
        if reading == "h4near" or (reading == "h4strong" and L.four_filters(d.iloc[max(0, n - L.PERIOD - 1):n], [], end)["strong"]):
            cand.append((end, "H4", int(r.wave_end_h4)))           # 波の端も「反対側の直近の高値」の1つ
    if not cand:
        return wave
    price, tf_, i = min(cand)
    return (round(float(s * price), F_DIGITS), tf_, int(i))


def figure_wave(book, r):
    """Q7 の絵の引き方(research_pdca/questions/make_charts.py の straddle_leg): 4時間足の山谷を交互に並べ、
    今の値段を挟む直近の上げ波(買いの向き)の高値の足。無ければ None。"""
    s = 1 if r.side == "long" else -1
    d = book.side[s]["H4"]
    n = book.closed("H4", np.datetime64(pd.Timestamp(r.time)))
    h, l = d.h.values[:n], d.l.values[:n]
    hi, lo = pivot_flags(h, l, book.P.k_h4)
    z = []
    for i, kind, v in sorted([(i, 1, h[i]) for i in np.nonzero(hi)[0]] + [(i, -1, l[i]) for i in np.nonzero(lo)[0]]):
        if z and z[-1][1] == kind:
            if (v - z[-1][2]) * kind > 0:
                z[-1] = (i, kind, v)
        else:
            z.append((i, kind, v))
    price = s * r.entry
    for a, b in zip(z[-2::-1], z[::-1]):
        if b[1] == 1 and a[2] <= price <= b[2]:
            return int(b[0])
    return None
