"""round13: round12 の写し。変えたのは(どれも切り替え):
 G1 止まって進む形(先生の大きさ): 入る足で左右3本の谷が2回(6本以上離れる)。2回目が1回目から ATR×0.5 以内(二番底)、
    または一番安い足を、それより高い2つの谷がはさむ(三尊)。首 = 最初と最後の谷の間の一番高い山。
    最初の谷から抜けの足まで G1 本以上 136 本以下。首を ATR×0.3 超えて閉じた最初の足だけ。
 G2 急な1本の波は使わない(ふるいは run.chosen。ここでは割合 one_bar を記録するだけ)。押し・戻りの端の見送りは無し。
 G3 大きい波の始まりが窓の左端から10本以内なら 500・1000・2000 本に広げる(SW["F2"]="near")。
 G1・G3 off、F2=True なら round12 の全部入り(③を除く前)の行と同じ。

round12: round10 の写し。変えたのは SW の4つだけ(どれも切り替え。全部 off なら round10 と同じ行)。
 F1 戻ってから = 抜けた足より後に、一度ネックから離れてから(抜けた足の終値より ATR×0.3 先まで)戻った時だけ。
    "neck" は別の読み(ネックから ATR×0.3 離れればよい)。比べる用。
 F2 大きい波の始まりが探す窓(250本)の一番左の足なら、窓を 500・1000・2000 本に広げる。
 F3 急な1本: 押しの端・抜けた足・入る足の値幅が 1本前の ATR の3倍以上、または波の端の足のひげが ATR の2倍超なら見送る(ふるいは run.chosen)。
 F4 1本が山でも谷でもある時は、1分足で先に付いた方を先に並べる。
元の説明(round10): round9 の写し。変えたのは足を差し替えられるようにしたことだけ(細かい版)。
walk / pick は round9 のまま。中の名前 "H4" は「波を見る足」、"D" は「上の足」と読む。
どの値も判断の足までで決まる。利確や損切りに届いたかは計算しない。成績なし。
"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code_round7"))
os.environ.setdefault("TRIPLE2_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/round13_cache")

import numpy as np
import pandas as pd

from common import CACHE, DATA, Params, _last_stepped, atr, load_bars, mirror, pivot_flags, push_pivot
from find_scenes import build_index

OUT = HERE.parent / "round13"
# 段: (波を見る足, 入る足, 上の足, 絵の中くらいの足)
LADDERS = {"L0": ("H4", "M15", "D", "H1"), "L1": ("H1", "M5", "H4", "M15"), "L2": ("H1", "M1", "H4", "M15"),
           "L3": ("M15", "M1", "H1", "M5"), "L4": ("M30", "M5", "H4", "M15")}
ZONES = {"Z1": (0.50, 0.618), "Z2": (0.382, 0.618), "Z3": (0.382, 0.786)}
FLIP = {"up": "down", "down": "up", "range": "range", "unknown": "unknown"}
BRK = 0.3        # 首を抜けた幅(資料 K28)
NEAR = 0.3       # 首へ戻ったとする近さ(今回の指示)
SAME = 0.5       # 二番底が「同じ高さ」(名前を付けるだけ。資料 K34)
STOP = 0.5       # 損切り(所有者 M164)
WAIT, TOUCH = 24, 2
NEED_NECK = True    # 戻ってからの足は首の外で閉じることも要る(9回目)
NECK = "new"        # "new" = 9回目の首 / "old" = 8回目の首(比べる用)
SW = {"F1": False, "F2": False, "F4": False, "G1": False}     # F1 は False / "close" / "neck"。G1 は False / 最短の本数(8, 12, 24)
G1_K, G1_GAP, G1_MAX = 3, 6, 136   # 左右3本の谷、2つの谷は6本以上離れる、長くて136本(先生の図 12〜136本)
AWAY = 0.3          # F1: 離れたとする幅(資料 K43 の戻りの深さの下の値を使うのは指示)
SPIKE_BAR = 3.0     # F3: 急な1本(資料 K06 の ATR×3)
EXTEND = (500, 1000, 2000)


def start_index(low, e, lookback, extend):
    """大きい波の始まり(買いの向き)。戻り値: 足の番号, 使った窓の本数。"""
    n = lookback
    first = max(0, e - n + 1)
    i0 = first + int(np.argmin(low[first:e + 1]))
    if extend:
        margin = 10 if extend == "near" else 1      # "near" は参考(点検で数えた「端から240本以上」と同じ幅)。全部入りには使わない
        for w in EXTEND:
            if i0 - first >= margin or first == 0:
                break
            n, first = w, max(0, e - w + 1)
            i0 = first + int(np.argmin(low[first:e + 1]))
    return i0, n


def held_end(S, ix):
    """code_round7/find_scenes.held_end の写し。違いは始まりを start_index で取る所だけ(F2 off なら同じ)。"""
    P = S.P
    h4, l4, c4 = S.H4_h, S.H4_l, S.H4_c
    out = np.full(len(c4), -1)
    e = -1
    for j in range(len(c4)):
        up = S.state["H4"][j] == "up"
        x = int(ix["ext"][j])
        if P.keep_redraw and up:
            e = x
        elif e < 0:
            e = x if up else -1
        else:
            k = e + 1 + int(np.argmax(h4[e + 1:j + 1])) if j > e else e
            if h4[k] > h4[e]:
                e = k
        if e >= 0:
            start = l4[start_index(l4, e, P.lookback, SW["F2"])[0]]
            if (c4[e + 1:j + 1] < h4[e] - P.fib_end * (h4[e] - start)).any():
                e = x if (up and x != e) else -1
        out[j] = e
    return out


def low_first(d, m1, k):
    """F4: 山でも谷でもある足のうち、1分足で安値が先に付いた足の番号。同じ1分足なら陽線=安値が先(AI の仮定)。"""
    hi, lo = pivot_flags(d.h.values, d.l.values, k)
    t1 = m1.t.values
    out, info = set(), dict(both=0, low_first=0, tie=0)
    for j in np.nonzero(hi & lo)[0]:
        a, b = np.searchsorted(t1, [d.t.values[j], d.end.values[j]])
        part = m1.iloc[a:b]
        assert len(part) and abs(part.h.max() - d.h.iloc[j]) < 1e-9 and abs(part.l.min() - d.l.iloc[j]) < 1e-9, d.t.iloc[j]
        ih, il = int(np.argmax(part.h.values)), int(np.argmin(part.l.values))
        info["both"] += 1
        if ih == il:
            info["tie"] += 1
        if il < ih or (il == ih and part.c.iloc[il] >= part.o.iloc[il]):
            out.add(int(j))
            info["low_first"] += 1
    return out, info


def dow_states(d, k, lowfirst=frozenset()):
    """common.dow_states の写し。違いは lowfirst の足だけ谷を先に並べる所。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, states, snaps = [], [], []
    override = None
    snap = ()
    for i in range(len(d)):
        j = i - k
        changed = False
        if j >= 0:
            todo = [("H", hi, h), ("L", lo, l)]
            if j in lowfirst:
                todo.reverse()
            for kind, flag, price in todo:
                if flag[j]:
                    changed |= push_pivot(seq, kind, j, price[j])
        if changed:
            snap = tuple(seq[-200:])
        highs = [p[2] for p in seq[-6:] if p[0] == "H"][-2:]
        lows = [p[2] for p in seq[-6:] if p[0] == "L"][-2:]
        if len(highs) < 2 or len(lows) < 2:
            base = "unknown"
        elif highs[1] > highs[0] and lows[1] > lows[0]:
            base = "up"
        elif highs[1] < highs[0] and lows[1] < lows[0]:
            base = "down"
        else:
            base = "range"
        if override == base:
            override = None
        cur = override or base
        if cur == "up" and i > 0:
            level = _last_stepped(seq, "L", +1)
            if level is not None and c[i] < level <= c[i - 1]:
                override = "down"
        elif cur == "down" and i > 0:
            level = _last_stepped(seq, "H", -1)
            if level is not None and c[i] > level >= c[i - 1]:
                override = "up"
        if override == base:
            override = None
        states.append(override or base)
        snaps.append(snap)
    return np.array(states), snaps


