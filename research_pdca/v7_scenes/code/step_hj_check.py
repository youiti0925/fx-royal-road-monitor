"""実験。観測専用 / 売買未使用。手順HJ の別の書き方(pandas の時刻の並びと素朴な繰り返し)で J1〜J8 を200行計算し、違いの数を出す。勝ち負けは読まない。
python3 -B step_hj_check.py [秒]"""
import itertools
import math
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

TAB = Path(__file__).resolve().parents[1] / "tables"; WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/hn")
UNK = "分からない"
MAIN = [f"J{k}" for k in range(1, 9)]
mins = lambda s: int(np.datetime64(s[:16], "m").astype(np.int64))
LO = mins("2022-02-11T00:00")
F = {}
for p in ("USDJPY", "EURJPY", "EURUSD"):
    z = np.load(WORK / f"{p}.npz")
    x = pd.DataFrame({k: z[k] for k in "ohlca"}, index=pd.Index(z["t"])); F[p] = x.loc[LO:]
U = F["USDJPY"]
cnt = pd.Series(U.index.values // 1440).value_counts(); DAYS = sorted(cnt[cnt >= 600].index)
M5 = {}


def frame(m):
    if m not in M5:
        g = U.groupby(U.index.values // m).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        g["t"] = g.index * m; g["last1"] = pd.Series(U.index.values, index=U.index).groupby(U.index.values // m).max()
        g["first1"] = pd.Series(U.index.values, index=U.index).groupby(U.index.values // m).min()
        g["gap"] = g.first1 - g.last1.shift()
        M5[m] = g
    return M5[m]


def tail(m, T, n):
    g = frame(m); q = g.loc[: T // m - 1].iloc[-n:]
    if len(q) < n: return None
    if max(q.gap.max(), U.loc[q.first1.iloc[0]:T - 1].index.to_series().diff().max()) > 4 * 1440: return None
    return q


def calc(r):
    T = mins(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
    out = {k: UNK for k in MAIN}
    u = U.loc[T - 20000:T - 1]; fresh = len(u) > 100 and u.index[-1] >= T - 4
    def recent(n):
        if not fresh or len(u) < n: return None
        w = u.iloc[-n:]
        return w if w.index[-1] - w.index[0] <= n + 9 else None
    w = recent(61)
    if w is not None:
        mid = (w.c + w.a) / 2; f, b = [], []
        for i in range(1, 61):
            d = round(sg * (mid.iloc[i] - mid.iloc[i - 1]), 6); sp = 100 * (w.a.iloc[i] - w.c.iloc[i])
            if d > 0: f.append(sp)
            elif d < 0: b.append(sp)
        if len(f) >= 5 and len(b) >= 5 and sum(b) > 1e-9: out["J1"] = (sum(f) / len(f)) / (sum(b) / len(b))
        v = w.c.diff().abs().iloc[1:]
        if v.sum() > 1e-9: out["J8"] = v.max() / v.sum()
    q = tail(int(r["tf"][1:]), T, 400)
    if q is not None:
        a = list(q.l if sg > 0 else -q.h); ix = []
        for i in range(2, len(a) - 2):
            if a[i] <= min(a[i - 2:i + 3]):
                if ix and i - ix[-1] <= 2: ix[-1] = i
                else: ix.append(i)
        if len(ix) >= 7:
            g = [ix[k + 1] - ix[k] for k in range(len(ix) - 7, len(ix) - 1)]
            out["J2"] = (len(a) - 1 - ix[-1]) / float(np.median(g))
    w = recent(60)
    if w is not None:
        c = list(w.c); n = {}
        for i in range(58):
            key = tuple(sorted(range(3), key=lambda k: (c[i + k], k))); n[key] = n.get(key, 0) + 1
        out["J3"] = -sum(v / 58 * math.log(v / 58) for v in n.values()) / math.log(6)
    q = tail(5, T, 288)
    if q is not None and fresh and q.t.iloc[-1] - q.t.iloc[0] <= 5 * 1440:
        tip = list(q.h if sg > 0 else -q.l); price = sg * u.c.iloc[-1]; N = len(tip); seen = 0
        top = -1e18
        for j in range(N - 1, -1, -1):
            ang = math.atan2(tip[j] - price, N - j)        # 見上げる角度が、手前のどの足よりも大きければ見える
            if ang > top + 1e-12: seen += 1
            top = max(top, ang)
        out["J4"] = seen / N
    a, b = tail(5, T, 48), tail(60, T, 48)
    if a is not None and b is not None and a.c.std() > 0 and b.c.std() > 0: out["J5"] = np.corrcoef(a.c.values, b.c.values)[0, 1]
    three = [F[p].loc[T - 3:T - 1] for p in ("USDJPY", "EURJPY", "EURUSD")]
    m = three[0].index.intersection(three[1].index).intersection(three[2].index)
    if len(m) == 3:
        d, e, f = [x.loc[m] for x in three]
        act = ((d.c + d.a) / 2).mean(); syn = (((e.c + e.a) / 2) / ((f.c + f.a) / 2)).mean(); sp = (d.a - d.c).mean()
        if sp > 1e-9: out["J6"] = sg * (syn - act) / sp
    if fresh:
        bd = [d for d in DAYS if d < T // 1440][-20:]
        def rng(end):
            x = U.loc[end - 30:end - 1]
            return x.h.max() - x.l.min() if len(x) >= 24 else None
        now = rng(T)
        if now is not None and len(bd) == 20 and T // 1440 - bd[0] <= 45:
            v = [rng(d * 1440 + T % 1440) for d in bd]; v = [x for x in v if x is not None]
            if len(v) >= 15 and np.median(v) > 1e-9: out["J7"] = now / np.median(v)
    return out


def dc_jump(c, th):
    """J9 の別の書き方:次に向きが変わる足へ、累積の最大・最小で飛ぶ。"""
    e = th - 1e-9
    up = c - np.minimum.accumulate(c); dn = np.maximum.accumulate(c) - c
    hit = np.flatnonzero((up >= e) | (dn >= e))
    if not len(hit): return None
    i = int(hit[0]); mode = -1 if dn[i] >= e else 1
    while True:
        rest = c[i:]
        ext = np.maximum.accumulate(rest) if mode > 0 else np.minimum.accumulate(rest)
        back = np.flatnonzero(mode * (ext - rest) >= e)
        if not len(back): return mode, i, c[i], ext[-1]
        i += int(back[0]); mode = -mode


def calc9(r):
    T = mins(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
    u = U.loc[:T - 1]
    if not len(u) or u.index[-1] < T - 4: return UNK
    bd = [d for d in DAYS if d < T // 1440][-20:]
    if len(bd) < 20 or T // 1440 - bd[0] > 45 or len(u) < 2880: return UNK
    x = U.loc[bd[0] * 1440: bd[-1] * 1440 + 1439]; x = x[np.isin(x.index.values // 1440, bd)]
    w = (x.h - x.l).median()
    if not w > 1e-9: return UNK
    seg = u.iloc[-2881:] if len(u) > 2880 else u
    if seg.index.to_series().diff().max() > 4 * 1440: return UNK
    c = u.c.values[-2880:]; v = []
    for m in (3, 6, 12):
        got = dc_jump(c, m * w)
        if got is None: return UNK
        mode, _i, conf, ext = got
        v.append(sg * (ext - conf) / (m * w))
    return float(np.mean(v))


def main9(budget):
    X = pd.read_csv(TAB / "step_hj_ways2.csv.gz", dtype=str, keep_default_na=False).set_index("id", drop=False)
    pick = list(np.random.RandomState(3105).choice(X.index.values, 200, replace=False))
    p = WORK / "hjcheck9.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    for i in pick:
        if i in done: continue
        if time.time() - t0 > budget: break
        a, b = calc9(X.loc[i].to_dict()), X.at[i, "J9"]
        done[i] = not (a == b if UNK in (str(a), b) else abs(float(a) - float(b)) <= 0.0011)
    p.write_bytes(pickle.dumps(done)); print("J9 別の書き方", len(done), "/ 200 行、違う行", sum(done.values()), [i for i, v in done.items() if v][:8])


def main(budget):
    X = pd.read_csv(TAB / "step_hj_ways.csv.gz", dtype=str, keep_default_na=False).set_index("id", drop=False)
    pick = list(np.random.RandomState(3104).choice(X.index.values, 200, replace=False))
    p = WORK / "hjcheck.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    for i in pick:
        if i in done: continue
        if time.time() - t0 > budget: break
        o = calc(X.loc[i].to_dict()); bad = []
        for k in MAIN:
            a, b = o[k], X.at[i, k]
            same = a == b if UNK in (str(a), b) else abs(float(a) - float(b)) <= 0.0011
            if not same: bad.append((k, str(a), b))
        done[i] = bad
    p.write_bytes(pickle.dumps(done))
    from collections import Counter
    print("別の書き方", len(done), "/ 200 行、違う行", sum(bool(v) for v in done.values()), dict(Counter(k for v in done.values() for k, *_ in v)))
    for i, v in [(i, v) for i, v in done.items() if v][:8]: print(i, v)


if __name__ == "__main__":
    if sys.argv[1:2] == ["9"]: main9(45)
    else: main(float(sys.argv[1]) if len(sys.argv) > 1 else 45)
