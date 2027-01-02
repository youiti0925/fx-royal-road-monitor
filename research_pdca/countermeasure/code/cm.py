"""python -B cm.py main | trunc YYYY-MM-DD   (rules: ../PLAN.md). Experiment. Data < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
sys.path.insert(0, str(RP / "clean_v2/code"))
sys.path.insert(0, str(RP / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

DEV_END = pd.Timestamp("2024-02-01")
CUTDATE = pd.Timestamp(sys.argv[2]) if sys.argv[1] == "trunc" else None
_load = own.load
if CUTDATE is not None:
    assert CUTDATE < DEV_END
    own.load = lambda: _load().query("t < @CUTDATE").reset_index(drop=True)
import v2

FILTERS = ("K1", "K2", "K3", "M1", "M2", "M3", "K2+M3")
SHAPES = (("old X0", v2.OLD, "X0"), ("v2 X2", v2.V2, "X2"))
DRAWS = 1000


def daily(W):
    D = W.B[True]["D"]
    c, h, l = pd.Series(D["c"]), pd.Series(D["h"]), pd.Series(D["l"])
    sma = c.rolling(20).mean()
    side = np.sign(c - sma)
    eff = (c - c.shift(20)).abs() / (h - l).rolling(20).sum()
    med = eff.shift(1).rolling(250, min_periods=1).median()
    nprior = eff.shift(1).rolling(250, min_periods=1).count()
    cross = ((side != side.shift(1)) & side.notna() & side.shift(1).notna()).astype(int)
    ncross = cross.rolling(20, min_periods=1).sum()
    return dict(D=D, c=c.values, h=D["h"], l=D["l"], sma=sma.values, eff=eff.values, med=med.values,
                nprior=nprior.values, ncross=ncross.values)


def progress(x, j):
    """latest position (0..9) of the extreme in the 10 bars ending at j is in the last 5. x: to be maximised."""
    w = x[j-9:j+1]
    return (len(w) - 1 - int(np.argmax(w[::-1]))) >= 5


def resolved(W, visits):
    M = W.D.B["M15"]
    out = []
    for v in visits:
        b = v["bars"][0]; L = own.mirror(M, v["s"]); u = v["u"]
        up, dn = L["h"][u+1:] >= b["z"], L["l"][u+1:] <= b["a"]
        iu = int(up.argmax()) if up.any() else 10**9
        idn = int(dn.argmax()) if dn.any() else 10**9
        if iu == idn == 10**9: continue
        out.append(dict(id=id(v), htf=v["htf"], done=M["end"][u + 1 + min(iu, idn)], reach=iu < idn))
    return pd.DataFrame(out).sort_values(["done"], kind="stable")


def flags(W, G, res, legsD, r):
    s = r.s; t = np.datetime64(r.time)
    j = int(np.searchsorted(G["D"]["end"], t, side="right") - 1)
    assert j >= 20 and G["D"]["end"][j] <= t
    k1 = s * (G["c"][j] - G["sma"][j]) > 0
    k2 = k1 and progress(G["h"] if s > 0 else -G["l"], j)
    st, E = legsD[s]
    age = j - E[j]
    k3 = age <= 10
    m1 = G["eff"][j] > G["med"][j]
    m2 = G["ncross"][j] <= 1
    q = res[(res.htf == r.htf) & (res.done <= t) & (res.id != id(r.vis))].tail(5)
    m3 = len(q) == 5 and q.reach.sum() >= 3
    return {"K1": bool(k1), "K2": bool(k2), "K3": bool(k3), "M1": bool(m1), "M2": bool(m2), "M3": bool(m3),
            "K2+M3": bool(k2 and m3), "daily_up_in_trade_side": int(st[j]), "extreme_age": int(age),
            "eff_prior_values": int(G["nprior"][j]), "n_completed": len(q), "n_reach": int(q.reach.sum())}


def build():
    W = v2.World()
    assert W.D.m.t.max() < (CUTDATE or DEV_END)
    G = daily(W)
    legsD = {}
    for s in (1, -1):
        r = W.legs("D", s, True)
        legsD[s] = (r[0], r[4])
    out = {}
    for name, f, ex in SHAPES:
        E = W.entries(f)
        res = resolved(W, W.visits(f))
        rows = []
        for r in E.itertuples():
            row = dict(time=r.time, s=r.s, htf=r.htf, u=r.u, **flags(W, G, res, legsD, r))
            if CUTDATE is None:
                q = W.exits(r.vis, r.bar, "fill" in f).get(ex)
                if q is None: continue
                row.update(year=r.year, pips=q["pips"], exit_time=W.D.t[q["k"]], fill=q["fill"])
            rows.append(row)
        out[name] = pd.DataFrame(rows)
    return W, G, legsD, out


# ---------------- tables
YEARS = {"y1": (own.YEARS[1][0], own.YEARS[1][1]), "y2": (own.YEARS[2][0], DEV_END)}
CELLS = dict(YEARS)
for q in pd.period_range("2022Q1", "2024Q1", freq="Q"):
    CELLS[str(q)] = (max(own.YEARS[1][0], q.start_time), min(DEV_END, (q + 1).start_time))
CELLS["total"] = (own.YEARS[1][0], DEV_END)


def inside(d, c):
    a, b = CELLS[c]
    return ((d.time >= a) & (d.time < b)).values


def owner(d, c):
    a, b = CELLS[c]
    x = d[inside(d, c)].sort_values("exit_time", kind="stable")
    p = x.pips.values; cum = np.r_[0, np.cumsum(p)]
    dd = float((np.maximum.accumulate(cum) - cum).max())
    lo, sh = x[x.s > 0].pips, x[x.s < 0].pips
    return dict(entries=len(p), wins=int((p > 0).sum()), losses=int((p <= 0).sum()),
                win_pct=round(100 * (p > 0).mean(), 1) if len(p) else np.nan, pips=round(p.sum()),
                yen=int(round(p.sum() * 100)), worst=round(min(0, p.min())) if len(p) else 0, maxdd=round(dd),
                short_n=len(sh), short_pips=round(sh.sum()), long_n=len(lo), long_pips=round(lo.sum()),
                per_week=round(len(p) / ((b - a).days / 7), 2))


def draws(d, keep, c, rng):
    """pips of DRAWS random removals of as many trades as the filter removed in cell c."""
    m = inside(d, c); p = d.pips.values[m]; n = int(keep[m].sum())
    if len(p) == 0: return np.zeros(DRAWS)
    pick = np.argsort(rng.random((DRAWS, len(p))), axis=1)[:, :n]
    return p[pick].sum(1) if n else np.zeros(DRAWS)


def main():
    W, G, legsD, out = build()
    rng = np.random.default_rng(92)
    rows = []
    for name, d in out.items():
        d.to_csv(HERE / f"tables/trades_{name.split()[0]}.csv", index=False)
        for flt in ("none",) + FILTERS:
            keep = np.ones(len(d), bool) if flt == "none" else d[flt].values.astype(bool)
            R = {}
            for c in CELLS:
                if c != "total": R[c] = draws(d, keep, c, rng)
            R["total"] = R["y1"] + R["y2"]
            for c in CELLS:
                row = dict(shape=name, filter=flt, cell=c, **owner(d[keep], c))
                base = d.pips.values[inside(d, c)]
                row.update(unfiltered_n=len(base), unfiltered_pips=round(base.sum()), removed=len(base) - row["entries"])
                if flt != "none":
                    got = d.pips.values[keep & inside(d, c)].sum()
                    row.update(rand_mean=round(float(R[c].mean())), p=round(float((R[c] >= got - 1e-9).mean()), 3),
                               above_mean=bool(got > R[c].mean() + 1e-9))
                rows.append(row)
    T = pd.DataFrame(rows)
    T.to_csv(HERE / "tables/cells.csv", index=False)
    V = []
    for (sh, flt), g in T[T["filter"] != "none"].groupby(["shape", "filter"], sort=False):
        g = g.set_index("cell")
        weak = ["2023Q1", "2023Q3"]; rest = [c for c in CELLS if c[:2] == "20" and c not in weak]
        V.append(dict(shape=sh, filter=flt, n=g.entries["total"], pips=g.pips["total"],
                      vs_unfiltered=g.pips["total"] - g.unfiltered_pips["total"], rand_mean=g.rand_mean["total"],
                      p=g.p["total"], p_y1=g.p["y1"], p_y2=g.p["y2"],
                      counts=bool(g.above_mean["y1"] and g.above_mean["y2"] and g.p["total"] <= .10),
                      weak_before=g.unfiltered_pips[weak].sum(), weak_after=g.pips[weak].sum(), weak_n=f"{g.entries[weak].sum()}/{g.unfiltered_n[weak].sum()}",
                      rest_before=g.unfiltered_pips[rest].sum(), rest_after=g.pips[rest].sum(), rest_n=f"{g.entries[rest].sum()}/{g.unfiltered_n[rest].sum()}",
                      per_week=g.per_week["total"]))
    V = pd.DataFrame(V); V.to_csv(HERE / "tables/verdicts.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    print(V.to_string(index=False))
    t = T[T.cell.isin(["y1", "y2", "total"])]
    print(t.to_string(index=False))
    for name, d in out.items():
        print(name, "trades", len(d), "M1 entries with <60 prior values", int((d.eff_prior_values < 60).sum()),
              "M3 veto for <5 completed", int((d.n_completed < 5).sum()))


def trunc():
    _, _, _, out = build()
    full = {n: pd.read_csv(HERE / f"tables/trades_{n.split()[0]}.csv", parse_dates=["time"]) for n, _, _ in SHAPES}
    for name, d in out.items():
        lim = CUTDATE - pd.Timedelta("1D")
        a = d[d.time < lim].reset_index(drop=True); b = full[name][full[name].time < lim].reset_index(drop=True)
        cols = ["time", "s", "htf"] + list(FILTERS) + ["extreme_age", "n_completed", "n_reach", "eff_prior_values"]
        # the full list holds only entries whose exit could trade (X0 can be undefined)
        a = a.merge(b[["time", "s"]], on=["time", "s"], how="left", indicator=True)
        extra = int((a._merge != "both").sum()); a = a[a._merge == "both"].reset_index(drop=True)
        diff = len(b) - len(a) if len(a) != len(b) else int((a[cols].values != b[cols].values).sum())
        print("cut", CUTDATE.date(), name, "compared", len(b), "differences", diff, "only-in-cut (no exit)", extra)


if __name__ == "__main__":
    main() if sys.argv[1] == "main" else trunc()
