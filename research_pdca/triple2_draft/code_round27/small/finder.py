"""round17: round16 の写し。足したのは(どれも切り替え。全部 off なら round16 の元の版と同じ行)。
 X1 (SW["X1"]) 不具合直し: 波の始まりの次の足から今までに、線の終わりより先の値があれば、そこを終わりにする(押しはその後で数え直す)。
 X2a 波の中(始まりと終わりを除く)に波の足の確定した山谷が2つ以上、または波が20本以上(record で印、run17 でふるう)。AIの案。
 X2b (SW["X2b"]) 波の終わりの足のひげが ATR×2(1本前)を超えたら、実体の端を終わりにする。AIの案。
 X2c 帯に入ってから、底から波の端まで半分以上戻る(終値)のを2回した後の3回目以降は使わない(record で数え、run17 でふるう)。AIの案/読み。
 X3 (SW["X3"]) 中くらいの足で、端より後に端より高い安値(左右2本、確定)が判断の足までに1つ以上。無ければその抜けは数えず、
    W1 の早い抜けと同じ扱いで次の抜け・戻りを待つ。AIの案。
 X4 入る足の前の6本に値幅 ATR×3 以上の足があれば、損切りをそのひげの外(ATR×0.5)に置く(record で stop4、run17 で切り替え)。
 X5 同じネックを一度抜けて内側に戻った後の抜けに印(second_break)。
---- ここから round16 の説明 ----
round16: round15 A の写し。足したのは2つ(どれも切り替え。両方 off なら round15 A の「3つ全部」と同じ行)。
 W1 (SW["W1"]=N, 0 は off) 押し・戻りの端の足から入る足まで N 本(入る足の時間足)以上。早い入りは数えず、同じ押しで次の抜けを探し続ける:
    早い抜けの後、値段が一度ネックの内側に戻ってからの抜けは「次の抜け」と数える(AIの読み)。早い抜けの戻りの入りも N 本以上なら使う。
 W2 (SW["W2"]) 戻ってからの入りは、入る値段がネックから ATR×1(入る足、1本前)以内。
 W3(帯の端)は行を作る所ではなく run16.py で分ける。
---- ここから round15 の説明 ----
round15 A: round14 の写し。足したのは R1〜R3(どれも切り替え。全部 off なら round14 と同じ行)。
 R1 右肩(二番底の2回目)は、ネックから「ネック〜一番安い所」の高さの3分の1以上離れる。満たさない足では形にしない。
 R2 抜けた足の値幅が ATR×2 以下、かつ終値がネックから ATR×1 以内の時だけ「抜けてすぐ」。外れたら戻ってからの入りを待つ。
    ATR は抜けた足の1本前(AIの仮定: 抜けた足が自分で物差しを広げないように)。
 R3 週の始まりから6時間以内に閉じた足の抜けは、抜けと数えない(戻りの入りも作らない)。週末をまたぐ形は外さない。
---- ここから round14 の説明 ----
round14: round13 の写し。足したのは(どれも切り替え。全部 off なら round13 の全部入りと同じ行):
 H1 中くらいの足が向きを変えてから(調べて決めた: entry_research/SYNTHESIS.md)。中くらいの足(左右3本)で、
    端より後に端より高い安値(確定)があり、判断の足で、最後に確定した中くらいの足の終値が、
    押しの最後の下げの中の一番新しい確定した高値より上。高値が無ければ通さない("alt" は端の後の戻りの高値を使う。比べる用)。
    通らない抜けは数えず、同じ押しで次の形を探し続ける。
 H2A 本物の肩・試し(AIの案): 試しの谷とネックは左右5本。隣り合う試しの間で、低い方の試しから ATR×1.0 以上戻る。
 H2B (AIの案): 左の試しが、押しの最後の下げの端側3分の1(値段)に入る。
 H3 損切り(所有者の決定 Q6): 三尊は右肩の少し外、二番底は低い方の試しの少し外。run.chosen で切り替える。
 H4 週末: 最初の試しから入る足まで週末をまたがない。週の始まりから入る足で12本以内は入らない。
 RE (AIの案): H1 で数えなかった抜けの後は、その足より後の一番安い所を中心に、同じ13回目の形を新しく探す(同じ押しの中)。
    端を中心にした形だけだと、中くらいの足が向きを変えた後には形がほとんど作れないため。
 H5 帯の端に触れただけ(端が38.2の線から帯の幅の1割以内)は印を付けるだけ(run.chosen の edge_only)。
売りは上下が逆。どの値も判断の足までで決まる。成績なし。

round13: round12 の写し。変えたのは(どれも切り替え):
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
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault("TRIPLE2_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/round17_cache")

import numpy as np
import pandas as pd

import pair as PR
from common import CACHE, DATA, Params, _last_stepped, atr, load_bars, mirror, pivot_flags, push_pivot
from find_scenes import build_index

OUT = HERE.parent / "round17"
X3_K, X2A_SWINGS, X2A_BARS, X2B_WICK, X2C_BACK, X4_N = 2, 2, 20, 2.0, 0.5, 6   # どれも AI の仮定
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
SW = {"F1": False, "F2": False, "F4": False, "G1": False, "H1": False, "H2A": False, "H2B": False, "H4": False, "RE": False,
      "R1": False, "R2": False, "R3": False, "W1": 0, "W2": False,
      "X1": False, "X2b": False, "X3": False}     # F1 は False / "close" / "neck"。G1 は False / 最短の本数(8, 12, 24)
G1_K, G1_GAP, G1_MAX = 3, 6, 136   # 左右3本の谷、2つの谷は6本以上離れる、長くて136本(先生の図 12〜136本)
AWAY = 0.3          # F1: 離れたとする幅(資料 K43 の戻りの深さの下の値を使うのは指示)
SPIKE_BAR = 3.0     # F3: 急な1本(資料 K06 の ATR×3)
EXTEND = (500, 1000, 2000)
MID_K = 3                  # H1: 中くらいの足の山谷は左右3本
H2_K, H2_BOUNCE = 5, 1.0   # H2A
R1_FRAC = 1 / 3
R2_RANGE, R2_BEYOND = 2.0, 1.0
R3_WAIT = np.timedelta64(6, "h")
WEEK_GAP = np.timedelta64(24, "h")   # H4: 足の間が24時間を超えたら週末(AIの仮定)
OPEN_BARS = 12             # H4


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
    df = pd.read_csv(DATA / f"{PR.PAIR}_m1_{year}.csv.gz", usecols=[0, 1, 2, 3, 4])
    df.columns = ["t", "o", "h", "l", "c"]
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
    df = df[(df.t >= P.start) & (df.t < P.end)].sort_values("t").reset_index(drop=True)
    if PR.CUT:
        df = df[df.t < PR.CUT].reset_index(drop=True)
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
    m1 = pd.concat([x for x in (m1_year(y, P) for y in range(int(P.start[:4]), int(P.end[:4]) + 1)) if len(x)])
    b["M1"] = _frame(P, m1.groupby("t", sort=True), "1min")
    pd.to_pickle(b, cache)
    return b


def context(P, bars, ladder, until=None):
    wave, entry, upper, _ = LADDERS[ladder]
    if until is not None:
        bars = {k: v[v.end <= pd.Timestamp(until)].reset_index(drop=True) for k, v in bars.items()}
    # walk の中の名前に合わせて差し替える。H1 と W は索引を作るのに要るだけで、判断には使わない。
    b = {entry: bars[entry], "H4": bars[wave], "D": bars[upper], "H1": bars["H1"], "W": bars["W"], "MID": bars[LADDERS[ladder][3]]}
    lw = low_first(b["H4"], bars["M1"], P.k_h4)[0] if SW["F4"] else frozenset()
    ld = low_first(b["D"], bars["M1"], P.k_htf)[0] if SW["F4"] else frozenset()
    st, ext = push_states(b["H4"], P.k_h4, lw)          # 所有者 M166
    daily = dow_states(b["D"], P.k_htf, ld)[0]
    return b, st, ext, daily


def last_index(flags):
    """位置 i まで(i を含む)で最後に True だった位置。無ければ -1。"""
    out = np.where(flags, np.arange(len(flags)), -1)
    return np.maximum.accumulate(out)


def walk(P, ctx, tf, k, sign, necked, rejected):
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
    piv4lo = np.nonzero(pivot_flags(H4h, H4l, P.k_h4)[1])[0]
    H4o, H4a = h4.o.values, h4.atr.values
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

    def shape13(t, A, s0):
        # A = 形の中心の一番安い足(13回目は端 L)。s0 = この足より後の谷だけを使う(13回目は大きい波の端 e5)
        # G1(買いの向き)。判断の足 t までに確定した左右3本の山谷だけ。戻り値: (首の値, 首の足, 最後の谷, 最初の谷, 形) か None
        K, sl, sh = (H2_K, sl5, sh5) if SW["H2A"] else (G1_K, sl3, sh3)
        if t - K < A:                                            # 一番安い足がまだ谷と言えない
            return None
        if SW["H2A"] and not lo_5[A]:
            return None
        lows = sl[np.searchsorted(sl, s0 + 1):np.searchsorted(sl, t - K, side="right")]
        near = sorted({int(i) for i in lows if l[i] - l[A] <= SAME * a[A]} | {A})
        if near[-1] - near[0] >= G1_GAP:
            p1, p2, form = near[0], near[-1], "double"           # 二番底(3回以上もここ)
        else:
            left = [int(i) for i in lows if i < A and l[i] - l[A] > SAME * a[A]]
            right = [int(i) for i in lows if i > A and l[i] - l[A] > SAME * a[A]]
            if not (left and right) or right[-1] - left[-1] < G1_GAP:
                return None
            p1, p2, form = left[-1], right[-1], "hs"             # 三尊の形: A の直前の谷と、A の後の一番新しい谷
        highs = sh[np.searchsorted(sh, p1 + 1):np.searchsorted(sh, p2)]
        highs = highs[highs <= t - K]
        if not len(highs):
            return None
        nb = int(highs[np.argmax(h[highs])])
        if SW["H2A"]:                                            # 試しと試しの間で、はっきり戻ったか
            tests = [p1, p2] if form == "double" else [p1, A, p2]
            for x, y in zip(tests[:-1], tests[1:]):
                if h[x:y + 1].max() - min(l[x], l[y]) < H2_BOUNCE * a[t]:
                    return None
        if SW["H2B"] and l[p1] - l[L] > (leg_high(e5, t) - l[L]) / 3:
            return None
        if SW["R1"] and h[nb] - l[p2] < R1_FRAC * (h[nb] - l[A]):    # 右肩がネックのすぐそばのこぶ
            rejected.append((side, e5, t, "r1"))
            return None
        return h[nb], nb, p2, p1, form

    mid = LADDERS_BY_WAVE_ENTRY[tf]
    Mr = bars["MID"]
    M = Mr if sign > 0 else mirror(Mr)
    mh, ml, mc = M.h.values, M.l.values, M.c.values
    mt, mend = Mr.t.values, Mr.end.values
    mhi, mlo = pivot_flags(mh, ml, MID_K)
    msh, msl = np.nonzero(mhi)[0], np.nonzero(mlo)[0]
    hi_5, lo_5 = pivot_flags(h, l, H2_K)
    sh5, sl5 = np.nonzero(hi_5)[0], np.nonzero(lo_5)[0]
    wopen = last_index(np.r_[False, np.diff(times) > WEEK_GAP])      # 直近の週の最初の足
    tend = T.end.values

    def mid_turn(t, e5):
        """判断の足 t の終わりまでに閉じた中くらいの足だけを使う。"""
        n = int(np.searchsorted(mend, tend[t], side="right"))        # 閉じた中くらいの足は [0, n)
        mL = int(np.searchsorted(mt, times[L], side="right")) - 1    # 端を含む中くらいの足
        mw = int(np.searchsorted(mt, times[e5], side="right")) - 1   # 大きい波の端を含む中くらいの足
        last_ok = n - 1 - MID_K                                      # 右に3本そろった山谷だけ
        last_of = lambda s_, lo_, hi_: int(s_[x - 1]) if (x := int(np.searchsorted(s_, hi_))) and s_[x - 1] > lo_ else -1
        hh = last_of(msh, mw, min(mL, last_ok + 1))                  # 押しの最後の下げの中の一番新しい高値
        hl = -1
        x = int(np.searchsorted(msl, last_ok, side="right"))
        while x and msl[x - 1] > mL:                                 # 端の後の、端より高い安値の一番新しい物
            x -= 1
            if ml[msl[x]] > l[L]:
                hl = int(msl[x])
                break
        alt = hh
        if alt < 0 and hl >= 0:                                      # "alt": 端の後、切り上げた安値の前の高値
            alt = last_of(msh, mL, min(hl, last_ok + 1))
        ok = lambda j: bool(hl >= 0 and j >= 0 and mc[n - 1] > mh[j])
        return SimpleNamespace(turned=ok(hh), turned_alt=ok(alt), hl=hl, hh=hh, alt=alt, mL=mL, n=n)

    def leg_high(e5, t):
        """H2B: 押しの最後の下げの始まり(中くらいの足の高値)。無ければ大きい波の端。"""
        m = mid_turn(t, e5)
        return mh[m.hh] if m.hh >= 0 else h[e5]

    mlo2 = np.nonzero(pivot_flags(mh, ml, X3_K)[1])[0]

    def x3_ok(t):
        """X3: 端を含む中くらいの足より後の、確定した(右に2本)安値で、端より高い物があるか。"""
        n = int(np.searchsorted(mend, tend[t], side="right"))
        mL = int(np.searchsorted(mt, times[L], side="right")) - 1
        x = mlo2[(mlo2 > mL) & (mlo2 <= n - 1 - X3_K)]
        return bool((ml[x] > l[L]).any())

    def old_visits(e5, t, start, end):
        """X2c: 帯に入って、その底から波の端まで半分以上戻った(終値)回数。"""
        lv, cnt, inside, low = end - .382 * (end - start), 0, False, 0.0
        for x in range(e5 + 1, t + 1):
            if not inside:
                if l[x] <= lv:
                    inside, low = True, l[x]
            elif c[x] >= low + X2C_BACK * (end - low):
                cnt, inside = cnt + 1, False
            else:
                low = min(low, l[x])
        return cnt

    def weekend_bad(p1, t):
        w = int(wopen[t])
        return w >= 0 and (p1 < w or t - w < OPEN_BARS)

    events, waves, pulls = [], {}, {}
    key, L, brk, origin = None, -1, None, None
    te = -1                                                  # W1: 早すぎて数えなかった一番新しい抜けの足
    for t in range(1, len(d)):
        j, jd = ix["H4"][t], ix["D"][t]
        if j < 0 or jd < 0 or not np.isfinite(a[t]) or held[j] < 0:
            key, brk = None, None
            continue
        e4 = int(held[j])
        i0, window = start_index(H4l, e4, P.lookback, SW["F2"])
        start, end, e5 = H4l[i0], H4h[e4], int(hi5[e4])
        x1_used = x2b_used = False
        if SW["X1"] and i0 < j:                              # X1: 始まりの次の足から今までの本当の端
            m1_ = i0 + 1 + int(np.argmax(H4h[i0 + 1:j + 1]))
            if H4h[m1_] > end:
                e4, e5, end, x1_used = m1_, int(hi5[m1_]), H4h[m1_], True
        s = last5[j] + 1                                     # できかけの4時間足が端を越えたら端を更新
        if s <= t and h[s:t + 1].max() > end:
            e5 = s + int(np.argmax(h[s:t + 1]))
            end, e4 = h[e5], j + 1
        if SW["X2b"]:                                        # X2b: 端の足の長いひげは実体の端にする
            if e4 <= j:
                body, av = max(H4o[e4], H4c[e4]), H4a[max(e4 - 1, 0)]
            else:                                            # できかけの波の足(判断の足まで)
                body, av = max(o[s], c[t]), H4a[j]
            if end - body > X2B_WICK * av:
                end, x2b_used = body, True
        if end <= start or e5 >= t:
            key, brk = None, None
            continue
        newkey = (i0, e5)
        if newkey != key:
            key, L, brk, origin = newkey, e5 + 1 + int(np.argmin(l[e5 + 1:t + 1])), None, None
            te = -1
        elif l[t] < l[L]:
            L, brk, origin = t, None, None
            te = -1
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
            rv = lambda x: round(float(sign * x), PR.DEC)
            rr = lambda x: round(float((x - entry) / (entry - stop)), 3)
            big = lambda x: bool(h[x] - l[x] >= SPIKE_BAR * a[x - 1])     # 1本前の ATR(AI の仮定)
            m = brk["m"] if brk else t
            p2 = brk.get("q", -1) if brk else -1
            # H3: 三尊は右肩、二番底は試しの中で一番低い所(=端)の少し外
            an = brk.get("anchor", L) if brk else L
            stop3 = (l[p2] if form == "hs" else l[an]) - STOP * a[t]
            conf = j - P.k_h4
            swings = int(((piv4 > i0) & (piv4 < e4) & (piv4 <= conf)).sum() + ((piv4lo > i0) & (piv4lo < e4) & (piv4lo <= conf)).sum())
            wbars = int(e4 - i0 + 1)
            wild = [x for x in range(max(t - X4_N, 1), t) if h[x] - l[x] >= SPIKE_BAR * a[x - 1]]
            stop4 = min([stop3] + [l[x] - STOP * a[t] for x in wild])
            second = bool(np.any(cm[nb + 1:m] >= neck))              # この抜け(m)より前に、もう抜けていた
            mm = mid_turn(t, e5)
            mpx = lambda j, x: rv(x[j]) if j >= 0 else np.nan
            mtm = lambda j: str(pd.Timestamp(mt[j])) if j >= 0 else ""
            events.append(dict(
                x1_used=x1_used, x2b_used=x2b_used, wave_swings=swings, wave_bars=wbars,
                x2a_ok=bool(swings >= X2A_SWINGS or wbars >= X2A_BARS), old_visits=old_visits(e5, t, start, end),
                x3_ok=x3_ok(t), wild_bars=len(wild), stop4=rv(stop4), second_break=second,
                stop3=rv(stop3), anchor_i=an, mid=mid, mid_turned=mm.turned, mid_turned_alt=mm.turned_alt,
                mid_high_time=mtm(mm.hh), mid_high=mpx(mm.hh, mh), mid_alt_time=mtm(mm.alt), mid_alt=mpx(mm.alt, mh),
                mid_hl_time=mtm(mm.hl), mid_hl=mpx(mm.hl, ml), mid_ext_time=mtm(mm.mL),
                weekend_bad=bool(t1 >= 0 and weekend_bad(t1, t)),
                tf=tf, k=k, side=side, kind=kind, i=t, time=str(pd.Timestamp(T.end.values[t])),
                retrace=round(float(ret), 4), daily_bad=bool(daily_bad), gap_bad=bool(adj[pts].any()),
                after_gap=bool(gap[t]), wave_start_h4=i0, wave_end_h4=e4, end_i=e5, low_i=L,
                neck_i=nb, low2_i=q, below_neck=bool(c[t] <= neck), shape=shape, wave_start=rv(start), wave_end=rv(end), low=rv(l[L]),
                neck=rv(neck), entry=rv(entry), stop=rv(stop), g1=rv(end), g2=rv(g2), g2src=g2src,
                rr1=rr(end), rr2=rr(g2), stop_pips=round(float((entry - stop) * PR.SCALE), 1),
                hours=round(float((T.end.values[t] - times[L]) / np.timedelta64(1, "h")), 2),
                h4_j=int(j), d_j=int(jd), brk_i=m, sp_low=big(L), sp_brk=big(m), sp_entry=big(t), window=window,
                start_edge=bool(i0 == max(0, e4 - window + 1) and e4 - window + 1 > 0),
                start_near_edge=bool(i0 - max(0, e4 - window + 1) < 10 and e4 - window + 1 > 0),
                one_bar=round(one_bar, 4), same_bar=bool(i0 >= e4), low_range_atr=round(float((h[L] - l[L]) / a[L - 1]), 3),
                form=form, test1_i=t1, span=int((brk["m"] if brk else t) - t1) if t1 >= 0 else -1,
                right_i=p2 if form == "hs" or p2 >= 0 else -1,
                right_gap_frac=round(float((neck - l[p2]) / (neck - l[an])), 4) if p2 >= 0 else np.nan,
                beyond_atr=round(float((entry - neck) / a[t - 1]), 4),
                brkbar_atr=round(float((h[m] - l[m]) / a[m - 1]), 4),
                brk_beyond_atr=round(float((c[m] - neck) / a[m - 1]), 4),
                brk_hours_after_open=(round(float((tend[m] - times[wopen[m]]) / np.timedelta64(1, "h")), 3) if wopen[m] >= 0 else np.nan),
                entry_hours_after_open=(round(float((tend[t] - times[wopen[t]]) / np.timedelta64(1, "h")), 3) if wopen[t] >= 0 else np.nan)))

        fired = False
        if SW["G1"] and (brk is None or brk.get("early")):
            cands = [(L, e5)]
            if SW["RE"] and origin is not None and origin < t:
                A = origin + 1 + int(np.argmin(l[origin + 1:t + 1]))
                if A != L:
                    cands.append((A, origin))
            for A, s0 in cands:
                found = shape13(t, A, s0)
                if found is None:
                    continue
                neck, nb, q, p1, form = found
                necked.add((side, e5))
                if not (c[t] >= neck + BRK * a[t] and SW["G1"] <= t - p1 <= G1_MAX):
                    continue
                j0 = nb + 1
                if te >= nb:                                             # W1: 早い抜けの後は、一度内側に戻ってからの抜け
                    back = np.nonzero(c[te + 1:t] <= neck)[0]
                    if not len(back):
                        continue
                    j0 = te + 1 + int(back[0])
                if np.nanmax(np.r_[cm[j0:t], -np.inf]) >= neck:          # 首の後にもう抜けていた(最初の抜けではない)
                    continue
                if SW["H1"]:
                    mm = mid_turn(t, e5)
                    if not (mm.turned_alt if SW["H1"] == "alt" else mm.turned):
                        rejected.append((side, e5, t, "nohigh" if mm.hh < 0 else "nohl" if mm.hl < 0 else "nobreak"))
                        origin = t                                  # この抜けは数えず、次の形を探し続ける
                        break
                if SW["H4"] and weekend_bad(p1, t):
                    continue
                if SW["R3"] and wopen[t] >= 0 and tend[t] - times[wopen[t]] <= R3_WAIT:
                    rejected.append((side, e5, t, "r3"))
                    continue
                brk = dict(m=t, neck=neck, nb=nb, q=q, p1=p1, form=form, anchor=A, n=0, on=False, done=False, late=False, away=not SW["F1"])
                big_bar = h[t] - l[t] > R2_RANGE * a[t - 1]
                far = c[t] - neck > R2_BEYOND * a[t - 1]
                if SW["R2"] and (big_bar or far):
                    rejected.append((side, e5, t, "r2_both" if big_bar and far else "r2_range" if big_bar else "r2_far"))
                elif SW["W1"] and t - L < SW["W1"]:
                    rejected.append((side, e5, t, "w1"))
                    brk["early"], te = True, t
                elif SW["X3"] and not x3_ok(t):
                    rejected.append((side, e5, t, "x3"))
                    brk["early"], te = True, t
                else:
                    record("A", neck, nb, q)
                fired = True
                break
        if fired:
            continue
        if brk is None and SW["G1"]:
            continue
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
                if brk.get("early"):
                    brk = None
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
                if brk.get("early"):
                    brk = None
            elif brk["n"] and c[t] > h[t - 1] and (not NEED_NECK or c[t] > neck):
                if SW["H4"] and weekend_bad(brk["p1"], t):
                    continue
                if SW["W2"] and c[t] - neck > a[t - 1]:
                    rejected.append((side, e5, t, "w2"))
                    continue
                if SW["W1"] and t - L < SW["W1"]:
                    rejected.append((side, e5, t, "w1"))
                    brk["early"], te = True, max(te, brk["m"])
                    continue
                if SW["X3"] and not x3_ok(t):
                    rejected.append((side, e5, t, "x3"))
                    brk["early"], te = True, max(te, brk["m"])
                    continue
                brk["done"] = True
                record("B", neck, brk["nb"], brk["q"])
    return events, waves, pulls


LADDERS_BY_WAVE_ENTRY = {v[1]: v[3] for k, v in LADDERS.items() if k in ("L0", "L1", "L3")}   # 入る足 -> 中くらいの足


def run(P, ctx, tf, k, necked=None, rejected=None):
    ev, waves, pulls = [], {}, {}
    necked = set() if necked is None else necked      # ネックが分かった押し(段ごとの数の表に使う)
    rejected = [] if rejected is None else rejected   # H1 で数えなかった抜け
    for sign in (1, -1):
        e, w, p = walk(P, ctx, tf, k, sign, necked, rejected)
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
