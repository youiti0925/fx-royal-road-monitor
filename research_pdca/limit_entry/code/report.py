"""python -B report.py : tables from tables/trades_*.csv.gz and rand_*.pkl. EXPERIMENT."""
import pickle
import numpy as np, pandas as pd
import run, own
from run import HERE, PIP

FR, EX, LV = ("base", "M30", "M15", "M5"), ("E1", "E2"), (500, 618)
MONTHS = {y: (b - a).days / 30.4375 for y, (a, b) in own.YEARS.items()}
WEEKS = {y: (b - a).days / 7 for y, (a, b) in own.YEARS.items()}


def main():
    W = run.World()
    ny = pd.DatetimeIndex(W.t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    days = {y: len(np.unique(ny[(W.t >= np.datetime64(a)) & (W.t < np.datetime64(b))].normalize()))
            for y, (a, b) in own.YEARS.items()}

    def marked(d):
        """max drawdown (pips) marked at every 1m close; number of positions open at once."""
        eq = np.zeros(W.N); cnt = np.zeros(W.N, int)
        for r in d.itertuples():
            i, k = int(r.i), int(r.k)
            eq[i:k] += (W.S[r.s]["c"][i:k] - r.px) / PIP
            eq[k:] += r.pips
            cnt[i:k+1] += 1
        e = np.r_[0, eq]
        return float((np.maximum.accumulate(e) - e).max()), int(cnt.max())

    def stats(d, y):
        if not len(d): return dict(n=0)
        P = d.pips.values; c = np.r_[0, np.cumsum(d.sort_values("k", kind="stable").pips.values)]
        mdd, mo = marked(d)
        win, loss = P[P > 0], P[P <= 0]
        be = 100 * -loss.mean() / (win.mean() - loss.mean()) if len(win) and len(loss) else np.nan
        return dict(n=len(d), per_day=round(len(d) / days[y], 2), per_week=round(len(d) / WEEKS[y], 2),
                    win=round(100 * (P > 0).mean(), 1), be_win=round(float(be), 1), pips=round(P.sum()), per_trade=round(P.mean(), 2),
                    per_month=round(P.sum() / MONTHS[y]), pct_of_1100=round(100 * P.sum() / MONTHS[y] / 1100, 1),
                    worst=round(P.min()), dd_closed=round(float((np.maximum.accumulate(c) - c).max())), dd_marked=round(mdd),
                    max_open=mo, wo_best5=round(np.sort(P)[:-5].sum()), med_stop=round(float(d.risk.median()), 1))

    main_, sens, rnd, adv, flags, pair = [], [], [], [], [], []
    for fr in FR:
        for lv in LV:
            T = pd.read_csv(HERE / f"tables/trades_{fr}_{lv}.csv.gz")
            with open(HERE / f"tables/rand_{fr}_{lv}.pkl", "rb") as f: R = pickle.load(f)
            for ex in EX + ("SYM",):
                cell = dict(W=fr, L=lv / 1000, E=ex)
                t = T[T.exit == ex]
                cond = {}; sim = []
                for y in (1, 2):
                    d = {k: g for k, g in t[t.year == y].groupby("kind")}
                    info = R["info"][y]
                    lim = d.get("limit", t.iloc[:0])
                    for kind in ("limit", "mkt_signal", "mkt_touch"):
                        g = d.get(kind, t.iloc[:0])
                        row = dict(**cell, year=y, order=kind, **stats(g, y))
                        if kind == "limit":
                            row.update(placed=info["placed"], visits=info["visits"], filled_orders=info["filled"],
                                       fill_of_placed=round(100 * info["filled"] / info["placed"], 1))
                        else:
                            row["per_trade_no_extra"] = round(g.pips.mean() + run.MKT_EXTRA, 2)
                        main_.append(row)
                    s = dict(**cell, year=y, base=round(lim.pips.sum()), gap_reading=round(d["gapalt"].pips.sum()) if "gapalt" in d else 0)
                    for slip, thr in run.SENS:
                        g = d.get(f"limit_slip{slip}_thr{thr}", t.iloc[:0])
                        s[f"slip{slip}_thr{thr}"] = round(g.pips.sum()); s[f"n_slip{slip}_thr{thr}"] = len(g)
                    sens.append(s)
                    real = lim.pips.mean(); row = dict(**cell, year=y, n=len(lim), real_per_trade=round(real, 2))
                    for nm in ("A", "B"):
                        x = R["rand"][ex, y, nm]
                        row.update({f"{nm}_mean": round(x["mean"].mean(), 2), f"{nm}_p95": round(np.quantile(x["mean"], .95), 2),
                                    f"{nm}_p": round(float((x["mean"] >= real - 1e-9).mean()), 3), f"{nm}_n": round(x["n"])})
                    rnd.append(row)
                    cond[y] = lim.pips.sum() > 0 and real > R["rand"][ex, y, "A"]["mean"].mean() and real > R["rand"][ex, y, "B"]["mean"].mean()
                    a, b = R["rand"][ex, y, "A"]["mean"], R["rand"][ex, y, "B"]["mean"]
                    sim.append((a > 0) & (a > a.mean()) & (a > b.mean()))
                    # pairs on the same visits
                    key = ["vid"]
                    for kind in ("mkt_signal", "mkt_touch"):
                        j = lim.merge(d.get(kind, t.iloc[:0]), on=key, suffixes=("_l", "_m"))
                        pair.append(dict(**cell, year=y, against=kind, shared=len(j), limit_per_trade=round(j.pips_l.mean(), 2),
                                         market_per_trade=round(j.pips_m.mean(), 2), diff=round((j.pips_l - j.pips_m).mean(), 2),
                                         entry_better_pips=round(float(((j.px_m - j.px_l) / PIP).mean()), 2)))
                    u = d.get("unfilled_would", t.iloc[:0])
                    sg = lim[lim.sig == True]; ns = lim[lim.sig == False]
                    ms = d.get("mkt_signal", t.iloc[:0]); mu = ms[ms.filled == False]
                    adv.append(dict(**cell, year=y, visits=info["visits"], never_filled=info["visits"] - info["filled"],
                                    never_pct=round(100 * (info["visits"] - info["filled"]) / max(info["visits"], 1), 1),
                                    unf_would_n=len(u), unf_would_pips=round(u.pips.sum()), unf_would_win=round(100 * (u.pips > 0).mean(), 1) if len(u) else np.nan,
                                    unf_mkt_n=len(mu), unf_mkt_pips=round(mu.pips.sum()),
                                    lim_signal_n=len(sg), lim_signal_per=round(sg.pips.mean(), 2), lim_signal_win=round(100 * (sg.pips > 0).mean(), 1),
                                    lim_nosignal_n=len(ns), lim_nosignal_per=round(ns.pips.mean(), 2) if len(ns) else np.nan,
                                    lim_nosignal_pips=round(ns.pips.sum()), lim_nosignal_win=round(100 * (ns.pips > 0).mean(), 1) if len(ns) else np.nan))
                if ex != "SYM":
                    flags.append(dict(**cell, flagged=bool(cond[1] and cond[2]), chance=round(float((sim[0] & sim[1]).mean()), 3)))
    out = dict(main=main_, sensitivity=sens, random=rnd, adverse=adv, flags=flags, paired=pair)
    pd.set_option("display.width", 300); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 50)
    for k, v in out.items():
        d = pd.DataFrame(v); d.to_csv(HERE / f"tables/{k}.csv", index=False)
        print("=====", k); print(d[d.E != "SYM"].to_string(index=False) if k in ("main", "random", "adverse", "paired", "sensitivity") else d.to_string(index=False))
    f = pd.DataFrame(flags); print("cells", len(f), "flagged", int(f.flagged.sum()), "expected by chance", round(f.chance.sum(), 2))


if __name__ == "__main__":
    main()
