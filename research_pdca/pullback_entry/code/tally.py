"""python -B tally.py : totals (run after pics.py). EXPERIMENT; study_gate has not passed. Rules: ../PREREG.md"""
from pb import *
import importlib.util
_s = importlib.util.spec_from_file_location("count2", ROOT / "research_pdca/sma_ride2/code/count.py")   # matched random baseline
_c = importlib.util.module_from_spec(_s); _s.loader.exec_module(_c)


def main():
    W = PBWorld(); W.check_no_lookahead()
    rng = np.random.default_rng(118); rows, two = [], []
    for tf in FR:
        b = W.B[tf]; t = W.t
        dist = {}                       # entry minute -> distance from the low used as first level, ATR
        for v in VARS:
            for i, sg, lv in W.V[tf, v][2]:
                if i + 1 < len(b["c"]):
                    dist.setdefault(v, []).append((b["end"][i], sg, sg * (b["o"][i + 1] - lv) / b["a"][i]))
        for y in (1, 2):
            J, I, hi = W.fills(tf, y); lo = int(I[0])
            hold = W.table([(1, lo, None)], hi).pips.sum()
            weeks = (t[hi - 1] - t[lo]) / np.timedelta64(7, "D")
            for v in VARS:
                d = W.vrides(tf, v, y)
                start = np.datetime64("2022-02-11", "ns") if y == 1 else MID_Y
                end = MID_Y if y == 1 else np.datetime64("2024-02-01", "ns")
                for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
                    e = d if side == 0 else d[d.side == side]
                    P = e.pips.values; win, loss = P[P > 0], P[P <= 0]; n = len(P)
                    D = [x[2] for x in dist.get(v, []) if start <= x[0] < end and (side == 0 or x[1] == side)]
                    R = _c.random_totals(W, tf, y, e, rng) if n else np.zeros(1000)
                    rows.append(dict(var=v, frame=tf, year=y, side=label, rides=n, wins=len(win), losses=len(loss),
                        win_pct=round(100 * len(win) / n, 1) if n else np.nan, pips=round(P.sum()), yen=round(P.sum() * 100),
                        avg_win=round(win.mean(), 1) if len(win) else np.nan, avg_loss=round(loss.mean(), 1) if len(loss) else np.nan,
                        entry_dist_atr=round(float(np.median(D)), 2) if D else np.nan, rides_per_week=round(n / weeks, 2),
                        without_top10=round(P.sum() - np.sort(P)[::-1][:10].sum()), hold=round(hold),
                        rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)),
                        p=round(float((R >= P.sum() - 1e-9).mean()), 3) if n else np.nan))
        for v in VARS:                   # two years added
            d = pd.concat([W.vrides(tf, v, 1), W.vrides(tf, v, 2)])
            for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
                e = d if side == 0 else d[d.side == side]
                P = e.pips.values; win, loss = P[P > 0], P[P <= 0]; n = len(P)
                D = [x[2] for x in dist.get(v, []) if side == 0 or x[1] == side]
                two.append(dict(var=v, frame=tf, side=label, rides=n, wins=len(win), losses=len(loss),
                    win_pct=round(100 * len(win) / n, 1) if n else np.nan, pips=round(P.sum()), yen=round(P.sum() * 100),
                    avg_win=round(win.mean(), 1) if len(win) else np.nan, avg_loss=round(loss.mean(), 1) if len(loss) else np.nan,
                    entry_dist_atr=round(float(np.median(D)), 2) if D else np.nan,
                    without_top10=round(P.sum() - np.sort(P)[::-1][:10].sum())))
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/rows.csv", index=False)
    s = pd.DataFrame(two); s.to_csv(HERE / "tables/two_years.csv", index=False)
    print(r.to_string(index=False)); print(s.to_string(index=False))
    h = W.B["D"]; st = state(h)
    print("first known daily state:", h["end"][np.flatnonzero(st)[0]])


if __name__ == "__main__":
    main()
