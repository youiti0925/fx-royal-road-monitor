"""python -B run.py {old|new} : all lists, random baselines, tables. EXPERIMENT."""
from collections import Counter
from common import *

# weekdays missing from the data file (given; checked below)
HOLES = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in (("2024-08-26", "2024-08-31"), ("2024-12-16", "2025-01-11"), ("2025-06-23", "2025-06-27"))]
spans = lambda a, b: any(pd.Timestamp(a) < h1 and pd.Timestamp(b) >= h0 for h0, h1 in HOLES)


def main(period):
    X = Env(period); p = P.PERIODS[period]
    T = HERE / "tables"
    days = np.unique(X.ny.normalize()); wd = pd.bdate_range(p["lo"], pd.Timestamp(p["hi"]) - pd.Timedelta("1D"))
    missing = wd.difference(pd.DatetimeIndex(days))
    print(period, "data", X.t[0], "..", X.t[-1], "weekdays per half", X.days, "missing weekdays in window", len(missing), flush=True)
    rows, per, qrows, fun = [], [], [], []
    for name, rule, e, row in LISTS:
        F = Counter(); sigs = signals(X, e)
        tr, draws = take(X, rule, e, row, sigs, F)
        pips = np.array([u["pips"] for u in tr]); yr = np.array([u["year"] for u in tr]); band = np.array([u["band"] for u in tr])
        when = pd.DatetimeIndex(X.t[[u["i"] for u in tr]])
        jst = (when + zs.JST).normalize(); nye = X.ny[[u["i"] for u in tr]].normalize(); nyx = X.ny[[u["j"] for u in tr]].normalize()
        for b in zs.BANDS + ("all",):
            bm = (band == b) if b != "all" else np.ones(len(tr), bool)
            for nm, pm, nd in (("1+2", yr > 0, sum(X.days)), ("1", yr == 1, X.days[0]), ("2", yr == 2, X.days[1])):
                mm = bm & pm; v = pips[mm]
                r = dict(list=name, band=b, period=nm, **zs.stats(v, nd, draws[:, mm].sum(axis=1)))
                if len(v):
                    r["median"] = round(float(np.median(v)), 1); r["weekdays"] = nd
                    for tag, d in (("jst_entry_day", jst), ("ny_entry_day", nye), ("ny_exit_day", nyx)):
                        s = pd.Series(v, index=d[mm]).groupby(level=0).sum()
                        r[f"best_{tag}"] = str(s.idxmax().date()); r[f"best_{tag}_pips"] = round(float(s.max()), 1)
                        r[f"net_without_best_{tag}"] = round(float(v.sum() - s.max()), 1)
                rows.append(r)
            for q in pd.period_range(p["lo"], pd.Timestamp(p["hi"]) - pd.Timedelta("1D"), freq="Q"):
                mm = bm & np.asarray(when.to_period("Q") == q); v = pips[mm]
                qrows.append(dict(list=name, band=b, quarter=str(q), trades=len(v), wins=int((v > 0).sum()), losses=int((v <= 0).sum()), net_pips=round(float(v.sum()), 1)))
        fun.append(dict(list=name, signals=len(sigs), **{k: F[k] for k in ("beyond stop at entry", "no wave", "against", "outside") + zs.BANDS},
                        **{"blocked " + b: F["blocked " + b] for b in zs.BANDS}, trades=len(tr)))
        for u in tr:
            ti, tj = pd.Timestamp(X.t[u["i"]]), pd.Timestamp(X.t[u["j"]])
            w = u["wave"]; s = u["sig"]
            per.append(dict(list=name, rule=rule, entry_type=e, year=u["year"], entry_jst=str(ti + zs.JST), exit_jst=str(tj + zs.JST), side=u["side"], band=u["band"], pct=round(u["pct"], 2),
                            pips=round(float(u["pips"]), 3), how=u["how"], i=u["i"], j=u["j"], signal_bar=s["i"], i1=s["i1"], i2=s["i2"], nd=round(float(u["nd"]), 2),
                            stopd=round(float(u["stopd"]), 2), wave_start_utc=str(w["s_time"])[:16], trade_spans_hole=spans(ti, tj),
                            shape_spans_hole=spans(X.m["start"][s["i1"]], ti), wave_spans_hole=spans(w["s_time"], ti)))
        print(name, "trades", len(tr), "net", round(pips.sum()), flush=True)
    pd.DataFrame(rows).to_csv(T / f"{period}_rows.csv", index=False)
    pd.DataFrame(per).to_csv(T / f"{period}_trades.csv", index=False)
    pd.DataFrame(qrows).to_csv(T / f"{period}_quarters.csv", index=False)
    pd.DataFrame(fun).to_csv(T / f"{period}_funnel.csv", index=False)
    pd.Series(missing.strftime("%Y-%m-%d"), dtype=str).to_csv(T / f"{period}_missing_weekdays.csv", index=False, header=False)


if __name__ == "__main__":
    main(sys.argv[1])
