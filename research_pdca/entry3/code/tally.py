"""python -B tally.py SIZE : 9 entry x target combos, two years, half-years, random baseline. EXPERIMENT. Rules: ../PREREG.md"""
from e3 import *
HALF = [pd.Timestamp(x) for x in ("2022-02-11", "2022-08-01", "2023-02-01", "2023-08-01", "2024-02-01")]


def main(size):
    W, S = load(size); m, t = W.B["M15"], W.t
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    E = ends(t)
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

    def frame(tr):
        d = pd.DataFrame(tr, columns=["side", "i", "j", "entry", "exit", "pips", "how", "stop", "target", "stopd", "line", "sig"])
        d = d.astype({"side": int, "i": int, "j": int})
        sp = lambda x: (W.ao[x] - W.bo[x]) / PIP
        d["cost"] = np.where(d.side > 0, sp(d.i.values), sp(d.j.values)) + 0.5
        d["gross"] = d.pips + d.cost
        d["rr"] = d.side * (d.target - d.entry) / (d.side * (d.entry - d.stop))
        return d

    def stats(d, nd, R):
        P = d.pips.values.astype(float); n = len(P); win, loss = P[P > 0], P[P <= 0]
        rr = d.rr.dropna().astype(float)
        f = lambda v, k=1: round(float(v), k)
        aw = win.mean() if len(win) else np.nan; al = loss.mean() if len(loss) else np.nan
        return dict(trades=n, wins=len(win), losses=len(loss), win_pct=f(100 * len(win) / n) if n else np.nan,
                    net_pips=f(P.sum(), 0), gross_pips=f(d.gross.sum(), 0), cost_pips=f(d.cost.sum(), 0), yen=f(P.sum() * 100, 0),
                    avg_win=f(aw), avg_loss=f(al), median_stop=f(d.stopd.median()) if n else np.nan,
                    median_rr=f(rr.median(), 2) if len(rr) else np.nan, no_target=int(d.target.isna().sum()),
                    breakeven_win_pct=f(100 * -al / (aw - al)) if len(win) and len(loss) else np.nan,
                    per_day=f(n / nd, 3), per_week=f(5 * n / nd, 2), without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum(), 0),
                    rand_mean=f(R.mean(), 0), rand_p95=f(np.percentile(R, 95), 0), p=f((R >= P.sum() - 1e-9).mean(), 3))

    rows, per, halves = [], [], []
    for entry, tg in COMBOS:
        D, R2 = [], 0
        for y in (1, 2):
            lo, hi = E[y - 1]
            d = frame(run(W, S[entry], tg.lower(), lo, hi)); D.append(d)
            R = random_totals(d, lo, hi); R2 = R2 + R
            rows.append(dict(size=size, entry=entry, target=tg, year=str(y), **stats(d, days[y - 1], R)))
        d = pd.concat(D, ignore_index=True)
        rows.append(dict(size=size, entry=entry, target=tg, year="1+2", **stats(d, sum(days), R2)))
        et = pd.DatetimeIndex(t[d.i.values.astype(int)])
        for q in range(4):
            e = d[(et >= HALF[q]) & (et < HALF[q + 1])]
            halves.append(dict(size=size, entry=entry, target=tg, half=q + 1, start=str(HALF[q].date()), trades=len(e), wins=int((e.pips > 0).sum()), net_pips=round(float(e.pips.sum()), 1)))
        for x in d.itertuples():
            s = x.sig
            per.append(dict(size=size, entry=entry, tgt=tg, side=x.side, first_low_bar=s["i1"], signal_bar=s["t"],
                            entry_time_jst=str(pd.Timestamp(t[x.i]) + pd.Timedelta("9h")), entry_price=round(x.entry, 3), exit=round(x.exit, 3), how=x.how,
                            pips=round(x.pips, 1), gross=round(x.gross, 1), stop=round(x.stop, 3), stop_pips=round(x.stopd, 1), target=x.target, rr=x.rr))
    for name, obj in (("rows", rows), ("halves", halves), ("trades", per)):
        pd.DataFrame(obj).round(3).to_csv(HERE / f"tables/{name}_{size}.csv", index=False)
    print(size, "trading days", days)
    pd.set_option("display.width", 400)
    print(pd.DataFrame(rows).drop(columns="size").to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
