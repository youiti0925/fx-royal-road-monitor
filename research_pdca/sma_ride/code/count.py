"""python -B count.py  (rules: ../PREREG.md). EXPERIMENT counts; study_gate has not passed."""
from ride import *
TB = HERE / "tables"


def stats(W, d, p, tf, y):
    a, z = YEARS[y]
    lo = W.fills(tf, y)[1][0]; hi = W.fills(tf, y)[2]
    P = d.pips.values; win, loss = P[P > 0], P[P <= 0]
    eq = np.cumsum(p); peak = np.maximum.accumulate(np.r_[0, eq])[1:]
    days = W.B["D"]["start"]; days = int(((days >= W.t[lo]) & (days < z)).sum())
    weeks = (z - W.t[lo]) / np.timedelta64(7, "D")
    top = np.sort(P)[::-1][:10]; bars = (d.j - d.i).values
    return dict(rides=len(d), wins=len(win), losses=len(loss), win_pct=round(100 * len(win) / len(d), 1),
                avg_win=round(win.mean(), 1), avg_loss=round(loss.mean(), 1), pips=round(P.sum()), yen=round(P.sum() * 100),
                cost=round(d.cost.sum()), pips_before_cost=round(d.gross.sum()), worst=round(P.min()),
                max_drawdown=round(float((peak - eq).max())), per_week=round(len(d) / weeks, 2), per_day=round(len(d) / days, 2),
                top10=round(top.sum()), top10_over_total=round(top.sum() / P.sum(), 2) if P.sum() > 0 else np.nan,
                top10_over_gross_win=round(top.sum() / win.sum(), 2), without_top10=round(P.sum() - top.sum()),
                med_hours_win=round(float(np.median(bars[P > 0])) / 60, 1), med_hours_loss=round(float(np.median(bars[P <= 0])) / 60, 1))


def main():
    W = World(); rng = np.random.default_rng(108)
    rows, months, hold, rides = [], [], [], []
    mon = W.t.astype("datetime64[M]")
    for tf in FRAMES:
        for y in (1, 2):
            J, I, hi = W.fills(tf, y); lo = I[0]
            h = W.table([(1, int(lo), None)], hi); hp = W.minute_pnl(h, lo, hi); e = np.cumsum(hp)
            hold.append(dict(frame=tf, year=y, start=str(W.t[lo])[:10], pips=round(h.pips.sum()),
                             max_drawdown=round(float((np.maximum.accumulate(np.r_[0, e])[1:] - e).max()))))
            for rule in RULES:
                for box in (False, True):
                    name = rule + ("+box" if box else "")
                    d = W.rides(tf, rule, y, box); p = W.minute_pnl(d, lo, hi); inb = W.boxed[lo:hi]
                    R = W.random_totals(tf, y, len(d), rng)
                    held = np.zeros(hi - lo, bool)
                    for r in d.itertuples(): held[r.i - lo:r.j - lo] = True
                    rows.append(dict(rule=name, frame=tf, year=y, **stats(W, d, p, tf, y),
                                     inbox_pips=round(p[inb].sum()), outbox_pips=round(p[~inb].sum()),
                                     inbox_time_pct=round(100 * inb.mean(), 1), in_market_pct=round(100 * held.mean(), 1),
                                     hold_pips=hold[-1]["pips"], rand_mean=round(R.mean()), rand_p95=round(np.percentile(R, 95)),
                                     p=round(float((R >= d.pips.sum() - 1e-9).mean()), 3)))
                    ms = mon[lo:hi]
                    for m in np.unique(ms):
                        k = ms == m
                        months.append(dict(rule=name, frame=tf, year=y, month=str(m), pips=round(p[k].sum(), 1),
                                           inbox_pips=round(p[k & inb].sum(), 1), rides_started=int(k[d.i.values - lo].sum())))
                    q = d.assign(rule=name, frame=tf, year=y, entry_utc=W.t[d.i], exit_utc=W.t[d.j])
                    rides.append(q.drop(columns=["i", "j"]))
                    # recheck against a plain loop
                    assert abs(sum(r.side * (r.exit - r.entry) / PIP - EXTRA for r in d.itertuples()) - d.pips.sum()) < 1e-6
            print(tf, y, flush=True)
    r = pd.DataFrame(rows); r.to_csv(TB / "rows.csv", index=False)
    pd.DataFrame(months).to_csv(TB / "months.csv", index=False)
    pd.DataFrame(hold).to_csv(TB / "hold.csv", index=False)
    pd.concat(rides).round({"entry": 3, "exit": 3, "pips": 3, "gross": 3, "cost": 3}).to_csv(TB / "rides.csv.gz", index=False)
    with open(TB / "rows.md", "w") as f:
        f.write("experiment (study gate not passed). 10,000 units, 1 pip = 100 yen.\n\n")
        for x in r.itertuples():
            f.write(f"- {x.rule} {x.frame} Y{x.year}: {x.rides} rides, {x.wins}W {x.losses}L ({x.win_pct}%), avg win {x.avg_win} / loss {x.avg_loss}, "
                    f"{x.pips:+} pips ({x.yen:+,} yen), cost {x.cost}, before cost {x.pips_before_cost:+}, worst {x.worst}, maxDD {x.max_drawdown}, "
                    f"{x.per_week}/week {x.per_day}/day, top10 {x.top10:+} (without them {x.without_top10:+}), "
                    f"in box {x.inbox_pips:+} / outside {x.outbox_pips:+}, hold {x.hold_pips:+}, random mean {x.rand_mean:+} p95 {x.rand_p95:+} p={x.p}\n")
    print(open(TB / "rows.md").read())
    print(pd.DataFrame(hold).to_string(index=False))
    print(r[["rule", "frame", "year", "top10_over_total", "top10_over_gross_win", "med_hours_win", "med_hours_loss", "inbox_time_pct", "in_market_pct"]].to_string(index=False))
    print("p<0.05:", int((r.p < .05).sum()), "p<0.01:", int((r.p < .01).sum()), "p>0.95:", int((r.p > .95).sum()), "positive:", int((r.pips > 0).sum()), "of", len(r))


if __name__ == "__main__":
    main()
