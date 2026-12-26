"""別の手法: 最後の上げ(下げ)の版(40回目の T2 を移した物)。大きい波の版とは混ぜない。合計もしない。
所有者 M167「どっちもありだと思う」M168: B(底からの上げ全部)を主にし、A(最後の上げだけ)は別に記録する。
波: 4時間足が同じ向きの間の、最後の確定した谷(天井)から一番高い(安い)所まで。押しが帯 Z01(38.2〜78.6%)で、
形(finder.py・shapes.py の決まりのまま)ができ、4時間足が同じ向き(K08)の時だけ。根拠2つ以上(50%以上の帯・形・昔の線)。
利確の線は2通りで別々に数える: far = 波全体の端(大きい波が続いていない時はこの波の端)、near = 値段をはさむ直近の4時間足の波の端。
使い方: python lastleg.py --out <フォルダ> [--cut N]    (--cut: N回分を、1分足を判断の時で切って作り直して比べる)
成績と、判断の足より後の値動きは計算しない。"""
import argparse
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
import pandas as pd

import finder as F
import lines as L
import record as Rc
import rules as Q
import targets as G
from common import pivot_flags


class Leg(F._Side):
    """最後の上げ(A の波)。finder._Side の波の決め方だけを替える。"""

    def __init__(self, P, bars, ctx, ix, sign):
        super().__init__(P, bars, ctx, ix, sign)
        self.plow, self.k = np.nonzero(pivot_flags(self.H4h, self.H4l, P.k_h4)[1])[0], P.k_h4
        self.memo = {}

    def foot(self, e4, j):
        if (e4, j >= e4) not in self.memo:
            p = self.plow[:np.searchsorted(self.plow, min(e4, j) - self.k)]
            self.memo[(e4, j >= e4)] = int(p[-1]) + int(np.argmin(self.H4l[p[-1]:min(e4, j) + 1])) if len(p) else -1
        return self.memo[(e4, j >= e4)]

    def wave(self, t):
        j, jd = self.ix["H4"][t], self.ix["D"][t]
        if j < 0 or jd < 0 or not np.isfinite(self.a[t]) or self.state[j] != "up":
            return None
        e4 = int(self.ix["ext"][j])
        end, e5 = self.H4h[e4], int(self.hi_bar[e4])
        s = self.last[j] + 1
        if s <= t:
            q = s + int(np.argmax(self.h[s:t + 1]))
            if self.h[q] > end:
                e4, end, e5 = int(j) + 1, self.h[q], q
        i0 = self.foot(e4, int(j))
        if i0 < 0 or end <= self.H4l[i0] or e5 >= t:
            return None
        return F.SimpleNamespace(i0=i0, e4=e4, e5=e5, start=self.H4l[i0], end=end, j=int(j), jd=int(jd))


def leg_rows(P, bars, ctx):
    """候補の行。形の探し方は大きい波の版と同じで、波だけ Leg に替える。"""
    keep, F._Side = F._Side, Leg
    try:
        return pd.concat([F.pattern_rows(P, bars, ctx), F.shape_rows(P, bars, ctx)], ignore_index=True)
    finally:
        F._Side = keep


