"""round25: round23 の C3・C2 を写し、流れの見方(T1)・15分足の向き直り(T2)・F3 の緩め(T3)を切り替える。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない。
python entry25.py run    段 S1・S6 の候補を作る(キャッシュに保存)
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad"
import entry22 as E

import numpy as np
import pandas as pd

B, W, F = E.B, E.W, E.F
PR = F.PR
OUT = B.HERE.parent / "round25"
ORDER = ("S1", "S6")
ZONE = "z38"
LO, HI = E.ZONES[ZONE]
HOLE_H = np.timedelta64(6, "h")          # AIの仮定(23回目のまま)
BOUNCE = 1.0                              # AIの仮定
MINBARS = 6                               # AIの仮定
STEP = 0.5                                # AIの仮定
TURN_BARS = 3                             # AIの仮定(今回の指示): 底の15分足の後に閉じた15分足の数
PROG_K = 1.0                              # AIの仮定(今回の指示): 日足ATR の倍率
MA_S, MA_L, MA_SL = 20, 75, 5             # AIの仮定: 本数(資料に無い)、傾きは5本前と比べる
DAY_H1 = 24                               # 1日 = 1時間足24本(週末は数えない)


def holes(m1t):
    """1分足の抜けのうち、週末の分を引いても 6 時間を超える物(23回目のまま)。"""
    m1t = np.asarray(m1t)
    out = []
    for k in np.nonzero(np.diff(m1t) > HOLE_H)[0]:
        a, b = pd.Timestamp(m1t[k]), pd.Timestamp(m1t[k + 1])
        fri = (a - pd.Timedelta(days=(a.weekday() - 4) % 7)).normalize() + pd.Timedelta(hours=21)
        weekend = pd.Timedelta(0)
        while fri < b:
            weekend += max(pd.Timedelta(0), min(b, fri + pd.Timedelta(hours=49)) - max(a, fri))
            fri += pd.Timedelta(days=7)
        if (b - a) - weekend > pd.Timedelta(HOLE_H):
            out.append((np.datetime64(a), np.datetime64(b)))
    return out


class Trend:
    """T1 の候補。時刻 T までに閉じた足だけを使う。"""

    def __init__(self, P, bars):
        self.h1, self.h4, self.d = bars["H1"], bars["H4"], bars["D"]
        lu = F.low_first(self.h4, bars["M1"], 5)[0]
        self.z4 = W.zigzag(self.h4, 5, lu)
        c = self.h1.c.astype(float)
        self.c1 = c.values
        self.ms = c.rolling(MA_S).mean().values
        self.ml = c.rolling(MA_L).mean().values

    def at(self, T, side):
        s = 1 if side in (1, "long") else -1
        T = np.datetime64(pd.Timestamp(T))
        j = int(np.searchsorted(self.h1.end.values, T, side="right")) - 1
        u = int(np.searchsorted(self.h4.end.values, T, side="right")) - 1
        k = int(np.searchsorted(self.d.end.values, T, side="right")) - 1
        a = bool(u >= 0 and s * W.trend_of(self.z4[u])[0] == 1)
        out = dict(a=a)
        # a2: 資料 K14。直近の谷(売りは山)を4時間足の終値で割っていない
        kind = "L" if s > 0 else "H"
        last = [p[2] for p in self.z4[u] if p[0] == kind] if u >= 0 else []
        out["a2"] = bool(a and last and s * (self.h4.c.iloc[u] - last[-1]) > 0)
        for n in (3, 5):
            i = j - n * DAY_H1
            out[f"b{n}"] = bool(i >= 0 and k >= 0 and s * (self.c1[j] - self.c1[i]) >= PROG_K * self.d.atr.iloc[k])
            out[f"d{n}"] = bool(a and out[f"b{n}"])
        out["c"] = bool(j >= MA_SL and s * (self.ms[j] - self.ml[j]) > 0 and s * (self.ms[j] - self.ms[j - MA_SL]) > 0
                        and s * (self.ml[j] - self.ml[j - MA_SL]) > 0)
        return out


class Ladder(E.Ladder):
    def __init__(self, P, bars, name):
        super().__init__(P, bars, name)
        h = holes(bars["M1"].t.values)
        self.ha = np.array([x[0] for x in h], dtype="datetime64[ns]")
        self.hb = np.array([x[1] for x in h], dtype="datetime64[ns]")
        self.sh3b, self.sl3b = {}, {}
        for s in (1, -1):
            D = self.D[s]
            hi, lo = W.pivot_flags(D.h, D.l, 3)
            self.sh3b[s], self.sl3b[s] = np.nonzero(hi)[0], np.nonzero(lo)[0]
        self.snap = {1: self.C.zw, -1: [W.mirror_snap(x) for x in self.C.zw]}
        m = bars["M15"]
        self.q_t, self.q_end = m.t.values, m.end.values
        q = {k: m[k].astype(float).values for k in ("h", "l", "c")}
        self.q_hi = {1: q["h"], -1: -q["l"]}
        self.q_c = {1: q["c"], -1: -q["c"]}

    # ---- T2: 15分足で向き直りが見える
    def turn(self, s, t, L):
        D = self.D[s]
        low_bar = int(np.searchsorted(self.q_t, D.times[L], side="right")) - 1
        last = int(np.searchsorted(self.q_end, D.tend[t], side="right")) - 1
        return bool(low_bar >= 0 and last - low_bar >= TURN_BARS and self.q_c[s][last] > self.q_hi[s][low_bar])

    # ---- 入りの形(round23 のまま)
    def c3m(self, s, t, r, mode):
        if mode == "m0":
            return self.c3(s, t, r)
        D = self.D[s]
        sl = self.sl3b[s]
        L = r[4]
        x = int(np.searchsorted(sl, L, side="right"))
        m = None
        while x < len(sl) and sl[x] + 3 <= t:
            i = int(sl[x])
            if D.l[i] > D.l[L] and i >= L + 2 and ("bounce" in PR.OFF or D.h[L + 1:i].max() - D.l[L] >= BOUNCE * D.a[t]):
                m = i
                break
            x += 1
        if m is None:
            return None
        nb = L + 1 + int(np.argmax(D.h[L + 1:m]))
        level = D.h[nb]
        if not D.c[t] > level or ("first" not in PR.OFF and (D.c[m + 3:t] > level).any()):
            return None
        low3 = nb + 1 + int(np.argmin(D.l[nb + 1:t + 1]))
        if not D.l[low3] > D.l[L]:
            return None
        return dict(level=level, a1=nb, a2=low3, a3=m, types="")

    def c2m(self, s, t, r, mode):
        if mode == "m0":
            return self.c2(s, t, r, 6)
        D, sh = self.D[s], self.sh3b[s]
        e5, L = r[3], r[4]
        if t - L < 6 and "c2bars" not in PR.OFF:
            return None
        x = int(np.searchsorted(sh, L)) - 1
        if x < 0 or sh[x] <= e5 or sh[x] + 3 > t:
            return None
        m = int(sh[x])
        level = D.h[m]
        if not D.c[t] > level or ("first" not in PR.OFF and (D.c[L + 1:t] > level).any()):
            return None
        return dict(level=level, a1=m, a2=-1, a3=-1, types="")

    def marks(self, s, t, r):
        D = self.D[s]
        j, p, i0, e5, L, ret, start, end, share = r
        w = np.searchsorted(D.wt, D.times[i0:e5 + 1], side="right")
        span_hole = bool(((self.ha >= D.times[i0]) & (self.hb < D.tend[t])).any())
        gap = lambda i: i > 0 and D.times[i] - D.times[i - 1] > np.timedelta64(3, "h")
        adj_old = bool(D.adj[[t, t - 1, L]].any())
        adj_new = bool(any(gap(i) or (i + 1 <= t and gap(i + 1)) for i in (t, t - 1, L)))
        snap = self.snap[s][j]
        hs = [x for x in snap if x[0] == "H"][-2:]
        ls = [x for x in snap if x[0] == "L"][-2:]
        step = min(abs(hs[1][2] - hs[0][2]), abs(ls[1][2] - ls[0][2])) if len(hs) == 2 and len(ls) == 2 else 0.0
        seq = list(snap)
        if not any(x[0] == "H" and x[2] >= end - 1e-9 and x[1] > p for x in seq):
            W.push_pivot(seq, "H", j + 1, end)
        h3 = [x[2] for x in seq if x[0] == "H"][-3:]
        l3 = [x[2] for x in seq if x[0] == "L"][-3:]
        two = len(h3) == 3 and len(l3) == 3 and h3[0] < h3[1] < h3[2] and l3[0] < l3[1] < l3[2]
        return dict(wbars=int(len(np.unique(w))), one_share=round(float(share), 4), span_hole=span_hole, adj_old=adj_old,
                    adj_new=adj_new, step_atr=round(float(step / D.wa[j]), 4), two_legs=bool(two),
                    zone_edge=bool(ret - LO <= 0.10 * (HI - LO) + 1e-9))

    def cands(self):
        """mode m0 / k3 = round23 と同じ。mode k3w = k3 の形が出た後、15分足の向き直りを待って入る。"""
        rows = []
        for s in (1, -1):
            D, recs = self.D[s], self.recs[s]
            waiting = {}
            for t in sorted(recs):
                r = recs[t]
                j, p, i0, e5, L, ret, start, end, share = r
                if "zone" not in PR.OFF and (ret > HI or ret < LO):
                    continue
                if "r3" not in PR.OFF and D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:
                    continue
                mk = None

                def add(form, mode, row):
                    nonlocal mk
                    mk = mk or self.marks(s, t, r)
                    if "gap" in PR.OFF or not (mk["adj_old"] and mk["adj_new"]):
                        rows.append(dict(ladder=self.name, form=form, mode=mode, t2=self.turn(s, t, L), **row, **mk))

                for form, fn in (("C3", self.c3m), ("C2", self.c2m)):
                    key = (form, p, e5, L)
                    for mode in ("m0", "k3"):
                        x = fn(s, t, r, mode)
                        if not x:
                            continue
                        row = self.row(s, t, r, x, L, ZONE)
                        if not row:
                            continue
                        add(form, mode, row)
                        if mode == "k3" and key not in waiting:
                            waiting[key] = [x, False]
                    w = waiting.get(key)
                    if w and not w[1] and D.c[t] > w[0]["level"] and self.turn(s, t, L):
                        row = self.row(s, t, r, w[0], L, ZONE)
                        if row:
                            m2 = self.marks(s, t, r)
                            if "gap" in PR.OFF or not m2["adj_new"]:
                                add(form, "k3w", row)
                                w[1] = True
        return pd.DataFrame(rows)


def passing(d, f1=False, f2=None, f3=None, f4a=False, f4b=False, t2=None, t1=None):
    """足切り → 押しごとに最初の1回。f3: None / 0.4 / 0.5 / "off"(何も切らない)。t2: None / "strict" / "wait"。
    t1: 流れの候補の名前(d に列がある)。"""
    mode = "k3w" if t2 == "wait" else ("k3" if f2 else "m0")
    d = d[d["mode"] == mode]
    if "gap" not in PR.OFF:
        d = d[~(d.adj_new if f1 else d.adj_old)]
    if f1 and "hole" not in PR.OFF:
        d = d[~d.span_hole]
    if f3 and f3 != "off":
        if "wbars" not in PR.OFF:
            d = d[d.wbars >= MINBARS]
        if "onebar" not in PR.OFF:
            d = d[d.one_share <= f3 + 1e-9]
    if f4a:
        d = d[d.step_atr >= STEP - 1e-9]
    if f4b:
        d = d[d.two_legs]
    if t2 == "strict":
        d = d[d.t2]
    if t1:
        d = d[d["t_" + t1]]
    return E.once(d)


def union(frames, hours=1):
    d = pd.concat([x for x in frames if len(x)]) if any(len(x) for x in frames) else pd.DataFrame()
    if not len(d):
        return d
    d = d.assign(_t=pd.to_datetime(d.time)).sort_values(["_t", "side", "form", "ladder"], kind="stable")
    last, keep = {}, []
    for t, side in zip(d._t, d.side):
        ok = side not in last or t - last[side] > pd.Timedelta(hours=hours)
        keep.append(ok)
        if ok:
            last[side] = t
    return d[keep].drop(columns="_t").reset_index(drop=True)


def scenes(c, **flags):
    """c: 段ごとの候補。S1+S6、C3+C2、同じ向き1時間以内は1つ。"""
    return union([passing(c[n][c[n].form == f], **flags) for n in ORDER for f in ("C3", "C2")])


def build():
    P = F.params()
    bars = F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    for d in bars.values():          # 打ち切り試験の作り直しでは object 型になることがある
        for col in ("o", "h", "l", "c", "atr"):
            d[col] = d[col].astype(float)
    T = Trend(P, bars)
    out = {}
    for n in ORDER:
        c = Ladder(P, bars, n).cands()
        tr = pd.DataFrame([T.at(t, s) for t, s in zip(c.time, c.side)]).add_prefix("t_")
        out[n] = pd.concat([c.reset_index(drop=True), tr], axis=1)
    return P, bars, T, out


def cache_file():
    return Path(SCRATCH) / "cands25.pkl"


if __name__ == "__main__":
    import pickle
    P, bars, T, c = build()
    with open(cache_file(), "wb") as fh:
        pickle.dump(c, fh)
    print({n: len(x) for n, x in c.items()})
