"""round11: round10 の写し + 資料の決まりを1つずつ足す切り替え(SW)。決まりの定義は CORE.csv と code_round7。
切り替えを全部 False にすると round10 と同じ。利確や損切りに届いたかは計算しない。成績なし。

(以下 round10 の説明) round9 の写し。変えたのは足を差し替えられるようにしたことだけ(細かい版)。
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
os.environ.setdefault("TRIPLE2_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/round11_cache")

import numpy as np
import pandas as pd

from common import CACHE, DATA, Params, atr, dow_states, load_bars, mirror, pivot_flags, push_pivot, push_states
from find_scenes import Side, Walker, build_index, held_end

OUT = HERE.parent / "round11"
# 段: (波を見る足, 入る足, 上の足, 絵の中くらいの足)
LADDERS = {"L0": ("H4", "M15", "D", "H1"), "L1": ("H1", "M5", "H4", "M15"), "L2": ("H1", "M1", "H4", "M15"),
           "L3": ("M15", "M1", "H1", "M5"), "L4": ("M30", "M5", "H4", "M15"),
           "L0m5": ("H4", "M5", "D", "H1")}                  # 決まり(a): 4時間足の波を5分足で入る
ZONES = {"Z1": (0.50, 0.618), "Z2": (0.382, 0.618), "Z3": (0.382, 0.786)}
FLIP = {"up": "down", "down": "up", "range": "range", "unknown": "unknown"}
BRK = 0.3        # 首を抜けた幅(資料 K28)
NEAR = 0.3       # 首へ戻ったとする近さ(今回の指示)
SAME = 0.5       # 二番底が「同じ高さ」(名前を付けるだけ。資料 K34)
STOP = 0.5       # 損切り(所有者 M164)
WAIT, TOUCH = 24, 2
NEED_NECK = True    # 戻ってからの足は首の外で閉じることも要る(9回目)
NECK = "new"        # "new" = 9回目の首 / "old" = 8回目の首(比べる用)
# round11: 入り方そのものが変わる切り替え(残りの決まりは印を付けて gates.py でふるう)
SW = dict(pattern=False,      # (b) 型(ダブル・トリプル・三尊)のネックを抜ける。型の作り方は code_round7
          pattern_low=False,  # (b') (b)のうえ、型が戻りの一番端を含むものだけ
          next_bar=False,     # (e) 抜けた次の足で入る
          depth=False,        # (j) 戻ってからの深さ ATR 0.3〜1.0
          candle_b=False)     # (f) の「戻ってから」側: ピンバー・包み足・実体ATR1.0以上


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
    st, _, ext, _ = push_states(b["H4"], P.k_h4)          # 所有者 M166
    daily = dow_states(b["D"], P.k_htf)[0]
    # round11: 型・転換の線・上の足の壁・足の形は code_round7 の関数をそのまま使う(印を付ける用)
    real = {"M5": bars[entry], "H1": bars["H1"], "H4": bars[wave], "D": bars["D"], "W": bars["W"]}
    states = {tf: dow_states(real[tf], P.k_htf) for tf in ("H1", "D", "W")}
    states["H4"] = push_states(real["H4"], P.k_h4)[:2]
    sides = {s: Side(real, s, P, states) for s in (1, -1)}
    ixr = build_index(real)
    return b, st, ext, daily, sides, ixr


def last_index(flags):
    """位置 i まで(i を含む)で最後に True だった位置。無ければ -1。"""
    out = np.where(flags, np.arange(len(flags)), -1)
    return np.maximum.accumulate(out)


def walk(P, ctx, tf, k, sign, necked):
    bars, st4, ext, daily, sides, ixr = ctx
    R = sides[sign]
    wk = Walker(R, ixr, None, None, None)                    # make_pattern / neck / candle を借りる
    tf_min = {"M1": 1, "M5": 5, "M15": 15}[tf]
    nbar = max(1, P.crisis_min // tf_min)
    seq, pend = [], None                                     # 型を作る山谷の並びと、まだ抜けていない型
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
    bul = pivot_flags(h, l, P.bu_k)[1]
    pivh, pivl = pivot_flags(h, l, k)
    lasth, lastl = last_index(pivh), last_index(pivl)
    piv4 = np.nonzero(pivot_flags(H4h, H4l, P.k_h4)[0])[0]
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

    events, waves, pulls = [], {}, {}
    key, L, brk = None, -1, None
    for t in range(len(d)):
        new_low = False
        qq = t - k
        if qq >= 0:
            if pivh[qq]:
                push_pivot(seq, "H", qq, h[qq])
            if pivl[qq]:
                new_low = push_pivot(seq, "L", qq, l[qq])
            if len(seq) > 40:
                del seq[:-20]
        if t < 1:
            continue
        j, jd = ix["H4"][t], ix["D"][t]
        if j < 0 or jd < 0 or not np.isfinite(a[t]) or held[j] < 0:
            key, brk = None, None
            continue
        e4 = int(held[j])
        first4 = max(0, e4 - P.lookback + 1)
        i0 = first4 + int(np.argmin(H4l[first4:e4 + 1]))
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
            pend = None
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
            pts = [L, nb] + ([q] if q >= 0 else [])
            rv = lambda x: round(float(sign * x), 3)
            rr = lambda x: round(float((x - entry) / (entry - stop)), 3)
            # --- round11: 決まりの印(どれも足 t までの値)
            m = brk["m"] if brk else t
            body, upw = abs(c[t] - o[t]), h[t] - max(o[t], c[t])
            conf = bool(c[t] > o[t] and body >= P.conf_atr * a[t] and not upw > body)          # K42 N08
            bl = [i for i in range(max(0, m - 120), m - P.bu_k + 1) if bul[i]][-2:]
            buildup = bool(len(bl) == 2 and l[bl[1]] > l[bl[0]])                                # K27 N09
            wdist, _, wlabel = R.walls(int(ixr["D"][t]), int(ixr["W"][t]), entry)               # K10
            wall = bool(wdist <= P.wall_atr * a[t])
            a0 = max(t - nbar + 1, 0)
            crisis = bool((h[a0:t + 1] - l[a0:t + 1] >= P.crisis_atr * a[a0:t + 1]).any())      # K06
            zs = R.flip_zones(int(j))                                                           # K36
            on = lambda tol: any(z["hi"] + tol >= l[L] and z["lo"] - tol <= entry for z in zs)  # 戻りの端〜入る値段
            at = lambda tol: any(z["lo"] - tol <= entry <= z["hi"] + tol for z in zs)           # 入る値段だけ
            events.append(dict(
                conf=conf, buildup=buildup, wall=wall, wall_label=wlabel if wall else "", crisis=crisis,
                flip05=on(.5 * a[t]), flip10=on(1.0 * a[t]), flip05_at=at(.5 * a[t]), flip10_at=at(1.0 * a[t]),
                flip20p=at(0.20), flip20r=on(0.20), ban158=bool(sign > 0 and c[t] > P.interv),
                tf=tf, k=k, side=side, kind=kind, i=t, time=str(pd.Timestamp(T.end.values[t])),
                retrace=round(float(ret), 4), daily_bad=bool(daily_bad), gap_bad=bool(adj[pts].any()),
                after_gap=bool(gap[t]), wave_start_h4=i0, wave_end_h4=e4, end_i=e5, low_i=L,
                neck_i=nb, low2_i=q, below_neck=bool(c[t] <= neck), shape=shape, wave_start=rv(start), wave_end=rv(end), low=rv(l[L]),
                neck=rv(neck), entry=rv(entry), stop=rv(stop), g1=rv(end), g2=rv(g2), g2src=g2src,
                rr1=rr(end), rr2=rr(g2), stop_pips=round(float((entry - stop) * 100), 1),
                hours=round(float((T.end.values[t] - times[L]) / np.timedelta64(1, "h")), 2),
                h4_j=int(j), d_j=int(jd), brk_i=brk["m"] if brk else t))

        if brk is None and (SW["pattern"] or SW["pattern_low"]):
            # round7 と同じ流れ: 新しい谷が確定した時に型を作る。型の谷を割ったら捨てる
            if new_low:
                pat = wk.make_pattern(seq, t, a[t], e5 + 1)
                if pat is not None and SW["pattern_low"] and pat["low"] != l[L]:
                    pat = None
                if pat is not None:
                    pend = pat
                    last = pat["pts"][-1]
                    if l[last + 1:t + 1].min(initial=np.inf) < pat["low"]:
                        pend = None
                    elif any(c[x] >= wk.neck(pat, x) + BRK * a[x] for x in range(last + 1, t)):
                        pend = None                                   # 確定の前に抜けていた型は捨てる
            if pend is not None and l[t] < pend["low"]:
                pend = None
            if pend is not None and t > pend["pts"][-1] and c[t] >= wk.neck(pend, t) + BRK * a[t]:
                neck = wk.neck(pend, t)
                nb = int(pend["necks"][-1])
                q = int(pend["pts"][-1])
                necked.add((side, e5))
                brk = dict(m=t, neck=neck, nb=nb, q=q, n=0, on=False, done=False, late=False, pat=pend)
                pend = None
                if not SW["next_bar"]:
                    record("A", neck, nb, q)
        elif brk is None:
            found = old_neck(t) if NECK == "old" else new_neck(t)
            if found is None:
                continue
            neck, nb, q = found
            necked.add((side, e5))
            if c[t] >= neck + BRK * a[t]:
                late = t - 1 > L and np.nanmax(cm[L + 1:t]) >= neck    # 首が分かる前に抜けていた
                brk = dict(m=t, neck=neck, nb=nb, q=q, n=0, on=False, done=False, late=bool(late))
                if late or not SW["next_bar"]:
                    record("late" if late else "A", neck, nb, q)     # late は数えるだけ(場面にしない)
        elif not brk["done"] and not brk["late"]:
            if t - brk["m"] > WAIT:
                brk["done"] = True
                continue
            neck = wk.neck(brk["pat"], t) if "pat" in brk else brk["neck"]
            if SW["next_bar"] and t == brk["m"] + 1:                  # (e) K28: 次の足も同じ向きなら入る
                if c[t] > o[t] and c[t] > c[brk["m"]]:
                    record("A", neck, brk["nb"], brk["q"])
                else:
                    brk["done"] = True                                # 続かない抜けはだまし(戻りも待たない)
                    continue
            if l[t] <= neck + NEAR * a[t]:
                if not brk["on"]:
                    brk["n"] += 1
                    brk["on"] = True
                    brk["from"] = t
            else:
                brk["on"] = False
            if brk["n"] > TOUCH:
                brk["done"] = True
            elif brk["n"] and c[t] > h[t - 1] and (not NEED_NECK or c[t] > neck) and not (SW["next_bar"] and t == brk["m"] + 1):
                if SW["depth"]:                                       # (j) K43
                    low_i = brk["from"] + int(np.argmin(l[brk["from"]:t + 1]))
                    depth = h[brk["m"]:low_i + 1].max() - l[low_i]
                    if not P.dep_lo * a[t] <= depth <= P.dep_hi * a[t]:
                        continue
                if SW["candle_b"]:                                    # (f) K41
                    cd = wk.candle(t)
                    if not (cd["pin"] or cd["engulf"] or cd["mid"]):
                        continue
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
