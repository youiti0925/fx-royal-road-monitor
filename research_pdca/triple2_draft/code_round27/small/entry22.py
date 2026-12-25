"""round22: round21 の波・流れ・帯のまま、入り方を作り分ける(小さい版)。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない。
python entry22.py run <段>
"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import entry21 as B          # round21 の写し(波・帯・足の型はそのまま使う)

import numpy as np
import pandas as pd

W, F = B.W, B.F
PR = F.PR
OUT = B.HERE.parent / "round22"
LADDERS = B.LADDERS
ORDER = ("S1", "S2", "S6", "S7", "S5")
ZONES = {"z38": (0.382, 0.618), "z50": (0.50, 0.618)}
ZLABEL = {"z38": "38.2〜61.8%", "z50": "50〜61.8%"}
VARIANTS = ("C0", "C1", "C2_3", "C2_6", "C2_12", "C2_6r", "C3", "C3h", "C4")
VNAME = {"C0": "C0 反転の足1本(21回目)", "C1": "C1 大きい足+次の足で高値越え", "C2_3": "C2 小さい山越え(3本以上)",
         "C2_6": "C2 小さい山越え(6本以上)", "C2_12": "C2 小さい山越え(12本以上)", "C2_6r": "参考: C2 6本以上・越え直しも可",
         "C3": "C3 安値が上がってから(損切り=一番下)", "C3h": "C3 同(損切り=上がった安値)", "C4": "C4 C3+一番下に根拠あり"}
K = 2                  # 小さい山谷の左右の本数(今回の指示)
SIZE = 1.0             # 実体・ひげの大きさ ATR倍(AIの仮定)
TWICE, TWICE_GAP = 0.5, 6   # 2回試し: ATR×0.5以内、6本以上離れる(AIの仮定。前の回の値)
MIDN = 6


class Ladder(B.Ladder):
    def __init__(self, P, bars, name):
        super().__init__(P, bars, name)
        self.sh, self.sl, self.ma = {}, {}, self.C.M.atr.values
        for s in (1, -1):
            D = self.D[s]
            hi, lo = W.pivot_flags(D.h, D.l, K)
            self.sh[s], self.sl[s] = np.nonzero(hi)[0], np.nonzero(lo)[0]

    # ---- 1本の足 t での各入り方。どれも t までの足だけ。戻り値: dict(印) か None
    def c1(self, s, t, r, lo):
        D, f = self.D[s], self.flags[s]
        t0 = t - 1
        r0 = self.recs[s].get(t0)
        if r0 is None or (r0[1], r0[3]) != (r[1], r[3]) or r0[5] > 0.618 or not D.c[t] > D.h[t0]:
            return None
        j, p, i0, e5, L, ret, start, end, share = r0
        ap = D.a[t0 - 1]
        big = f["body_atr"][t0] >= SIZE - 1e-9
        pin = f["P"][t0] and (min(D.o[t0], D.c[t0]) - D.l[t0]) >= SIZE * ap - 1e-9
        kinds = []
        for k in B.TYPES:
            if not f[k][t0] or not (big or (k == "P" and pin)):
                continue
            b = t0 - 1 if k == "H" else t0
            if b <= e5 or (end - D.l[b]) / (end - start) < lo:
                continue
            kinds.append(k)
        if not kinds:
            return None
        return dict(level=D.h[t0], a1=t0, a2=-1, a3=-1, types="+".join(kinds))

    def c2(self, s, t, r, need, recross=False):
        D, sh = self.D[s], self.sh[s]
        e5, L = r[3], r[4]
        if t - L < need:
            return None
        x = int(np.searchsorted(sh, L)) - 1           # 下げの途中の最後の小さい山(端より後、一番下より前)
        if x < 0 or sh[x] <= e5 or sh[x] + K > t:
            return None
        m = int(sh[x])
        level = D.h[m]
        if not D.c[t] > level:
            return None
        if recross:
            if D.c[t - 1] > level:
                return None
        elif (D.c[L + 1:t] > level).any():
            return None
        return dict(level=level, a1=m, a2=-1, a3=-1, types="")

    def c3(self, s, t, r):
        D, sl = self.D[s], self.sl[s]
        L = r[4]
        x = int(np.searchsorted(sl, L, side="right"))
        m = None
        while x < len(sl) and sl[x] + K <= t:
            if D.l[sl[x]] > D.l[L] and sl[x] >= L + 2:
                m = int(sl[x])
                break
            x += 1
        if m is None:
            return None
        nb = L + 1 + int(np.argmax(D.h[L + 1:m]))
        level = D.h[nb]
        if not D.c[t] > level or (D.c[m + K:t] > level).any():
            return None
        low3 = nb + 1 + int(np.argmin(D.l[nb + 1:t + 1]))       # 戻りの山より後の一番安い足(上がった安値)
        if not D.l[low3] > D.l[L]:          # 一番下と同じ値まで戻った物は「上がった安値」ではない
            return None
        return dict(level=level, a1=nb, a2=low3, a3=m, types="")

    def base_at_low(self, s, t, r, x):
        """C4: 一番下に反転の足があるか、2回試している。"""
        D, f, sl = self.D[s], self.flags[s], self.sl[s]
        e5, L = r[3], r[4]
        candle = bool(f["P"][L] or any(f[k][b] for k in ("E", "H", "L") for b in (L, L + 1) if b <= t))
        before = [i for i in sl[(sl > e5) & (sl <= L - TWICE_GAP)] if D.l[i] - D.l[L] <= TWICE * D.a[L]]
        m = x["a2"]
        twice = bool(before) or bool(m - L >= TWICE_GAP and D.l[m] - D.l[L] <= TWICE * D.a[L])
        return candle, twice

    def row(self, s, t, r, x, stop_i, zone):
        D = self.D[s]
        j, p, i0, e5, L, ret, start, end, share = r
        lo, hi = ZONES[zone]
        entry, stop, tgt = D.c[t], D.l[stop_i] - B.STOP * D.a[t], end
        if not entry > stop or ("rr" not in PR.OFF and (tgt - entry) / (entry - stop) < B.RR - 1e-9):
            return None
        n = int(np.searchsorted(D.mend, D.tend[t], side="right"))
        slope = -np.polyfit(np.arange(MIDN), D.mc[n - MIDN:n], 1)[0] / self.ma[n - 1]
        rv = lambda v: round(float(s * v), PR.DEC)
        level = x.get("level")
        pt = lambda i: int(x.get(i, -1))
        return dict(
            side="long" if s > 0 else "short", i=t, time=str(pd.Timestamp(D.tend[t])), j=j, start_p=p, start_i=i0, end_i=e5,
            low_i=L, stop_i=int(stop_i), a1=pt("a1"), a2=pt("a2"), a3=pt("a3"), types=x.get("types", ""),
            retrace_low=round(float(ret), 4), wave_start=rv(start), wave_end=rv(end), low=rv(D.l[L]), entry=rv(entry),
            stop=rv(stop), target=rv(tgt), level=np.nan if level is None else rv(level),
            stop_pips=round(float((entry - stop) * PR.SCALE), 1), target_pips=round(float((tgt - entry) * PR.SCALE), 1),
            rr=round(float((tgt - entry) / (entry - stop)), 6),
            minutes=round(float((D.tend[t] - D.times[L]) / np.timedelta64(1, "m")), 1), bars_from_low=int(t - L),
            entry_retrace=round(float((end - entry) / (end - start)), 4),
            outside_zone=bool((end - entry) / (end - start) < lo - 1e-9),
            over_1atr=np.nan if level is None else float(entry - level > D.a[t]),
            mid_slope_against=round(float(slope), 4), low_in_last3=bool(t - L <= 2))

    def build(self, zone):
        lo, hi = ZONES[zone]
        rows = {v: [] for v in VARIANTS if v != "C0"}
        for s in (1, -1):
            D, recs = self.D[s], self.recs[s]
            for t in sorted(recs):
                r = recs[t]
                j, p, i0, e5, L, ret, start, end, share = r
                if ret > hi or D.adj[[t, t - 1, L]].any():
                    continue
                if D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:
                    continue
                found = {}
                x = self.c1(s, t, r, lo)
                if x:
                    found["C1"] = (x, L)
                if ret >= lo:
                    for v, need, rc in (("C2_3", 3, False), ("C2_6", 6, False), ("C2_12", 12, False), ("C2_6r", 6, True)):
                        x = self.c2(s, t, r, need, rc)
                        if x:
                            found[v] = (x, L)
                    x = self.c3(s, t, r)
                    if x:
                        found["C3"] = (x, L)
                        found["C3h"] = (x, x["a2"])
                        candle, twice = self.base_at_low(s, t, r, x)
                        if candle or twice:
                            found["C4"] = (dict(x, types="+".join((["足"] if candle else []) + (["2回"] if twice else []))), L)
                for v, (x, stop_i) in found.items():
                    row = self.row(s, t, r, x, stop_i, zone)
                    if row:
                        rows[v].append(row)
        out = {v: once(pd.DataFrame(x)) for v, x in rows.items()}
        # C0 は21回目そのまま(行を同じ形に直すだけ)
        c0 = B.trades(self.candidates(zone, "ANY"))
        rows0 = []
        for q in c0.itertuples():
            s = 1 if q.side == "long" else -1
            row = self.row(s, q.i, self.recs[s][q.i], dict(types=q.types, a1=q.candle_i), q.low_i, zone)
            assert abs(row["stop"] - q.stop) < 0.2 * PR.PIP and abs(row["entry"] - q.entry) < 0.2 * PR.PIP
            rows0.append(row)
        out["C0"] = pd.DataFrame(rows0)
        return out


def once(d):
    """押し(同じ脚の同じ端)ごとに最初の1回。"""
    if not len(d):
        return d
    d = d.sort_values(["i", "side"]).drop_duplicates(["side", "start_p", "end_i"]).drop_duplicates(["i", "side"])
    return d.reset_index(drop=True)


def pkl(name):
    return F.CACHE / f"res22_{name}.pkl"


def run(name):
    P = F.params()
    bars = F.all_bars(P)
    assert bars["M1"].t.min() >= pd.Timestamp("2022-01-01") and bars["M1"].t.max() < pd.Timestamp("2025-07-01")
    Ld = Ladder(P, bars, name)
    res = {(z, v): d for z in ZONES for v, d in Ld.build(z).items()}
    rr, B.RR = B.RR, -1e9          # 内訳用: 利確2倍の決まりを外した時の押しの数
    nr = {v: len(d) for v, d in Ld.build("z38").items() if v != "C0"}
    B.RR = rr
    nr["C0"] = len(B.trades(Ld.candidates("z38", "ANY"), rr=None))
    pulls = len(Ld.sets[1]["zpull_z38"] | Ld.sets[-1]["zpull_z38"])
    with open(pkl(name), "wb") as fh:
        pickle.dump(res, fh)
    pd.DataFrame([dict(ladder=name, variant=v, pulls_in_zone=pulls, entries_without_rr=nr[v], entries=len(res["z38", v]))
                  for v in VARIANTS]).to_csv(B.HERE.parent / "round22" / f"funnel_{name}.csv", index=False, encoding="utf-8-sig")
    OUT.mkdir(parents=True, exist_ok=True)
    pd.concat([res["z38", v].assign(ladder=name, variant=v) for v in VARIANTS]).to_csv(
        OUT / f"scenes_{name}.csv", index=False, encoding="utf-8-sig")
    print(name, {f"{z}_{v}": len(d) for (z, v), d in res.items()}, flush=True)


def load(name):
    with open(pkl(name), "rb") as fh:
        return pickle.load(fh)


if __name__ == "__main__":
    run(sys.argv[2])
