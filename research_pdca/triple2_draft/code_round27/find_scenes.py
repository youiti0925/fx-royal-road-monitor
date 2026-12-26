"""round7: code_round6 の写し。変えた所は「round7」と書いた行だけ。
 1. 帯: 端の後の一番深い値が 50%〜78.6% にあり、型がその値を含むか(band_ok)。[資料 K24 K40。決め方は AI]
 2. 型を見る足は run.py が bars["M5"] を5分足か15分足に差し替えて決める(列名の M5 は「型の足」)。
 4. 利確は一番手前の4時間足の山(谷)。飛ばさない(target_mode=nearest。山谷は前からのコードの S.snap)。[資料 K57 K56、所有者 Q7。山谷の取り方は AI]
 6. 転換の線が入る場所にあるか(line_ok)。[幅と測り方は AI]
場面はふるい落とさず全部出して、印を付ける(ふるうのは run.py)。

triple2: 時間を前へ進めて、5分足の「判断の足」ごとに場面を測る。

出すのは判断の足までに分かる物だけ。成績・その後の値動きは計算も保存もしない。
使い方: python find_scenes.py [--until 2023-01-01] [--out path]
"""
import argparse
import json
from collections import Counter

import numpy as np
import pandas as pd

from common import (OUT, Params, dow_states, load_bars, mirror, pivot_flags,
                    push_pivot, push_states)

NAMES = {("long", "double"): "ダブルボトム", ("short", "double"): "ダブルトップ",
         ("long", "triple"): "トリプルボトム", ("short", "triple"): "トリプルトップ",
         ("long", "hs"): "逆三尊", ("short", "hs"): "三尊"}
JA = {"up": "上昇", "down": "下降", "range": "レンジ", "unknown": "不明"}
FLIPSTATE = {"up": "down", "down": "up", "range": "range", "unknown": "unknown"}


class Side:
    """買いはそのまま、売りは符号を反対にした足。"""

    def __init__(self, bars, sign, P, states):
        self.sign, self.P = sign, P
        self.side = "long" if sign > 0 else "short"
        self.b = bars if sign > 0 else {k: mirror(v) for k, v in bars.items()}
        for k in ("M5", "H1", "H4", "D", "W"):
            d = self.b[k]
            for col in ("o", "h", "l", "c", "atr"):
                setattr(self, f"{k}_{col}", d[col].values)
        self.state = {k: (s if sign > 0 else np.array([FLIPSTATE[x] for x in s])) for k, (s, _) in states.items()}
        # ダウの並びは反対側では山と谷を入れ替える
        self.snap = {}
        for k, (_, snaps) in states.items():
            if sign > 0:
                self.snap[k] = snaps
            else:
                cache = {}
                out = []
                for s in snaps:
                    if id(s) not in cache:
                        cache[id(s)] = tuple(("L" if t == "H" else "H", i, -p) for t, i, p in s)
                    out.append(cache[id(s)])
                self.snap[k] = out
        self.flip_cache = {}
        self.h4piv = pivot_flags(self.H4_h, self.H4_l, P.k_h4)[0]   # round7
        self.held = None      # round6: 4時間足ごとの、続いている波の端(なければ -1)
        self.pivh, self.pivl = pivot_flags(self.M5_h, self.M5_l, P.k_m5)
        self.buh, self.bul = pivot_flags(self.M5_h, self.M5_l, P.bu_k)

    def price(self, x):
        return self.sign * x

    # CORE K36 K23: レジサポ転換ライン(2度抑えられる → 力強く突破 → 今は反対側から支える)
    def flip_zones(self, j):  # CORE K24
        if j in self.flip_cache:
            return self.flip_cache[j]
        P = self.P
        tf = P.flip_tf                                              # L02
        o, c, atr = (getattr(self, f"{tf}_{x}") for x in ("o", "c", "atr"))
        first = max(0, j - P.flip_back + 1)
        piv = [p for p in self.snap[tf][j] if p[1] >= first]
        highs = [p for p in piv if p[0] == "H"]
        brk = c[:j] + 0  # 次の足がある突破だけ
        ok_next = (c[1:j + 1] > o[1:j + 1]) & (c[1:j + 1] > brk)
        if P.flip_nonext:
            ok_next = np.ones(j, bool)
        zones = []
        for x, a in enumerate(highs):
            for b in highs[x + 1:]:
                ref = atr[min(b[1] + P.k_h4, j)]
                if not np.isfinite(ref) or abs(a[2] - b[2]) > P.flip_same * ref:
                    continue
                zlo, zhi = min(a[2], b[2]), max(a[2], b[2])
                if not P.flip_mid_ok and (c[a[1]:b[1] + 1] > zhi).any():
                    continue
                s = b[1] + 1
                if s >= j:
                    continue
                cand = np.nonzero((c[s:j] >= zhi + P.flip_brk * atr[s:j]) & ok_next[s:j])[0]
                if not len(cand):
                    continue
                m = s + int(cand[0])
                if not P.flip_broken_ok and (c[m + 1:j + 1] < zlo).any():
                    continue
                seg = c[a[1]:j + 1]
                sgn = np.where(seg > zhi, 1, np.where(seg < zlo, -1, 0))
                sgn = sgn[sgn != 0]
                breaks = int((np.diff(sgn) != 0).sum())
                touches = sum(1 for p in piv if zlo <= p[2] <= zhi)
                zones.append(dict(lo=zlo, hi=zhi, a=a[1], b=b[1], m=m, breaks=breaks, touches=touches))
        self.flip_cache[j] = zones
        return zones

    # CORE K10: 日足・週足の主要な線(確定した山と谷で終値でまだ越えていない物)とキリ番
    def walls(self, jd, jw, entry):
        out = []
        for tf, j, label in (("D", jd, "日足"), ("W", jw, "週足")):
            if j < 0:
                continue
            c = getattr(self, f"{tf}_c")
            for kind, i, price in self.snap[tf][j]:
                if price <= entry:
                    continue
                later = c[i + 1:j + 1]
                if kind == "H" and (later > price).any():
                    continue
                if kind == "L" and (later < price).any():
                    continue
                out.append((price - entry, price, label + ("の高値" if (kind == "H") == (self.sign > 0) else "の安値")))
        step = self.P.round_step
        rn = (np.floor(entry / step) + 1) * step
        if self.P.wall_round:
            out.append((rn - entry, rn, "キリ番"))
        return min(out) if out else (np.inf, np.nan, "なし")


