"""1分足の組の点検の土台。study の code は使わない(../repair/recheck.py は点検役が書いた物)。成績は計算しない。"""
import os, pickle, sys
os.environ.setdefault("OMP_NUM_THREADS", "1"); sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "repair"))
import numpy as np, pandas as pd
import recheck as R
START = R.START


def raw():
    """1分足。買値と売値。2025-07-01 の前だけ。並べ替えも重なりの除きもしない。"""
    out = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(R.REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); out.append(d[(d.t >= "2022-01-01") & (d.t < R.Z)])
    d = pd.concat(out, ignore_index=True)
    return d.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskOpen="ao", AskHigh="ah", AskLow="al", AskClose="ac"))


def world(tmp):
    """足と向き。作業フォルダに置いて使い回す。"""
    f = Path(tmp) / "m1_check_world.pkl"
    if f.exists(): return pickle.loads(f.read_bytes())
    m = raw().sort_values("t").reset_index(drop=True); F = {k: R.frame(m, k) for k in ("H4", "H1", "M15", "M5")}
    b = R.Bars(); b.t = m.t.values.astype("datetime64[ns]"); b.end = b.t + np.timedelta64(1, "m"); b.o, b.h, b.l, b.c = (m[k].values.astype(float) for k in "ohlc")
    tr = np.r_[b.h[0] - b.l[0], np.maximum(b.h[1:], b.c[:-1]) - np.minimum(b.l[1:], b.c[:-1])]; a = np.empty(len(tr)); a[0] = tr[0]
    for i in range(1, len(tr)): a[i] = a[i - 1] * 13 / 14 + tr[i] / 14
    a[:13] = np.nan; b.a = a; F["M1"] = b; ST = {k: R.trend(F[k]) for k in ("H4", "H1", "M15", "M5")}
    F = {k: v.__dict__ for k, v in F.items()}; f.write_bytes(pickle.dumps((m, F, ST))); return m, F, ST


def get(tmp):
    m, F, ST = world(tmp); G = {}
    for k, v in F.items(): G[k] = R.Bars(); G[k].__dict__.update(v)
    return m, G, ST


ny = lambda t: pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
day = lambda t: (ny(t) + pd.Timedelta("7h")).normalize()


def gated(C, lad, F, ST, cal):
    """一覧の行に、入らない決まりと利益2倍を自分で当てる。違いの数も返す。"""
    d = pd.read_pickle(Path(C) / f"USDJPY_{lad.replace('>', '-')}_base.pkl"); ht, lt = lad.split(">"); H0, L0 = F[ht], F[lt]
    V = {s: (R.flip(H0, s), R.flip(L0, s)) for s in (1, -1)}; J = np.searchsorted(H0.end, L0.end, side="right") - 1; keep = []; bad = dict(gate=0, price=0, side=0); opp = []
    for x in d.itertuples():
        s = 1 if x.side == "long" else -1; H, L = V[s]; e, top = int(x.i), int(x.top_i); T = L.end[e]; j = int(J[e]); en, sp = L.c[e], s * x.stop
        k = np.searchsorted(cal, T - np.timedelta64(60, "m")); news = k < len(cal) and cal[k] <= T + np.timedelta64(60, "m")
        g = x.rr_top >= 2 and not L.h[top + 1:e + 1].max() > L.h[top] and not news and not R.spike(L0, e, 4, s) and not R.spike(H0, j, 6, s) and not (s > 0 and 158 <= en <= 162)
        rr = (L.h[top] - en) / (en - sp); bad["price"] += abs(rr - x.rr_top) > .02 * max(1, rr) or abs(s * en - x.entry) > 2e-5 or abs(s * L.h[top] - x.target) > 2e-5 or str(pd.Timestamp(T)) != x.time
        bad["gate"] += bool(g) != (x.rr_top >= 2 and not (x.pull_over or x.news or x.fall or x.band)); bad["side"] += ST[ht][j] != s
        keep.append(bool(g)); opp.append((x.side, L.t[top + 1 + int(np.argmin(L.l[top + 1:e + 1]))]))
    return d.assign(keep=keep, myopp=opp, toptime=[L0.t[i] for i in d.top_i]), bad


def union(ds, methods=("reversal", "line_htf", "cont_pull")):
    seen = {}
    for d in ds:
        for x in d.itertuples():
            if x.keep and x.method in methods: seen.setdefault((x.time, x.side), x)
    return [seen[k] for k in sorted(seen)]