def push_states(d, k, lowfirst=frozenset()):
    """common.push_states の写し(向きと端だけ返す)。"""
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
            if p is not None and c[i] < l[p]:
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


def params():
    P = Params()
    assert (P.start, P.end) == ("2022-01-01", "2025-07-01")
    P.keep_redraw = False
    return P


def _frame(P, g, freq):
    d = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})
    t = d.index
    d = d.reset_index(drop=True)
    d.insert(0, "t", t.values)
    d["end"] = (t + pd.Timedelta(freq)).values
    d["atr"] = atr(d, P.atr_n, P.atr_simple)
    return d


def m1_year(year, P):
    """1年分の1分足(読み方と期間は common.build_year と同じ)。"""
    cache = CACHE / f"m1_{year}.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    df = pd.read_csv(DATA / f"USDJPY_m1_{year}.csv.gz", usecols=[0, 1, 2, 3, 4])
    df.columns = ["t", "o", "h", "l", "c"]
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
    df = df[(df.t >= P.start) & (df.t < P.end)].sort_values("t").reset_index(drop=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    df.to_pickle(cache)
    return df


def all_bars(P):
    """M1/M5/M15/M30/H1/H4/D/W。作り直しは1回だけ(キャッシュ)。"""
    cache = CACHE / "all.pkl"
    CACHE.mkdir(parents=True, exist_ok=True)
    if cache.exists():
        return pd.read_pickle(cache)
    b = load_bars(P)
    for tf, freq in (("M15", "15min"), ("M30", "30min")):
        b[tf] = _frame(P, b["M5"].groupby(b["M5"].t.dt.floor(freq), sort=True), freq)
    m1 = pd.concat([m1_year(y, P) for y in range(int(P.start[:4]), int(P.end[:4]) + 1)])
    b["M1"] = _frame(P, m1.groupby("t", sort=True), "1min")
    pd.to_pickle(b, cache)
    return b


def context(P, bars, ladder, until=None):
    wave, entry, upper, _ = LADDERS[ladder]
    if until is not None:
        bars = {k: v[v.end <= pd.Timestamp(until)].reset_index(drop=True) for k, v in bars.items()}
    # walk の中の名前に合わせて差し替える。H1 と W は索引を作るのに要るだけで、判断には使わない。
    b = {entry: bars[entry], "H4": bars[wave], "D": bars[upper], "H1": bars["H1"], "W": bars["W"]}
    lw = low_first(b["H4"], bars["M1"], P.k_h4)[0] if SW["F4"] else frozenset()
    ld = low_first(b["D"], bars["M1"], P.k_htf)[0] if SW["F4"] else frozenset()
    st, ext = push_states(b["H4"], P.k_h4, lw)          # 所有者 M166
    daily = dow_states(b["D"], P.k_htf, ld)[0]
    return b, st, ext, daily


def last_index(flags):
    """位置 i まで(i を含む)で最後に True だった位置。無ければ -1。"""
    out = np.where(flags, np.arange(len(flags)), -1)
    return np.maximum.accumulate(out)


def walk(P, ctx, tf, k, sign, necked):
    bars, st4, ext, daily = ctx
    T = bars[tf]
    b = {key: (bars[key] if sign > 0 else mirror(bars[key])) for key in (tf, "H4")}
    d, h4 = b[tf], b["H4"]
    o, h, l, c, a = (d[x].values for x in ("o", "h", "l", "c", "atr"))
    H4h, H4l, H4c = h4.h.values, h4.l.values, h4.c.values
    state = st4 if sign > 0 else np.array([FLIP[x] for x in st4])
    dstate = daily if sign > 0 else np.array([FLIP[x] for x in daily])
    ix = build_index({"M5": T, "H1": bars["H1"], "H4": bars["H4"], "D": bars["D"], "W": bars["W"]})
    ix["ext"] = ext
    side = "long" if sign > 0 else "short"
    S = SimpleNamespace(P=P, H4_h=H4h, H4_l=H4l, H4_c=H4c, state={"H4": state})
    held = held_end(S, ix)                                   # 4時間足の終値が78.6%を越えるまで波を保つ
    hi5, last5 = ix["hi5"][side], ix["last5_of_h4"]
    pivh, pivl = pivot_flags(h, l, k)
    lasth, lastl = last_index(pivh), last_index(pivl)
    piv4 = np.nonzero(pivot_flags(H4h, H4l, P.k_h4)[0])[0]
    hi3, lo3 = pivot_flags(h, l, G1_K)
    sh3, sl3 = np.nonzero(hi3)[0], np.nonzero(lo3)[0]
    times = T.t.values
    gap = np.r_[False, np.diff(times) > np.timedelta64(3, "h")]
    adj = gap | np.r_[gap[1:], False]                        # 週末・休みのすきまの隣の足
    cm = c - BRK * a

    def old_neck(t):
        # 8回目の首: 底の後に山谷の谷ができていれば、底とその谷の間の一番高い所。まだなら底の手前の最後の戻り高値
        q = int(lastl[t - k]) if t - k >= 0 else -1
        if q > L:
            nb = L + 1 + int(np.argmax(h[L + 1:q + 1]))
            return h[nb], nb, q
        nb = int(lasth[max(min(L - 1, t - k), 0)])
        return None if nb <= e5 else (h[nb], nb, -1)

    def new_neck(t):
        # 9回目の首(買いの向きの座標。売りは上下が逆)。どれも判断の足 t までの値で決まる。
        # 底を2回以上試した(底の後の確定した谷が、底から ATR×0.5 以内)時は、底と最後の試しの間の一番高い所
        tests = [i for i in np.nonzero(pivl[L + 1:max(t - k + 1, L + 1)])[0] + L + 1 if l[i] - l[L] <= SAME * a[L]]
        if tests:
            q = int(tests[-1])
            nb = L + 1 + int(np.argmax(h[L + 1:q]))
            return h[nb], nb, q
        # それ以外は、底を付ける前の最後の確定した山(波の端より後)
        for i in range(max(t - k + 1, e5 + 1), L):                # まだ山になるかもしれない足がある間は待つ
            if h[i] > h[i - k:i].max() and h[i] >= h[i + 1:t + 1].max():
                return None
        j0 = min(L - 1, t - k)
        nb = int(lasth[j0]) if j0 >= 0 else -1
        return None if nb <= e5 else (h[nb], nb, -1)

    def shape13(t):
        # G1(買いの向き)。判断の足 t までに確定した左右3本の山谷だけ。戻り値: (首の値, 首の足, 最後の谷, 最初の谷, 形) か None
        if t - G1_K < L:                                         # 一番安い足がまだ谷と言えない
            return None
        lows = sl3[np.searchsorted(sl3, e5 + 1):np.searchsorted(sl3, t - G1_K, side="right")]
        near = sorted({int(i) for i in lows if l[i] - l[L] <= SAME * a[L]} | {L})
        if near[-1] - near[0] >= G1_GAP:
            p1, p2, form = near[0], near[-1], "double"           # 二番底(3回以上もここ)
        else:
            left = [int(i) for i in lows if i < L and l[i] - l[L] > SAME * a[L]]
            right = [int(i) for i in lows if i > L and l[i] - l[L] > SAME * a[L]]
            if not (left and right) or right[-1] - left[-1] < G1_GAP:
                return None
            p1, p2, form = left[-1], right[-1], "hs"             # 三尊の形: L の直前の谷と、L の後の一番新しい谷
        highs = sh3[np.searchsorted(sh3, p1 + 1):np.searchsorted(sh3, p2)]
        if not len(highs):
            return None
        nb = int(highs[np.argmax(h[highs])])
        return h[nb], nb, p2, p1, form

    events, waves, pulls = [], {}, {}
    key, L, brk = None, -1, None
    for t in range(1, len(d)):
        j, jd = ix["H4"][t], ix["D"][t]
        if j < 0 or jd < 0 or not np.isfinite(a[t]) or held[j] < 0:
            key, brk = None, None
            continue
        e4 = int(held[j])
        i0, window = start_index(H4l, e4, P.lookback, SW["F2"])
        start, end, e5 = H4l[i0], H4h[e4], int(hi5[e4])
        s = last5[j] + 1                                     # できかけの4時間足が端を越えたら端を更新
        if s <= t and h[s:t + 1].max() > end:
            e5 = s + int(np.argmax(h[s:t + 1]))
            end, e4 = h[e5], j + 1
        if end <= start or e5 >= t:
            key, brk = None, None
            continue
        newkey = (i0, e5)
        if newkey != key:
            key, L, brk = newkey, e5 + 1 + int(np.argmin(l[e5 + 1:t + 1])), None
        elif l[t] < l[L]:
            L, brk = t, None
        daily_bad = dstate[jd] == "down"
        ret = (end - l[L]) / (end - start)
        waves[(side, i0)] = waves.get((side, i0), False) or not daily_bad    # 波 = 始点ごとに1つ
        if .382 <= ret <= .786:                                             # 押し = 波の端ごとに1つ
            zs = pulls.setdefault((side, e5), set())                        # 空のまま = 日足が逆の時だけ
            if not daily_bad:
                zs.update(z for z, (x, y) in ZONES.items() if x <= ret <= y)
        if t <= L:
            continue

        def record(kind, neck, nb, q):
            entry, stop = c[t], l[L] - STOP * a[t]
            # G2: 上にある4時間足の山で、その後まだ越えていない一番近い物
            tail = h[s:t + 1].max() if s <= t else -np.inf
            g2, g2src = end, "波の端(ほかに無い)"
            cands = [H4h[i] for i in piv4[piv4 <= j - P.k_h4]
                     if H4h[i] > entry and H4h[i] >= tail and not (H4h[i + 1:j + 1] > H4h[i]).any()]
            if cands:
                g2, g2src = min(cands), "4時間足の山"
            # G2 用: 大きい波の長さのうち、波の足1本が作った一番大きい割合(判断の足までの値)
            wl, wh = H4l[i0:min(e4, j) + 1], H4h[i0:min(e4, j) + 1]
            part = np.minimum(wh, end) - np.maximum(wl, start)
            if e4 > j:                                       # できかけの波の足
                part = np.r_[part, min(h[s:t + 1].max(), end) - max(l[s:t + 1].min(), start)]
            one_bar = float(part.max() / (end - start))
            shape = "1回で反転"
            tol = SAME * a[t]
            lows = [i for i in np.nonzero(pivl[e5 + 1:t - k + 1])[0] + e5 + 1 if i != L]
            near = [i for i in lows if l[i] - l[L] <= tol]
            if len(near) >= 2:
                shape = "3回(トリプル)"
            elif near or q >= 0:
                shape = "2回(ダブル)"
                if not near and any(i < L and l[i] - l[L] > tol for i in lows):
                    shape = "三尊の形"
            form, t1 = (brk["form"], brk["p1"]) if brk and "form" in brk else ("", -1)
            pts = [L, nb] + ([q] if q >= 0 else []) + ([t1] if t1 >= 0 else [])
            rv = lambda x: round(float(sign * x), 3)
            rr = lambda x: round(float((x - entry) / (entry - stop)), 3)
            big = lambda x: bool(h[x] - l[x] >= SPIKE_BAR * a[x - 1])     # 1本前の ATR(AI の仮定)
            m = brk["m"] if brk else t
            events.append(dict(
                tf=tf, k=k, side=side, kind=kind, i=t, time=str(pd.Timestamp(T.end.values[t])),
                retrace=round(float(ret), 4), daily_bad=bool(daily_bad), gap_bad=bool(adj[pts].any()),
                after_gap=bool(gap[t]), wave_start_h4=i0, wave_end_h4=e4, end_i=e5, low_i=L,
                neck_i=nb, low2_i=q, below_neck=bool(c[t] <= neck), shape=shape, wave_start=rv(start), wave_end=rv(end), low=rv(l[L]),
                neck=rv(neck), entry=rv(entry), stop=rv(stop), g1=rv(end), g2=rv(g2), g2src=g2src,
                rr1=rr(end), rr2=rr(g2), stop_pips=round(float((entry - stop) * 100), 1),
                hours=round(float((T.end.values[t] - times[L]) / np.timedelta64(1, "h")), 2),
                h4_j=int(j), d_j=int(jd), brk_i=m, sp_low=big(L), sp_brk=big(m), sp_entry=big(t), window=window,
                start_edge=bool(i0 == max(0, e4 - window + 1) and e4 - window + 1 > 0),
                start_near_edge=bool(i0 - max(0, e4 - window + 1) < 10 and e4 - window + 1 > 0),
                one_bar=round(one_bar, 4), same_bar=bool(i0 >= e4), low_range_atr=round(float((h[L] - l[L]) / a[L - 1]), 3),
                form=form, test1_i=t1, span=int((brk["m"] if brk else t) - t1) if t1 >= 0 else -1))

        if brk is None and SW["G1"]:
            found = shape13(t)
            if found is None:
                continue
            neck, nb, q, p1, form = found
            necked.add((side, e5))
            if c[t] >= neck + BRK * a[t] and SW["G1"] <= t - p1 <= G1_MAX:
                if np.nanmax(np.r_[cm[nb + 1:t], -np.inf]) >= neck:      # 首の後にもう抜けていた(最初の抜けではない)
                    continue
                brk = dict(m=t, neck=neck, nb=nb, q=q, p1=p1, form=form, n=0, on=False, done=False, late=False, away=not SW["F1"])
                record("A", neck, nb, q)
        elif brk is None:
            found = old_neck(t) if NECK == "old" else new_neck(t)
            if found is None:
                continue
            neck, nb, q = found
            necked.add((side, e5))
            if c[t] >= neck + BRK * a[t]:
                late = t - 1 > L and np.nanmax(cm[L + 1:t]) >= neck    # 首が分かる前に抜けていた
                brk = dict(m=t, neck=neck, nb=nb, q=q, n=0, on=False, done=False, late=bool(late), away=not SW["F1"])
                record("late" if late else "A", neck, nb, q)     # late は数えるだけ(場面にしない)
        elif not brk["done"] and not brk["late"]:
            if t - brk["m"] > WAIT:
                brk["done"] = True
                continue
            neck = brk["neck"]
            if not brk["away"]:                    # F1: まだ離れていない。離れた足は「戻り」に数えない
                ref = c[brk["m"]] if SW["F1"] == "close" else neck
                brk["away"] = bool(h[t] >= ref + AWAY * a[t])
                continue
            if l[t] <= neck + NEAR * a[t]:
                if not brk["on"]:
                    brk["n"] += 1
                    brk["on"] = True
            else:
                brk["on"] = False
            if brk["n"] > TOUCH:
                brk["done"] = True
            elif brk["n"] and c[t] > h[t - 1] and (not NEED_NECK or c[t] > neck):
                brk["done"] = True
                record("B", neck, brk["nb"], brk["q"])
    return events, waves, pulls


def run(P, ctx, tf, k, necked=None):
    ev, waves, pulls = [], {}, {}
    necked = set() if necked is None else necked      # ネックが分かった押し(段ごとの数の表に使う)
    for sign in (1, -1):
        e, w, p = walk(P, ctx, tf, k, sign, necked)
        ev += e
        waves.update(w)
        pulls.update(p)
    df = pd.DataFrame(ev).sort_values(["i", "side", "kind"]).reset_index(drop=True)
    return df, waves, pulls


def pick(ev, zone, kinds=("A", "B")):
    """場面の決め方: 日足が逆でない・すきまの隣でない・帯の中 → 1つの押しに付き型ごとに最初の1回。"""
    lo, hi = ZONES[zone]
    d = ev[~ev.daily_bad & ~ev.gap_bad & (ev.retrace >= lo) & (ev.retrace <= hi) & ev.kind.isin(kinds)]
    d = d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i", "kind"])
    return d.drop_duplicates(["i", "side"]).reset_index(drop=True)
