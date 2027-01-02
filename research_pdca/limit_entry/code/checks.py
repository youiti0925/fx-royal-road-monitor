"""python -B checks.py : truncation test (no look-ahead in orders) and overlap with clean v2 entries. EXPERIMENT."""
import numpy as np, pandas as pd
import run, own

_load = own.load


def build(cut, frames=("base", "M15")):
    own.load = (lambda: (lambda m: m[m.t < cut].reset_index(drop=True))(_load())) if cut else _load
    W = run.World(); out = {}
    for fr in frames:
        dirs, waves, etf = run.FRAMES[fr]
        rows = []
        for htf in waves:
            for s in (1, -1):
                lv, ok = run.levels(W, htf, s, dirs, etf)
                rows += run.orders(W, lv, ok, htf, s, etf, 0.5)
        out[fr] = rows
    own.load = _load
    return out


def key(rows, lim):
    """every placement, and every touch with its order values, known before lim."""
    lim = np.datetime64(lim)
    p = {(r["s"], r["htf"], str(r["ptime"]), round(r["pP"], 3), round(r["pa"], 3), round(r["pz"], 3)) for r in rows if r["ptime"] < lim}
    t = {(r["s"], r["htf"], str(r["ttime"]), round(r["P"], 3), r["tk"]) for r in rows if r["touched"] and r["ttime"] < lim}
    return p, t


full = build(None)
for cut in (pd.Timestamp("2022-09-07 13:00"), pd.Timestamp("2023-08-16 09:00")):
    part = build(cut)
    for fr in full:
        a, b = key(full[fr], cut - pd.Timedelta("1D")), key(part[fr], cut - pd.Timedelta("1D"))
        print("cut", cut, fr, "placements", len(a[0]), "differences", len(a[0] ^ b[0]), "| touches", len(a[1]), "differences", len(a[1] ^ b[1]))

E = pd.read_csv(run.HERE.parent / "clean_v2/tables/trades_v2.csv", parse_dates=["time"])
T = pd.read_csv(run.HERE / "tables/trades_base_500.csv.gz")
T = T[(T.kind == "mkt_signal") & (T.exit == "E1")]
t = run.World().t
mine = {(r.s, pd.Timestamp(t[r.i]).floor("15min")) for r in T.itertuples()}
ref = {(r.s, r.time) for r in E.itertuples()}
print("clean v2 entries", len(ref), "my MKT_signal (base 50%, E1)", len(mine), "same side and time", len(ref & mine))