def held_end(S, ix):
    """round6: 4時間足の足ごとの「続いている大きい波の端」(買いの向きの座標。売りは符号反対の足)。足 j の値は足 j までで決まる。
    始まり = その向きになった時の端(今までと同じ)。端は高値を超えたら更新。直前の安値を割っても消さない。
    消すのは、終値が 78.6% を越えた時だけ(資料 K31 の今のコードの決まり)。ほかの終わり方は足さない。"""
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
            a = max(0, e - P.lookback + 1)
            start = l4[a:e + 1].min()
            if (c4[e + 1:j + 1] < h4[e] - P.fib_end * (h4[e] - start)).any():
                # 終わった波は捨てる。今も同じ向きで、別の端があればそれを使う
                e = x if (up and x != e) else -1
        out[j] = e
    return out


class Walker:
    def __init__(self, S, idx, funnel, rows, stream):
        self.S, self.ix, self.funnel, self.rows, self.stream = S, idx, funnel, rows, stream

    def run(self):
        S, P, ix, F = self.S, self.S.P, self.ix, self.funnel
        h, l, o, c, atr = S.M5_h, S.M5_l, S.M5_o, S.M5_c, S.M5_atr
        h4_c, h4_h = S.H4_c, S.H4_h
        n = len(c)
        seq = []            # 5分足の山谷
        cl = c if P.touch_close else l          # B08
        pending = []        # まだ抜けていない型(既定は最新の1つだけ。X17)
        broken = []         # 抜けた型
        wave_key = None     # (start, end5)
        dead_start = None   # 78.6% を越えて終わった波の始点
        fib_at = None       # 帯に着いた5分足
        deep = None         # 端の後の一番深い値
        since = 0
        k = P.k_m5
        for t in range(n):
            # 5分足の山谷(t-k が今確定)
            new_low = False
            q = t - k
            if q >= 0:
                if S.pivh[q]:
                    push_pivot(seq, "H", q, h[q])
                if S.pivl[q]:
                    new_low = push_pivot(seq, "L", q, l[q])
                if len(seq) > 40:
                    del seq[:-20]
            jh4, jd, jw, jh1 = ix["H4"][t], ix["D"][t], ix["W"][t], ix["H1"][t]
            jf = jh1 if P.flip_tf == "H1" else jh4
            if jh4 < 0 or jd < 0 or not np.isfinite(atr[t]):
                continue
            s4, sd = S.state["H4"][jh4], S.state["D"][jd]  # CORE K08 K15
            gate = None
            if s4 == "unknown" or (sd == "unknown" and not P.d_unknown_ok):
                gate = 1
            elif s4 != "up" and not (self.stream == "big" and S.held is not None and S.held[jh4] >= 0):
                gate = 9      # 反対側の向き(相手の側で数える)
            elif sd == "down" and not P.d_opposite_ok:           # H05
                gate = 3
            elif P.other_tf_stop and (jw < 0 or jh1 < 0 or S.state["W"][jw] == "down" or S.state["H1"][jh1] == "down"):
                gate = 3                                         # D04 の別案
            if S.sign > 0 and gate != 1:
                F["a2"] += 1
            wave = None
            if gate is None:
                wave, dead_start = self.wave(t, jh4, dead_start)
                F["a3"] += 1
                F["a4"] += wave is not None
            key = (wave["start4"], wave["end5"]) if wave else None
            if key != wave_key:
                wave_key, fib_at = key, None
                if not P.keep_pending:                             # X10
                    pending = []
                if wave:
                    seg = l[wave["end5"] + 1:t + 1]
                    hit = np.nonzero(cl[wave["end5"] + 1:t + 1] <= wave["l50"])[0]
                    fib_at = wave["end5"] + 1 + int(hit[0]) if len(hit) else None
                    deep = float(seg.min()) if len(seg) else None
            elif wave and t > wave["end5"]:
                deep = l[t] if deep is None else min(deep, l[t])
                if fib_at is None and cl[t] <= wave["l50"]:
                    fib_at = t
            if P.arrive_expire and wave and c[t] > wave["l382"]:       # X09 の別案
                fib_at, deep = None, None
            # 型を探す場所(P03): フィボの帯か転換ラインに着いた後
            start_from = None
            if wave:
                cands = [fib_at] if fib_at is not None else []
                zones = [z for z in S.flip_zones(jf) if P.flip_any_price or z["hi"] < wave["end"]]
                if zones and deep is not None:
                    top = max(z["hi"] for z in zones)
                    if deep <= top:
                        seg = l[wave["end5"] + 1:t + 1]
                        cands.append(wave["end5"] + 1 + int(np.argmax(seg <= top)))
                start_from = min(cands) if cands else None  # CORE K09
                if P.search_anywhere:
                    start_from = wave["end5"] + 1
                if start_from is not None:
                    F["a5"] += 1

            # ---- 型を作る(CORE K33 K38)
            if not P.no_die:                                       # X18
                pending = [p for p in pending if not l[t] < p["low"]]
            if new_low and start_from is not None:
                pat = self.make_pattern(seq, t, atr[t], start_from)  # CORE K33
                if pat is not None:
                    pending = (pending if P.multi_pending else []) + [pat]
                    # 確定の前に抜けていた型は、その時には知りようがないので捨てる
                    for m in range(pat["pts"][-1] + 1, t):
                        if c[m] >= self.neck(pat, m) + P.brk_atr * atr[m]:
                            if m == t - 1 or P.keep_late:
                                pat["brk"] = m
                                broken.append(pat)
                            else:
                                F["late"] += 1
                            pending.pop()
                            break
            # CORE K28: 終値でネックラインをATRの0.3倍以上越える
            still = []
            for p in pending:
                if t > p["pts"][-1] and c[t] >= self.neck(p, t) + P.brk_atr * atr[t]:
                    p["brk"] = t
                    broken.append(p)
                else:
                    still.append(p)
            pending = still
            if wave and (pending or broken):
                F["a6"] += 1

            # ---- 判断の足
            keep = []
            for pat in broken:
                m = pat["brk"]
                if t == m:
                    keep.append(pat)
                    continue
                if t == m + 1:
                    ref = self.neck(pat, t) if P.cont_loose else c[m]
                    if not (P.no_cont or (c[t] > o[t] and c[t] > ref)):    # N04 N05: 続かない抜けはフェイク
                        if P.failed_ok_b:                                  # X21
                            keep.append(pat)
                        continue
                    if gate is None and wave:
                        self.emit("A", pat, t, wave, deep, fib_at, start_from)
                    keep.append(pat)
                    continue
                # 入り方B(CORE K43)
                if t - m > P.retest_wait:                          # E09
                    continue
                # 戻りの失敗を残す時(E10 を外す)も、型の一番外を越えた型は捨てる(X18 は資料の「根拠崩壊」)
                if P.keep_after_fail and not P.no_die and l[t] < pat["low"]:
                    continue
                if c[t] < self.neck(pat, t):                       # E10
                    if P.keep_after_fail:
                        keep.append(pat)
                    continue
                if l[t] <= self.neck(pat, t) + P.touch_atr * atr[t]:
                    if not pat.get("touching"):
                        pat["n_touch"] = pat.get("n_touch", 0) + 1
                        pat["touching"] = True
                        pat["touch_from"] = t
                    if pat["n_touch"] > P.retest_max:
                        continue
                else:
                    pat["touching"] = False
                if pat.get("n_touch"):
                    tf = pat["touch_from"]
                    low_i = tf + int(np.argmin(l[tf:t + 1]))
                    depth = h[m:low_i + 1].max() - l[low_i]
                    depth_neck = self.neck(pat, t) - l[low_i]
                    if P.depth_from_neck:                    # E06 の別案
                        depth = depth_neck
                    in_range = lambda x: P.dep_lo * atr[t] <= x <= P.dep_hi * atr[t]   # E04
                    deep_ok = P.depth_off or in_range(depth) or (P.depth_either and in_range(depth_neck))
                    kind = self.candle(t)
                    ok_c = (kind["pin"] or kind["engulf"] or kind["mid"] or (P.rev_any and c[t] > o[t])) \
                        and c[t] > self.neck(pat, t)
                    if ok_c and deep_ok:
                        if gate is None and wave:
                            self.emit("B", pat, t, wave, deep, fib_at, start_from,
                                      depth=depth / atr[t], n_touch=pat["n_touch"])
                        continue
                keep.append(pat)
            broken = keep

    # CORE K31 K32: フィボは流れの始点から直近の端まで(4時間足)
    def wave(self, t, j, dead_start):
        """big = 底(天井)からの全部(M167 M168 の主の記録)。small = 最後の上げ(下げ)だけ(別の記録)。混ぜない。
        端 = 4時間足の今の向きの一番端(2-イ)。まだ確定していない4時間足の5分足がそれを越えたらそちら。"""
        S, P, ix = self.S, self.S.P, self.ix
        e = int(ix["ext"][j])
        if self.stream == "big" and S.held is not None:
            e = int(S.held[j])      # round6
        if e < 0:
            return None, dead_start
        o4, h4, l4, c4 = S.H4_o, S.H4_h, S.H4_l, S.H4_c
        hi4 = np.maximum(o4, c4) if P.wave_body else h4          # B05
        lo4 = np.minimum(o4, c4) if P.wave_body else l4
        if self.stream == "big":
            a = max(0, e - P.lookback + 1)                        # B03 B14
            i0 = a + int(np.argmin(lo4[a:e + 1]))
        else:
            i0 = int(ix["sub"][j])
            if i0 < 0:
                return None, dead_start
        start = lo4[i0]
        if e > i0:
            end5, end, e4 = int(ix["hi5"][S.side][e]), hi4[e], e
        else:
            x0, x1 = ix["lo5"][S.side][i0], ix["last5_of_h4"][i0] + 1
            end5 = x0 + 1 + int(np.argmax(S.M5_h[x0 + 1:x1])) if x1 > x0 + 1 else x0
            end, e4 = S.M5_h[end5], i0
        a = ix["last5_of_h4"][j] + 1
        if a <= t and not P.end_closed_only:                      # B04 X07
            seg = np.maximum(S.M5_o[a:t + 1], S.M5_c[a:t + 1]) if P.wave_body else S.M5_h[a:t + 1]
            if seg.max() > end:
                end5 = a + int(np.argmax(seg))
                end, e4 = seg.max(), j + 1
        if end <= start:
            return None, dead_start
        rng = end - start
        w = dict(start4=i0, end4=int(e4), end5=int(end5), start=start, end=end,
                 l382=end - .382 * rng, l50=end - P.fib_lo * rng, l618=end - P.fib_hi * rng,
                 l786=end - P.fib_end * rng)
        if P.no_dead:                                            # B09 を外す
            return w, dead_start
        if i0 == dead_start and not P.dead_revive:               # X08
            return None, dead_start
        if ((l4 if P.dead_wick else c4)[w["end4"] + 1:j + 1] < w["l786"]).any():     # B09 B10
            return None, i0
        return w, dead_start

    def neck(self, pat, i):
        x0, y0, slope = pat["line"]
        return y0 + slope * (i - x0)

    # CORE K34 K35: ダブル・トリプル・三尊(P04-P13)
    def make_pattern(self, seq, t, a, start_from):  # CORE K38
        P = self.S.P
        if not seq or seq[-1][0] != "L":
            if len(seq) < 2 or seq[-2][0] != "L":
                return None
            seq = seq[:-1]
        if len(seq) >= 5:
            l1, h1, l2, h2, l3 = seq[-5:]
            if l1[1] >= start_from or P.pts_before_ok:          # P13
                v = [l1[2], l2[2], l3[2]]
                slope = (h2[2] - h1[2]) / (h2[1] - h1[1])
                line = (h1[1], h1[2], slope)
                kind = None
                if max(v) - min(v) <= P.tri_atr * a:
                    kind, low = "triple", min(v)
                elif min(v[0], v[2]) - v[1] > P.hs_atr * a:
                    kind, low = "hs", v[1]
                if kind:
                    stop_edge = min(v) if kind == "triple" else v[2]       # R01 R02
                    return dict(kind=kind, pts=[l1[1], l2[1], l3[1]], necks=[h1[1], h2[1]],
                                line=line, low=low, edge=stop_edge)
        if len(seq) >= 3:
            l1, h1, l2 = seq[-3:]
            if (l1[1] >= start_from or P.pts_before_ok) and abs(l1[2] - l2[2]) <= P.dbl_atr * a:
                low = min(l1[2], l2[2])
                return dict(kind="double", pts=[l1[1], l2[1]], necks=[h1[1]],
                            line=(h1[1], h1[2], 0.0), low=low, edge=low)
        return None

    # CORE K41: ローソク足(C01-C04)
    def candle(self, t):
        S, P = self.S, self.S.P
        o, h, l, c, a = S.M5_o[t], S.M5_h[t], S.M5_l[t], S.M5_c[t], S.M5_atr[t]
        po, pc = S.M5_o[t - 1], S.M5_c[t - 1]
        body = abs(c - o)
        up, dn = h - max(o, c), min(o, c) - l
        return dict(body_atr=body / a,
                    pin=bool(dn >= P.pin * body and dn > up and h > l),
                    engulf=bool(c > o and min(o, c) <= min(po, pc) and max(o, c) >= max(po, pc) and body > abs(pc - po)),
                    mid=bool(c > o and body >= P.conf_atr * a),
                    big=bool(body >= P.bigbar * a),
                    harami=bool(max(o, c) <= max(po, pc) and min(o, c) >= min(po, pc)),
                    long_counter_wick=bool(up > body))

    def emit(self, entry_kind, pat, t, wave, deep, fib_at, start_from, depth=None, n_touch=None):
        S, P, ix = self.S, self.S.P, self.ix
        T = ix["T"]
        sign = S.sign
        c, atr = S.M5_c, S.M5_atr
        m = pat["brk"]
        a = atr[t]
        jh4, jd, jw, jh1 = ix["H4"][t], ix["D"][t], ix["W"][t], ix["H1"][t]
        jf = jh1 if P.flip_tf == "H1" else jh4
        neck = self.neck(pat, m)
        entry = c[t]
        edge = pat["edge"]
        if P.edge_second and pat["kind"] != "hs":                      # R02 の別案
            edge = sorted(S.M5_l[i] for i in pat["pts"])[1]
        stop = edge - P.stop_atr * (S.H4_atr[jh4] if P.stop_h4atr else atr[m + 1])   # CORE K53 K54 K55
        # CORE K57 K52: R05(所有者 M162「直近の主要な線(反対側の直近の高値・安値)」)。
        # 「主要」= 4時間足の確定した山谷(左右5本)は AI の読み(R06)。波の端は別の列に残す。
        swings = [p[2] for p in S.snap["H4"][jh4] if p[0] == "H" and p[2] > entry]
        # round7 参考(読み方の違い): 全部の確定した山(交互に間引かない) / そのうち終値でまだ越えていない山
        conf = max(jh4 - P.k_h4 + 1, 0)
        cand_i = np.nonzero(S.h4piv[:conf])[0]
        raw = [float(S.H4_h[i]) for i in cand_i if S.H4_h[i] > entry]
        unbroken = [float(S.H4_h[i]) for i in cand_i
                    if S.H4_h[i] > entry and not (S.H4_c[i + 1:jh4 + 1] > S.H4_h[i]).any()]
        for group in (raw, unbroken):
            if wave["end"] > entry:
                group.append(float(wave["end"]))
        beyond = [x for x in swings if x > entry + (entry - stop)]   # 損切りの幅より先
        target_far = wave["end"]
        t_near = min(beyond) if beyond else target_far
        t_nearest = min(swings) if swings else target_far            # 参考: 条件なしの一番手前
        target = {"near": t_near, "far": target_far, "nearest": t_nearest}[P.target_mode]
        target_src = "波の端(手前の山谷がない)" if P.target_mode == "near" and not beyond else P.target_mode
        cost = P.cost_pips * P.pip
        rr_of = lambda x: (x - entry - cost) / (entry - stop + cost) if entry > stop else float("nan")
        rr = rr_of(target)

        def gap_band(lo, hi):
            g = max(0.0, wave["l618"] - hi, lo - wave["l50"])
            return 0.0 if g <= P.gap_pips * P.pip else g           # V02
        neck_gap = gap_band(neck, neck)
        fib_ok = fib_at is not None or P.fib_any
        zones = [z for z in S.flip_zones(jf) if P.flip_any_price or z["hi"] < wave["end"]]
        arrived = [z for z in zones if P.flip_no_arrive or (deep is not None and deep <= z["hi"])]
        pool = arrived

        def zgap(z):
            g = max(0.0, z["lo"] - neck, neck - z["hi"])
            return 0.0 if g <= P.gap_pips * P.pip else g
        z = min(pool, key=lambda z: (gap_band(z["lo"], z["hi"]), zgap(z), -z["m"])) if pool else None
        z_arr = z is not None and z in arrived
        flip_gap = gap_band(z["lo"], z["hi"]) if z else None
        nb = fib_ok and neck_gap == 0                                  # 型 × フィボ
        cb = fib_ok and z_arr and flip_gap == 0                        # 転換 × フィボ
        nz = next((y for y in sorted(arrived, key=lambda y: -y["m"]) if zgap(y) == 0), None)  # 型 × 転換
        # CORE K29 K30: 3つの根拠(幅0 = V02)
        if nb and cb and (not P.same_price or zgap(z) == 0):  # CORE K37
            count, combo = 3, "型+フィボ+転換"
        elif nb:
            count, combo = 2, "型+フィボ"
        elif nz is not None:
            count, combo = 2, "型+転換"
            z, flip_gap = nz, gap_band(nz["lo"], nz["hi"])
        elif cb:
            count, combo = 2, "フィボ+転換(型は帯の外)"
        else:
            count, combo = 1, "1つ"
        cd = self.candle(t)
        is_conf = lambda x: x["body_atr"] >= P.conf_atr and not (P.wick_rule and x["long_counter_wick"])
        conf_ok = is_conf(cd)                                          # CORE K42: N06 N08  # CORE K40
        if P.conf_either and entry_kind == "A":                        # E02 を外す: 抜けた足でもよい
            conf_ok = conf_ok or is_conf(self.candle(m))
        # CORE K27: ビルドアップ(N09)。損切りの蓄積は測れない(N10)
        bl = [i for i in range(max(0, m - 120), m - P.bu_k + 1) if S.bul[i]][-2:]
        buildup = len(bl) == 2 and S.M5_l[bl[1]] > S.M5_l[bl[0]]
        real_close = sign * entry
        nbar = max(1, P.crisis_min // P.tf_min)          # round7
        rng = S.M5_h[t - nbar + 1:t + 1] - S.M5_l[t - nbar + 1:t + 1]
        crisis = bool((rng >= P.crisis_atr * atr[t - nbar + 1:t + 1]).any())          # CORE K06
        interv = bool(P.interv_block and sign > 0 and real_close > P.interv)                            # CORE K05
        wdist, wprice, wlabel = S.walls(jd, jw, entry)                               # CORE K10
        wall = bool(wdist <= P.wall_atr * (S.H4_atr[jh4] if P.wall_h4atr else a))
        skip = []
        if P.min_count > 1 and (count < 2 or (combo.startswith("フィボ+転換") and not P.pair_ok)):
            skip.append("根拠が足りない")
        if P.need_buildup and not buildup:
            skip.append("ビルドアップがない")
        if entry_kind == "A" and not conf_ok and (P.need_confirm or (P.wick_only and cd["long_counter_wick"])):
            skip.append("確認足の条件に届かない")
        if crisis and P.crisis_block:
            skip.append("急変の後")
        if interv:
            skip.append("158円より上の買い")
        if wall and P.wall_block:
            skip.append("上位足の壁が近い")
        if not (rr >= P.rr_min):                                                     # CORE K56
            skip.append("リスクリワードが2.0未満")
        # ---- round7 変更1: 帯にいる時にできた型だけ(端の後の一番深い値が帯にあり、型がそれを含む)
        l = S.M5_l
        e5 = wave["end5"]
        ext = float(l[e5 + 1:t + 1].min()) if t > e5 else float("nan")
        lows = [float(l[i]) for i in pat["pts"]]
        after_end = pat["pts"][0] > e5
        in_band = bool(wave["l786"] - 1e-9 <= ext <= wave["l50"] + 1e-9)
        has_ext = bool(after_end and min(lows) <= ext + 1e-9)
        # ---- round7 変更6: 転換の線。型の一番外〜入る値段の間に線があるか(幅は型の足の ATR の0.5倍。AI)
        tol = P.line_tol * a
        plow = min(lows)
        zs = S.flip_zones(jf)
        on = [q for q in zs if q["hi"] + tol >= plow and q["lo"] - tol <= entry]
        strict = [q for q in zs if q["lo"] - tol <= entry <= q["hi"] + tol]
        line = min(on, key=lambda q: (max(0.0, q["lo"] - plow, plow - q["hi"]), -q["m"])) if on else None
        other = []
        if entry_kind == "A" and not conf_ok and (P.need_confirm or (P.wick_only and cd["long_counter_wick"])):
            other.append("確認足の条件に届かない")
        if crisis and P.crisis_block:
            other.append("急変の後")
        if interv:
            other.append("158円より上の買い")
        if wall and P.wall_block:
            other.append("上位足の壁が近い")
        iso = lambda i: str(pd.Timestamp(T[i]))
        t4 = ix["H4t"]
        pips = lambda x: round(x / P.pip, 1)
        row = dict(
            stream=self.stream, entry_kind=entry_kind, side=S.side,
            band_ok=bool(in_band and has_ext), in_band=in_band, has_ext=has_ext, ext_price=sign * ext,
            line_ok=bool(line), line_strict=bool(strict),
            line_lo=None if not line else min(sign * line["lo"], sign * line["hi"]),
            line_hi=None if not line else max(sign * line["lo"], sign * line["hi"]),
            line_a_h4=None if not line else line["a"], line_b_h4=None if not line else line["b"],
            rr_ok=bool(rr >= P.rr_min), other="・".join(other),
            rr_raw=None if not raw else round(rr_of(min(raw)), 2),
            rr_unbroken=None if not unbroken else round(rr_of(min(unbroken)), 2),
            pat_bars=int(m - pat["pts"][0] + 1), height_pips=pips(neck - plow),
            decision_i=t, decision_open_utc=iso(t),
            decision_close_utc=str(pd.Timestamp(T[t]) + pd.Timedelta("5min")),
            pattern=NAMES[(S.side, pat["kind"])], pattern_kind=pat["kind"],
            pattern_id=f"{S.side}-{pat['kind']}-{pat['pts'][-1]}",
            points=json.dumps([[int(i), round(float(sign * S.M5_l[i]), 3)] for i in pat["pts"]]),
            neck_points=json.dumps([[int(i), round(float(sign * S.M5_h[i]), 3)] for i in pat["necks"]]),
            neck_x0=int(pat["line"][0]), neck_y0=sign * pat["line"][1], neck_slope=sign * pat["line"][2],
            break_i=m, break_utc=iso(m), neck_at_break=sign * neck,
            break_width_atr=round((c[m] - neck) / atr[m], 2),
            atr5_pips=pips(a), atr4_pips=pips(S.H4_atr[jh4]),
            dow_w=JA[self.dow("W", jw)], dow_d=JA[self.dow("D", jd)],
            dow_h4=JA[self.dow("H4", jh4)], dow_h1=JA[self.dow("H1", jh1)],
            h4_j=int(jh4), h1_j=int(jh1), d_j=int(jd), w_j=int(jw),
            fib_start_h4=wave["start4"], fib_start_utc=str(pd.Timestamp(t4[wave["start4"]])),
            fib_start=sign * wave["start"], fib_end_h4=wave["end4"], fib_end_i=wave["end5"],
            fib_end_utc=iso(wave["end5"]), fib_end=sign * wave["end"],
            fib_382=sign * wave["l382"], fib_50=sign * wave["l50"], fib_618=sign * wave["l618"],
            fib_786=sign * wave["l786"],
            retrace_pct=None if deep is None else round(100 * (wave["end"] - deep) / (wave["end"] - wave["start"]), 1),
            fib_arrived_i=fib_at, search_from_i=start_from,
            flip_tf=P.flip_tf, flip_a_h4=z["a"] if z else None, flip_b_h4=z["b"] if z else None, flip_break_h4=z["m"] if z else None,
            flip_lo=min(sign * z["lo"], sign * z["hi"]) if z else None,
            flip_hi=max(sign * z["lo"], sign * z["hi"]) if z else None,
            flip_touches=z["touches"] if z else None, flip_breaks=z["breaks"] if z else None,
            flip_round_pips=pips(abs((z["lo"] + z["hi"]) / 2 - round((z["lo"] + z["hi"]) / 2))) if z else None,
            flip_arrived=bool(z is not None and z in arrived),
            neck_gap_pips=pips(neck_gap), neck_gap_atr=round(neck_gap / a, 2),
            flip_gap_pips=None if z is None else pips(flip_gap),
            flip_gap_atr=None if z is None else round(flip_gap / a, 2),
            reason_fib=fib_ok, reason_pattern=True, reason_flip=z_arr, reason_count=count, combo=combo,
            buildup=bool(buildup), stop_pile="未確認",
            candle_body_atr=round(cd["body_atr"], 2), candle_pin=cd["pin"], candle_engulf=cd["engulf"],
            candle_mid=cd["mid"], candle_big=cd["big"], candle_harami=cd["harami"],
            candle_long_counter_wick=cd["long_counter_wick"], confirm_ok=bool(conf_ok),
            retest_depth_atr=None if depth is None else round(depth, 2), retest_count=n_touch,
            entry=sign * entry, stop=sign * stop, stop_edge=sign * edge, target=sign * target,
            rr=None if not np.isfinite(rr) else round(rr, 2), target_src=target_src,
            target_far=sign * target_far, rr_far=rr_of(target_far),
            target_nearest=sign * t_nearest, rr_nearest=rr_of(t_nearest),
            crisis=crisis, intervention=interv, wall=wall, wall_price=sign * wprice,
            wall_label=wlabel, wall_pips=pips(wdist),
            skip="・".join(skip), enter=not skip,
            fundamentals="未収集", officials="未収集(円の通貨)", events="表なし",  # CORE K01
        )
        for key, v in row.items():
            if isinstance(v, (float, np.floating)):
                row[key] = round(float(v), 3)
        self.rows.append(row)

    def dow(self, tf, j):
        """表示用の向き(実際の値段の向き)。"""
        if j < 0:
            return "unknown"
        s = str(self.S.state[tf][j])
        return s if self.S.sign > 0 else FLIPSTATE[s]


def build_index(bars):
    m5 = bars["M5"]
    T = m5.t.values
    close = m5.end.values
    ix = {"T": T, "H4t": bars["H4"].t.values}
    for tf in ("H1", "H4", "D", "W"):
        ix[tf] = np.searchsorted(bars[tf].end.values, close, side="right") - 1
    h4 = bars["H4"]
    a = np.searchsorted(T, h4.t.values, side="left")
    b = np.searchsorted(close, h4.end.values, side="right")
    h, l = m5.h.values, m5.l.values
    ix["last5_of_h4"] = b - 1
    ix["hi5"] = {"long": np.array([x + int(np.argmax(h[x:y])) if y > x else x for x, y in zip(a, b)]),
                 "short": np.array([x + int(np.argmin(l[x:y])) if y > x else x for x, y in zip(a, b)])}
    ix["lo5"] = {"long": np.array([x + int(np.argmin(l[x:y])) if y > x else x for x, y in zip(a, b)]),
                 "short": np.array([x + int(np.argmax(h[x:y])) if y > x else x for x, y in zip(a, b)])}
    return ix


def prepare(P, until=None):  # CORE K07
    bars = load_bars(P)
    if until:
        bars = {k: v[v.end <= pd.Timestamp(until)].reset_index(drop=True) for k, v in bars.items()}
    states = {tf: dow_states(bars[tf], P.k_htf) for tf in ("H1", "D", "W")}
    st, snaps, ext, sub = push_states(bars["H4"], P.k_h4)          # 4時間足の向き(所有者 M166)
    states["H4"] = (st, snaps)
    if P.d_push:
        states["D"] = push_states(bars["D"], P.k_htf)[:2]
    ix = build_index(bars)
    ix["ext"], ix["sub"] = ext, sub
    return bars, states, ix


STREAMS = (("big", "大きい波(主の記録)"), ("small", "小さい波(別の記録)"))


def find(P, bars, states, ix, streams=("big", "small")):
    """場面の表と、波ごとの段の数。波の2つは混ぜない。"""
    funnels, rows = {s: Counter() for s in streams}, []
    for S in [Side(bars, s, P, states) for s in (1, -1)]:
        if S.side in P.keep_sides:
            S.held = held_end(S, ix)
        for stream in streams:
            Walker(S, ix, funnels[stream], rows, stream).run()
    df = pd.DataFrame(rows).sort_values(["stream", "decision_i", "side", "entry_kind", "pattern_id"])
    if not P.keep_dups:                                                    # X30
        df = df.drop_duplicates(["stream", "decision_i", "side", "entry_kind"], keep="last")
    df = df.reset_index(drop=True)
    df.insert(0, "scene_id", [f"S{i:05d}" for i in range(len(df))])
    return df, funnels


def funnel_text(df, funnels, n_bars):
    lines = []
    for stream, label in STREAMS:
        F, d = funnels[stream], df[df.stream == stream]
        lines += [f"== {label} ==",
                  f"全部の5分足, {n_bars}",
                  f"4時間足と日足の向きが分かる, {F['a2']}",
                  f"日足が4時間足と逆でない, {F['a3']}",
                  f"フィボの波が引ける(78.6%を越えていない), {F['a4']}",
                  f"帯か転換ラインに着いた後, {F['a5']}",
                  f"型を追っている間, {F['a6']}",
                  f"判断の足(入るか決める足), {len(d)} (抜けの次の足 {int((d.entry_kind == 'A').sum())} / "
                  f"戻って反発 {int((d.entry_kind == 'B').sum())})",
                  "  根拠の数: " + " / ".join(f"{n}つ {int((d.reason_count == n).sum())}" for n in (3, 2, 1))]
        e = d
        for name, mask in (("根拠がそろう(型+フィボ / 型+転換 / 3つ)", lambda x: ~x.skip.str.contains("根拠が足りない")),
                           ("抜けの次の足の実体が大きい(戻りの入りはそのまま)", lambda x: ~x.skip.str.contains("確認足")),
                           ("急な値動きの後でない", lambda x: ~x.crisis),
                           ("158円より上の買いでない", lambda x: ~x.intervention),
                           ("上の足の壁が近くない", lambda x: ~x.wall),
                           ("リスクリワード2.0以上(全部の決まりを通る)", lambda x: x.enter)):
            e = e[mask(e)]
            lines.append(f"  {name}, {len(e)}")
        lines.append(f"    通った中の根拠3つ {int((e.reason_count == 3).sum())} / 2つ {int((e.reason_count == 2).sum())}")
        lines.append(f"  確定の前にもう抜けていて捨てた型(のべ), {F['late']}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", help="この時刻より後のデータを捨てて走らせる(先読みの確かめ用)")
    ap.add_argument("--out", default=str(OUT / "scenes.csv"))
    args = ap.parse_args()
    P = Params()
    bars, states, ix = prepare(P, args.until)
    df, funnels = find(P, bars, states, ix)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    text = funnel_text(df, funnels, len(bars["M5"]))
    print(text)
    if not args.until:
        (OUT / "funnel.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
