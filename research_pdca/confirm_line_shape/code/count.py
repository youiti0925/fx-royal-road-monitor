"""EXPERIMENT (study gate not passed). run_cut2/code/rc2.py main() with the period as a parameter; trade / run / frame / flow are rc2's own.
python -B count.py PERIOD SIZE"""
from period import *
from rc2 import run, frame, hist_of, events, PIP              # noqa: E402

ALL = (("E1", "E2a", "E2", "E3"), tuple(rc2.ROWS))
LISTED = (("E1", "E2a", "E2"), ("RC+N+W", "RC+N", "RC+N+F3+W"))     # PREREG: C1-C3, without W, with F3
SETS = {("old", "small"): ALL, ("old", "tiny"): ALL, ("new", "small"): LISTED, ("new", "tiny"): (LISTED[0], ("RC+N+W",))}


def main(period, size):
    m1 = load(period, "tiny")[0].B["M15"]
    W, S = load(period, size); m, t = W.B["M15"], W.t
    P = PERIODS[period]; CUT = np.datetime64(P["data_end"], "ns")
    ENTRIES, ROWS = SETS[period, size]
    assert t[-1] < CUT and m["end"][-1] <= CUT
    assert m1["end"][-1] <= CUT
    ev, hist = events(m, 2.0), hist_of(m)
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    E = ends(period, t)
    first = W.B["H4"]["end"][14]
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    days = []
    for lo, hi in E:
        d = pd.DatetimeIndex(np.unique(ny[max(lo, np.searchsorted(t, first)):hi].normalize()))
        days.append(int((d.dayofweek < 5).sum()))

    def random_totals(d, lo, hi, draws=1000):
        if not len(d): return np.zeros(draws)
        o = opens[(opens >= lo) & (opens < hi)]; N = len(o)
        k = lambda x: np.searchsorted(o, x, side="right") - 1
        dur = np.clip(k(d.j.values.astype(int)) - k(d.i.values.astype(int)), 1, N)
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        return (np.where(d.side.values > 0, bid[a + dur] - ask[a], bid[a] - ask[a + dur]) / PIP - 0.5).sum(axis=1)

    def stats(d, nd_, R):
        n = len(d)
        if not n: return dict(trades=0, wins=0, losses=0, net_pips=0.0)
        P = d.pips.values.astype(float); w = d[d.pips > 0]; l = d[d.pips <= 0]
        f = lambda v, k=1: round(float(v), k)
        return dict(trades=n, wins=len(w), losses=len(l), win_pct=f(100 * len(w) / n), net_pips=f(P.sum()), yen=f(P.sum() * 100, 0),
                    avg_win=f(w.pips.mean()) if len(w) else np.nan, avg_loss=f(l.pips.mean()) if len(l) else np.nan, largest_loss=f(P.min()),
                    med_nd=f(d.nd.median()), nd_le1=int((d.nd <= 1).sum()), med_stopd=f(d.stopd.median()),
                    gave_back=int(((d.mfe >= d.stopd) & (d.pips <= 0)).sum()), gave_back_n=int(((d.mfe >= d.nd) & (d.mfe > 0) & (d.pips <= 0)).sum()),
                    per_day=f(n / nd_, 3), per_week=f(5 * n / nd_, 2), without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum()),
                    rand_mean=f(R.mean()), rand_p95=f(np.percentile(R, 95)), p=f((R >= P.sum() - 1e-9).mean(), 3),
                    how=" ".join(f"{k}:{v}" for k, v in d.how.value_counts().items()), macd_on_side=int(d.macd_side.sum()))

    got = {(e, r): [frame(W, run(W, S[e], e, r, ev, hist, *E[y], m1)) for y in (0, 1)] for e in ENTRIES for r in ROWS}
    rows, halves, per = [], [], []
    for e in ENTRIES:
        for r in ROWS:
            R2 = 0
            for y in (1, 2):
                d = got[e, r][y - 1]; R = random_totals(d, *E[y - 1]); R2 = R2 + R
                rows.append(dict(size=size, entry=e, row=r, year=str(y), **stats(d, days[y - 1], R)))
            d = pd.concat(got[e, r], ignore_index=True)
            rows.append(dict(size=size, entry=e, row=r, year="1+2", **stats(d, sum(days), R2)))
            et = pd.DatetimeIndex(t[d.i.values.astype(int)])
            for q in pd.period_range(P["lo"], pd.Timestamp(P["hi"]) - pd.Timedelta("1D"), freq="Q"):
                x = d[et.to_period("Q") == q]
                halves.append(dict(size=size, entry=e, row=r, quarter=str(q), trades=len(x), wins=int((x.pips > 0).sum()), net_pips=round(float(x.pips.sum()), 1)))
            z = d.copy(); z.insert(0, "row", r); z.insert(0, "entry_type", e)
            z["entry_jst"] = [str(pd.Timestamp(t[int(i)]) + pd.Timedelta("9h")) for i in z.i]
            per.append(z)
    pd.DataFrame(rows).to_csv(HERE / f"tables/{period}_rows_{size}.csv", index=False)
    pd.DataFrame(halves).to_csv(HERE / f"tables/{period}_quarters_{size}.csv", index=False)
    pd.concat(per).round(3).to_csv(HERE / f"tables/{period}_trades_{size}.csv", index=False)
    print(period, size, "days", days)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
