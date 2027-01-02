"""python -B owner_tables.py (2 processes). Description only. No entries, no profit numbers."""
from rule import *
from multiprocessing import Pool

TAB = HERE / "tables"
JST = pd.Timedelta("9h")
EDGES = pd.date_range("2022-02-11", "2024-02-01", periods=11)
SETS = {"H4_60": (H4, 60, False), "H4_120": (H4, 120, False), "H1_60": (H1, 60, False), "H1_120": (H1, 120, False),
        "H4_60_hold": (H4, 60, True), "H4_120_hold": (H4, 120, True)}
DATA = {k: build(*v) for k, v in SETS.items()}
day = lambda B, i: str(B.start[i] + JST)[:13] if i < B.n else ""

ref = pd.read_csv(ROOT / "research_pdca/zone_turn_diag/tables/big_legs.csv")
hor = pd.read_csv(ROOT / "research_pdca/watch_lines/tables/legs.csv")
for P in slant.W.reversal(slant.H, 3.0): pass
LEGS = [(p[1], p[2], 1 if p[0] == "L" else -1) for p, q in zip(P, P[1:])
        if np.isfinite(H4.a[p[1]]) and abs(q[2] - p[2]) >= 4 * H4.a[p[1]]]
assert len(LEGS) == len(ref) == len(hor) == 107 and np.allclose(ref.from_price, [g[1] for g in LEGS])
NOFLAT = ((hor.L1 == 0) & (hor.L2 == 0) & (hor.L3 == 0)).to_numpy()


def cover(runs):
    out = np.zeros(107, bool)
    for n, (t, price, _) in enumerate(LEGS):
        out[n] = any(shown(r, t) and abs(val(r, t) - price) <= 0.5 * H4.a[t] for r in runs)
    return out


def first(B, z, a, b, f):
    """first bar in [a, b) where f(t) is true, searched in growing blocks."""
    step = 64
    while a < b:
        t = np.arange(a, min(a + step, b)); m = f(t)
        if m.any(): return int(t[np.argmax(m)])
        a += step; step *= 4
    return None


def twin(B, r, v0):
    """random line with the same slope and birth bar, under the same life rules."""
    z = dict(sg=r["sg"], x0=r["born"] - 1, v0=v0, slope=r["slope"], born=r["born"], flip=None, end=B.n - 1)
    sg = z["sg"]
    cap = r["end"] if r["why"] == "replaced" else B.n - 1        # a replaced line's twin is removed at the same bar
    fl = first(B, z, z["born"], cap + 1, lambda t: (sg * (B.c[t - 1] - val(z, t - 1)) < -BRK * B.a[t - 1]) & (sg * (B.c[t] - val(z, t)) < 0))
    if fl is None:
        z["end"] = cap
        return z
    z["flip"] = fl
    e = first(B, z, fl, B.n, lambda t: (sg * (B.c[t] - val(z, t)) > 0) | (np.abs(val(z, t) - B.c[t]) > FAR * B.a[t]))
    z["end"] = B.n - 1 if e is None else e
    return z


def share(T):
    w, l = sum(x[2] == 1 for x in T), sum(x[2] == -1 for x in T)
    return 100 * w / max(1, w + l), w, l


def one(job):
    key, seed = job
    B, W, _ = SETS[key]; runs = DATA[key][1]
    rng = np.random.default_rng(seed)
    dist = [r["sg"] * (B.c[r["born"] - 1] - val(r, r["born"])) / B.a[r["born"] - 1] for r in runs]
    R = [twin(B, r, B.c[r["born"] - 1] - r["sg"] * d * B.a[r["born"] - 1] - r["slope"]) for r, d in zip(runs, rng.permutation(dist))]
    T = [x for z in R for x in touches(B, z)]
    c = cover(R) if B is H4 else np.zeros(107, bool)
    return share(T)[0], len(T), c.sum(), c[NOFLAT].sum()


