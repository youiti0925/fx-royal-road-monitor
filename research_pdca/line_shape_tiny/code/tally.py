"""python -B tally.py : line_shape_small/code/tally.py plus half-years and +0.5 pip cost. EXPERIMENT. Rules: ../PREREG.md"""
from tiny import *
HALF = [pd.Timestamp(x) for x in ("2022-02-11", "2022-08-01", "2023-02-01", "2023-08-01", "2024-02-01")]

VARS = [("breakout", x, b) for b in ("all", "noagainst") for x in ("hold", "tp", "mm", "q7")] + [("retest", x, b) for b in ("all", "noagainst") for x in ("mm", "q7")]


def main():
    W = load(); m, t = W.B["M15"], W.t
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    E = ends(t)
    # trading days: weekday dates (New York + 7 h) with data, from the 15th line-frame bar's close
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

    def frame(tr, hold):
        d = pd.DataFrame(tr) if tr else pd.DataFrame(columns=["side", "i", "j", "entry", "exit", "pips", "how", "stop", "target", "stopd", "line", "sig"])
        if len(d):
            sp = lambda x: (W.ao[x] - W.bo[x]) / PIP
            d["cost"] = np.where(d.side > 0, sp(d.i.values), sp(d.j.values)) + 0.5
            d["gross"] = d.pips + d.cost
            d["rr"] = np.nan if hold else d.side * (d.target - d.entry) / (d.side * (d.entry - d.stop))
            d["hold_h"] = (t[d.j.values] - t[d.i.values]) / np.timedelta64(1, "h")
        else:
            for k in ("cost", "gross", "rr", "hold_h"): d[k] = []
        return d

    def stats(d, nd, R):
        P = d.pips.values.astype(float); n = len(P); win, loss = P[P > 0], P[P <= 0]
        rr = d.rr.dropna().astype(float)
        f = lambda v, k=1: round(float(v), k)
        return dict(trades=n, wins=len(win), losses=len(loss), win_pct=f(100 * len(win) / n) if n else np.nan,
                    net_pips=f(P.sum(), 0), gross_pips=f(d.gross.sum(), 0), cost_pips=f(d.cost.sum(), 0), yen=f(P.sum() * 100, 0),
                    avg_win=f(win.mean()) if len(win) else np.nan, avg_loss=f(loss.mean()) if len(loss) else np.nan,
                    median_stop=f(d.stopd.median()) if n else np.nan, median_rr=f(rr.median(), 2) if len(rr) else np.nan,
                    median_hold_h=f(d.hold_h.median(), 2) if n else np.nan,
                    net_cost_plus05=f(P.sum() - 0.5 * n, 0), per_day=f(n / nd, 3), per_week=f(5 * n / nd, 2), without_top5=f(P.sum() - np.sort(P)[::-1][:5].sum(), 0),
                    rand_mean=f(R.mean(), 0), rand_p95=f(np.percentile(R, 95), 0), p=f((R >= P.sum() - 1e-9).mean(), 3))

    rows, per, halves = [], [], []
    for entry, ex, base in VARS:
        name = f"{entry}-{ex}-{base}"
        D, R2 = [], {0: 0, 1: 0, -1: 0}
        for y in (1, 2):
            lo, hi = E[y - 1]
            d = frame(trades(W, entry, ex, base, lo, hi), ex == "hold"); D.append(d)
            for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
                e = d if side == 0 else d[d.side == side]
                R = random_totals(e, lo, hi); R2[side] = R2[side] + R
                rows.append(dict(var=name, year=str(y), side=label, **stats(e, days[y - 1], R)))
        d = pd.concat([x for x in D if len(x)], ignore_index=True)
        for side, label in ((0, "all"), (1, "buy"), (-1, "sell")):
            e = d if side == 0 else d[d.side == side]
            rows.append(dict(var=name, year="1+2", side=label, **stats(e, sum(days), R2[side])))
        et = pd.DatetimeIndex(t[d.i.values.astype(int)])
        for q in range(4):
            e = d[(et >= HALF[q]) & (et < HALF[q + 1])]
            halves.append(dict(var=name, half=q + 1, start=str(HALF[q].date()), trades=len(e), wins=int((e.pips > 0).sum()), net_pips=round(float(e.pips.sum()), 1)))
        for x in d.itertuples():
            s = x.sig
            mm, line = W.candidates(s, x.entry, W.S4, int(np.searchsorted(W.B["H4"]["end"], t[x.i], side="right")))
            per.append(dict(var=name, side=x.side, shape=s.get("k", -1), entry_time_jst=str(pd.Timestamp(t[x.i]) + pd.Timedelta("9h")),
                            entry=round(x.entry, 3), exit=round(x.exit, 3), how=x.how, pips=round(x.pips, 1), gross=round(x.gross, 1),
                            cost=round(x.cost, 1), stop=round(x.stop, 3), stop_pips=round(x.stopd, 1), target=x.target, rr=x.rr,
                            measured=mm, line=line, hold_h=round(x.hold_h, 2), band_atr=(s["hi"] - s["lo"]) / s["A"]))
    pd.DataFrame(halves).to_csv(HERE / "tables/halves.csv", index=False)
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/rows.csv", index=False)
    pd.DataFrame(per).round(3).to_csv(HERE / "tables/trades.csv", index=False)
    print("trading days", days, "cells", len(r))
    pd.set_option("display.width", 400)
    print(r[r.side == "all"].drop(columns="side").to_string(index=False))
    print(r[(r.side != "all") & (r.year == "1+2")][["var", "side", "trades", "wins", "losses", "net_pips", "gross_pips", "p"]].to_string(index=False))


if __name__ == "__main__":
    main()
