"""python -B run.py SIZE : reproduce entry3, then all cells. EXPERIMENT."""
from common import *
HALF = [pd.Timestamp(x) for x in ("2022-02-11", "2022-08-01", "2023-02-01", "2023-08-01", "2024-02-01")]


def main(size):
    W, S = load(size); m, t = W.B["M15"], W.t
    E = ends(t)
    old = pd.read_csv(ROOT / f"research_pdca/entry3/tables/rows_{size}.csv", dtype={"year": str})
    for entry, tg in (("E2", "MM"), ("E3", "Q7")):
        both = []
        for y in ("1", "2", "1+2"):
            u = [x for lo, hi in (E if y == "1+2" else [E[int(y) - 1]]) for x in run(W, S[entry], tg.lower(), lo, hi)]
            got = (len(u), sum(x["pips"] > 0 for x in u), sum(x["pips"] <= 0 for x in u), float(round(sum(x["pips"] for x in u))))
            r = old[(old.entry == entry) & (old.target == tg) & (old.year == y)].iloc[0]
            want = (r.trades, r.wins, r.losses, float(r.net_pips))
            print(f"reproduce {size} {entry}-{tg} year {y}: {got} entry3 {want}", flush=True); assert got == want
    pts = swing_points(W.B["H4"])
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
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
        dur = np.clip(k(d.j.values) - k(d.i.values), 1, N)
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        return (np.where(d.side.values > 0, bid[a + dur] - ask[a], bid[a] - ask[a + dur]) / PIP - 0.5).sum(axis=1)

    def stats(d, nd, R):
        P = d.pips.values.astype(float); n = len(P); win, loss = P[P > 0], P[P <= 0]
        f = lambda v, k=1: round(float(v), k)
        med = lambda c, k=1: f(d[c].median(), k) if n else np.nan
        aw = win.mean() if len(win) else np.nan; al = loss.mean() if len(loss) else np.nan
        return dict(trades=n, wins=len(win), losses=len(loss), win_pct=f(100 * len(win) / n) if n else np.nan, net_pips=f(P.sum(), 0), yen=f(P.sum() * 100, 0),
                    avg_pips=f(P.mean(), 2) if n else np.nan, avg_win=f(aw), avg_loss=f(al), median_stop=med("stopd"), median_target=med("tgtd"), median_rr=med("rr", 2),
                    breakeven_win_pct=f(100 * -al / (aw - al)) if len(win) and len(loss) else np.nan, per_day=f(n / nd, 3), per_week=f(5 * n / nd, 2),
                    without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum(), 0), end_exits=int((d.how == "end").sum()), be_exits=int((d.how == "be").sum()),
                    rand_mean=f(R.mean(), 0), rand_p95=f(np.percentile(R, 95), 0), p=f((R >= P.sum() - 1e-9).mean(), 4) if n else np.nan)

    rows, halves, per, noplace = [], [], [], []
    cols = ["side", "i", "j", "entry", "exit", "pips", "how", "stop", "target", "stopd", "tgtd", "rr", "sig"]
    for entry in ENTRIES:
        C = [candidates_list(W, S[entry], pts, lo, hi) for lo, hi in E]
        for key in ("T1", "T12"):
            noplace.append(dict(size=size, entry=entry, target=key, year1=sum(c[key] is None for c in C[0]), year2=sum(c[key] is None for c in C[1]),
                                signals1=len(C[0]), signals2=len(C[1])))
            for group in ("taken", "refused"):
                for ex in ("plain", "BE"):
                    D, R2 = [], 0
                    base = dict(size=size, entry=entry, target=key, group=group, exit=ex)
                    for y in (1, 2):
                        lo, hi = E[y - 1]
                        d = pd.DataFrame(run_group(W, C[y - 1], key, group == "taken", ex == "BE", hi), columns=cols).astype({"side": int, "i": int, "j": int})
                        D.append(d); R = random_totals(d, lo, hi); R2 = R2 + R
                        rows.append(dict(base, year=str(y), **stats(d, days[y - 1], R)))
                    d = pd.concat(D, ignore_index=True)
                    rows.append(dict(base, year="1+2", **stats(d, sum(days), R2)))
                    et = pd.DatetimeIndex(t[d.i.values.astype(int)])
                    for q in range(4):
                        e = d[(et >= HALF[q]) & (et < HALF[q + 1])]
                        halves.append(dict(base, half=q + 1, start=str(HALF[q].date()), trades=len(e), wins=int((e.pips > 0).sum()), net_pips=round(float(e.pips.sum()), 1)))
                    for x in d.itertuples():
                        s = x.sig
                        per.append(dict(base, side=x.side, first_low_bar=s["i1"], signal_bar=s["t"], entry_min=x.i, exit_min=x.j,
                                        entry_time_jst=str(pd.Timestamp(t[x.i]) + pd.Timedelta("9h")), entry_price=round(x.entry, 3), stop=round(x.stop, 3),
                                        target_price=round(x.target, 3), stop_pips=round(x.stopd, 1), target_pips=round(x.tgtd, 1), rr=round(x.rr, 3),
                                        exit_price=round(x.exit, 3), how=x.how, pips=round(x.pips, 1)))
    for name, obj in (("rows", rows), ("halves", halves), ("trades", per), ("noplace", noplace)):
        pd.DataFrame(obj).to_csv(RR / f"tables/{name}_{size}.csv", index=False)
    print(size, "done; trading days", days, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
