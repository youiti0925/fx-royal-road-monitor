"""round21: round20 の脚の波(legwave)のまま、入りを「帯の中の反転の足」に替えた版。
波・流れ・帯の決まりは 19回目の土台 + 「半分より多くが1本の脚は使わない」。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない。
python entry21.py run <段>
"""
import os
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad"
sys.path.insert(0, str(HERE))
import legwave as W          # round20 のまま(読むだけ)

import numpy as np
import pandas as pd

F = W.F
PR = F.PR
OUT = HERE.parent / "round21"
# 段: (波の足, 入る足, 上の足, 中くらいの足)。S7 は M15 と M5 の間の足が無いので中くらいの図も5分足
LADDERS = {"S1": ("H1", "M5", "H4", "M15"), "S2": ("M30", "M5", "H4", "M15"), "S6": ("H1", "M15", "H4", "M30"),
           "S7": ("M15", "M5", "H1", "M5"), "S5": ("H4", "M15", "D", "H1"), "S4": ("H1", "M1", "H4", "M15")}
W.LADDERS.update(LADDERS)
ORDER = ("S1", "S2", "S6", "S7", "S5", "S4")
ZONES = {"z50": (0.50, 0.618), "z38": (0.382, 0.618), "z786": (0.382, 0.786)}
ZLABEL = {"z50": "50〜61.8%", "z38": "38.2〜61.8%", "z786": "38.2〜78.6%"}
RULES = {"ANY": "4種類のどれか", "STRICT": "実体が ATR×1.0 以上の足だけ", "NEXT": "参考: 次の足が高値を越えて閉じてから",
         "ALTPIN": "参考: ピンバーを別の定義に"}
ONE_BAR = 0.5
PIN_WICK, PIN_UP = 2.0, 0.5      # AIの仮定
BIG = 1.0                        # 資料 K42 (ATR×1.0)
STOP = W.STOP                    # 所有者 (ATR×0.5)
RR = 2.0                         # 資料 K56
TYPES = ("P", "E", "H", "L")


def scan(C, D):
    """legwave.stage1 の写し。違い: 押しの底の足そのものも候補にする(t>=L)、1本の脚の印、押しごとの数え上げ。"""
    sign, h, l, c, a, times, tend = D.sign, D.h, D.l, D.c, D.a, D.times, D.tend
    wh, wl, wa, wt, wend = D.wh, D.wl, D.wa, D.wt, D.wend
    zw = C.zw if sign > 0 else [W.mirror_snap(s) for s in C.zw]
    wtrend = [sign * W.trend_of(s)[0] for s in C.zw]
    utrend = [sign * W.trend_of(s)[0] for s in C.zu]
    jw = np.searchsorted(wend, tend, side="right") - 1
    ju = np.searchsorted(C.U.end.values, tend, side="right") - 1
    side = "long" if sign > 0 else "short"
    recs, shares = {}, {}
    sets = {k: set() for k in ["legs", "trend"] + [f"{x}_{z}" for z in ZONES for x in ("zleg", "zpull")]}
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
            if max(after, partial) > peak:
                p = pc
                break
        if j < 0 or p < 0 or not np.isfinite(a[t]) or not np.isfinite(wa[j]):
            start_p, e5 = -1, -1
            continue
        if p != start_p:
            start_p = p
            x0, x1 = np.searchsorted(times, wt[p]), np.searchsorted(times, wend[p])
            i0 = int(x0 + np.argmin(l[x0:x1]))
            if i0 >= t:
                start_p, e5 = -1, -1
                continue
            e5 = i0 + 1 + int(np.argmax(h[i0 + 1:t + 1]))
            dead = "dead" not in PR.OFF and bool((c[i0 + 1:t + 1] < wl[p]).any())
            L = e5 + 1 + int(np.argmin(l[e5 + 1:t + 1])) if e5 < t else -1
        else:
            if c[t] < wl[p] and "dead" not in PR.OFF:
                dead = True
            if h[t] > h[e5]:
                e5, L = t, -1
            elif L < 0 or l[t] < l[L]:
                L = t
        if dead:
            continue
        start, end = wl[p], h[e5]
        if end <= start:
            continue
        p = int(p)
        sets["legs"].add((side, p))
        if not (("tall" in PR.OFF or end - start >= W.TALL * wa[j]) and ("h1dow" in PR.OFF or wtrend[j] == 1)
                and ju[t] >= 0 and ("h4" in PR.OFF or utrend[ju[t]] != -1)):
            continue
        key = (i0, e5, p)
        if key not in shares:     # 脚を波の足ごとに分けて一番大きい1本の割合
            w = np.searchsorted(wt, times[i0:e5 + 1], side="right")
            cut = np.r_[0, np.nonzero(np.diff(w))[0] + 1]
            one = np.maximum.reduceat(h[i0:e5 + 1], cut) - np.minimum.reduceat(l[i0:e5 + 1], cut)
            shares[key] = float(one.max() / (end - start))
        if shares[key] > ONE_BAR and "onebar" not in PR.OFF:
            continue
        sets["trend"].add((side, p))
        if L < 0:
            continue
        ret = (end - l[L]) / (end - start)
        for z, (lo, hi) in ZONES.items():
            if lo <= ret <= hi:
                sets[f"zleg_{z}"].add((side, p))
                sets[f"zpull_{z}"].add((side, p, e5))
        if "zone" in PR.OFF or 0.382 <= ret <= 0.786:
            recs[t] = (j, p, i0, e5, L, float(ret), float(start), float(end), shares[key])
    return recs, sets


