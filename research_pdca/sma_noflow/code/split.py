"""python -B split.py : the fixed comparison of ../PREREG.md. 「実験」."""
from noflow import *
import g12                                   # sma_1h G/G1a, imported read-only
B = g12.B; W = B.W
SEED, DRAWS = 111, 1000
assert (HERE / "PREREG.md").exists()
S = State()
C = g12.candidates(False)
SETS = {"old": W.signals(), "G1a": g12.select(C, "a", "S1", None)}


def trades(events):
    out = []
    for e in events:
        r = B.trade(e["s"], e["i"], B.stop(e["s"], e["i"], "S1", e["low"]), None)
        if r: out.append(dict(e=e, year=e["year"], i=e["i"], s=e["s"], pips=r["pips"], k=r["k"], how=r["how"], px=r["px"], width=r["width"]))
    return pd.DataFrame(out)


T = {m: trades(v) for m, v in SETS.items()}
for m in T:
    for k in ("N1", "N2", "N3"):
        T[m][k] = S.h1[k][T[m].i.to_numpy()]
EXPECT = {"old": [(142, 389), (158, -1448)], "G1a": [(36, -89), (35, -93)]}
for m, v in EXPECT.items():
    got = [(int((T[m].year == y).sum()), round(T[m][T[m].year == y].pips.sum())) for y in (1, 2)]
    assert got == v, f"STOP: {m} differs from sma_1h: {got} != {v}"


def row(d):
    n = len(d); w = int((d.pips > 0).sum()) if n else 0; p = float(d.pips.sum()) if n else 0.0
    return dict(entries=n, wins=w, losses=n - w, win_pct=round(100 * w / n, 1) if n else np.nan, pips=round(p), yen=round(p * 100))


if __name__ == "__main__":
    out, rnd = [], []
    years = ((1, [1]), (2, [2]), ("both", [1, 2]))
    for m, d in T.items():
        for lab, ys in years:
            out.append(dict(method=m, no_flow="none", part="unfiltered", year=lab, **row(d[d.year.isin(ys)])))
        for k in ("N1", "N2", "N3"):
            rng = np.random.default_rng(SEED)
            draws = {}
            for y in (1, 2):
                q = d[d.year == y]; nrem = int(q[k].sum()); p = q.pips.to_numpy()
                draws[y] = -np.array([p[rng.choice(len(p), nrem, replace=False)].sum() for _ in range(DRAWS)])
            for lab, ys in years:
                q = d[d.year.isin(ys)]
                out.append(dict(method=m, no_flow=k, part="kept", year=lab, **row(q[~q[k]])))
                out.append(dict(method=m, no_flow=k, part="removed", year=lab, **row(q[q[k]])))
                real = -float(q[q[k]].pips.sum()); x = sum(draws[y] for y in ys)
                rnd.append(dict(method=m, no_flow=k, year=lab, removed=int(q[k].sum()), improvement_pips=round(real),
                                random_mean=round(float(x.mean())), random_p95=round(float(np.percentile(x, 95))),
                                p=round(float((x >= real - 1e-9).mean()), 3)))
    for k in ("N1", "N2", "N3"):               # secondary: a skipped signal frees the one-position slot
        r = trades(g12.select([c for c in C if not S.h1[k][c["i"]]], "a", "S1", None))
        for lab, ys in years:
            out.append(dict(method="G1a", no_flow=k, part="re-selected", year=lab, **row(r[r.year.isin(ys)])))
    O, R = pd.DataFrame(out), pd.DataFrame(rnd)
    O.to_csv(HERE / "tables/rows.csv", index=False); R.to_csv(HERE / "tables/random_removal.csv", index=False)
    pd.concat([d.drop(columns=["e", "k"]).assign(method=m, signal_close=pd.to_datetime(W.end[d.i])) for m, d in T.items()]).to_csv(
        HERE / "tables/trades.csv", index=False)
    print(O.to_string(index=False)); print(R.to_string(index=False))
    n3 = {m: int(S.flat[d.i].sum()) for m, d in T.items()}
    print("entries with flat 75 (should be 0):", n3)
