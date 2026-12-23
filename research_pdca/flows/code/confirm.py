"""PREREG.md: one run of C1 and C2 on EURJPY 2015-21 with engine.py unchanged (only data folder, window, holidays swapped)."""
import glob as _glob
import math

import numpy as np
import pandas as pd

import engine as E
import report as R

DONE = E.OUT / "confirm.txt"
TRADES = E.OUT / "confirm_trades.csv.gz"
HOL1521 = """2015 01-01 01-12 02-11 04-29 05-04 05-05 05-06 07-20 09-21 09-22 09-23 10-12 11-03 11-23 12-23
2016 01-01 01-11 02-11 03-21 04-29 05-03 05-04 05-05 07-18 08-11 09-19 09-22 10-10 11-03 11-23 12-23
2017 01-02 01-09 03-20 05-03 05-04 05-05 07-17 08-11 09-18 10-09 11-03 11-23
2018 01-01 01-08 02-12 03-21 04-30 05-03 05-04 07-16 09-17 09-24 10-08 11-23 12-24
2019 01-01 01-14 02-11 03-21 04-29 04-30 05-01 05-02 05-03 05-06 07-15 08-12 09-16 09-23 10-14 10-22 11-04
2020 01-01 01-13 02-11 02-24 03-20 04-29 05-04 05-05 05-06 07-23 07-24 08-10 09-21 09-22 11-03 11-23
2021 01-01 01-11 02-11 02-23 04-29 05-03 05-04 05-05 07-22 07-23 08-09 09-20 09-23 11-03 11-23"""


def trade_all():
    """Same calls as engine.tokyo() for EURJPY, T05 -> C1 and T01 -> C2 (T09 is not registered)."""
    b = E.Book(E.Px("EURJPY"))
    notw = [d for d in E.WEEK if d not in E.CALW]
    for test, st, days in (("C1", "test", E.ME_T), ("C1", "control", E.ORD), ("C1", "control2", E.CALH - E.ME_T),
                           ("C2", "test", E.CALW), ("C2", "control", notw)):
        b.window(test, st, sorted(days), E.TK, "09:55", "11:55", -1)
    t = pd.DataFrame(b.rows, columns=["test", "set", "day", "pair", "tmin", "pnl", "exit", "spread"])
    return t, b


def switch_to_old():
    real_glob, real_range = _glob.glob, pd.period_range
    E.glob = type("G", (), {"glob": staticmethod(lambda p: real_glob(p.replace("/fxcm_m1/", "/fxcm_m1_old/")))})
    E.START, E.END = pd.Timestamp("2015-01-05"), pd.Timestamp("2021-12-31")
    E.HOLS = {pd.Timestamp(f"{l.split()[0]}-{d}") for l in HOL1521.splitlines() for d in l.split()[1:]}
    pd.period_range = lambda a, b, freq: real_range("2015-01", "2021-12", freq=freq)
    E.CALW, E.CALH, E.ME_T, E.ME_L = E.calendars()
    pd.period_range = real_range
    E.DAYS = list(pd.date_range(E.START, E.END, freq="D"))
    E.WEEK = [d for d in E.DAYS if d.weekday() < 5]
    E.TBDS = [d for d in E.WEEK if E.tbd(d)]
    E.ORD = [d for d in E.TBDS if d not in E.CALH]
    n = (len(E.CALW), len(E.ME_T), len(E.CALH - E.ME_T), len(E.ORD))
    assert n == (538, 84, 446, 1180), n


