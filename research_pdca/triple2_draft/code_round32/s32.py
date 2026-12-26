"""round32: 小さい版の掃除。round25 / round28 の部品を読んで使い、条件を1つずつ切り替える。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない(判断の足より後の足は読まない。
ただし資料K28「次の足の確認」は、次の足が閉じた時を判断の足にする)。
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[2]
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/r32")
os.environ.setdefault("TRIPLE2_CACHE", str(SCR / "cache"))
sys.path.insert(0, str(ROOT / "code_round25"))
sys.path.insert(0, str(ROOT / "code_round28"))
import entry25 as G
import shapes28 as S

import numpy as np
import pandas as pd

E, B, W, F = G.E, G.B, G.W, G.F
OUT = ROOT / "round32"
PAGE = REPO / "docs/research/round32/index.html"
MONTHS = 42
HOLES = [("2023-06-30", "2023-07-10"), ("2024-08-23", "2024-09-02"), ("2024-12-13", "2025-01-13"), ("2025-06-20", "2025-06-28")]
CAL_TYPES = ("FOMC", "BOJ", "CPI", "PCE", "NFP", "GDP")

# True = その条件を使う
BASE25 = dict(wave=True, upper=True, zone=True, zone_hi=0.618, tall=True, onebar=True, wbars=True, hole=True, adj=True,
              r3=True, t1=True, t2=True, bounce=True, c2six=True, margin=0.0, rr=2.0)
AI_DROP = dict(tall=False, onebar=False, wbars=False, hole=False, adj=False, r3=False, t1=False, t2=False, bounce=False, c2six=False)
NOMARGIN = dict(BASE25, **AI_DROP)
BASE32 = dict(NOMARGIN, margin=0.3)


def load(build_only=False):
    P = F.params()
    bars = F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    for d in bars.values():
        for col in ("o", "h", "l", "c", "atr"):
            d[col] = d[col].astype(float)
    return P, bars


def scan(C, D, wave=True, upper=True):
    """entry21.scan の写し。脚の高さ3倍と「1本が半分超」はここでは切らず記録だけ。流れの2条件は切り替え。"""
    sign, h, l, c, a, times, tend = D.sign, D.h, D.l, D.c, D.a, D.times, D.tend
    wh, wl, wa, wt, wend = D.wh, D.wl, D.wa, D.wt, D.wend
    zw = C.zw if sign > 0 else [W.mirror_snap(s) for s in C.zw]
    wtrend = [sign * W.trend_of(s)[0] for s in C.zw]
    utrend = [sign * W.trend_of(s)[0] for s in C.zu]
    jw = np.searchsorted(wend, tend, side="right") - 1
    ju = np.searchsorted(C.U.end.values, tend, side="right") - 1
    recs, shares = {}, {}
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
            dead = bool((c[i0 + 1:t + 1] < wl[p]).any())
            L = e5 + 1 + int(np.argmin(l[e5 + 1:t + 1])) if e5 < t else -1
        else:
            if c[t] < wl[p]:
                dead = True
            if h[t] > h[e5]:
                e5, L = t, -1
            elif L < 0 or l[t] < l[L]:
                L = t
        if dead:
            continue
        start, end = wl[p], h[e5]
        if end <= start or L < 0:
            continue
        p = int(p)
        if wave and wtrend[j] != 1:
            continue
        if upper and not (ju[t] >= 0 and utrend[ju[t]] != -1):
            continue
        ret = (end - l[L]) / (end - start)
        if not 0.382 <= ret <= 0.786:
            continue
        key = (i0, e5, p)
        if key not in shares:
            w = np.searchsorted(wt, times[i0:e5 + 1], side="right")
            cut = np.r_[0, np.nonzero(np.diff(w))[0] + 1]
            one = np.maximum.reduceat(h[i0:e5 + 1], cut) - np.minimum.reduceat(l[i0:e5 + 1], cut)
            shares[key] = float(one.max() / (end - start))
        recs[t] = (j, p, i0, e5, L, float(ret), float(start), float(end), shares[key])
    return recs


class Lad:
    def __init__(self, P, bars, name, T):
        self.X = G.Ladder(P, bars, name)          # 25回目の部品(足・山谷・穴・15分足の向き直り)
        self.name, self.T, self.cache = name, T, {}
        self.entry = B.LADDERS[name][1]

    def recs(self, s, wave, upper):
        k = (s, wave, upper)
        if k not in self.cache:
            self.cache[k] = scan(self.X.C, self.X.D[s], wave, upper)
        return self.cache[k]

    def c3(self, s, t, r, bounce, margin):
        D, sl = self.X.D[s], self.X.sl3b[s]
        L = r[4]
        x = int(np.searchsorted(sl, L, side="right"))
        m = None
        while x < len(sl) and sl[x] + 3 <= t:
            i = int(sl[x])
            if D.l[i] > D.l[L] and i >= L + 2 and (not bounce or D.h[L + 1:i].max() - D.l[L] >= G.BOUNCE * D.a[t]):
                m = i
                break
            x += 1
        if m is None:
            return None
        nb = L + 1 + int(np.argmax(D.h[L + 1:m]))
        level = D.h[nb]
        if not broke(D, t, level, margin) or any_broke(D, m + 3, t, level, margin):
            return None
        low3 = nb + 1 + int(np.argmin(D.l[nb + 1:t + 1]))
        if not D.l[low3] > D.l[L]:
            return None
        return dict(level=level, a1=nb, a2=low3, a3=m)

    def c2(self, s, t, r, six, margin):
        D, sh = self.X.D[s], self.X.sh3b[s]
        e5, L = r[3], r[4]
        if six and t - L < 6:
            return None
        x = int(np.searchsorted(sh, L)) - 1
        if x < 0 or sh[x] <= e5 or sh[x] + 3 > t:
            return None
        m = int(sh[x])
        level = D.h[m]
        if not broke(D, t, level, margin) or any_broke(D, L + 1, t, level, margin):
            return None
        return dict(level=level, a1=m, a2=-1, a3=-1)


def broke(D, t, level, margin):
    return bool(D.c[t] > level + margin * D.a[t]) if margin else bool(D.c[t] > level)


def any_broke(D, i, t, level, margin):
    return bool((D.c[i:t] > level + margin * D.a[i:t]).any())


def spans_hole(Ld, i0, t):
    D = Ld.X.D[1]
    a, b = pd.Timestamp(D.times[i0]), pd.Timestamp(D.tend[t])
    return any(a < pd.Timestamp(y) and b > pd.Timestamp(x) for x, y in HOLES)


def make_row(Ld, s, t, r, ref, level, form, stop_low=None, **extra):
    """入り1件。ref = 損切りの基準の足。利確は波の先(直近の端)。"""
    D = Ld.X.D[s]
    j, p, i0, e5, L, ret, start, end, share = r
    entry, stop = D.c[t], D.l[ref] - B.STOP * D.a[t]
    if not entry > stop:
        return None
    rv = lambda v: round(float(s * v), 3)
    return dict(side="long" if s > 0 else "short", ladder=Ld.name, form=form, i=int(t), time=str(pd.Timestamp(D.tend[t])),
                j=int(j), start_p=int(p), start_i=int(i0), end_i=int(e5), low_i=int(L), ref_i=int(ref),
                pull_end=str(pd.Timestamp(D.times[e5]).floor("1h")), retrace=round(float(ret), 4), wave_start=rv(start),
                wave_end=rv(end), low=rv(D.l[L]), entry=rv(entry), stop=rv(stop), target=rv(end), level=rv(level),
                stop_pips=round(float((entry - stop) * 100), 1), target_pips=round(float((end - entry) * 100), 1),
                rr=round(float((end - entry) / (entry - stop)), 6),
                dead=bool((D.l[ref + 1:t + 1] <= stop).any()), data_hole=spans_hole(Ld, i0, t), **extra)


def gen(Ld, cfg):
    """C3・C2 の候補の行(形ごと・押しごとの最初を選ぶ前)。"""
    X, rows = Ld.X, []
    for s in (1, -1):
        D, recs = X.D[s], Ld.recs(s, cfg["wave"], cfg["upper"])
        waiting = {}
        for t in sorted(recs):
            r = recs[t]
            j, p, i0, e5, L, ret, start, end, share = r
            if cfg["zone"] and not (G.LO <= ret <= cfg["zone_hi"]):
                continue
            if cfg["r3"] and D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:
                continue
            mk = None

            def keep(row):
                nonlocal mk
                if cfg["rr"] and row["rr"] < cfg["rr"] - 1e-9:
                    return
                mk = mk or X.marks(s, t, r)
                if cfg["adj"] and mk["adj_new"]:
                    return
                if cfg["hole"] and mk["span_hole"]:
                    return
                if cfg["wbars"] and mk["wbars"] < G.MINBARS:
                    return
                if cfg["onebar"] and mk["one_share"] > 0.5 + 1e-9:
                    return
                if cfg["tall"] and not end - start >= 3.0 * D.wa[j]:
                    return
                if cfg["t1"] and not Ld.T.at(D.tend[t], s)["b3"]:
                    return
                rows.append(row)

            for form in ("C3", "C2"):
                x = Ld.c3(s, t, r, cfg["bounce"], cfg["margin"]) if form == "C3" else Ld.c2(s, t, r, cfg["c2six"], cfg["margin"])
                if not cfg["t2"]:
                    if x:
                        row = make_row(Ld, s, t, r, L, x["level"], form, low3_i=x["a2"], a1=x["a1"])
                        if row:
                            keep(row)
                    continue
                key = (form, p, e5, L)          # 25回目の「15分足の向き直りを待つ」形
                if x and key not in waiting:
                    row = make_row(Ld, s, t, r, L, x["level"], form)
                    if row and (not cfg["rr"] or row["rr"] >= cfg["rr"] - 1e-9):
                        waiting[key] = [x, False]
                w = waiting.get(key)
                if w and not w[1] and D.c[t] > w[0]["level"] and X.turn(s, t, L):
                    row = make_row(Ld, s, t, r, L, w[0]["level"], form, low3_i=w[0]["a2"], a1=w[0]["a1"])
                    if row and (not cfg["rr"] or row["rr"] >= cfg["rr"] - 1e-9):
                        mk = mk or X.marks(s, t, r)
                        if not (cfg["adj"] and mk["adj_new"]):
                            keep(row)
                            w[1] = True
    return rows


def gen_shapes(Ld, cfg, npts):
    """旗・三角・くさびの線を終値で ATR×0.3 抜けた足で入る(shapes28)。損切りは形の中の一番安い所の下。"""
    X, rows = Ld.X, []
    for s in (1, -1):
        D, recs = X.D[s], Ld.recs(s, cfg["wave"], cfg["upper"])
        h, l, c, a = (np.asarray(x, float) for x in (D.h, D.l, D.c, D.a))
        sh, sl = S.pivots(h, l)
        for t in sorted(recs):
            r = recs[t]
            j, p, i0, e5, L, ret, start, end, share = r
            if not (G.LO <= ret <= cfg["zone_hi"]):
                continue
            _, hit = S.detect(h, l, c, a, sh, sl, t, e5, end - start, G.MINBARS, 136, npts=npts)
            if not hit:
                continue
            line = lambda i: h[hit["s"]] + (h[hit["b"]] - h[hit["s"]]) / (hit["b"] - hit["s"]) * (i - hit["s"])
            row = make_row(Ld, s, t, r, hit["low_bar"], line(t), "SH", low3_i=-1, a1=-1, shape=hit["shape"],
                           s_i=hit["s"], b_i=hit["b"], c1_i=hit["c1"], c2_i=hit["c2"])
            if row and row["rr"] >= cfg["rr"] - 1e-9:
                rows.append(row)
    return rows


def choose(rows):
    """形ごと・押しごとに最初の1回 → 同じ向き1時間以内は1つ(25回目と同じ選び方)。"""
    if not len(rows):
        return pd.DataFrame()
    d = pd.DataFrame(rows)
    parts = [E.once(d[(d.ladder == n) & (d.form == f)]) for n in ("S1", "S6") for f in ("C3", "C2", "SH")]
    d = G.union([x for x in parts if len(x)])
    d.insert(0, "number", range(1, len(d) + 1))
    return d


class Book:
    def __init__(self, P, bars):
        self.P, self.bars = P, bars
        self.T = G.Trend(P, bars)
        self.lad = {n: Lad(P, bars, n, self.T) for n in ("S1", "S6")}

    def rows(self, cfg, shapes=0):
        out = []
        for n, Ld in self.lad.items():
            out += gen(Ld, cfg)
            if shapes:
                out += gen_shapes(Ld, cfg, shapes)
        return out
