"""python -B tables.py  (about 3-5 min, 2 processes). Description only."""
from lines import *
from multiprocessing import Pool

TAB = HERE / "tables"
DRAWS = 1000
JST = pd.Timedelta("9h")
day = lambda i: str(pd.Timestamp(H["start"][i]) + JST)[:10]


def legs():
    """the 107 legs of zone_turn_diag, with the H4 bar of their start point."""
    for P in reversal(H, 3.0): pass
    out = []
    for p, q in zip(P, P[1:]):
        if not np.isfinite(A[p[1]]) or abs(q[2] - p[2]) < 4 * A[p[1]]: continue
        out.append(dict(bar=p[1], price=p[2], end_price=q[2], side="up" if p[0] == "L" else "down"))
    ref = pd.read_csv(ROOT / "research_pdca/zone_turn_diag/tables/big_legs.csv")
    assert len(ref) == len(out) == 107
    assert np.allclose(ref.from_price, [x["price"] for x in out]) and np.allclose(ref.to_price, [x["end_price"] for x in out])
    for x, r in zip(out, ref.itertuples()):
        x.update(leg=r.leg, start_jst=r.start_jst, pips=r.pips, why=r.why_no_trade if isinstance(r.why_no_trade, str) else "traded")
    return out


LEGS = legs()
SETS = build()


def near(zs, g):
    """lines alive before the leg began within 0.5 ATR of its start: (any role, role that fits the leg)."""
    t, sg = g["bar"], 1 if g["side"] == "up" else -1
    hit = [(z, alive(z, t)) for z in zs if abs(z["price"] - g["price"]) <= SAME * A[t]]
    return [z for z, r in hit if r], [z for z, r in hit if r == sg]


def draw(args):
    key, seed = args
    rng = np.random.default_rng(seed)
    zs, res = [], []
    for z in SETS[key]:
        lo, hi = box(z["born"])
        v = rng.uniform(lo, hi)
        r = make(v, z["born"], 1 if v < C[z["born"] - 1] else -1, [])
        zs.append(r); res += [x[2] for x in touches(r)]
    b, k = res.count(1), res.count(-1)
    cov = [near(zs, g) for g in LEGS]
    nalive = np.median([sum(1 for z in zs if alive(z, t)) for t in range(0, N, 12)])
    return (b / (b + k), len(res) / len(zs), sum(1 for c in cov if c[0]), sum(1 for c in cov if c[1]), nalive)


