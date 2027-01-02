"""python -B count.py  (rules: ../PREREG.md). EXPERIMENT; study_gate has not passed."""
from ride2 import *
TB = HERE / "tables"
BASE = {("H1", 1): 2167, ("H1", 2): 56, ("H4", 1): -52, ("H4", 2): -435}


def random_totals(W, tf, y, d, rng, draws=1000):
    J, I, hi = W.fills(tf, y); N = len(I); n = len(d)
    bid = np.r_[W.bo[I], W.bc[hi - 1]]; ask = np.r_[W.ao[I], W.ac[hi - 1]]
    dur, side = (d.k1 - d.k0).values, d.side.values
    gap = N - dur.sum(); assert gap >= 0 and (dur > 0).all()
    tot = np.empty(draws)
    for k in range(draws):
        o = rng.permutation(n); L, s = dur[o], side[o]
        cuts = np.sort(rng.choice(gap + n, n, replace=False)) - np.arange(n)   # flat slots before each ride
        a = cuts + np.r_[0, np.cumsum(L)[:-1]]; b = a + L
        tot[k] = (np.where(s > 0, bid[b] - ask[a], bid[a] - ask[b]) / PIP - EXTRA).sum()
    return tot


def main():
    W = World2(); rng = np.random.default_rng(114)
    rows, give = [], []
    for tf in FR:
        for y in (1, 2):                     # baseline must reproduce before anything else is shown
            assert round(W.rides2(tf, "A0", y).pips.sum()) == BASE[tf, y], (tf, y, W.rides2(tf, "A0", y).pips.sum())
    print("baseline reproduced")
    for tf in FR:
        for y in (1, 2):
            J, I, hi = W.fills(tf, y); lo = int(I[0])
            hold = W.table([(1, lo, None)], hi).pips.sum()
            D = {v: W.rides2(tf, v, y) for v in VARS}
            for v in VARS:
                d = D[v]; P = d.pips.values; win, loss = P[P > 0], P[P <= 0]
                held = np.zeros(hi - lo, bool)
                for r in d.itertuples(): held[r.i - lo:r.j - lo] = True
                R = random_totals(W, tf, y, d, rng)
                rows.append(dict(var=v, frame=tf, year=y, rides=len(d), wins=len(win), losses=len(loss),
                                 win_pct=round(100 * len(win) / len(d), 1), pips=round(P.sum()), yen=round(P.sum() * 100),
                                 in_market_pct=round(100 * held.mean(), 1), avg_win=round(win.mean(), 1), avg_loss=round(loss.mean(), 1),
                                 without_top10=round(P.sum() - np.sort(P)[::-1][:10].sum()), hold=round(hold),
                                 rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)),
                                 p=round(float((R >= P.sum() - 1e-9).mean()), 3)))
            # the 10 largest A0 rides against the same stretch in each variant
            for v in VARS[1:]:
                tot = got = 0; on = 0; lost = 0.0
                for r in D["A0"].nlargest(10, "pips").itertuples():
                    e = D[v][(D[v].side == r.side) & (D[v].k0 >= r.k0) & (D[v].k0 < r.k1)]
                    assert len(e) <= 1
                    tot += r.pips; got += e.pips.sum(); on += len(e)
                give.append(dict(var=v, frame=tf, year=y, a0_top10=round(tot), same_stretch=round(got), got_on=on, given_up=round(tot - got)))
    r = pd.DataFrame(rows); g = pd.DataFrame(give)
    r.to_csv(TB / "rows.csv", index=False); g.to_csv(TB / "top10_given_up.csv", index=False)
    print(r.to_string(index=False)); print(g.to_string(index=False))


if __name__ == "__main__":
    main()
