"""Stage 2: tables from out/run_<TF>.pkl.  Grid fixed before any result was seen.  `python analyze.py H1 M15`."""
import pickle
import sys

import numpy as np
import pandas as pd

import wm
from wm import PAIRS, TFS

SPANS = {"all": ("2022-07-01", "2027-01-01"), "2022-23": ("2022-07-01", "2024-01-01"),
         "2024-25H1": ("2024-01-01", "2025-07-01"), "2025H2-end": ("2025-07-01", "2027-01-01")}
SPANS = {k: tuple(np.datetime64(x, "ns") for x in v) for k, v in SPANS.items()}
BUCKETS = [("maj", 0.5), (">=60", 0.6), (">=65", 0.65), (">=70", 0.7)]
NB = 2000
M0, NM = np.datetime64("2022-01", "M"), 60
W_BOOT = np.random.default_rng(wm.SEED).multinomial(NM, np.ones(NM) / NM, size=NB).astype(float)


def mon(ts):
    return (ts.astype("datetime64[M]") - M0).astype(int)


def boot(month, num, den=None):
    """ratio sum(num)/sum(den) with a month-block bootstrap, joint across pairs.  Only months that occur are drawn."""
    den = np.ones(len(num)) if den is None else den.astype(float)
    if den.sum() == 0:
        return np.nan, np.nan, np.nan
    a = np.bincount(month, num.astype(float), NM)
    b = np.bincount(month, den, NM)
    use = np.flatnonzero(np.bincount(month, minlength=NM))
    rng = np.random.default_rng(wm.SEED)
    w = rng.multinomial(len(use), np.ones(len(use)) / len(use), size=NB)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (w @ a[use]) / (w @ b[use])
    return num.sum() / den.sum(), *np.nanpercentile(r, [2.5, 97.5])


def pct(x, d=1):
    return "-" if not np.isfinite(x) else f"{100 * x:.{d}f}"


def ci(t, scale=100, d=1):
    if not np.isfinite(t[0]):
        return "-"
    return f"{scale * t[0]:.{d}f} [{scale * t[1]:.{d}f},{scale * t[2]:.{d}f}]"


