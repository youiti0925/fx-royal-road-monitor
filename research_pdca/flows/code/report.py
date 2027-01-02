"""Statistics, controls, multiplicity and gate from out/trades.csv.gz."""
import math
from pathlib import Path

import numpy as np
import pandas as pd

from engine import CALH, CALW, HOLS, ME_T, START, END

OUT = Path(__file__).resolve().parents[1] / "out"
SPANS = [("TRAIN", "2022-01-01", "2024-01-01"), ("TEST", "2024-01-01", "2025-07-01"), ("LATE", "2025-07-01", "2027-01-01")]
YEARS = (END - START).days / 365.25


def betai(a, b, x):
    if x <= 0 or x >= 1:
        return float(x >= 1)
    if x > (a + 1) / (a + b + 2):
        return 1 - betai(b, a, 1 - x)
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)) / a
    f, c, d = 1.0, 1.0, 0.0
    for i in range(400):
        m = i // 2
        num = 1 if i == 0 else (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)) if i % 2 == 0
                                else -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1)))
        d = 1 + num * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + num / (c if abs(c) > 1e-30 else 1e-30)
        f *= c * d
        if abs(1 - c * d) < 1e-10:
            break
    return front * (f - 1)


def ev(x):
    return x.groupby("day").pnl.mean()


def tstat(e):
    return e.mean() / (e.std() / len(e) ** .5) if len(e) > 1 and e.std() > 0 else np.nan


def stats(x):
    n = len(x)
    if not n:
        return {"n": 0, "events": 0}
    x = x.sort_values(["tmin", "pair"])
    p = x.pnl.to_numpy()
    w = p[p > 0].mean() if (p > 0).any() else 0.0
    l = -p[p <= 0].mean() if (p <= 0).any() else 0.0
    cum = np.cumsum(p)
    run = best = 0
    for v in p:
        run = run + 1 if v <= 0 else 0
        best = max(best, run)
    e = ev(x)
    r = {"n": n, "events": len(e), "per_year": n / YEARS, "per_month": n / (YEARS * 12),
         "win": 100 * (p > 0).mean(), "BE": 100 * l / (l + w) if l + w else np.nan, "mean": p.mean(),
         "median": np.median(p), "avg_win": w, "avg_loss": l, "t": tstat(e), "worst": p.min(),
         "worst5pct_mean": np.sort(p)[:max(1, math.ceil(.05 * n))].mean(),
         "maxDD": (np.maximum(np.maximum.accumulate(cum), 0) - cum).max(), "lose_run": best, "total": p.sum(),
         "mean_c08": p.mean() - .5, "mean_c15": p.mean() - 1.2}
    for c, extra in (("c08", .5), ("c15", 1.2)):
        q = p - extra
        ww = q[q > 0].mean() if (q > 0).any() else 0.0
        ll = -q[q <= 0].mean() if (q <= 0).any() else 0.0
        r["win_" + c], r["BE_" + c] = 100 * (q > 0).mean(), 100 * ll / (ll + ww)
    for k in ("target", "stop", "time"):
        r["sh_" + k] = 100 * (x["exit"] == k).mean()
    y = x.groupby(x.day.dt.year).pnl.sum()
    for yr in range(2022, 2027):
        r[f"y{yr}"] = y.get(yr, 0.0)
    r["spread_med"], r["spread_p90"] = x.spread.median(), x.spread.quantile(.9)
    r["near_target"] = bool(l > 1.3 * w)
    return r


def diff(a, b):
    if not len(a) or not len(b):
        return np.nan, np.nan
    x, y = ev(a), ev(b)
    return a.pnl.mean() - b.pnl.mean(), (x.mean() - y.mean()) / math.sqrt(x.var() / len(x) + y.var() / len(y))


