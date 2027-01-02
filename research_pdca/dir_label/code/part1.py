"""python -B part1.py : shares, changes, forward move, checks. EXPERIMENT (../PREREG.md)."""
from lab import *

CUT = np.datetime64("2023-02-01T00:00", "ns")
NAME = {UP: "up", DOWN: "down", BUP: "BRK-up", BDN: "BRK-down", NONE: "none"}


def wick_test():
    """down trend, then a wick above the last rally high (stays down), then a body close above it (BRK-up)."""
    P = []
    marks = {0: ("H", 0, 110.0), 1: ("L", 1, 100.0), 2: ("H", 2, 108.0), 3: ("L", 3, 98.0)}
    def gen():
        for i in range(6):
            if i in marks: put(P, *marks[i], i)
            yield P
    c = np.array([109, 101, 107, 99, 107.9, 108.1])      # bar 4 high would be 109 (wick), close 107.9
    s, ev, _ = labels(c, gen())
    assert s["L1"].tolist()[3:] == [DOWN, DOWN, BUP], s["L1"]
    assert s["L0"][5] == DOWN
    return "wick test: close 107.9 (wick above 108) stays down; close 108.1 -> BRK-up: OK"


def main():
    print(wick_test())
    B = load_bars(("H4", "H1"))
    for v in B.values(): assert v["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    R = compute(B)
    h1 = B["H1"]; n = len(h1["c"]); K = 24
    move = (h1["c"][K:] - h1["c"][:-K]) / h1["a"][:-K]
    end = h1["end"][:-K]; ok = np.isfinite(move)
    years = {1: ok & (end < CUT), 2: ok & (end >= CUT)}
    months = (h1["end"][-1] - h1["start"][0]) / np.timedelta64(1, "D") / 30.44
    rng = np.random.default_rng(123); shares, fwd = [], []
    for (tf, z), (S, ev, P) in R.items():
        for lab in LABELS:
            s = S[lab]
            row = dict(tf=tf, swing=z, label=lab, **{NAME[k]: round(100 * float(np.mean(s == k)), 1) for k in NAME},
                       changes_per_month=round(float((s[1:] != s[:-1]).sum() / months), 1), swings=len(P))
            shares.append(row)
            st = at_ends(B, tf, s, h1["end"])[:-K]
            for y, m in years.items():
                x, q = move[m], st[m]; N = len(x)
                def spread(q_):
                    a, b = x[q_ == UP], x[q_ == DOWN]
                    return a.mean() - b.mean() if len(a) and len(b) else np.nan
                obs = spread(q)
                draws = np.array([spread(np.roll(q, int(o))) for o in rng.integers(120, N - 120, 1000)])
                d = dict(tf=tf, swing=z, label=lab, year=y, all_mean=round(float(x.mean()), 3))
                for k in NAME:
                    a = x[q == k]; d[NAME[k]] = round(float(a.mean()), 3) if len(a) else np.nan; d["n_" + NAME[k]] = len(a)
                d.update(spread=round(float(obs), 3), p=round(float(np.mean(draws >= obs)), 3))
                fwd.append(d)
    shares, fwd = pd.DataFrame(shares), pd.DataFrame(fwd)
    shares.to_csv(HERE / "tables/shares.csv", index=False); fwd.to_csv(HERE / "tables/forward.csv", index=False)
    out = [f"H1 bars {n}, H4 bars {len(B['H4']['c'])}, months {months:.1f}"]
    for r in shares.to_dict("records"):
        out.append(f"{r['tf']} {r['swing']} {r['label']}: up {r['up']}% down {r['down']}% BRK-up {r['BRK-up']}% BRK-down {r['BRK-down']}% none {r['none']}%, changes {r['changes_per_month']}/month, swings {r['swings']}")
    nyes = nsingle = 0
    for (tf, z, lab), g in fwd.groupby(["tf", "swing", "label"], sort=False):
        parts = []
        for r in g.to_dict("records"):
            parts.append(f"y{r['year']} up {r['up']:+.2f} down {r['down']:+.2f} BRKup {r['BRK-up']:+.2f} BRKdn {r['BRK-down']:+.2f} none {r['none']:+.2f} (all {r['all_mean']:+.2f}) spread {r['spread']:+.2f} p {r['p']}")
        yes = bool(((g.spread > 0) & (g.p < .05)).all()); nyes += yes; nsingle += int(((g.spread > 0) & (g.p < .05)).sum())
        out.append(f"{tf} {z} {lab} -> {'YES' if yes else 'no'} | " + " | ".join(parts))
    out.append(f"labels YES: {nyes}/18; single-year passes {nsingle}/36 (about 1.8 expected by luck); spread > 0 in {int((fwd.spread > 0).sum())}/36 cells")
    # cut-off check
    m = td.own.load()
    T = np.sort(rng.choice(h1["end"][200:], 20, replace=False)); bad = 0
    for t in T:
        b = bars_until(m, t)
        for v in b.values(): assert v["end"][-1] <= t
        C = compute(b)
        for key, (S, ev, P) in C.items():
            for lab in LABELS:
                i = int(np.searchsorted(B[key[0]]["end"], t, side="right")) - 1
                bad += int(S[lab][-1] != R[key][0][lab][i]) + int(len(S[lab]) != i + 1)
    out.append(f"cut-off check: 20 times x 18 labels, mismatches {bad}")
    (HERE / "tables/part1.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