def main():
    months = (H4.start[-1] - H4.start[0]).days / 30.4375
    summary, lost_rows, strip_rows = [], [], []
    legs = pd.DataFrame(dict(leg=ref.leg, side=ref.side, start_jst=ref.start_jst, price=ref.from_price,
                             horizontal_line=(~NOFLAT).astype(int)))
    pool = Pool(2)
    for key, (B, W, hold) in SETS.items():
        lines, runs, alone = DATA[key]
        T = [x for r in runs for x in touches(B, r)]
        ts = np.arange(W, B.n)
        alive, near = np.zeros(B.n, int), np.zeros(B.n, int)
        for r in runs:
            u = np.arange(r["born"], min(r["end"], B.n - 1) + 1)
            alive[u] += 1
            near[u] += np.abs(val(r, u) - B.c[u - 1]) <= 3 * B.a[u]
        solid = [(r["flip"] or r["end"]) - r["born"] + 1 for r in runs]
        deep = 0
        for z in lines.values():
            u = np.arange(z["x0"] + 1, z["x2"])
            body = np.minimum(B.o[u], B.c[u]) if z["sg"] > 0 else np.maximum(B.o[u], B.c[u])
            deep += bool((z["sg"] * (body - val(z, u)) < -BRK * B.a[u]).any())
        draws = 1000 if B is H4 else 200
        M = np.array(pool.map(one, [(key, s) for s in range(draws)], chunksize=10), float)
        row = dict(set=key, lines=len(lines), rule_alone_lines=len(alone), appearances=len(runs),
                   lines_per_month=round(len(lines) / months, 1), alive_median=float(np.median(alive[ts])), alive_max=int(alive[ts].max()),
                   bars_with_line_within_3atr_pct=round(100 * float((near[ts] > 0).mean()), 1),
                   solid_bars_median=float(np.median(solid)), solid_1_bar=sum(s <= 1 for s in solid),
                   replaced=sum(r["why"] == "replaced" for r in runs), broke=sum(r["flip"] is not None for r in runs),
                   body_cross=sum(z["cross"] for z in lines.values()), body_cross_over_0_3atr=deep,
                   touches=len(T), bounce=share(T)[1], broke_through=share(T)[2], bounce_pct=round(share(T)[0], 1),
                   bounce_pct_rand=round(float(np.median(M[:, 0])), 1), bounce_pct_rand_lo=round(float(np.percentile(M[:, 0], 2.5)), 1),
                   bounce_pct_rand_hi=round(float(np.percentile(M[:, 0], 97.5)), 1), bounce_draws_ge_real=round(float((M[:, 0] >= share(T)[0]).mean()), 3),
                   touches_rand=float(np.median(M[:, 1])), draws=draws)
        if B is H4:
            c = cover(runs); legs[key] = c.astype(int)
            for name, col, real in (("legs", M[:, 2], int(c.sum())), ("noflat84", M[:, 3], int(c[NOFLAT].sum()))):
                row.update({name: real, name + "_rand": float(np.median(col)), name + "_rand_lo": float(np.percentile(col, 2.5)),
                            name + "_rand_hi": float(np.percentile(col, 97.5)), name + "_draws_ge_real": round(float((col >= real).mean()), 3)})
        summary.append(row); print(row, flush=True)
        pd.DataFrame([dict(no=z["no"], side="lower" if z["sg"] > 0 else "upper", start=day(B, z["x0"]), price1=round(z["v0"], 3),
                           end_point=day(B, z["x2"]), price2=round(z["v2"], 3), found=day(B, z["found"]), touches_between=len(z["pts"]),
                           body_cross=int(z["cross"])) for z in lines.values()]).to_csv(TAB / f"lines_{key}.csv", index=False)
        if hold: continue
        # K20 per strip: owner rule alone (steepest, no life rules) against what is drawn
        if B is H4:
            strips = [(f"H4_{i + 1:02d}", EDGES[i], EDGES[i + 1]) for i in range(10)]
        else:
            strips = []
            for m in ("2022-06", "2023-06"):
                cuts = [pd.Timestamp(f"{m}-01"), pd.Timestamp(f"{m}-11"), pd.Timestamp(f"{m}-21"), pd.Timestamp(f"{m}-01") + pd.DateOffset(months=1)]
                strips += [(f"H1_{m}_{i + 1}", cuts[i], cuts[i + 1]) for i in range(3)]
        for name, t0, t1 in strips:
            i0, i1 = int(B.start.searchsorted(t0)), int(B.start.searchsorted(t1))
            a = {k for k, z in alone.items() if any(i0 <= t + 1 < i1 for t in z["seen"])}
            d = {r["key"] for r in runs if r["born"] < i1 and r["end"] >= i0}
            lost = a - set(lines)
            strip_rows.append(dict(set=key, strip=name, rule_alone=len(a), drawn=len(d), lost=len(lost), added_by_next_steepest=len(d - set(alone))))
            for k in sorted(lost, key=lambda k: k[1]):
                z = alone[k]
                lost_rows.append(dict(set=key, strip=name, side="lower" if k[0] > 0 else "upper", start=day(B, k[1]),
                                      end_point=day(B, k[2]), price1=round(z["v0"], 3), price2=round(z["v2"], 3),
                                      why="already broken (K28) after its end point when first found"))
    pool.close()
    pd.DataFrame(summary).to_csv(TAB / "summary.csv", index=False)
    pd.DataFrame(strip_rows).to_csv(TAB / "k20_per_strip.csv", index=False)
    pd.DataFrame(lost_rows).to_csv(TAB / "k20_lost_lines.csv", index=False)
    legs.to_csv(TAB / "legs.csv", index=False)
    print(pd.DataFrame(strip_rows).to_string())


if __name__ == "__main__":
    main()
