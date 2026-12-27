"""python -B tally.py : totals (run after pics.py). EXPERIMENT; study_gate has not passed. Rules: ../PREREG.md"""
from zt import *
from pb import run as _unused   # noqa: F401
T0, T1 = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")
VS = ("ZT-hold", "ZT-tp", "X0", "PB1")


def main():
    W = ZTWorld(); W.check_no_lookahead(); W.check_no_lookahead_zt()
    for y, want in ((1, 789), (2, 166)):
        got = round(W.vrides("H4", "PB1", y).pips.sum()); assert got == want, (y, got)
    print("reproduced X0 +767/+317, PB1 +789/+166")
    h, m, t = W.B["H4"], W.B["M15"], W.t
    rng = np.random.default_rng(119)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]

    def common(i, sg):
        k = np.searchsorted(h["start"], t[i], side="right") - 1
        L = [x for x in W.full4 if x[0] == ("L" if sg > 0 else "H") and x[1] <= k]
        return sg * ((W.ao[i] if sg > 0 else W.bo[i]) - L[-1][2]) / h["a"][k] if L else np.nan

    def frame(v, y):
        start, end = (T0, MID_Y) if y == 1 else (MID_Y, T1)
        lo, hi = np.searchsorted(t, start), np.searchsorted(t, end)
        if v.startswith("ZT"):
            d = pd.DataFrame(W.trades(v, lo, hi))
            d["stopd"] = d.stop_pips
        else:
            d = W.vrides("H4", v, y).copy()
            lv = {}
            for i, sg, x in W.V["H4", v][2]:
                if i + 1 < len(h["c"]): lv[int(np.searchsorted(t, h["end"][i])), sg] = (sg * (h["o"][i + 1] - x), h["a"][i])
            got = [lv.get((r.i, r.side), (np.nan, np.nan)) for r in d.itertuples()]
            d["stopd"] = [g[0] / PIP for g in got]; d["dist"] = [g[0] / g[1] for g in got]
            d["dist_common"] = [common(r.i, r.side) for r in d.itertuples()]
        d["year"] = y
        return d, lo, hi

    def random_totals(d, lo, hi, draws=1000):
        o = opens[(opens >= lo) & (opens < hi)]; N = len(o)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        k = lambda x: np.searchsorted(o, x, side="right") - 1
        dur = np.clip(k(d.j.values) - k(d.i.values), 1, N); s = d.side.values
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int); b = a + dur
        p = np.where(s > 0, bid[b] - ask[a], bid[a] - ask[b]) / PIP - 0.5
        return p.sum(axis=1)

    def stats(e):
        P = e.pips.values.astype(float); win, loss = P[P > 0], P[P <= 0]; n = len(P)
        med = lambda c: round(float(np.nanmedian(e[c])), 2) if n else np.nan
        return dict(trades=n, wins=len(win), losses=len(loss), win_pct=round(100 * len(win) / n, 1) if n else np.nan,
                    pips=round(P.sum()), yen=round(P.sum() * 100), avg_win=round(win.mean(), 1) if len(win) else np.nan,
                    avg_loss=round(loss.mean(), 1) if len(loss) else np.nan, median_stop_pips=med("stopd"),
                    dist_atr=med("dist"), dist_common_atr=med("dist_common"),
                    without_top5=round(P.sum() - np.sort(P)[::-1][:5].sum()))

    rows = []
    for v in VS:
        D, R2, hold2, weeks2 = [], {0: 0, 1: 0, -1: 0}, 0, 0
        for y in (1, 2):
            d, lo, hi = frame(v, y); D.append(d)
            J, I, _ = W.fills("H4", y)
            hold = W.table([(1, int(I[0]), None)], hi).pips.sum()
            weeks = (t[hi - 1] - t[int(I[0])]) / np.timedelta64(7, "D")
            hold2 += hold; weeks2 += weeks
            for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
                e = d if side == 0 else d[d.side == side]
                R = random_totals(e, lo, hi); R2[side] = R2[side] + R
                rows.append(dict(var=v, year=str(y), side=label, **stats(e), per_week=round(len(e) / weeks, 2), buy_hold=round(hold),
                                 rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)),
                                 p=round(float((R >= e.pips.sum() - 1e-9).mean()), 3)))
        d = pd.concat(D, ignore_index=True)
        for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
            e = d if side == 0 else d[d.side == side]; R = R2[side]
            rows.append(dict(var=v, year="1+2", side=label, **stats(e), per_week=round(len(e) / weeks2, 2), buy_hold=round(hold2),
                             rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)),
                             p=round(float((R >= e.pips.sum() - 1e-9).mean()), 3)))
        if v.startswith("ZT"):
            ov = max(int(((d.i <= x) & (d.j > x)).sum()) for x in d.i)
            print(v, "max open at once", ov, "| exits", d.how.value_counts().to_dict(), "| entry already past target", int(d.past_target.sum()))
            d.drop(columns=["line", "sig"]).to_csv(HERE / f"tables/trades_{v}.csv", index=False)
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/rows.csv", index=False)
    print(r.to_string(index=False))
    z = pd.DataFrame([dict(year=1 if x["t0"] < MID_Y else 2, side=x["side"], formed=1, reached=x["arr"] is not None, entered=x["entered"]) for x in W.zones])
    zz = z.groupby(["year", "side"])[["formed", "reached", "entered"]].sum()
    zz.to_csv(HERE / "tables/zone_counts.csv"); print(zz.to_string()); print(z[["formed", "reached", "entered"]].sum().to_string())


if __name__ == "__main__":
    main()