def md(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def queries(res, tf, var, hi, h):
    """One flat frame of all grid and ORB queries of every pair."""
    parts = []
    for p, pair in enumerate(PAIRS):
        r, b = res["q"][var, pair], res["bars"][pair]
        t = r["t"]
        ok = t + h < len(b["c"])
        t = t[ok]
        c = b["c"]
        z = res["q"]["z", pair][ok]
        parts.append(pd.DataFrame({
            "pair": p, "t": t, "ts": b["ts"][t], "grid": r["grid"][ok], "n": r["n"][ok],
            "up": r["up"][ok, hi], "dn": r["dn"][ok, hi], "bull": r["bull"][ok, hi], "bear": r["bear"][ok, hi],
            "rup": r["rup"][ok, hi], "rdn": r["rdn"][ok, hi], "nbf": r["mfa"][ok, hi],
            "avg": r["avg"][ok], "top": r["top"][ok], "epi": r["episodes"][ok],
            "act": (c[t + h] - c[t]) / b["atr"][t], "mom": np.sign(c[t] - c[t - 60]), "mr": -np.sign(z[:, -1])}))
    q = pd.concat(parts, ignore_index=True)
    q = q[(q.n >= 20) & np.isfinite(q.act)].reset_index(drop=True)
    q["dir"] = np.sign(q.up - q.dn)
    q["side1"] = np.maximum(q.up, q.dn)
    q["m"] = mon(q.ts.values)
    return q


def hit(q, d):
    """hit rate of direction d (array) on frame q; ties and no-direction excluded."""
    ok = (d != 0) & (q.act.values != 0)
    return boot(q.m.values[ok], (np.sign(q.act.values) == d)[ok]), int(ok.sum())


def prediction(res, tf, out):
    main, spans, pairs, calib, simil, extra, meta = [], [], [], [], [], [], []
    for var in "AB":
        for hi, h in enumerate(TFS[tf]["hor"]):
            q = queries(res, tf, var, hi, h)
            q = q[q.grid].reset_index(drop=True)
            key = [tf, var, h]
            rd = np.sign(q.rup - q.rdn)
            rs = np.maximum(q.rup, q.rdn)
            meta.append(key + [len(q), pct((q.act > 0).mean()), f"{q.avg.median():.3f}", f"{q.top.median():.3f}",
                               f"{(q.top >= 0.85).mean():.2f}", f"{q.epi.median():.0f}", pct((q.n < 30).mean(), 2)])
            for name, th in BUCKETS:
                m = (q.side1 >= th - 1e-9) & (q.dir != 0)
                s = q[m]
                (hb, n) = hit(s, s.dir.values)
                fwd = boot(s.m.values, (s.act * s.dir).values)
                mo, _ = hit(s, s.mom.values)
                mr, _ = hit(s, s.mr.values)
                sr = q[(rs >= th - 1e-9) & (rd != 0)]
                hr, nr = hit(sr, np.sign(sr.rup - sr.rdn).values)
                ok = (s.act != 0) & (s.mom != 0)
                diff = boot(s.m.values[ok], ((np.sign(s.act) == s.dir).astype(float) - (np.sign(s.act) == s.mom))[ok].values)
                main.append(key + [name, n, pct(m.mean()), ci(hb), ci(fwd, 1, 3), pct(mo[0]), pct(mr[0]),
                                   f"{pct(hr[0])} (n={nr})", ci(diff)])
                if name in ("maj", ">=65"):
                    spans.append(key + [name] + [(lambda a: f"{ci(a[0])} n={a[1]}")(hit(x, x.dir.values)) for x in
                                 [s[(s.ts >= lo) & (s.ts < up)] for k, (lo, up) in SPANS.items() if k != "all"]])
                    pairs.append(key + [name] + [(lambda a: f"{pct(a[0][0])} ({a[1]})")(hit(x, x.dir.values))
                                                 for x in [s[s.pair == p] for p in range(5)]])
            edges = [0, .3, .35, .4, .45, .5, .55, .6, .65, .7, 1.0001]
            row = []
            for lo, up in zip(edges[:-1], edges[1:]):
                x = q[(q.up >= lo - 1e-9) & (q.up < up - 1e-9) & (q.act != 0)]
                row.append(f"{pct((x.act > 0).mean())} ({len(x)})" if len(x) else "-")
            calib.append(key + row)
            # similarity: quintiles of the mean composite score of the 30 neighbours
            qu = pd.qcut(q.avg, 5, labels=False)
            for name, th in (("maj", 0.5), (">=60", 0.6)):
                row = []
                for k in range(5):
                    s = q[(qu == k) & (q.side1 >= th - 1e-9) & (q.dir != 0)]
                    a, n = hit(s, s.dir.values)
                    row.append(f"{ci(a)} n={n}")
                simil.append(key + [name] + row)
            s = q[q.dir != 0]
            r4 = [(lambda a: f"{ci(a[0])} n={a[1]}")(hit(x, x.dir.values)) for x in (s[s.top >= 0.85], s[s.top < 0.85])]
            lab = np.where((q.bull >= 0.6 - 1e-9) & (q.bull > q.bear), 1,
                           np.where((q.bear >= 0.6 - 1e-9) & (q.bear > q.bull), -1, 0))
            conf = np.where(lab > 0, q.bull, q.bear) * q.avg
            app = [(lambda a: f"{ci(a[0])} n={a[1]}")(hit(q[m], lab[m])) for m in
                   (lab != 0, (lab != 0) & (conf >= 0.5), (lab != 0) & (conf < 0.5))]
            extra.append(key + [pct((lab != 0).mean())] + app + r4)
    out.append(f"\n## {tf} prediction: context\n" + md(["tf", "lib", "h", "queries", "went up %", "median mean-score",
               "median top-1 score", "share top-1>=0.85", "median distinct episodes of 30", "% queries with <30 neighbours"], meta))
    out.append(f"\n## {tf} prediction: hit rate by one-sidedness (pooled; % [95% month-block])\n" + md(
        ["tf", "lib", "h", "bucket", "n", "% of queries", "neighbour bias hit", "mean fwd ATR in bias dir", "momentum hit (same q)",
         "mean-rev hit (same q)", "random neighbours (own bucket)", "bias minus momentum, pts"], main))
    out.append(f"\n## {tf} prediction by span\n" + md(["tf", "lib", "h", "bucket", "2022-07..23", "2024-25H1", "2025H2-end"], spans))
    out.append(f"\n## {tf} prediction by pair, hit % (n)\n" + md(["tf", "lib", "h", "bucket"] + PAIRS, pairs))
    out.append(f"\n## {tf} calibration: actual up % (n) by neighbours' up share\n" + md(
        ["tf", "lib", "h", "<30", "30-35", "35-40", "40-45", "45-50", "50-55", "55-60", "60-65", "65-70", ">=70"], calib))
    out.append(f"\n## {tf} similarity quintiles of mean score (Q1 least similar .. Q5 most similar), hit %\n" + md(
        ["tf", "lib", "h", "bucket", "Q1", "Q2", "Q3", "Q4", "Q5"], simil))
    out.append(f"\n## {tf} earlier app's own label (BUY/SELL at share>=0.6, +-0.05% neutral band), R3 and R4\n" + md(
        ["tf", "lib", "h", "% labelled", "label hit", "R3 conf>=0.5", "R3 conf<0.5", "R4 top>=0.85", "R4 top<0.85"], extra))


def trading(res, tf, out, full):
    pooled, perpair, spanrows = [], [], []
    for var in "AB":
        for hi, h in enumerate(TFS[tf]["hor"]):
            q = queries(res, tf, var, hi, h)
            # queries() drops rows without an outcome, which never have a tradable R either
            q = q[q.grid]
            pools = {}
            for p, pair in enumerate(PAIRS):
                R = res["trade"][pair][0][hi]
                ts = res["bars"][pair]["ts"]
                m = mon(ts)
                for si in range(2):
                    ok = np.flatnonzero(np.isfinite(R[si]) & (ts >= SPANS["all"][0]))
                    for k in np.unique(m[ok]):
                        pools[p, k, si] = R[si, ok[m[ok] == k]]
            for th in (0.6, 0.65, 0.7):
                rows = []
                for p, pair in enumerate(PAIRS):
                    R, ex = res["trade"][pair]
                    ts = res["bars"][pair]["ts"]
                    s = q[(q.pair == p) & (q.side1 >= th - 1e-9) & (q.dir != 0)]
                    free = np.datetime64("2000-01-01", "ns")
                    for t, d in zip(s.t.values, s.dir.values):
                        si = 0 if d > 0 else 1
                        close = ts[t] + TFS[tf]["dur"]
                        if close < free or not np.isfinite(R[hi, si, t]):
                            continue
                        free = ex[hi, si, t]
                        rows.append((p, si, ts[t], free, R[hi, si, t]))
                T = pd.DataFrame(rows, columns=["pair", "si", "ts", "exit", "R"])
                T["m"] = mon(T.ts.values)
                rng = np.random.default_rng(wm.SEED)
                draws = np.empty((1000, len(T)))
                for (p, k, si), g in T.groupby(["pair", "m", "si"]):
                    pool = pools[p, k, si]
                    draws[:, g.index] = pool[rng.integers(0, len(pool), (1000, len(g)))]
                for unit in ["pooled"] + PAIRS:
                    for span, (lo, up) in SPANS.items():
                        mask = ((T.ts >= lo) & (T.ts < up)).values
                        if unit != "pooled":
                            mask = mask & (T.pair == PAIRS.index(unit)).values
                        x = T[mask].sort_values("exit")
                        n = len(x)
                        months = (min(up, res["bars"]["EURUSD"]["ts"][-1]) - lo) / np.timedelta64(1, "D") / 30.44
                        if n == 0:
                            rec = dict(tf=tf, lib=var, h=h, thr=th, unit=unit, span=span, n=0)
                        else:
                            r = x.R.values
                            w = (r > 0).mean()
                            z = 1.96
                            c = (w + z * z / 2 / n) / (1 + z * z / n)
                            e = z * np.sqrt(w * (1 - w) / n + z * z / 4 / n / n) / (1 + z * z / n)
                            win, loss = r[r > 0].mean() if w > 0 else 0, r[r <= 0].mean() if w < 1 else 0
                            eq = np.r_[0, np.cumsum(r)]
                            mr = boot(x.m.values, r)
                            rm = draws[:, np.flatnonzero(mask)].mean(1)
                            rec = dict(tf=tf, lib=var, h=h, thr=th, unit=unit, span=span, n=n, per_month=n / months,
                                       win=w, win_lo=c - e, win_hi=c + e, breakeven=-loss / (win - loss),
                                       meanR=mr[0], R_lo=mr[1], R_hi=mr[2], rand_pct=100 * (rm < r.mean()).mean(),
                                       rand_meanR=rm.mean(), maxDD=(np.maximum.accumulate(eq) - eq).max(), totalR=r.sum())
                        full.append(rec)
    F = pd.DataFrame([r for r in full if r["tf"] == tf])

    def row(r):
        if r.n == 0:
            return [r.lib, r.h, r.thr, r.span, 0] + ["-"] * 6
        return [r.lib, r.h, r.thr, r.span, r.n, f"{r.per_month:.1f}", f"{pct(r.win)} [{pct(r.win_lo)},{pct(r.win_hi)}]",
                pct(r.breakeven), f"{r.meanR:+.3f} [{r.R_lo:+.3f},{r.R_hi:+.3f}]", f"{r.rand_pct:.0f}", f"{r.maxDD:.0f}"]
    out.append(f"\n## {tf} trading, pooled 5 pairs (1.5 ATR stop/target, real bid/ask, +0.3 pip)\n" + md(
        ["lib", "h", "thr", "span", "n", "trades/month", "win % [95]", "break-even %", "mean R [month boot]", "random-entry pctile", "maxDD R"],
        [row(r) for r in F[F.unit == "pooled"].itertuples()]))
    pp = []
    for (var, h, th), g in F[F.unit != "pooled"].groupby(["lib", "h", "thr"], sort=False):
        cells = []
        for pair in PAIRS:
            a = g[(g.unit == pair) & (g.span == "all")].iloc[0]
            cells.append(f"{a.meanR:+.3f} ({a.n}, p{a.rand_pct:.0f})" if a.n else "-")
        pos = [int((g[(g.span == s) & (g.n > 0)].meanR > 0).sum()) for s in SPANS]
        pp.append([var, h, th] + cells + ["/".join(map(str, pos))])
    out.append(f"\n## {tf} trading per pair, all span: mean R (n, random pctile)\n" + md(
        ["lib", "h", "thr"] + PAIRS + ["pairs with mean R>0: all/22-23/24-25H1/25H2-"], pp))


def orb(res, tf, out):
    rows, app = [], []
    for var in "AB":
        for hi, h in enumerate(TFS[tf]["hor"]):
            q = queries(res, tf, var, hi, h)
            T = []
            for p, pair in enumerate(PAIRS):
                d = pd.read_csv(wm.ROOT / "research_pdca" / "out" / "xpair" / f"trades_{pair}_ORB_original.csv",
                                parse_dates=["signal_close"])
                ts = res["bars"][pair]["ts"]
                d["t"] = np.searchsorted(ts, d.signal_close.values.astype("datetime64[ns]")) - 1
                # outcome-independent join: take the query even if its own h-bar outcome is missing
                r = res["q"][var, pair]
                j = pd.DataFrame({"t": r["t"], "n": r["n"], "up": r["up"][:, hi], "dn": r["dn"][:, hi], "bull": r["bull"][:, hi],
                                  "bear": r["bear"][:, hi], "avg": r["avg"], "top": r["top"]})
                d = d.merge(j[j.n >= 20], on="t", how="inner")
                d["pair"] = p
                T.append(d)
            T = pd.concat(T, ignore_index=True)
            T["m"] = mon(T.signal_close.values.astype("datetime64[ns]"))
            for name, th in (("maj", 0.5), (">=60", 0.6)):
                bias = np.where((T.up >= th - 1e-9) & (T.up > T.dn), 1, np.where((T.dn >= th - 1e-9) & (T.dn > T.up), -1, 0))
                ag, dg = bias == T.side.values, bias == -T.side.values
                cells, diffs = [], []
                for p in range(5):
                    a, b = T.R[ag & (T.pair == p)], T.R[dg & (T.pair == p)]
                    diffs.append(a.mean() - b.mean())
                    cells.append(f"{a.mean():+.3f}({len(a)}) / {b.mean():+.3f}({len(b)})")
                use = np.flatnonzero(np.bincount(T.m, minlength=NM))
                w = np.random.default_rng(wm.SEED).multinomial(len(use), np.ones(len(use)) / len(use), size=NB)
                sums = [np.bincount(T.m, x, NM)[use] for x in (T.R * ag, ag * 1.0, T.R * dg, dg * 1.0)]
                with np.errstate(invalid="ignore", divide="ignore"):
                    s = [w @ x for x in sums]
                    bd = s[0] / s[1] - s[2] / s[3]
                lo, up = np.nanpercentile(bd, [2.5, 97.5])
                spans = []
                for k, (a0, a1) in SPANS.items():
                    if k != "all":
                        m = (T.signal_close >= a0) & (T.signal_close < a1)
                        spans.append(f"{T.R[ag & m].mean() - T.R[dg & m].mean():+.3f}")
                pos, neg = sum(x > 0 for x in diffs), sum(x < 0 for x in diffs)
                rows.append([tf, var, h, name, len(T)] + cells + [
                    f"{T.R[ag].mean():+.3f}({ag.sum()}) / {T.R[dg].mean():+.3f}({dg.sum()})",
                    f"{T.R[ag].mean() - T.R[dg].mean():+.3f} [{lo:+.3f},{up:+.3f}]", "/".join(spans), f"{pos}+ {neg}-",
                    "yes(agree better)" if pos >= 4 else ("yes(reverse)" if neg >= 4 else "no")])
            if h == max(TFS[tf]["hor"]) or h == 24:
                lab = np.where((T.bull >= 0.6 - 1e-9) & (T.bull > T.bear), 1,
                               np.where((T.bear >= 0.6 - 1e-9) & (T.bear > T.bull), -1, 0))
                conf = np.where(lab > 0, T.bull, T.bear) * T.avg * (lab != 0)
                groups = [lab == 0, lab == T.side, lab == -T.side, conf >= 0.5, (conf >= 0.5) & (lab == T.side),
                          (conf >= 0.5) & (lab == -T.side), T.top >= 0.85, T.top < 0.85]
                app.append([tf, var, h] + [f"{T.R[g].mean():+.3f}({g.sum()})" if g.sum() else "-" for g in groups])
    out.append(f"\n## {tf} ORB x shape bias at the signal bar: mean R agree(n) / disagree(n)\n" + md(
        ["tf", "lib", "h", "bias def", "ORB trades"] + PAIRS + ["pooled agree / disagree", "pooled diff [95]",
         "diff by span 22-23/24-25H1/25H2-", "pairs diff sign", ">=4 of 5?"], rows))
    out.append(f"\n## {tf} ORB split by the earlier app's label (R7, R3, R4): mean R (n)\n" + md(
        ["tf", "lib", "h", "R7 wf=HOLD", "R7 concur", "R7 disagree", "R3 conf>=0.5", "R3 conf>=0.5 concur",
         "R3 conf>=0.5 disagree", "R4 top>=0.85", "R4 top<0.85"], app))


if __name__ == "__main__":
    full = []
    for tf in sys.argv[1:]:
        with open(wm.OUT / f"run_{tf}.pkl", "rb") as f:
            res = pickle.load(f)
        out = [f"# {tf}", f"search {res['t_search']:.0f}s, total {res['t_total']:.0f}s; library size (min, median, max) per query: "
               + "; ".join(f"{v}/{p} {res['libsize'][v, p]}" for v in "AB" for p in PAIRS[:1])]
        prediction(res, tf, out)
        trading(res, tf, out, full)
        orb(res, tf, out)
        (wm.OUT / f"tables_{tf}.md").write_text("\n".join(out) + "\n")
        print(tf, "written", flush=True)
    pd.DataFrame(full).to_csv(wm.OUT / f"trading_all_cells_{'_'.join(sys.argv[1:])}.csv", index=False)
