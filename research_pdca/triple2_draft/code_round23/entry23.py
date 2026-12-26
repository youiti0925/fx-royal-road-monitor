"""round23: round22 の C3 と C2(6本以上)に、切り替え式の足切り F1〜F5 を付ける。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない。
python entry23.py run <段>     段ごとの候補(全部の足切りの印つき)を作り、場面の表を書く
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad"
os.environ.setdefault("TRIPLE2_CACHE", SCRATCH + "/round23_cache")
import entry22 as E

import numpy as np
import pandas as pd

B, W, F = E.B, E.W, E.F
OUT = B.HERE.parent / "round23"
LADDERS = B.LADDERS
ORDER = ("S1", "S6", "S2", "S5")
ZONE = "z38"
LO, HI = E.ZONES[ZONE]
HOLE_H = np.timedelta64(6, "h")          # AIの仮定(今回の指示)
BOUNCE = 1.0                              # AIの仮定: 戻りの高さ ATR(入る足)×1.0
MINBARS = 6                               # AIの仮定: 脚は波の足で6本以上
STEP = 0.5                                # AIの仮定: 山2つ・谷2つの差 ATR(波の足)×0.5
EDGE = 0.10                               # AIの仮定: 帯の幅の10%


def holes(m1t):
    """1分足の抜けのうち、週末(金21時〜日22時 UTC)の分を引いても 6 時間を超える物。(抜ける前の最後, 抜けた後の最初)。"""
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


class Ladder(E.Ladder):
    def __init__(self, P, bars, name):
        super().__init__(P, bars, name)
        h = holes(bars["M1"].t.values)
        self.ha = np.array([x[0] for x in h], dtype="datetime64[ns]")
        self.hb = np.array([x[1] for x in h], dtype="datetime64[ns]")
        self.sh3b, self.sl3b, self.cnt = {}, {}, {}
        for s in (1, -1):
            D = self.D[s]
            hi, lo = W.pivot_flags(D.h, D.l, 3)
            self.sh3b[s], self.sl3b[s] = np.nonzero(hi)[0], np.nonzero(lo)[0]
        self.snap = {1: self.C.zw, -1: [W.mirror_snap(x) for x in self.C.zw]}

    # ---- 入りの形。mode: "m0" = 22回目のまま / "k2","k3" = F2(戻りの高さ、上がった安値の左右の本数)
    def c3m(self, s, t, r, mode):
        if mode == "m0":
            return self.c3(s, t, r)
        D = self.D[s]
        k = 2 if mode == "k2" else 3
        sl = self.sl[s] if k == 2 else self.sl3b[s]
        L = r[4]
        x = int(np.searchsorted(sl, L, side="right"))
        m = None
        while x < len(sl) and sl[x] + k <= t:
            i = int(sl[x])
            if D.l[i] > D.l[L] and i >= L + 2 and D.h[L + 1:i].max() - D.l[L] >= BOUNCE * D.a[t]:
                m = i
                break
            x += 1
        if m is None:
            return None
        nb = L + 1 + int(np.argmax(D.h[L + 1:m]))
        level = D.h[nb]
        if not D.c[t] > level or (D.c[m + k:t] > level).any():
            return None
        low3 = nb + 1 + int(np.argmin(D.l[nb + 1:t + 1]))
        if not D.l[low3] > D.l[L]:
            return None
        return dict(level=level, a1=nb, a2=low3, a3=m, types="")

    def c2m(self, s, t, r, mode):
        if mode != "k3":
            return self.c2(s, t, r, 6)
        D, sh = self.D[s], self.sh3b[s]
        e5, L = r[3], r[4]
        if t - L < 6:
            return None
        x = int(np.searchsorted(sh, L)) - 1
        if x < 0 or sh[x] <= e5 or sh[x] + 3 > t:
            return None
        m = int(sh[x])
        level = D.h[m]
        if not D.c[t] > level or (D.c[L + 1:t] > level).any():
            return None
        return dict(level=level, a1=m, a2=-1, a3=-1, types="")

    # ---- 足切りの材料(どれも t まで)
    def marks(self, s, t, r):
        D = self.D[s]
        j, p, i0, e5, L, ret, start, end, share = r
        w = np.searchsorted(D.wt, D.times[i0:e5 + 1], side="right")
        wbars = int(len(np.unique(w)))
        span_hole = bool(((self.ha >= D.times[i0]) & (self.hb < D.tend[t])).any())
        # 週末のすきま: 22回目(次の足を見る)と、今回(t より後を見ない)
        gap = lambda i: i > 0 and D.times[i] - D.times[i - 1] > np.timedelta64(3, "h")
        adj_old = bool(D.adj[[t, t - 1, L]].any())
        adj_new = bool(any(gap(i) or (i + 1 <= t and gap(i + 1)) for i in (t, t - 1, L)))
        snap = self.snap[s][j]
        hs = [x for x in snap if x[0] == "H"][-2:]
        ls = [x for x in snap if x[0] == "L"][-2:]
        step = min(abs(hs[1][2] - hs[0][2]), abs(ls[1][2] - ls[0][2])) if len(hs) == 2 and len(ls) == 2 else 0.0
        # 上げの脚2本: 確定した山谷に今の脚の先を足して、山3つ・谷3つが順に高い
        seq = list(snap)
        if not any(x[0] == "H" and x[2] >= end - 1e-9 and x[1] > p for x in seq):
            W.push_pivot(seq, "H", j + 1, end)
        h3 = [x[2] for x in seq if x[0] == "H"][-3:]
        l3 = [x[2] for x in seq if x[0] == "L"][-3:]
        two = len(h3) == 3 and len(l3) == 3 and h3[0] < h3[1] < h3[2] and l3[0] < l3[1] < l3[2]
        return dict(wbars=wbars, one_share=round(float(share), 4), span_hole=span_hole, adj_old=adj_old, adj_new=adj_new,
                    step_atr=round(float(step / D.wa[j]), 4), two_legs=bool(two),
                    zone_edge=bool(ret - LO <= EDGE * (HI - LO) + 1e-9))

    def cands(self):
        """形が出て、帯と利確2倍を通った足の全部(押しごとに1つにする前)。"""
        rows = []
        for s in (1, -1):
            D, recs = self.D[s], self.recs[s]
            for t in sorted(recs):
                r = recs[t]
                j, p, i0, e5, L, ret, start, end, share = r
                if ret > HI or ret < LO:
                    continue
                if D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:
                    continue
                mk = None
                for form, fn in (("C3", self.c3m), ("C2", self.c2m)):
                    for mode in ("m0", "k2", "k3"):
                        x = fn(s, t, r, mode)
                        if not x:
                            continue
                        row = self.row(s, t, r, x, L, ZONE)
                        if not row:
                            continue
                        mk = mk or self.marks(s, t, r)
                        if mk["adj_old"] and mk["adj_new"]:
                            continue
                        rows.append(dict(ladder=self.name, form=form, mode=mode, **row, **mk))
        return pd.DataFrame(rows)


def passing(d, f1=False, f2=None, f3=None, f4a=False, f4b=False):
    """足切りを通った候補 → 押しごとに最初の1回。f2: None/"k2"/"k3"。f3: None か 1本の割合の上限。"""
    d = d[d["mode"] == (f2 or "m0")]
    d = d[~(d.adj_new if f1 else d.adj_old)]
    if f1:
        d = d[~d.span_hole]
    if f3:
        d = d[(d.wbars >= MINBARS) & (d.one_share <= f3 + 1e-9)]
    if f4a:
        d = d[d.step_atr >= STEP - 1e-9]
    if f4b:
        d = d[d.two_legs]
    return E.once(d)


ALL = dict(f1=True, f2="k3", f3=0.4, f4a=True, f4b=True)
FILTERS = {
    "なし(22回目のまま)": {},
    "F1 だけ": dict(f1=True),
    "F2 だけ(3本)": dict(f2="k3"),
    "F2 だけ(2本)": dict(f2="k2"),
    "F3 だけ(40%)": dict(f3=0.4),
    "F3 だけ(50%)": dict(f3=0.5),
    "F4 だけ": dict(f4a=True, f4b=True),
    "F4 前半だけ(山谷の差)": dict(f4a=True),
    "F4 後半だけ(脚2本)": dict(f4b=True),
    "全部(F1+F2 3本+F3 40%+F4)": ALL,
    "全部・F2 を2本": dict(ALL, f2="k2"),
    "全部・F3 を50%": dict(ALL, f3=0.5),
    "全部から F1 を抜く": dict(ALL, f1=False),
    "全部から F2 を抜く": dict(ALL, f2=None),
    "全部から F3 を抜く": dict(ALL, f3=None),
    "全部から F4 を抜く": dict(ALL, f4a=False, f4b=False),
    "全部・F4 は山谷の差だけ": dict(ALL, f4b=False),
}


def union(frames, hours=1):
    """いくつかの表を合わせ、同じ向きで前に残した物から1時間以内は1つにする(早い方)。"""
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


def cache_file(name):
    return Path(SCRATCH) / f"cands23_{name}.pkl"


def run(name):
    P = F.params()
    bars = F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    Ld = Ladder(P, bars, name)
    c = Ld.cands()
    c.to_pickle(cache_file(name))
    # 再現の確認: 足切りなしは22回目の C3 / C2_6 と同じ行
    ref = pd.read_csv(B.HERE.parent / "round22" / f"scenes_{name}.csv", encoding="utf-8-sig")
    for form, v in (("C3", "C3"), ("C2", "C2_6")):
        a, b = passing(c[c.form == form]), ref[ref.variant == v]
        ka, kb = set(zip(a.time, a.side, a.stop)), set(zip(b.time, b.side, b.stop.round(3)))
        print(name, form, "round22", len(b), "now", len(a), "same", ka == kb, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.concat([passing(c[c.form == f], **ALL) for f in ("C3", "C2")]).to_csv(
        OUT / f"scenes_{name}.csv", index=False, encoding="utf-8-sig")
    if name == "S1":
        pd.DataFrame([dict(last_minute_before=str(pd.Timestamp(a)), first_minute_after=str(pd.Timestamp(b)),
                           hours=round((b - a) / np.timedelta64(1, "h"), 1)) for a, b in zip(Ld.ha, Ld.hb)]
                     ).to_csv(OUT / "holes.csv", index=False, encoding="utf-8-sig")
        print("holes", len(Ld.ha))


if __name__ == "__main__":
    run(sys.argv[2])
