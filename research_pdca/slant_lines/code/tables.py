"""python -B tables.py  (2 processes). Description only. No entries, no profit numbers."""
from slant import *
from multiprocessing import Pool

TAB = HERE / "tables"
DRAWS = 1000
JST = pd.Timedelta("9h")
day = lambda i: str(pd.Timestamp(H["start"][i]) + JST)[:10]
SETS = build_all()

ref = pd.read_csv(ROOT / "research_pdca/zone_turn_diag/tables/big_legs.csv")
hor = pd.read_csv(ROOT / "research_pdca/watch_lines/tables/legs.csv")
for P in W.reversal(H, 3.0): pass
LEGS = [dict(bar=p[1], price=p[2], side="up" if p[0] == "L" else "down")
        for p, q in zip(P, P[1:]) if np.isfinite(A[p[1]]) and abs(q[2] - p[2]) >= 4 * A[p[1]]]
assert len(LEGS) == len(ref) == len(hor) == 107 and np.allclose(ref.from_price, [g["price"] for g in LEGS])
NOFLAT = ((hor.L1 == 0) & (hor.L2 == 0) & (hor.L3 == 0)).to_numpy()


def cover(zs):
    """per leg: (a line of any role alive at the start within 0.5 ATR, one whose role fits the leg)."""
    out = np.zeros((107, 2), bool)
    for n, g in enumerate(LEGS):
        t, sg = g["bar"], 1 if g["side"] == "up" else -1
        for z in zs:
            r = alive(z, t)
            if r and abs(val(z, t) - g["price"]) <= 0.5 * A[t]:
                out[n, 0] = True
                if r == sg: out[n, 1] = True
    return out


def dist(z):
    b = z["born"] - 1
    return z["sg"] * (C[b] - val(z, z["born"])) / A[b]


def draw(seed):
    """one draw of random lines (same slopes, same birth bars) for the three methods, two kinds of offset."""
    out = {}
    for kind in ("box", "near"):
        rng = np.random.default_rng(seed)
        union = np.zeros((107, 2), bool)
        for key, zs in SETS.items():
            pool = np.array([dist(z) for z in zs])
            rs = []
            for z in zs:
                b = z["born"]
                if kind == "box":       # anywhere in the range of the last 60 days
                    v = rng.uniform(*W.box(b)); sg = 1 if v < C[b - 1] else -1
                else:                   # same spread of distances from price as the real lines, shuffled
                    sg = z["sg"]; v = C[b - 1] - sg * rng.choice(pool) * A[b - 1]
                rs.append(life(dict(x0=b, v0=v, slope=z["slope"], sg=sg, born=b)))
            T = [x[2] for r in rs for x in touches(r)]
            c = cover(rs); union |= c
            win, los = T.count(1), T.count(-1)
            out[kind, key] = (win / max(1, win + los), len(T) / len(rs), c[:, 0].sum(), c[:, 1].sum(), c[NOFLAT, 0].sum(), c[NOFLAT, 1].sum())
        out[kind, "S123"] = (np.nan, np.nan, union[:, 0].sum(), union[:, 1].sum(), union[NOFLAT, 0].sum(), union[NOFLAT, 1].sum())
    return out


