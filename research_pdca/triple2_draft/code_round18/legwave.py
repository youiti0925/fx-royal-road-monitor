"""round18: 波を「今の流れの一番新しい1本の足(脚)」にする。入る形は round17 の finder.walk の写し(波に関係ない部分はそのまま)。
どの値も判断の足までで決まる。利確・損切りに届いたかは計算しない。成績なし。

脚(買いの向き。売りは上下が逆):
 - 波の時間足で左右 S 本の山谷(S 本後に分かる)を交互に並べる(ジグザグ)。
 - 上げの流れ = 確定した直近2つの山が切り上がり、直近2つの谷が切り上がる。
 - 脚の始まり = 確定した谷のうち「その後の高値が、その谷の前の山を越えた」一番新しい物(読み "new"。AIの読み)。
   読み "lit" = 単に確定した一番新しい谷(指示の文のとおり。比べる用)。
 - 脚の終わり = 始まりより後の一番高い足(入る足の判断の足まで。高値を更新すれば動く)。
 - 始まりを終値(入る足)で割ったら、その脚は終わり。
 - 脚の高さ >= 波の足の ATR×3。押しの端が 38.2〜61.8%(別に 38.2〜78.6%)。一段上の足が同じ決め方で逆向きでない。
"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code_round17"))
sys.path.insert(0, str(HERE.parent / "code_round7"))
SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad"
os.environ.setdefault("TRIPLE2_CACHE", SCRATCH + "/round18_cache")

import numpy as np
import pandas as pd

import finder as F
from common import mirror, pivot_flags, push_pivot

OUT = HERE.parent / "round18"
# 段: (波の足, 入る足, 上の足, 中くらいの足)
LADDERS = {"S1": ("H1", "M5", "H4", "M15"), "S2": ("M30", "M5", "H4", "M15"), "S3": ("M15", "M1", "H1", "M5"),
           "S4": ("H1", "M1", "H4", "M15"), "B0": ("H4", "M15", "D", "H1")}
ZONES = {"base": (0.382, 0.618), "wide": (0.382, 0.786)}
TALL = 3.0                                    # 脚の高さ >= 波の足の ATR×3(指示。AIの案)
BRK, SAME, STOP = 0.3, 0.5, 0.5               # round17 と同じ
NEAR, WAIT, TOUCH, AWAY = 0.3, 24, 2, 0.3
G1, G1_K, G1_GAP, G1_MAX, MID_K, X3_K = 12, 3, 6, 136, 3, 2
R1_FRAC, R2_RANGE, R2_BEYOND = 1 / 3, 2.0, 1.0
R3_WAIT, WEEK_GAP = np.timedelta64(6, "h"), np.timedelta64(24, "h")
W1 = 27                                       # 押しの端から入る足まで 27 本以上
STAGES = ("legs", "tall", "trend", "zone", "shape", "entry")


def zigzag(d, S, lowfirst):
    """足ごとの、その足の確定の時点で分かるジグザグ(最後の12個)。"""
    h, l = d.h.values, d.l.values
    hi, lo = pivot_flags(h, l, S)
    seq, snaps, snap = [], [], ()
    for i in range(len(d)):
        j, changed = i - S, False
        if j >= 0:
            todo = [("H", hi, h), ("L", lo, l)]
            if j in lowfirst:
                todo.reverse()
            for kind, flag, price in todo:
                if flag[j]:
                    changed |= push_pivot(seq, kind, j, price[j])
        if changed:
            snap = tuple(seq[-12:])
        snaps.append(snap)
    return snaps


def trend_of(snap):
    highs = [p[2] for p in snap if p[0] == "H"][-2:]
    lows = [p[2] for p in snap if p[0] == "L"][-2:]
    if len(highs) < 2 or len(lows) < 2:
        return 0
    if highs[1] > highs[0] and lows[1] > lows[0]:
        return 1
    if highs[1] < highs[0] and lows[1] < lows[0]:
        return -1
    return 0


def mirror_snap(snap):
    return tuple(("L" if k == "H" else "H", i, -p) for k, i, p in snap)


def context(P, bars, ladder, S):
    wave, entry, upper, mid = LADDERS[ladder]
    lw = F.low_first(bars[wave], bars["M1"], S)[0]
    lu = F.low_first(bars[upper], bars["M1"], S)[0]
    return SimpleNamespace(W=bars[wave], E=bars[entry], U=bars[upper], M=bars[mid],
                           zw=zigzag(bars[wave], S, lw), zu=zigzag(bars[upper], S, lu))


def walk(C, sign, reading, stages):
    Wb = C.W if sign > 0 else mirror(C.W)
    T = C.E
    d = T if sign > 0 else mirror(T)
    o, h, l, c, a = (d[x].values for x in ("o", "h", "l", "c", "atr"))
    wh, wl, wa = Wb.h.values, Wb.l.values, Wb.atr.values
    wt, wend = C.W.t.values, C.W.end.values
    zw = C.zw if sign > 0 else [mirror_snap(s) for s in C.zw]
    wtrend = [sign * trend_of(s) for s in C.zw]          # 1 = 入る向きの流れ
    utrend = [sign * trend_of(s) for s in C.zu]          # -1 = 逆向き
    times, tend = T.t.values, T.end.values
    jw = np.searchsorted(wend, tend, side="right") - 1
    ju = np.searchsorted(C.U.end.values, tend, side="right") - 1
    gap = np.r_[False, np.diff(times) > np.timedelta64(3, "h")]
    adj = gap | np.r_[gap[1:], False]
    cm = c - BRK * a
    hi3, lo3 = pivot_flags(h, l, G1_K)
    sh3, sl3 = np.nonzero(hi3)[0], np.nonzero(lo3)[0]
    wopen = F.last_index(np.r_[False, np.diff(times) > WEEK_GAP])
    M = C.M if sign > 0 else mirror(C.M)
    mh, ml, mc = M.h.values, M.l.values, M.c.values
    mt, mend = C.M.t.values, C.M.end.values
    mhi, mlo = pivot_flags(mh, ml, MID_K)
    msh, msl = np.nonzero(mhi)[0], np.nonzero(mlo)[0]
    mlo2 = np.nonzero(pivot_flags(mh, ml, X3_K)[1])[0]
    side = "long" if sign > 0 else "short"

    L = e5 = i0 = -1

    def shape13(t):
        A, s0, K = L, e5, G1_K
        if t - K < A:
            return None
        lows = sl3[np.searchsorted(sl3, s0 + 1):np.searchsorted(sl3, t - K, side="right")]
        near = sorted({int(i) for i in lows if l[i] - l[A] <= SAME * a[A]} | {A})
        if near[-1] - near[0] >= G1_GAP:
            p1, p2, form = near[0], near[-1], "double"
        else:
            left = [int(i) for i in lows if i < A and l[i] - l[A] > SAME * a[A]]
            right = [int(i) for i in lows if i > A and l[i] - l[A] > SAME * a[A]]
            if not (left and right) or right[-1] - left[-1] < G1_GAP:
                return None
            p1, p2, form = left[-1], right[-1], "hs"
        highs = sh3[np.searchsorted(sh3, p1 + 1):np.searchsorted(sh3, p2)]
        highs = highs[highs <= t - K]
        if not len(highs):
            return None
        nb = int(highs[np.argmax(h[highs])])
        m = mid_turn(t)                                                   # H2B: 左の試しは最後の下げの端側3分の1
        top = mh[m.hh] if m.hh >= 0 else h[e5]
        if l[p1] - l[L] > (top - l[L]) / 3:
            return None
        if h[nb] - l[p2] < R1_FRAC * (h[nb] - l[A]):                      # R1
            return None
        return h[nb], nb, p2, p1, form

    def mid_turn(t):
        n = int(np.searchsorted(mend, tend[t], side="right"))
        mL = int(np.searchsorted(mt, times[L], side="right")) - 1
        mw = int(np.searchsorted(mt, times[e5], side="right")) - 1
        last_ok = n - 1 - MID_K
        x = int(np.searchsorted(msh, min(mL, last_ok + 1)))
        hh = int(msh[x - 1]) if x and msh[x - 1] > mw else -1
        hl = -1
        x = int(np.searchsorted(msl, last_ok, side="right"))
        while x and msl[x - 1] > mL:
            x -= 1
            if ml[msl[x]] > l[L]:
                hl = int(msl[x])
                break
        return SimpleNamespace(turned=bool(hl >= 0 and hh >= 0 and mc[n - 1] > mh[hh]), hh=hh)

    def x3_ok(t):
        n = int(np.searchsorted(mend, tend[t], side="right"))
        mL = int(np.searchsorted(mt, times[L], side="right")) - 1
        x = mlo2[(mlo2 > mL) & (mlo2 <= n - 1 - X3_K)]
        return bool((ml[x] > l[L]).any())

    events = []
    prevj, partial, cands = -1, -np.inf, []
    start_p, dead = -1, False
    brk, te = None, -1
    for t in range(1, len(d)):
        j = int(jw[t])
        if j != prevj:
            prevj = j
            s = int(np.searchsorted(times, wend[j])) if j >= 0 else 0
            partial = h[s:t + 1].max() if j >= 0 and s <= t else -np.inf
            cands = []
            if j >= 0:
                lows = [p[1] for p in zw[j] if p[0] == "L"]
                for x in range(len(lows) - 1, 0, -1):                     # 新しい順
                    p, q = lows[x], lows[x - 1]
                    peak = wh[q + 1:p].max() if p > q + 1 else wh[q]
                    cands.append((p, peak, wh[p + 1:j + 1].max() if p < j else -np.inf))
        else:
            partial = max(partial, h[t])
        p = -1
        for pc, peak, after in cands:
            if reading == "lit" or max(after, partial) > peak:
                p = pc
                break
        if j < 0 or p < 0 or not np.isfinite(a[t]) or not np.isfinite(wa[j]):
            start_p, e5, brk = -1, -1, None
            continue
        if p != start_p:                                                  # 脚が替わった
            start_p, brk, te = p, None, -1
            x0, x1 = np.searchsorted(times, wt[p]), np.searchsorted(times, wend[p])
            i0 = int(x0 + np.argmin(l[x0:x1]))
            if i0 >= t:
                start_p, e5 = -1, -1
                continue
            e5 = i0 + 1 + int(np.argmax(h[i0 + 1:t + 1]))
            dead = bool((c[i0 + 1:t + 1] < wl[p]).any())
            L = e5 + 1 + int(np.argmin(l[e5 + 1:t + 1])) if e5 < t else -1
        else:
            if c[t] < wl[p]:
                dead = True
            if h[t] > h[e5]:
                e5, L, brk, te = t, -1, None, -1
            elif L < 0 or l[t] < l[L]:
                L, brk, te = t, None, -1
        if dead:
            brk = None
            continue
        start, end = wl[p], h[e5]
        if end <= start:
            continue
        key = (side, int(p))
        tall = bool(end - start >= TALL * wa[j])
        trend = bool(wtrend[j] == 1 and ju[t] >= 0 and utrend[ju[t]] != -1)
        ret = (end - l[L]) / (end - start) if L >= 0 else np.nan
        inz = {z: bool(L >= 0 and lo_ <= ret <= hi_) for z, (lo_, hi_) in ZONES.items()}

        def reach(stage, z):
            stages.setdefault((z, stage, key), tend[t])

        for z in ZONES:
            reach("legs", z)
            if tall:
                reach("tall", z)
                if trend:
                    reach("trend", z)
                    if inz[z]:
                        reach("zone", z)
        if not inz["wide"] or t <= L:
            continue

        def record(kind, neck, nb, q):
            entry, stop13 = c[t], l[L] - STOP * a[t]
            form, p1, p2, an = brk["form"], brk["p1"], brk["q"], brk["anchor"]
            stop = (l[p2] if form == "hs" else l[an]) - STOP * a[t]
            m = brk["m"]
            gb = bool(adj[[L, nb, q, p1]].any())
            rv = lambda x: round(float(sign * x), 3)
            events.append(dict(
                side=side, kind=kind, i=t, time=str(pd.Timestamp(tend[t])), start_p=int(p), start_i=i0, end_i=int(e5), low_i=int(L),
                neck_i=int(nb), low2_i=int(q), test1_i=int(p1), form=form, span=int(m - p1), j=j, retrace=round(float(ret), 4),
                tall=tall, trend=trend, gap_bad=gb, leg_atr=round(float((end - start) / wa[j]), 2),
                leg_pips=round(float((end - start) * 100), 1), wave_start=rv(start), wave_end=rv(end), low=rv(l[L]), neck=rv(neck),
                entry=rv(entry), stop=rv(stop), g1=rv(end), rr1=round(float((end - entry) / (entry - stop)), 3),
                stop_pips=round(float((entry - stop) * 100), 1), target_pips=round(float((end - entry) * 100), 1),
                hours=round(float((tend[t] - times[L]) / np.timedelta64(1, "h")), 2),
                second_break=bool(np.any(cm[nb + 1:m] >= neck)), x3_ok=x3_ok(t), mid_turned=mid_turn(t).turned,
                leg_wave_bars=int(np.searchsorted(wt, times[e5], side="right") - 1 - p)))

        def shaped():
            for z in ZONES:
                if tall and trend and inz[z]:
                    reach("shape", z)

        if brk is None or brk.get("early"):
            found = shape13(t)
            if found is not None:
                neck, nb, q, p1, form = found
                shaped()
                if c[t] >= neck + BRK * a[t] and G1 <= t - p1 <= G1_MAX:
                    j0, ok = nb + 1, True
                    if te >= nb:
                        back = np.nonzero(c[te + 1:t] <= neck)[0]
                        ok = bool(len(back))
                        if ok:
                            j0 = te + 1 + int(back[0])
                    if ok and not np.nanmax(np.r_[cm[j0:t], -np.inf]) >= neck:
                        if not (wopen[t] >= 0 and tend[t] - times[wopen[t]] <= R3_WAIT):      # R3
                            brk = dict(m=t, neck=neck, nb=nb, q=q, p1=p1, form=form, anchor=L, n=0, on=False, done=False,
                                       away=False)
                            if h[t] - l[t] > R2_RANGE * a[t - 1] or c[t] - neck > R2_BEYOND * a[t - 1]:
                                pass                                      # R2: 抜けてすぐは使わず、戻りを待つ
                            elif t - L < W1:
                                brk["early"], te = True, t
                            else:
                                record("A", neck, nb, q)
                            continue
        if brk is None:
            continue
        if not brk["done"]:
            if t - brk["m"] > WAIT:
                brk["done"] = True
                if brk.get("early"):
                    brk = None
                continue
            neck = brk["neck"]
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
                if brk.get("early"):
                    brk = None
            elif brk["n"] and c[t] > h[t - 1] and c[t] > neck:
                if c[t] - neck > a[t - 1]:                                # W2
                    continue
                if t - L < W1:
                    brk["early"], te = True, max(te, brk["m"])
                    continue
                brk["done"] = True
                record("B", neck, brk["nb"], brk["q"])
    return events


def run(P, bars, ladder, S, reading="new"):
    C = context(P, bars, ladder, S)
    ev, stages = [], {}
    for sign in (1, -1):
        ev += walk(C, sign, reading, stages)
    df = pd.DataFrame(ev)
    if len(df):
        df = df.sort_values(["i", "side", "kind"]).reset_index(drop=True)
    return df, stages


def chosen(ev, zone="base", x3=False):
    """帯・高さ・流れ・週末のすきま → 脚の同じ端ごとに型ごと最初の1回 → 利確が損切りの2倍以上。場面 = 脚ごとに1つ。"""
    lo, hi = ZONES[zone]
    d = ev[ev.tall & ev.trend & ~ev.gap_bad & (ev.retrace >= lo) & (ev.retrace <= hi)]
    if x3:
        d = d[d.x3_ok]
    d = d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "start_p", "end_i", "kind"])
    d = d[d.rr1 >= 2].drop_duplicates(["i", "side"]).reset_index(drop=True)
    d.insert(0, "scene", d.groupby(["side", "start_p"], sort=False).ngroup() + 1)
    assert (d.i - d.low_i >= W1).all() and ((d.entry - d.stop) * np.where(d.side == "long", 1, -1) > 0).all()
    return d


def firsts(d):
    return d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "start_p"]).reset_index(drop=True)