def candle_flags(o, h, l, c, a):
    """買いの向きの配列から、判断の足 t の型。どれも t までの足だけ。"""
    prev = lambda x, k=1: np.r_[np.full(k, np.nan), x[:-k]]
    ap = prev(a)
    body = c - o
    bull = body > 1e-9
    up, lw = h - np.maximum(o, c), np.minimum(o, c) - l
    ok = bull & (up <= body + 1e-9)          # 上の長いひげがある足は使わない(K42。長い=実体より長い は AIの仮定)
    o1, c1, o2, c2, h2 = prev(o), prev(c), prev(o, 2), prev(c, 2), prev(h, 2)
    P = bull & (lw >= PIN_WICK * body - 1e-9) & (up <= PIN_UP * body + 1e-9)
    PA = bull & (lw >= PIN_WICK * body - 1e-9) & (c >= l + (2 / 3) * (h - l) - 1e-9)
    E = ok & (c1 < o1) & (o <= c1 + 1e-9) & (c >= o1 - 1e-9) & (body > (o1 - c1) + 1e-9)
    mother = c2 < o2
    inside = (np.maximum(o1, c1) <= o2 + 1e-9) & (np.minimum(o1, c1) >= c2 - 1e-9) & (np.abs(c1 - o1) < (o2 - c2) - 1e-9)
    H = ok & mother & inside & (c > h2 + 1e-9)
    Lg = ok & (body >= BIG * ap - 1e-9)
    big = bull & (body >= BIG * ap - 1e-9)
    return dict(P=P, PA=PA, E=E, H=H, L=Lg, big=big, body_atr=body / ap, range_atr=(h - l) / ap)


