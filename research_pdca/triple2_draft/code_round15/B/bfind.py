"""15回目 案B「止まる→向きが変わる→小さく戻る→進む」。成績は計算しない(利確・損切りに届いたかは見ない)。

足・大きい波・帯・上の足の向きは code_round14/finder.py(13回目の設定)をそのまま使う。
判断の足 t までに閉じた足と、右に3本そろった山谷だけを使う。売りは値段の符号を逆にして同じ決まり。

 1 波と帯: 波の端の後の一番安い所(端)が、戻り38.2〜78.6%。日足が逆でない。1本の急な足の波は使わない。
 2 向きが変わる(中くらいの足): 端より後に、端より高い確定した安値。その後の終値が、
   押しの最後の下げの中の一番新しい確定した高値より上。
 3 小さく戻る(入る足): 2 が分かった後に、確定した安値(端より上)。端からその後の高値までの上げの 25〜75%(別版 38〜62%)。
 4 入る: その戻りの中の一番新しい確定した高値を、終値が ATR×0.3 以上超えた最初の足。足の値幅は ATR×2 以下。
 5 損切り = 戻りの安値 - ATR×0.5(別に、端 - ATR×0.5 も記録)。利確 = 大きい波の端。利確/損切り < 2 は見送り。
押し1回につき最初の1回。端から中くらいの足136本まで。
"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                      # triple2_draft
SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad"
os.environ.setdefault("TRIPLE2_CACHE", SCRATCH + "/round15B_cache")
sys.path.insert(0, str(ROOT / "code_round14"))
sys.path.insert(0, str(ROOT / "code_round7"))

import numpy as np
import pandas as pd

import finder as F
from common import mirror, pivot_flags
from find_scenes import build_index

OUT = ROOT / "round15"
LADDERS = ("L0", "L1", "L3")
K = 3                      # 山谷は左右3本(指示)
BRK, BAR_MAX, STOP = 0.3, 2.0, 0.5
MAX_MID = 136
ZLO, ZHI = 0.382, 0.786
VARIANTS = {"25-75": (0.25, 0.75, False), "38-62": (0.382, 0.618, False), "first": (0.25, 0.75, True)}
STAGES = ("zone", "turned", "dipped", "broke", "entry")


def settings():
    F.SW.update(F1="close", F2="near", F4=True, G1=12, H1=False, H2A=False, H2B=False, H4=False, RE=False)   # 13回目の波の作り


def walk(P, ctx, name, sign, waves, stage, events):
    bars, st4, ext, daily = ctx
    tf, mid = F.LADDERS[name][1], F.LADDERS[name][3]
    T = bars[tf]
    d = T if sign > 0 else mirror(T)
    h4 = bars["H4"] if sign > 0 else mirror(bars["H4"])
    o, h, l, c, a = (d[x].values for x in ("o", "h", "l", "c", "atr"))
    H4h, H4l, H4c = h4.h.values, h4.l.values, h4.c.values
    state = st4 if sign > 0 else np.array([F.FLIP[x] for x in st4])
    dstate = daily if sign > 0 else np.array([F.FLIP[x] for x in daily])
    ix = build_index({"M5": T, "H1": bars["H1"], "H4": bars["H4"], "D": bars["D"], "W": bars["W"]})
    ix["ext"] = ext
    side = "long" if sign > 0 else "short"
    held = F.held_end(SimpleNamespace(P=P, H4_h=H4h, H4_l=H4l, H4_c=H4c, state={"H4": state}), ix)
    hi5, last5 = ix["hi5"][side], ix["last5_of_h4"]
    pivh, pivl = pivot_flags(h, l, K)
    lasth = F.last_index(pivh)
    times, tend = T.t.values, T.end.values
    gap = np.r_[False, np.diff(times) > np.timedelta64(3, "h")]
    adj = gap | np.r_[gap[1:], False]
    Mr = bars["MID"]
    M = Mr if sign > 0 else mirror(Mr)
    mh, ml, mc = M.h.values, M.l.values, M.c.values
    mt, mend = Mr.t.values, Mr.end.values
    mhi, mlo = pivot_flags(mh, ml, K)
    msh, msl = np.nonzero(mhi)[0], np.nonzero(mlo)[0]
    mclosed = np.searchsorted(mend, tend, side="right")      # 判断の足の終わりまでに閉じた中くらいの足の数

    def turn(mw, mL, low, n):
        """閉じた中くらいの足 [0, n) だけを使う。戻り値: None か (高値の足, 切り上げた安値の足, 超えた足, 分かった足)"""
        last_ok = n - 1 - K
        x = int(np.searchsorted(msh, min(mL, last_ok + 1)))
        if not x or msh[x - 1] <= mw:
            return None
        hh = int(msh[x - 1])
        y = int(np.searchsorted(msl, mL, side="right"))
        while y < len(msl) and msl[y] <= last_ok:
            hl = int(msl[y])
            if ml[hl] > low:                                  # 端より高い、一番早い確定した安値
                over = np.nonzero(mc[hl + 1:n] > mh[hh])[0]
                if not len(over):
                    return None
                k1 = hl + 1 + int(over[0])
                return hh, hl, k1, max(k1, hl + K)
            y += 1
        return None

    key, L, hb, D, mL = None, -1, -1, -1, -1
    tcache = {}
    done, dips, broke_seen = {v: set() for v in VARIANTS}, {}, set()

    def reset(t):
        """端 L が変わった時: [L, t) の一番高い足と、その後の一番安い足"""
        hb_ = L + int(np.argmax(h[L:t]))
        D_ = hb_ + 1 + int(np.argmin(l[hb_ + 1:t])) if t > hb_ + 1 else -1
        return hb_, D_, int(np.searchsorted(mt, times[L], side="right")) - 1

    for t in range(1, len(d)):
        j, jd = ix["H4"][t], ix["D"][t]
        if j < 0 or jd < 0 or not np.isfinite(a[t]) or held[j] < 0:
            key = None
            continue
        e4 = int(held[j])
        i0, window = F.start_index(H4l, e4, P.lookback, F.SW["F2"])
        start, end, e5 = H4l[i0], H4h[e4], int(hi5[e4])
        s = last5[j] + 1
        if s <= t and h[s:t + 1].max() > end:
            e5 = s + int(np.argmax(h[s:t + 1]))
            end, e4 = h[e5], j + 1
        if end <= start or e5 >= t:
            key = None
            continue
        newkey = (i0, e5)
        fresh = False
        if newkey != key:
            key, L, fresh = newkey, e5 + 1 + int(np.argmin(l[e5 + 1:t + 1])), True
        elif l[t] < l[L]:
            L, fresh = t, True
        else:
            if fresh is False and hb >= 0:                    # 足 t-1 を足し込む
                p = t - 1
                if p >= L:
                    if h[p] > h[hb]:
                        hb, D = p, -1
                    elif p > hb and (D < 0 or l[p] < l[D]):
                        D = p
        if fresh:
            if L >= t:
                hb, D, mL = -1, -1, -1
            else:
                hb, D, mL = reset(t)
        elif hb < 0 and L < t:
            hb, D, mL = reset(t)
        daily_bad = dstate[jd] == "down"
        if not daily_bad:
            waves.add((side, i0))
        ret = (end - l[L]) / (end - start)
        if daily_bad or not (ZLO <= ret <= ZHI):
            continue
        # 急な1本の波は使わない(13回目 G2)
        wl, wh = H4l[i0:min(e4, j) + 1], H4h[i0:min(e4, j) + 1]
        part = np.minimum(wh, end) - np.maximum(wl, start)
        if e4 > j:
            part = np.r_[part, min(h[s:t + 1].max(), end) - max(l[s:t + 1].min(), start)]
        one_bar = float(part.max() / (end - start))
        if i0 >= e4 or one_bar > 0.5:
            continue
        pull = (side, e5)
        for v in VARIANTS:
            stage[v]["zone"].add(pull)
        if t <= L or hb < 0:
            continue
        n = int(mclosed[t])
        if n - 1 - mL > MAX_MID:
            continue
        mw = int(np.searchsorted(mt, times[e5], side="right")) - 1
        ck = (mw, mL, L, n)
        if ck not in tcache:
            tcache.clear()
            tcache[ck] = turn(mw, mL, l[L], n)
        tn = tcache[ck]
        if tn is None:
            continue
        hh, hl, k1, known = tn
        for v in VARIANTS:
            stage[v]["turned"].add(pull)
        # 3 小さい戻り: 高値 hb の後の一番安い足 D が確定した谷
        if D < 0 or D > t - K or not pivl[D] or times[D] < mend[known] or l[D] <= l[L] or l[t] <= l[D] or h[hb] <= l[L]:
            continue
        dr = (h[hb] - l[D]) / (h[hb] - l[L])
        live = []
        for v, (lo, hi, only_first) in VARIANTS.items():
            if not lo <= dr <= hi:
                continue
            seen = dips.setdefault((v, pull), [])
            if hb not in seen:
                seen.append(hb)
            stage[v]["dipped"].add(pull)
            if only_first and seen.index(hb) > 0:
                continue
            if pull not in done[v]:
                live.append((v, seen.index(hb) + 1))
        if not live:
            continue
        # 4 入る
        nb = int(lasth[t - K])
        if nb <= hb:
            continue
        neck = h[nb]
        if not c[t] >= neck + BRK * a[t]:
            continue
        s0 = max(D, nb) + 1
        if s0 < t and (c[s0:t] - BRK * a[s0:t]).max() >= neck:     # 最初の抜けではない
            continue
        for v, _ in live:
            stage[v]["broke"].add(pull)
        why = ""
        entry, stop, alt = c[t], l[D] - STOP * a[t], l[L] - STOP * a[t]
        rr = (end - entry) / (entry - stop)
        if h[t] - l[t] > BAR_MAX * a[t - 1]:
            why = "big_bar"
        elif adj[[L, D, nb, t]].any():
            why = "gap"
        elif rr < 2:
            why = "rr"
        rv = lambda x: round(float(sign * x), 3)
        for v, dipno in live:
            row = dict(variant=v, ladder=name, side=side, i=t, time=str(pd.Timestamp(tend[t])), why=why, end_i=e5,
                       wave_start_h4=i0, wave_end_h4=e4, low_i=L, turn_high_mid=hh, turn_hl_mid=hl, turn_close_mid=k1,
                       turn_known_mid=known, high_i=hb, dip_i=D, neck_i=nb, dip_number=dipno,
                       wave_start=rv(start), wave_end=rv(end), low=rv(l[L]), turn_level=rv(mh[hh]), turn_hl=rv(ml[hl]),
                       high=rv(h[hb]), dip=rv(l[D]), neck=rv(neck), entry=rv(entry), stop=rv(stop), stop_alt=rv(alt),
                       target=rv(end), retrace=round(float(ret), 4), dip_ratio=round(float(dr), 4),
                       stop_pips=round(float((entry - stop) * 100), 1), stop_alt_pips=round(float((entry - alt) * 100), 1),
                       target_pips=round(float((end - entry) * 100), 1), target_over_stop=round(float(rr), 3),
                       target_over_stop_alt=round(float((end - entry) / (entry - alt)), 3),
                       hours=round(float((tend[t] - times[L]) / np.timedelta64(1, "h")), 2))
            events.append(row)
            if not why:
                done[v].add(pull)
                stage[v]["entry"].add(pull)


def run(P, bars, name):
    settings()
    ctx = F.context(P, bars, name)
    waves, events = set(), []
    stage = {v: {s: set() for s in STAGES} for v in VARIANTS}
    for sign in (1, -1):
        walk(P, ctx, name, sign, waves, stage, events)
    ev = pd.DataFrame(events)
    if len(ev):
        ev = ev.sort_values(["variant", "i", "side"]).reset_index(drop=True)
    return ev, waves, stage


def scenes(ev, v):
    s = ev[(ev.variant == v) & (ev.why == "")].sort_values(["i", "side"]).reset_index(drop=True)
    assert not s.duplicated(["side", "end_i"]).any()
    s.insert(0, "scene", np.arange(1, len(s) + 1))
    return s
