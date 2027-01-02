"""round20: round19 の写し(入りの作り方は同じ。利確・流れの切り替えは run20.py)。
round19: round18 の脚の波のまま、入りの決まりを1つずつ切り替えられるようにした版。
2段に分ける: stage1 = 脚を追って「帯(38.2〜78.6%)の中で端より後の足」を並べる。stage2 = 決まりの組ごとに入りを作る。
どの値も判断の足までで決まる。利確・損切りに届いたかは計算しない。成績なし。
全部の決まりを round18 と同じにすると round18 の場面と同じ行になる(run19.py repro で確かめる)。
"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad"
os.environ.setdefault("TRIPLE2_CACHE", SCRATCH + "/round20_cache")

import numpy as np
import pandas as pd

import finder as F
PR = F.PR
from common import mirror, pivot_flags, push_pivot

OUT = HERE.parent / "round20"
# 段: (波の足, 入る足, 上の足, 中くらいの足)
LADDERS = {"S1": ("H1", "M5", "H4", "M15"), "S2": ("M30", "M5", "H4", "M15"), "S3": ("M15", "M1", "H1", "M5"),
           "S4": ("H1", "M1", "H4", "M15"), "S5": ("H4", "M5", "D", "H1"), "S6": ("H1", "M15", "H4", "M30")}
ZONES = {"base": (0.382, 0.618), "wide": (0.382, 0.786)}
TALL = 3.0
BRK, SAME, STOP = 0.3, 0.5, 0.5
NEAR, WAIT, TOUCH, AWAY = 0.3, 24, 2, 0.3
G1, G1_K, G1_GAP, G1_MAX, MID_K = 12, 3, 6, 136, 3
R1_FRAC, R2_RANGE, R2_BEYOND = 1 / 3, 2.0, 1.0
R3_WAIT, WEEK_GAP = np.timedelta64(6, "h"), np.timedelta64(24, "h")
STRONG = 0.5                       # 流れの強さの切り替え: 直近の山2つ・谷2つの差が波の足の ATR×0.5 以上
FLOOR = 5 * PR.PIP                       # V2 の損切りの下限 5pips(M1/M5 で入る組)
# 入りの決まり(stage2)。全部この値なら round18 と同じ
FULL = dict(w1=27, third=True, r1=True, r2=True, w2=True, r3=True, brk=True, span=True, first=True)
OFF = dict(w1=0, third=False, r1=False, r2=False, w2=False, r3=False, brk=False, span=False, first=False)


def zigzag(d, S, lowfirst):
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
    """(向き, 山2つの差と谷2つの差の小さい方)。"""
    highs = [p[2] for p in snap if p[0] == "H"][-2:]
    lows = [p[2] for p in snap if p[0] == "L"][-2:]
    if len(highs) < 2 or len(lows) < 2:
        return 0, 0.0
    step = min(abs(highs[1] - highs[0]), abs(lows[1] - lows[0]))
    if highs[1] > highs[0] and lows[1] > lows[0]:
        return 1, step
    if highs[1] < highs[0] and lows[1] < lows[0]:
        return -1, step
    return 0, step


def mirror_snap(snap):
    return tuple(("L" if k == "H" else "H", i, -p) for k, i, p in snap)


def context(P, bars, ladder, S=5):
    wave, entry, upper, mid = LADDERS[ladder]
    lw = F.low_first(bars[wave], bars["M1"], S)[0]
    lu = F.low_first(bars[upper], bars["M1"], S)[0]
    return SimpleNamespace(ladder=ladder, W=bars[wave], E=bars[entry], U=bars[upper], M=bars[mid],
                           zw=zigzag(bars[wave], S, lw), zu=zigzag(bars[upper], S, lu))


def side_data(C, sign):
    """向きごとの配列(売りは値段の符号を反対にする)。"""
    Wb = C.W if sign > 0 else mirror(C.W)
    T = C.E
    d = T if sign > 0 else mirror(T)
    M = C.M if sign > 0 else mirror(C.M)
    o, h, l, c, a = (d[x].values for x in ("o", "h", "l", "c", "atr"))
    times, tend = T.t.values, T.end.values
    gap = np.r_[False, np.diff(times) > np.timedelta64(3, "h")]
    hi3, lo3 = pivot_flags(h, l, G1_K)
    mhi, mlo = pivot_flags(M.h.values, M.l.values, MID_K)
    return SimpleNamespace(
        sign=sign, h=h, l=l, c=c, a=a, times=times, tend=tend, adj=gap | np.r_[gap[1:], False],
        wopen=F.last_index(np.r_[False, np.diff(times) > WEEK_GAP]), sh3=np.nonzero(hi3)[0], sl3=np.nonzero(lo3)[0],
        wh=Wb.h.values, wl=Wb.l.values, wa=Wb.atr.values, wt=C.W.t.values, wend=C.W.end.values,
        mh=M.h.values, ml=M.l.values, mc=M.c.values, mt=C.M.t.values, mend=C.M.end.values,
        msh=np.nonzero(mhi)[0], msl=np.nonzero(mlo)[0])


def stage1(C, D, stages, reading="new"):
    """round18 の walk の脚の追い方そのまま。戻り値: 帯(広い方)の中で端より後の足の一覧。
    stages: (帯, 段, 脚) の集まり。"""
    sign, h, l, c, a, times, tend = D.sign, D.h, D.l, D.c, D.a, D.times, D.tend
    wh, wl, wa, wt, wend = D.wh, D.wl, D.wa, D.wt, D.wend
    zw = C.zw if sign > 0 else [mirror_snap(s) for s in C.zw]
    wtr = [trend_of(s) for s in C.zw]
    wtrend = [sign * x for x, _ in wtr]
    wstep = [s for _, s in wtr]
    utrend = [sign * trend_of(s)[0] for s in C.zu]
    jw = np.searchsorted(wend, tend, side="right") - 1
    ju = np.searchsorted(C.U.end.values, tend, side="right") - 1
    side = "long" if sign > 0 else "short"
    recs, seg = [], 0
    L = e5 = i0 = -1
    prevj, partial, cands = -1, -np.inf, []
    start_p, dead = -1, False
    for t in range(1, len(h)):
        j = int(jw[t])
        if j != prevj:
            prevj = j
            s = int(np.searchsorted(times, wend[j])) if j >= 0 else 0
            partial = h[s:t + 1].max() if j >= 0 and s <= t else -np.inf
            cands = []
            if j >= 0:
                lows = [p[1] for p in zw[j] if p[0] == "L"]
                for x in range(len(lows) - 1, 0, -1):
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
            start_p, e5 = -1, -1
            seg += 1
            continue
        if p != start_p:
            start_p = p
            seg += 1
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
                e5, L = t, -1
                seg += 1
            elif L < 0 or l[t] < l[L]:
                L = t
                seg += 1
        if dead:
            seg += 1
            continue
        start, end = wl[p], h[e5]
        if end <= start:
            continue
        key = (side, int(p))
        tall = bool(end - start >= TALL * wa[j])
        trend = bool(wtrend[j] == 1 and ju[t] >= 0 and utrend[ju[t]] != -1)
        strong = bool(wstep[j] >= STRONG * wa[j])
        ret = (end - l[L]) / (end - start) if L >= 0 else np.nan
        inz = {z: bool(L >= 0 and lo_ <= ret <= hi_) for z, (lo_, hi_) in ZONES.items()}
        for z in ZONES:
            stages.add((z, "legs", key))
            if tall:
                stages.add((z, "tall", key))
                if trend:
                    stages.add((z, "trend", key))
                    if strong:
                        stages.add((z, "strong", key))
                    if inz[z]:
                        stages.add((z, "zone", key))
        if not inz["wide"] or t <= L:
            continue
        recs.append((seg, t, j, int(p), i0, int(e5), int(L), tall, trend, strong, float(ret)))
    return recs


def mid_high(D, L, e5, t):
    """押しの最後の下げの始まり(中くらいの足の高値)。無ければ脚の端。"""
    n = int(np.searchsorted(D.mend, D.tend[t], side="right"))
    mL = int(np.searchsorted(D.mt, D.times[L], side="right")) - 1
    mw = int(np.searchsorted(D.mt, D.times[e5], side="right")) - 1
    x = int(np.searchsorted(D.msh, min(mL, n - MID_K)))
    return D.mh[D.msh[x - 1]] if x and D.msh[x - 1] > mw else D.h[e5]


def geometry(D, L, e5, t):
    """2回の試し(二番底か三尊の形)とネック。決まり(左の試しの位置、右肩の高さ)は印にするだけ。"""
    h, l, a, K = D.h, D.l, D.a, G1_K
    if t - K < L:
        return None
    sl3, sh3 = D.sl3, D.sh3
    lows = sl3[np.searchsorted(sl3, e5 + 1):np.searchsorted(sl3, t - K, side="right")]
    lim = SAME * a[L]
    near = sorted({int(i) for i in lows if l[i] - l[L] <= lim} | {L})
    if near[-1] - near[0] >= G1_GAP:
        p1, p2, form = near[0], near[-1], "double"
    else:
        left = [int(i) for i in lows if i < L and l[i] - l[L] > lim]
        right = [int(i) for i in lows if i > L and l[i] - l[L] > lim]
        if not (left and right) or right[-1] - left[-1] < G1_GAP:
            return None
        p1, p2, form = left[-1], right[-1], "hs"
    highs = sh3[np.searchsorted(sh3, p1 + 1):np.searchsorted(sh3, p2)]
    highs = highs[highs <= t - K]
    if not len(highs):
        return None
    nb = int(highs[np.argmax(h[highs])])
    if h[nb] <= l[p2]:                      # 2回目の試しがネックより上 = 形ではない
        return None
    third = not (l[p1] - l[L] > (mid_high(D, L, e5, t) - l[L]) / 3)
    r1 = not (h[nb] - l[p2] < R1_FRAC * (h[nb] - l[L]))
    return h[nb], nb, p2, p1, form, third, r1


def dip_index(l, q, m, t, kind):
    """V2: 抜ける足の手前の押しの底。抜けてすぐ = 抜けた足から戻って最初の小さい底(無ければ2回目の試し)。
    戻ってから = 抜けた足より後の一番安い足。"""
    if kind == "B":
        return m + 1 + int(np.argmin(l[m + 1:t + 1]))
    for i in range(m, q, -1):
        if l[i] <= l[i - 1] and (i == m or l[i] <= l[i + 1]):
            return i
    return q


def stage2(C, D, recs, cache, flags):
    """決まりの組 flags で入りを作る(round18 の walk の入りの部分)。cache: 足 → 形。"""
    F_ = dict(FULL, **flags)
    sign, h, l, c, a, times, tend, wopen, adj = D.sign, D.h, D.l, D.c, D.a, D.times, D.tend, D.wopen, D.adj
    margin = BRK if F_["brk"] else 0.0
    cm = c - margin * a
    W1 = F_["w1"]
    floor_on = LADDERS[C.ladder][1] in ("M1", "M5")
    side = "long" if sign > 0 else "short"
    rv = lambda x: round(float(sign * x), PR.DEC)
    events = []
    cur, brk, te = None, None, -1
    for seg, t, j, p, i0, e5, L, tall, trend, strong, ret in recs:
        if seg != cur:
            cur, brk, te = seg, None, -1

        def record(kind, neck, nb):
            start, end = D.wl[p], h[e5]
            entry = c[t]
            form, p1, q, an, m = brk["form"], brk["p1"], brk["q"], brk["anchor"], brk["m"]
            stop = (l[q] if form == "hs" else l[an]) - STOP * a[t]
            di = dip_index(l, q, m, t, kind)
            dip = l[di] - STOP * a[t]
            stop2, use_dip = (dip, True) if dip > stop else (stop, False)
            floored = bool(floor_on and use_dip and entry - stop2 < FLOOR - 1e-9)
            if floored:
                stop2 = max(stop, entry - FLOOR)
            events.append(dict(
                side=side, kind=kind, i=t, time=str(pd.Timestamp(tend[t])), start_p=p, start_i=i0, end_i=e5, low_i=L,
                neck_i=int(nb), low2_i=int(q), test1_i=int(p1), form=form, span=int(m - p1), j=j, retrace=round(ret, 4),
                tall=tall, trend=trend, strong=strong, gap_bad=bool(adj[[L, nb, q, p1]].any()),
                leg_pips=round(float((end - start) * PR.SCALE), 1), wave_start=rv(start), wave_end=rv(end),
                low=rv(l[L]), neck=rv(neck), entry=rv(entry), stop=rv(stop), g1=rv(end),
                ext127=rv(start + 1.27 * (end - start)),
                rr1=round(float((end - entry) / (entry - stop)), 3),
                stop_pips=round(float((entry - stop) * PR.SCALE), 1), target_pips=round(float((end - entry) * PR.SCALE), 1),
                hours=round(float((tend[t] - times[L]) / np.timedelta64(1, "h")), 2),
                hole=bool(l[q + 1:t + 1].min() <= stop),
                stop_v2=rv(stop2), rr_v2=round(float((end - entry) / (entry - stop2)), 3) if entry > stop2 else np.nan,
                stop_v2_pips=round(float((entry - stop2) * PR.SCALE), 1), v2_uses_dip=use_dip, v2_floored=floored,
                hole_v2=bool(l[(di if use_dip else q) + 1:t + 1].min(initial=np.inf) <= stop2)))

        if brk is None or brk.get("early"):
            if t not in cache:
                cache[t] = geometry(D, L, e5, t)
            g = cache[t]
            if g is not None and (g[5] or not F_["third"]) and (g[6] or not F_["r1"]):
                neck, nb, q, p1, form = g[:5]
                if c[t] >= neck + margin * a[t] and (not F_["span"] or G1 <= t - p1 <= G1_MAX):
                    j0, ok = nb + 1, True
                    if te >= nb:
                        back = np.nonzero(c[te + 1:t] <= neck)[0]
                        ok = bool(len(back))
                        if ok:
                            j0 = te + 1 + int(back[0])
                    if ok and not (F_["first"] and np.nanmax(np.r_[cm[j0:t], -np.inf]) >= neck):
                        if not (F_["r3"] and wopen[t] >= 0 and tend[t] - times[wopen[t]] <= R3_WAIT):
                            brk = dict(m=t, neck=neck, nb=nb, q=q, p1=p1, form=form, anchor=L, n=0, on=False, done=False,
                                       away=False)
                            if F_["r2"] and (h[t] - l[t] > R2_RANGE * a[t - 1] or c[t] - neck > R2_BEYOND * a[t - 1]):
                                pass
                            elif t - L < W1:
                                brk["early"], te = True, t
                            else:
                                record("A", neck, nb)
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
                if F_["w2"] and c[t] - neck > a[t - 1]:
                    continue
                if t - L < W1:
                    brk["early"], te = True, max(te, brk["m"])
                    continue
                brk["done"] = True
                record("B", neck, brk["nb"])
    return events


class Ladder:
    def __init__(self, P, bars, name, reading="new", recs=None, stages=None):
        self.name = name
        self.C = context(P, bars, name)
        self.D = {s: side_data(self.C, s) for s in (1, -1)}
        self.stages = set() if stages is None else stages
        self.recs = recs if recs is not None else {s: stage1(self.C, self.D[s], self.stages, reading) for s in (1, -1)}
        self.cache = {1: {}, -1: {}}

    def events(self, flags=None):
        ev = []
        for s in (1, -1):
            ev += stage2(self.C, self.D[s], self.recs[s], self.cache[s], flags or {})
        df = pd.DataFrame(ev)
        if len(df):
            df = df.sort_values(["i", "side", "kind"]).reset_index(drop=True)
        return df


def chosen(ev, zone="base", rr=2.0, v2=False, hole=True, strong=False, gap=True):
    """帯・高さ・流れ(・強さ)・週末のすきま・損切りを先に越えた物 → 脚の同じ端ごとに型ごと最初の1回 → 利確÷損切り >= rr。"""
    lo, hi = ZONES[zone]
    if not len(ev):
        return ev.assign(scene=[])
    m = ev.tall & ev.trend & (ev.retrace >= lo) & (ev.retrace <= hi)
    if gap:
        m &= ~ev.gap_bad
    if strong:
        m &= ev.strong
    if hole:
        m &= ~ev["hole_v2" if v2 else "hole"]
    d = ev[m].sort_values(["i", "side", "kind"]).drop_duplicates(["side", "start_p", "end_i", "kind"])
    if v2:
        d = d.assign(stop=d.stop_v2, rr1=d.rr_v2, stop_pips=d.stop_v2_pips)
    if rr:
        d = d[d.rr1 >= rr]
    d = d.drop_duplicates(["i", "side"]).reset_index(drop=True)
    d.insert(0, "scene", d.groupby(["side", "start_p"], sort=False).ngroup() + 1)
    assert ((d.entry - d.stop) * np.where(d.side == "long", 1, -1) > 0).all() and (d.i > d.low2_i).all()
    return d


def firsts(d):
    return d.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "start_p"]).reset_index(drop=True)