def line(name, x):
    s = R.stats(x)
    e = R.ev(x)
    p = R.betai((len(e) - 1) / 2, .5, (len(e) - 1) / (len(e) - 1 + s["t"] ** 2))
    years = x.groupby(x.day.dt.year).pnl.agg(["size", "sum", "mean", lambda v: 100 * (v > 0).mean()])
    out = [f"== {name}",
           "n=%d events=%d win=%.1f BE=%.1f mean=%+.2f median=%+.2f avg_win=%.2f avg_loss=%.2f t=%.2f p=%.2g" % (
               s["n"], s["events"], s["win"], s["BE"], s["mean"], s["median"], s["avg_win"], s["avg_loss"], s["t"], p),
           "worst=%.1f worst5pct=%.1f maxDD=%.1f lose_run=%d total=%.1f stopped=%.1f%% spread_med=%.2f p90=%.2f" % (
               s["worst"], s["worst5pct_mean"], s["maxDD"], s["lose_run"], s["total"], s["sh_stop"], s["spread_med"], s["spread_p90"]),
           "cost0.8 mean=%+.2f win=%.1f BE=%.1f | cost1.5 mean=%+.2f win=%.1f BE=%.1f" % (
               s["mean_c08"], s["win_c08"], s["BE_c08"], s["mean_c15"], s["win_c15"], s["BE_c15"]),
           "years(n,total,mean,win) " + " ".join(f"{y}:{int(r.iloc[0])},{r.iloc[1]:+.1f},{r.iloc[2]:+.2f},{r.iloc[3]:.0f}" for y, r in years.iterrows())]
    return "\n".join(out), s, p, int((years["sum"] > 0).sum())


def main():
    if DONE.exists() or TRADES.exists():
        raise SystemExit("REFUSED: confirm output exists; the run is one-shot")
    d, _ = trade_all()
    for t, n, m in (("C1", 54, 18.52), ("C2", 348, 4.57)):
        x = d[(d.test == t) & (d["set"] == "test")]
        assert len(x) == n and abs(x.pnl.mean() - m) < .006, (t, len(x), x.pnl.mean())
        print(f"reproduced 2022-26 {t}: n={len(x)} mean={x.pnl.mean():+.2f}", flush=True)
    switch_to_old()
    t, b = trade_all()
    with open(DONE, "x") as f:
        t.to_csv(TRADES, index=False)
        out = [f"bars {np.datetime64(int(b.px.t[0]), 'm')} .. {np.datetime64(int(b.px.t[-1]), 'm')}; calendar counts CAL_W 538 ME_T 84 G_X 446 ORD_T 1180"]
        res = {}
        for test in ("C1", "C2"):
            sets = {s: t[(t.test == test) & (t["set"] == s)] for s in ("test", "control", "control2", "twin")}
            for s, x in sets.items():
                if len(x):
                    txt, st, p, pos = line(f"{test} {s} (dropped {b.drop.get((test, s), 0)})", x)
                    out.append(txt)
                    if s == "test":
                        res[test] = (x, st, p, pos, sets)
        a = res["C2"][0]
        out.append(line("C2 without ME_T days (diagnostic)", a[~a.day.isin(E.ME_T)])[0])
        small = min(res, key=lambda k: res[k][2])
        for test, (x, s, p, pos, sets) in res.items():
            if test == small:
                holm = s["t"] > 0 and p <= .025
            else:
                holm = res[small][2] <= .025 and res[small][1]["t"] > 0 and s["t"] > 2.0 and p <= .05
            diffs = {c: R.diff(x, sets[c]) for c in ("control", "control2") if len(sets[c])}
            need = 60 if test == "C1" else 400
            cond = [("1 mean>0 at 0.3 and 0.8", s["mean"] > 0 and s["mean_c08"] > 0),
                    ("2 t positive, Holm-2", holm),
                    ("3 above control(s)", all(v[0] > 0 for v in diffs.values())),
                    (f"4 positive years >=5/7 (got {pos})", pos >= 5),
                    ("5 win above break-even", s["win"] > s["BE"]),
                    ("6 avg_loss <= 1.3 avg_win", s["avg_loss"] <= 1.3 * s["avg_win"]),
                    (f"7 n>={need} (got {s['n']})", s["n"] >= need)]
            verdict = "INCONCLUSIVE" if s["n"] < need else "PASS" if all(v for _, v in cond) else "FAIL"
            out.append(f"== {test} VERDICT {verdict}; 70% win goal reached: {s['win'] >= 70}")
            out += [f"  {k}: {'pass' if v else 'FAIL'}" for k, v in cond]
            out += [f"  minus {c}: {v[0]:+.2f} pips, Welch t={v[1]:.2f}" for c, v in diffs.items()]
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