def main():
    months = (pd.Timestamp(H["end"][-1]) - pd.Timestamp(H["start"][0])).days / 30.4375
    with Pool(2) as pool:
        R = pool.map(draw, range(DRAWS), chunksize=10)
    summary, rand = [], []
    legs = pd.DataFrame(dict(leg=ref.leg, side=ref.side, start_jst=ref.start_jst, price=ref.from_price, pips=ref.pips,
                             horizontal_line=(~NOFLAT).astype(int)))
    union = np.zeros((107, 2), bool)
    for key, zs in list(SETS.items()) + [("S123", None)]:
        if zs is not None:
            c = cover(zs); union |= c
        else:
            c = union
        legs[key] = c[:, 0].astype(int); legs[key + "_fit"] = c[:, 1].astype(int)
        cov = dict(method=key, legs_with_line=int(c[:, 0].sum()), legs_fit=int(c[:, 1].sum()),
                   noflat_legs=int(NOFLAT.sum()), noflat_now_line=int(c[NOFLAT, 0].sum()), noflat_now_fit=int(c[NOFLAT, 1].sum()))
        if zs is not None:
            TT = [touches(z) for z in zs]
            T = [(z, x) for z, ts in zip(zs, TT) for x in ts]
            count = np.array([sum(1 for z in zs if alive(z, t)) for t in range(N)])
            nearby = np.array([sum(1 for z in zs if alive(z, t) and abs(val(z, t) - PREV[t]) <= 3 * A[t]) for t in range(14, N)])
            def share(sel):
                w = sum(x[2] == 1 for _, x in sel); l = sum(x[2] == -1 for _, x in sel)
                return round(100 * w / max(1, w + l), 1), w, l
            three = [z for z in zs if z["third"] is not None]
            after3 = [(z, x) for z, x in T if z["third"] is not None and x[0] >= z["third"]]
            cov.update(lines=len(zs), rising_first=sum(z["sg"] > 0 for z in zs), lines_per_month=round(len(zs) / months, 1),
                alive_median=float(np.median(count)), alive_max=int(count.max()),
                near3atr_median=float(np.median(nearby)), near3atr_max=int(nearby.max()), no_line_near_pct=round(100 * float((nearby == 0).mean()), 1),
                touches=len(T), touches_per_line=round(len(T) / len(zs), 2), never_touched=sum(1 for ts in TT if not ts),
                bounce_pct=share(T)[0], bounce=share(T)[1], broke=share(T)[2],
                bounce_pct_before_break=share([(z, x) for z, x in T if x[1] == z["sg"]])[0],
                bounce_pct_after_break=share([(z, x) for z, x in T if x[1] != z["sg"]])[0],
                lines_3touch=len(three), touches_after_3rd=len(after3), bounce_pct_after_3rd=share(after3)[0],
                lines_meeting_K17=sum(map(k17, zs)), span_bars_median=float(np.median([z["x2"] - z["x0"] for z in zs])),
                wait_bars_median=float(np.median([z["born"] - z["x2"] for z in zs])),
                span_under_20=sum(z["x2"] - z["x0"] < 20 for z in zs))
            pd.DataFrame([dict(no=n, kind="rising" if z["sg"] > 0 else "falling", point1=day(z["x0"]), price1=round(z["v0"], 3),
                               point2=day(z["x2"]), price2=round(z["v2"], 3), usable_from=day(z["born"]),
                               third_point_from=day(z["third"]) if z["third"] is not None and z["third"] < N else "",
                               broken=day(z["flip"]) if z["flip"] is not None else "", ended=day(z["end"]) if z["end"] is not None else "",
                               per_h4_bar=round(z["slope"], 4), touches=len(t), bounce=sum(x[2] == 1 for x in t),
                               broke=sum(x[2] == -1 for x in t), k17=int(k17(z)))
                          for n, (z, t) in enumerate(zip(zs, TT), 1)]).to_csv(TAB / f"lines_{key}.csv", index=False)
        summary.append(cov)
        for kind in ("box", "near"):
            M = np.array([r[kind, key] for r in R], float)
            row = dict(method=key, random=kind, draws=DRAWS)
            for i, (name, real) in enumerate([("bounce_pct", cov.get("bounce_pct")), ("touches_per_line", cov.get("touches_per_line")),
                    ("legs_with_line", cov["legs_with_line"]), ("legs_fit", cov["legs_fit"]),
                    ("noflat_now_line", cov["noflat_now_line"]), ("noflat_now_fit", cov["noflat_now_fit"])]):
                if real is None: continue
                col = M[:, i] * (100 if name == "bounce_pct" else 1)
                row.update({name: real, name + "_rand": round(float(np.median(col)), 2), name + "_rand_lo": round(float(np.percentile(col, 2.5)), 2),
                            name + "_rand_hi": round(float(np.percentile(col, 97.5)), 2), name + "_draws_ge_real": round(float((col >= real - 1e-9).mean()), 3)})
            rand.append(row)
    pd.DataFrame(summary).to_csv(TAB / "summary.csv", index=False)
    pd.DataFrame(rand).to_csv(TAB / "random.csv", index=False)
    legs.to_csv(TAB / "legs.csv", index=False)
    for r in summary + rand: print(r)
    same = sum(any(o["sg"] == z["sg"] and o["x0"] == z["x0"] and o["x2"] == z["x2"] for o in SETS["S1"]) for z in SETS["S2"])
    print("S2 lines identical to an S1 line:", same, "of", len(SETS["S2"]))


if __name__ == "__main__":
    main()