class Kit:
    def __init__(self, end=None):
        self.P = F.Params(end)
        self.bars = F.load_bars(self.P)
        self.ctx = F.context(self.P, self.bars)
        ix = F.build_index(self.bars, self.ctx[1])
        a = (self.P, self.bars, self.ctx)
        self.J = Q.Judge(self.P, self.bars, leg_rows(*a))
        self.book = self.J.book
        self.leg = {s: Leg(*a, ix, s) for s in (1, -1)}
        self.big = {s: F._Side(*a, ix, s) for s in (1, -1)}
        self.memo = {}

    def good_lines(self, sign, n):
        """人が使う線(40回目): 2回以上抑えられ(①)、強く突破され(②)、後で床として止まった(③)4時間足の横の線のうち、
        タッチ3点以上・ブレイク3回未満。値はその時の4時間足 n 本まで。戻り値: (安い側, 高い側) の組。"""
        if (sign, n) not in self.memo:
            s0 = max(0, n - L.PERIOD - 10)
            d = self.book.side[sign]["H4"].iloc[s0:n]
            out = set()
            if n > 30:
                l, h, c, atr = d.l.values, d.h.values, d.c.values, d.atr.values
                hs = L.swings(d)[0]
                hs = hs[hs >= max(0, len(d) - L.PERIOD)]
                for x, a in enumerate(hs):
                    for b in hs[x + 1:]:
                        if not abs(h[a] - h[b]) <= L.SAME * atr[min(b + L.K, len(d) - 1)]:
                            continue
                        lo, hi = min(h[a], h[b]), max(h[a], h[b])
                        if (c[a:b + 1] > hi).any():
                            continue
                        broke = np.nonzero(c[b + 1:] >= hi + L.FLIP_BREAK * atr[b + 1:])[0]
                        if not len(broke):
                            continue
                        m = b + 1 + int(broke[0])
                        if (c[m + 1:] < lo).any():
                            continue
                        back = (l[m + 1:] <= hi + L.SAME * atr[m + 1:]) & (l[m + 1:] >= lo - L.SAME * atr[m + 1:]) & (c[m + 1:] > hi)
                        if not back.any():
                            continue
                        f = L.four_filters(d, [], (lo + hi) / 2)
                        if f["strong"] and not f["worn"]:
                            out.add((round(float(lo), 5), round(float(hi), 5)))
            self.memo[(sign, n)] = out
        return self.memo[(sign, n)]

    def judge(self, r):
        """資料の決まり(40回目の T2)。通れば True。"""
        x = self.J.record(r)
        s = 1 if r.side == "long" else -1
        good = self.good_lines(s, self.book.closed("H4", np.datetime64(pd.Timestamp(r.time))))
        flips = [z for z in x["flips"] if (round(z["lo"], 5), round(z["hi"], 5)) in good]
        x = dict(x, flips=flips, axis_c=bool(flips), line_below=bool(x["line_below"]))
        if not all(rule(r, x, True) for k, rule in Q.RULES.items() if k not in ("K30", "K40", "K27")):
            return False
        if x["reversal"] is None or (r.kind not in Rc.RETURNS and not x["buildup"]):     # K40・K27
            return False
        axes = int(Q.AXIS_A_FROM <= r.retrace <= F.ZONE[1]) + 1 + int(x["axis_c"])       # K30
        return axes >= Q.AXES_MIN and x["favour"]["H4"] == 1                              # K08

    def built(self):
        """決まりを通った形(利確の倍率の前)。"""
        d = self.J.rows
        back = d.kind.isin(Rc.RETURNS)
        d = pd.concat([d[back], Q.next_bar(self.book, d[~back].reset_index(drop=True))], ignore_index=True)
        d = d.astype({k: int for k in ("i", "brk_i", "end_i", "low_i", "wave_end_h4", "wave_start_h4")})
        d = Q.higher_zone(d)
        keep = []
        for r in d.itertuples():                           # 78.6% を4時間足の終値で超えた波は終わり
            X = self.leg[1 if r.side == "long" else -1]
            w = X.wave(int(r.i))
            keep.append(w is not None and not (X.H4c[w.e4 + 1:w.j + 1] < w.end - self.P.fib_end * (w.end - w.start)).any())
        d = d[np.array(keep, bool)]
        d = Q.line_stop(self.book, d)
        d = d[[not Q.dead(self.book, r) for r in d.itertuples()]].sort_values(["i", "side"])
        d = d[np.array([self.judge(r) for r in d.itertuples()], bool)]
        return d[(d.kind != "T") & (d["shape"].fillna("") != "tri_sym")]   # 38回目の目の確かめで悪かった2つは入れない(AI の仮定)

    def choose(self):
        """{"far": 表, "near": 表}。1つの首の線で抜け1回と戻り1回まで(C06)、そのあと利確が X02 倍以上。"""
        d = Q.one_line(self.built().reset_index(drop=True))
        far, near = [], []
        for r in d.itertuples():
            s = 1 if r.side == "long" else -1
            w = self.big[s].wave(int(r.i))
            far.append(r.wave_end if w is None or w.end < s * r.wave_end else round(float(s * w.end), 3))
            i = G.figure_wave(self.book, r)
            near.append(r.wave_end if i is None else round(float(s * self.book.side[s]["H4"].h.values[i]), 3))
        out = {}
        for name, g in (("far", far), ("near", near)):
            q = d.assign(g1=g, stop=d.stop3)
            out[name] = Q.rr_filter(q)
        return out


COLS = ["side", "time", "kind", "form", "entry", "stop", "g1", "rr", "neck", "low", "retrace", "wave_start", "wave_end", "end_i"]


def summary(out):
    weeks = len(pd.period_range("2022-01-03", "2025-06-30", freq="W-SUN")) - 1
    rows = []
    for name, d in out.items():
        k = len(set(Q.opportunities(d))) if len(d) else 0
        rows.append(dict(手法="最後の波の版(大きい波の版とは別。合計しない)", 利確の線_AIの仮定={"far": "遠い線", "near": "近い線"}[name],
                         入り=len(d), 別々の機会=k, 週に=round(k / weeks, 2), 買い=int((d.side == "long").sum()), 売り=int((d.side == "short").sum())))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cut", type=int, default=0)
    a = ap.parse_args()
    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = Kit().choose()
    t = summary(out)
    print(t.to_string(index=False), flush=True)
    t.to_csv(out_dir / "lastleg_table.csv", index=False, encoding="utf-8-sig")
    pd.concat([d[COLS].assign(利確の線={"far": "遠い線", "near": "近い線"}[k]) for k, d in out.items()]).to_csv(out_dir / "lastleg_entries.csv", index=False, encoding="utf-8-sig")
    if a.cut:
        os.environ["TRIPLE2_CACHE"] = tempfile.mkdtemp(prefix="lastleg_cut_")
        full, bad = out["far"], 0
        for n in sorted({round(k * (len(full) - 1) / max(1, a.cut - 1)) for k in range(a.cut)}):
            r = full.iloc[n]
            cut = Kit(end=r.time)
            assert cut.bars["M1"].t.max() < pd.Timestamp(r.time)
            got = cut.choose()["far"][COLS].astype(str).values.tolist()
            want = full[full.i <= r.i][COLS].astype(str).values.tolist()
            bad += got != want
            print(f"切って作り直し {r.time}: {'同じ' if got == want else '違う'}", flush=True)
        print("違い", bad)
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