class Ladder:
    def __init__(self, P, bars, name):
        self.name = name
        self.C = W.context(P, bars, name)
        self.D, self.recs, self.sets, self.flags = {}, {}, {}, {}
        for s in (1, -1):
            D = W.side_data(self.C, s)
            E = self.C.E if s > 0 else W.mirror(self.C.E)
            D.o = E.o.values
            M = self.C.M if s > 0 else W.mirror(self.C.M)
            D.mo = M.o.values
            self.D[s] = D
            self.recs[s], self.sets[s] = scan(self.C, D)
            self.flags[s] = candle_flags(D.o, D.h, D.l, D.c, D.a)

    def candidates(self, zone, rule):
        """帯・型の決まりを通った足(利確÷損切りはまだ見ない)。判断の足の順。"""
        lo, hi = ZONES[zone]
        rows = []
        for s in (1, -1):
            D, f, recs = self.D[s], self.flags[s], self.recs[s]
            pin = f["PA"] if rule == "ALTPIN" else f["P"]
            masks = dict(P=pin, E=f["E"], H=f["H"], L=f["L"])
            if rule == "STRICT":
                masks = {k: v & f["big"] for k, v in masks.items()}
            anym = masks["P"] | masks["E"] | masks["H"] | masks["L"]

            def valid(t):
                """t の足が帯の中の反転の足なら (型, 脚の記録, 帯の中の安値の足)。"""
                r = recs.get(t)
                if r is None or not anym[t]:
                    return None
                j, p, i0, e5, L, ret, start, end, share = r
                if ret > hi:
                    return None
                kinds, low_at = [], None
                for k in TYPES:
                    if not masks[k][t]:
                        continue
                    b = t - 1 if k == "H" else t          # はらみ足は中の小さい足の安値を見る
                    if b <= e5 or (end - D.l[b]) / (end - start) < lo:
                        continue
                    kinds.append(k)
                    low_at = b if low_at is None else max(low_at, b)
                return (kinds, r, low_at) if kinds else None

            for t0 in sorted(recs):
                v = valid(t0)
                if v is None:
                    continue
                kinds, r, b = v
                t = t0
                if rule == "NEXT":
                    t = t0 + 1
                    r2 = recs.get(t)
                    if r2 is None or (r2[1], r2[3]) != (r[1], r[3]) or r2[5] > hi or not D.c[t] > D.h[t0]:
                        continue
                    r = r2
                j, p, i0, e5, L, ret, start, end, share = r
                if D.adj[[t, t - 1, L]].any():
                    continue
                if D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:
                    continue
                entry, stop, tgt = D.c[t], D.l[L] - STOP * D.a[t], end
                if not entry > stop:
                    continue
                k0 = t0
                # 説明用の印(決まりには使わない): 中くらいの足の直近の確定足が、端より後の一番安い所を更新した陰線
                n = int(np.searchsorted(D.mend, D.tend[t], side="right"))
                m0 = int(np.searchsorted(D.mt, D.times[e5], side="right"))
                falling = bool(n - 1 > m0 and D.mc[n - 1] < D.mo[n - 1] and D.ml[n - 1] <= D.ml[m0:n].min() + 1e-9)
                rv = lambda x: round(float(s * x), PR.DEC)
                rows.append(dict(
                    side="long" if s > 0 else "short", i=t, candle_i=k0, time=str(pd.Timestamp(D.tend[t])), j=j, start_p=p,
                    start_i=i0, end_i=e5, low_i=L, types="+".join(kinds), retrace_low=round(ret, 4),
                    retrace_candle=round(float((end - D.l[b]) / (end - start)), 4), one_share=round(share, 3),
                    wave_start=rv(start), wave_end=rv(end), leg_pips=round(float((end - start) * PR.SCALE), 1), low=rv(D.l[L]),
                    entry=rv(entry), stop=rv(stop), target=rv(tgt), stop_pips=round(float((entry - stop) * PR.SCALE), 1),
                    target_pips=round(float((tgt - entry) * PR.SCALE), 1), rr=round(float((tgt - entry) / (entry - stop)), 6),
                    minutes=round(float((D.tend[t] - D.times[L]) / np.timedelta64(1, "m")), 1), bars_from_low=int(t - L),
                    body_atr=round(float(f["body_atr"][k0]), 3), range_atr=round(float(f["range_atr"][k0]), 3),
                    mid_still_falling=falling))
        df = pd.DataFrame(rows)
        if len(df):
            df = df.sort_values(["i", "side"]).reset_index(drop=True)
        return df


def trades(cand, rr=RR):
    """押し(同じ脚の同じ端)ごとに、利確÷損切りが rr 以上の最初の足。"""
    if not len(cand):
        return cand
    d = cand[cand.rr >= rr - 1e-9] if rr else cand
    d = d.drop_duplicates(["side", "start_p", "end_i"]).drop_duplicates(["i", "side"])
    return d.reset_index(drop=True)


def pkl(name):
    return F.CACHE / f"res21_{name}.pkl"


def run(name):
    P = F.params()
    bars = F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    Ld = Ladder(P, bars, name)
    res, funnel = {}, {}
    sets = {k: Ld.sets[1][k] | Ld.sets[-1][k] for k in Ld.sets[1]}
    for z in ZONES:
        for rule in RULES:
            cand = Ld.candidates(z, rule)
            tr = trades(cand)
            first = cand.drop_duplicates(["side", "start_p", "end_i"]) if len(cand) else cand
            res[z, rule] = tr
            keys = lambda d, cols: set(map(tuple, d[cols].values.tolist())) if len(d) else set()
            funnel[z, rule] = dict(
                legs=len(sets["legs"]), trend=len(sets["trend"]), zone_legs=len(sets[f"zleg_{z}"]),
                zone_pulls=len(sets[f"zpull_{z}"]), candle_legs=len(keys(cand, ["side", "start_p"])),
                candle_pulls=len(keys(cand, ["side", "start_p", "end_i"])), rr_legs=len(keys(tr, ["side", "start_p"])),
                rr_pulls=len(tr), first_only_rr=int((first.rr >= RR - 1e-9).sum()) if len(first) else 0)
    with open(pkl(name), "wb") as fh:
        pickle.dump(dict(res=res, funnel=funnel), fh)
    OUT.mkdir(parents=True, exist_ok=True)
    res["z38", "ANY"].assign(ladder=name).to_csv(OUT / f"scenes_{name}.csv", index=False, encoding="utf-8-sig")
    print(name, {f"{z}_{r}": len(v) for (z, r), v in res.items()}, funnel["z38", "ANY"], flush=True)


def load(name):
    with open(pkl(name), "rb") as fh:
        return pickle.load(fh)


if __name__ == "__main__":
    run(sys.argv[2])
