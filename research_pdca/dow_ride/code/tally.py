"""python -B tally.py : totals (run after pics.py). EXPERIMENT; study_gate has not passed. Rules: ../PREREG.md"""
from dow import *
import importlib.util
_s = importlib.util.spec_from_file_location("count2", ROOT / "research_pdca/sma_ride2/code/count.py")   # matched random baseline
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)
random_totals, BASE = _c.random_totals, _c.BASE


def cut(b, n):
    return {k: v[:n] for k, v in b.items()}


def main():
    W = DowWorld(); rng = np.random.default_rng(115); rows = []
    for tf in ("H1", "H4"):
        for n in (500, 1500, len(W.B[tf]["c"]) * 2 // 3):      # no look-ahead: a cut-off history gives the same positions
            assert (run(cut(W.B[tf], n))[0] == W.D[tf][0][:n]).all(), (tf, n)
    for tf in ("H1", "H4"):
        for y in (1, 2):
            J, I, hi = W.fills(tf, y); lo = int(I[0])
            hold = W.table([(1, lo, None)], hi).pips.sum()
            weeks = (W.t[hi - 1] - W.t[lo]) / np.timedelta64(7, "D")
            A = W.rides2(tf, "A0", y); assert round(A.pips.sum()) == BASE[tf, y]
            for name, d in (("DOW", W.dow(tf, y)), ("A0", A)):
                for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
                    e = d if side == 0 else d[d.side == side]
                    P = e.pips.values; win, loss = P[P > 0], P[P <= 0]
                    held = np.zeros(hi - lo, bool)
                    for r in e.itertuples(): held[r.i - lo:r.j - lo] = True
                    R = random_totals(W, tf, y, e, rng)
                    hours = np.median((W.t[e.j.values] - W.t[e.i.values]) / np.timedelta64(1, "h"))
                    rows.append(dict(rule=name, frame=tf, year=y, side=label, rides=len(e), wins=len(win), losses=len(loss),
                        win_pct=round(100 * len(win) / len(e), 1), pips=round(P.sum()), yen=round(P.sum() * 100),
                        in_market_pct=round(100 * held.mean(), 1), avg_win=round(win.mean(), 1), avg_loss=round(loss.mean(), 1),
                        win_over_loss=round(win.mean() / -loss.mean(), 2), median_hold_hours=round(float(hours), 1),
                        median_hold_bars=float(np.median(e.k1 - e.k0)), rides_per_week=round(len(e) / weeks, 2),
                        without_top10=round(P.sum() - np.sort(P)[::-1][:10].sum()), hold=round(hold),
                        rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)),
                        p=round(float((R >= P.sum() - 1e-9).mean()), 3)))
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/rows.csv", index=False)
    print(r.drop(columns=["median_hold_bars"]).to_string(index=False))


if __name__ == "__main__":
    main()
