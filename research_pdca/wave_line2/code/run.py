"""python -B run.py : recognition counts and truncation test. No trade outcomes."""
from core import *
import core

B = load_bars()
rng = np.random.default_rng(98)
rows, delay, lines, visits, strength = [], [], [], [], []
for tf, b in B.items():
    st, W = states(b)
    d = np.array([s["dir"] for s in st])
    rows.append(dict(tf=tf, bars=len(d), **{n: round(float((d == v).mean()) * 100, 1) for v, n in ((1, "up_pct"), (-1, "down_pct"), (0, "range_pct"), (9, "unknown_pct"))}))
    for name, P in (("big", W.big), ("small", W.raw)):
        x = np.array([p[3] - p[1] for p in P])
        delay.append(dict(tf=tf, level=name, swings=len(x), delay_median_bars=float(np.median(x)), delay_max=int(x.max())))
    # truncation test
    bad = 0
    for t in rng.integers(len(d) // 4, len(d), 4):
        cut = {k: v[:t+1] for k, v in b.items()}
        st2, _ = states(cut)
        bad += sum(repr(x) != repr(y) for x, y in zip(st[:t+1], st2))
    print(tf, "truncation differences:", bad)
    if tf == "D":
        continue
    # lines near price at sampled times
    step = 30 if tf == "H4" else 300
    for t in range(LOOK, len(d), step):
        for q in horizontal(b, W, t):
            strength.append(dict(tf=tf, t=t, bounces=q["bounce"] + q["flip"], passes=q["pass"], strength=q["strength"]))
    # next visit statistic: swing lines vs random lines, first version (rearm 0) and current
    c, a = b["c"], b["a"]
    for rearm in (0.0, 2.0):
        core.REARM = rearm; rng2 = np.random.default_rng(98)
        active = {"swing": [], "random": []}
        for x in sorted(W.big + W.raw, key=lambda x: x[3]):
            k, price = x[3], x[2]
            if not np.isfinite(a[k]): continue
            for kind, p in (("swing", price), ("random", c[k] + rng2.choice([-1, 1]) * rng2.uniform(1, 6) * a[k])):
                act = active[kind] = [(q, born) for q, born in active[kind] if k - born <= LOOK]
                if any(abs(q - p) <= 2 * MARGIN * a[k] for q, _ in act): continue
                act.append((p, k))
                ev = events(b, flat(p), max(0, k - LOOK), min(len(c) - 1, k + LOOK))
                for e in ev:
                    if e[0] <= k or e[3] == "none": continue
                    prior = sum(f[3] in ("bounce", "flip") for f in ev if f[1] < e[0] and f[0] >= e[0] - LOOK)
                    visits.append(dict(tf=tf, rearm=rearm, line=kind, prior="0-1" if prior <= 1 else "2" if prior == 2 else "3+",
                                       year=1 if pd.Timestamp(b["start"][e[0]]) < pd.Timestamp("2023-02-01") else 2,
                                       bounced=e[3] != "pass"))
    core.REARM = 2.0

T = HERE / "tables"
pd.DataFrame(rows).to_csv(T / "state_share.csv", index=False)
pd.DataFrame(delay).to_csv(T / "confirm_delay.csv", index=False)
s = pd.DataFrame(strength)
s["bounce_count"] = pd.cut(s.bounces, [-1, 1, 2, 4, 999], labels=["0-1", "2", "3-4", "5+"])
s["strength_bin"] = pd.cut(s.strength, [-99, 0, 1, 2, 999], labels=["<=0", "0-1", "1-2", ">2"])
for col in ("bounce_count", "strength_bin"):
    g = s.groupby(["tf", col], observed=False).size().rename("lines").reset_index()
    g.to_csv(T / f"lines_by_{col}.csv", index=False); print(g.to_string(index=False))
print("lines per sampled time:", s.groupby(["tf", "t"]).size().groupby("tf").median().to_dict())
v = pd.DataFrame(visits)
g = v.groupby(["tf", "rearm", "line", "prior"]).bounced.agg(["size", "mean"]).reset_index()
y = v.groupby(["tf", "rearm", "line", "prior", "year"]).bounced.mean().unstack()
g = g.join(y, on=["tf", "rearm", "line", "prior"])
g.columns = ["tf", "rearm", "line", "earlier_bounces", "visits", "bounced_again", "year1", "year2"]
g.round(3).to_csv(T / "next_visit_bounce.csv", index=False)
print(g.round(3).to_string(index=False))
print(pd.DataFrame(rows).to_string(index=False)); print(pd.DataFrame(delay).to_string(index=False))