def main():
    assert len(CALH) == 379 and len(ME_T) == 59, (len(CALH), len(ME_T))
    t = pd.read_csv(OUT / "trades.csv.gz", parse_dates=["day"])
    cnt = pd.read_csv(OUT / "counts.csv")
    tests = [f"T{i:02d}" for i in range(1, 23)]
    get = lambda T, s: t[(t.test == T) & (t.set == s)]
    rows, summ = [], []
    for T in tests:
        main_ = get(T, "test")
        sets = {s: get(T, s) for s in ("test", "twin", "control", "control2", "removed")}
        if T in ("T18", "T19"):
            h = main_.day.isin(HOLS)
            sets["test_JPholMon"], sets["test_nonhol"] = main_[h], main_[~h]
        for s, x in sets.items():
            if s != "test" and not len(x):
                continue
            for nm, a, b in [("ALL", "2000", "2100")] + SPANS:
                r = {"test": T, "set": s, "span": nm} | stats(x[(x.day >= a) & (x.day < b)])
                c = cnt[(cnt.test == T) & (cnt.set == s)]
                if nm == "ALL":
                    r |= {k: int(v) for k, v in zip(c.what, c["count"])}
                rows.append(r)
        m = stats(main_)
        e = ev(main_)
        n = len(e)
        p = betai((n - 1) / 2, .5, (n - 1) / (n - 1 + m["t"] ** 2)) if n > 1 and np.isfinite(m["t"]) else 1.0
        d, dt = diff(main_, sets["control"])
        g = main_.groupby("day").pnl.agg(["sum", "mean"])
        wo = min(main_[~main_.day.isin(g.nlargest(5, k).index)].pnl.mean() for k in ("sum", "mean"))
        sp = [main_[(main_.day >= a) & (main_.day < b)].pnl.mean() for _, a, b in SPANS]
        q = {"test": T, "n": m["n"], "events": n, "t": m["t"], "p": p, "mean": m["mean"], "diff_ctl": d, "diff_t": dt,
             "wo_best5": wo, "spans": sp}
        if T in ("T07", "T08", "T09"):
            q["diff_removed"], q["diff_removed_t"] = diff(main_, sets["removed"])
        if T in ("T03", "T05"):
            other = get("T04", "test") if T == "T03" else sets["control2"]
            q["diff_other"], q["diff_other_t"] = diff(main_, other)
        q["near"] = m["near_target"]
        summ.append(q)
    # Benjamini-Hochberg, q = 0.10
    ps = np.array([s["p"] for s in summ])
    order = np.argsort(ps)
    k = max([i + 1 for i, j in enumerate(order) if ps[j] <= .10 * (i + 1) / 22], default=0)
    passed = set(order[:k])
    for i, s in enumerate(summ):
        sp = s.pop("spans")
        g = [s["mean"] > 0 and s["mean"] - .5 > 0,
             s["t"] >= 2.0 and i in passed,
             sum(v > 0 for v in sp) >= 2 and sp[2] > 0,
             s["diff_ctl"] > 0 and (s["test"] not in ("T07", "T08", "T09") or s["diff_removed"] > 0),
             s["wo_best5"] > 0, s["events"] >= 40, not s["near"]]
        s["BH"] = i in passed
        s["gate_fail"] = " ".join(str(n + 1) for n, v in enumerate(g) if not v) or "PASS"
    s = pd.DataFrame(summ)
    d = pd.DataFrame(rows).merge(s[["test", "p", "BH", "diff_ctl", "diff_t", "wo_best5", "gate_fail"] +
                                   ["diff_removed", "diff_removed_t", "diff_other", "diff_other_t"]], on="test", how="left")
    d.to_csv(OUT / "discovery.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    f = lambda v: f"{v:.2f}"
    a = d[d.span == "ALL"]
    print(a[["test", "set", "n", "events", "per_month", "win", "BE", "mean", "median", "t", "worst", "maxDD", "lose_run", "mean_c08", "mean_c15", "near_target"]].to_string(index=False, float_format=f))
    print(a[["test", "set", "per_year", "avg_win", "avg_loss", "worst5pct_mean", "win_c08", "BE_c08", "win_c15", "BE_c15", "sh_target", "sh_stop", "sh_time", "spread_med", "spread_p90"]].to_string(index=False, float_format=f))
    print(a[["test", "set", "y2022", "y2023", "y2024", "y2025", "y2026", "total"]].to_string(index=False, float_format=lambda v: f"{v:.0f}"))
    for k_ in ("n", "win", "BE", "mean", "median", "t"):
        d[k_] = d[k_].astype(float)
    sp = d[d.span != "ALL"]
    for (T, s_), x in sp.groupby(["test", "set"], sort=False):
        print(T, s_, " | ".join("%s n=%d w=%.1f be=%.1f m=%+.2f med=%+.1f t=%+.2f" % (r.span, r.n, r.win, r.BE, r["mean"], r["median"], r.t) if r.n else f"{r.span} n=0" for _, r in x.iterrows()))
    print(s.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print(cnt.sort_values(["test", "set"]).to_string(index=False))


if __name__ == "__main__":
    main()