def main():
    months = (pd.Timestamp(H["end"][-1]) - pd.Timestamp(H["start"][0])).days / 30.4375
    summary, legrows, rand = [], {g["leg"]: dict(leg=g["leg"], side=g["side"], start_jst=g["start_jst"], price=g["price"],
                                                  pips=g["pips"], zone_turn=g["why"]) for g in LEGS}, []
    with Pool(2) as pool:
        for key, zs in SETS.items():
            T = [(z, x) for z in zs for x in touches(z)]
            pd.DataFrame([dict(no=n, price=round(z["price"], 3), first_role="support" if z["sg"] > 0 else "resistance",
                               point_dates=" ".join(day(p[0]) for p in z["pts"]), alive_from=day(z["born"]),
                               flipped=day(z["flip"]) if z["flip"] is not None else "", ended=day(z["end"]) if z["end"] is not None else "",
                               touches=len(t), bounce=sum(x[2] == 1 for x in t), broke=sum(x[2] == -1 for x in t))
                          for n, z in enumerate(zs, 1) for t in [touches(z)]]).to_csv(TAB / f"lines_{key}.csv", index=False)
            count = np.array([sum(1 for z in zs if alive(z, t)) for t in range(N)])
            nearby = np.array([sum(1 for z in zs if alive(z, t) and abs(z["price"] - PREV[t]) <= 3 * A[t]) for t in range(14, N)])
            share = lambda sel: round(100 * sum(x[2] == 1 for _, x in sel) / max(1, sum(x[2] != 0 for _, x in sel)), 1)
            orig = [(z, x) for z, x in T if x[1] == z["sg"]]; flipped = [(z, x) for z, x in T if x[1] != z["sg"]]
            got = [near(zs, g) for g in LEGS]
            for g, (a, f) in zip(LEGS, got):
                legrows[g["leg"]][key] = len(a); legrows[g["leg"]][key + "_fit"] = len(f)
            R = np.array(pool.map(draw, [(key, s) for s in range(DRAWS)], chunksize=20))
            real = share(T) / 100
            q = lambda c, p: float(np.percentile(R[:, c], p))
            summary.append(dict(method=key, lines=len(zs), lines_per_month=round(len(zs) / months, 1),
                alive_median=float(np.median(count)), alive_max=int(count.max()), near3atr_median=float(np.median(nearby)), near3atr_max=int(nearby.max()),
                touches=len(T), touches_per_line=round(len(T) / len(zs), 2), never_touched=sum(1 for z in zs if not touches(z)),
                bounce=sum(x[2] == 1 for _, x in T), broke=sum(x[2] == -1 for _, x in T), undecided=sum(x[2] == 0 for _, x in T),
                bounce_pct=share(T), bounce_pct_first_role=share(orig), n_first=len(orig), bounce_pct_flipped=share(flipped), n_flipped=len(flipped),
                legs_with_line=sum(1 for a, f in got if a), legs_with_fitting_role=sum(1 for a, f in got if f), legs=len(LEGS)))
            rand.append(dict(method=key, draws=DRAWS, rand_bounce_median=round(100 * q(0, 50), 1), rand_bounce_p2_5=round(100 * q(0, 2.5), 1),
                rand_bounce_p97_5=round(100 * q(0, 97.5), 1), real_bounce=round(100 * real, 1),
                share_of_draws_at_or_above_real=round(float((R[:, 0] >= real).mean()), 3), rand_touches_per_line=round(q(1, 50), 2),
                rand_alive_median=q(4, 50), rand_legs_median=q(2, 50), rand_legs_p2_5=q(2, 2.5), rand_legs_p97_5=q(2, 97.5),
                rand_fit_median=q(3, 50), rand_fit_p2_5=q(3, 2.5), rand_fit_p97_5=q(3, 97.5),
                draws_at_or_above_real_legs=round(float((R[:, 2] >= summary[-1]["legs_with_line"]).mean()), 3),
                draws_at_or_above_real_fit=round(float((R[:, 3] >= summary[-1]["legs_with_fitting_role"]).mean()), 3)))
            print(summary[-1]); print(rand[-1], flush=True)
    pd.DataFrame(summary).to_csv(TAB / "summary.csv", index=False)
    pd.DataFrame(rand).to_csv(TAB / "random.csv", index=False)
    # ceiling for any horizontal method: was there ANY earlier known swing point (marks B, H4 or daily) near the start?
    old = [(p[3], p[2]) for p in points(H, 2.0)] + [(int(np.searchsorted(H["start"], D["end"][p[3]])) - 1, p[2]) for p in points(D, 2.0)]
    for g in LEGS:
        legrows[g["leg"]]["any_old_swing"] = int(any(k < g["bar"] and abs(v - g["price"]) <= SAME * A[g["bar"]] for k, v in old))
    print("legs with any earlier swing point within 0.5 ATR:", sum(r["any_old_swing"] for r in legrows.values()))
    L = pd.DataFrame(legrows.values()); L.to_csv(TAB / "legs.csv", index=False)
    for k in SETS:
        print(k, "no line:", " ".join(str(x) for x in L.leg[L[k] == 0]))
    none = L[(L.L1 == 0) & (L.L2 == 0) & (L.L3 == 0)]
    print("no line in any:", len(none), " ".join(map(str, none.leg)))
    nz = L[L.zone_turn == "no_zone"]
    print("zone_turn had no place:", len(L[L.zone_turn.isin(["no_zone", "state_opposite"])]), "; of those covered",
          {k: int((L[L.zone_turn.isin(["no_zone", "state_opposite"])][k] > 0).sum()) for k in SETS})
    print(L.zone_turn.value_counts())


if __name__ == "__main__":
    main()
