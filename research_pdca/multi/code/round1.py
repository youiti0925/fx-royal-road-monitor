"""Round 1: re-measure R2-O1 / R1-O2 alone, then M-O1, M-O2, M-S1, M-S2.  `python round1.py` (needs out/build_<PAIR>.pkl).

Every rule is a pure skip of an ORIGINAL trade (one ORB trade per day; one SWEEP event per level per day; overlaps
allowed), so each variant is a subset of the build_*.pkl trades and keeps its matched random draws.  The subsets for
the current ORB rules and for M-S2 are checked against a fresh methods.py + sim.py run; ADR20, the overnight move and
the break-bar percentile are recomputed here from their written definitions."""
import pickle

from mlib import *

H = pd.Timedelta(hours=1)
NBOOT = 10000
D = pd.Timedelta(days=1)


def prepare(pair):
    B = pickle.load(open(OUT / f"build_{pair}.pkl", "rb"))
    xlib.use_pair(pair)
    mkt = sim.Market()
    ctx = methods.Context(mkt)
    P = sim.PIP
    d1, h1, m1 = ctx.d1, ctx.h1, mkt.m1
    rng_d = (d1.h - d1.l) / P
    h1r = (h1.bh - h1.bl) / P
    res = {}
    for m in METHODS:
        tr = B[m, "trades"].copy()
        adr, night, pctl = [], [], []
        for t in tr.itertuples(index=False):
            day = mkt.day[int(mkt.entry_index(t.signal_close)[0])]
            prior = rng_d[rng_d.index < day].iloc[-20:]
            a = prior.mean() if len(prior) >= 15 else np.nan
            adr.append(a)
            date = t.signal_bar.normalize()
            j = m1.index.searchsorted(date + 7 * H)
            prev = d1[d1.index < day]
            mv = np.nan
            if j < len(m1) and m1.index[j] < date + D and len(prev) and day - prev.index[-1] <= 4 * D:
                mv = abs(m1.bo.iat[j] - prev.c.iat[-1]) / P
            night.append(mv / a)
            hist = h1r[(h1r.index >= t.signal_bar - 60 * D) & (h1r.index < t.signal_bar)].values
            pctl.append(features.pct(hist, h1r.at[t.signal_bar]))
        tr["x_adr"], tr["x_night"], tr["x_pctl"] = adr, night, pctl
        assert np.allclose(tr.x_pctl, tr.sig_range_pctl60, equal_nan=True), (pair, m, "pctl")
        assert np.allclose(tr.risk_pips / tr.x_adr, tr.stop_over_adr, equal_nan=True), (pair, m, "adr")
        res[m] = (tr, B[m, "draws"])
    # fresh-simulation checks
    for m, sig, mask in (
            ("ORB", methods.orb_signals(ctx, skip_monday=True, last_signal_hour=10), CUR_O(res["ORB"][0])),
            ("SWEEP", methods.sweep_signals(ctx, pdir_filter="with"), M_S2(res["SWEEP"][0])),
            ("SWEEP", methods.sweep_signals(ctx), np.ones(len(res["SWEEP"][0]), bool))):
        fresh = pd.concat([sim.simulate(mkt, [s for s in sig if a <= s["signal_close"] < b])[0]
                           for a, b in SPANS.values()], ignore_index=True)
        sub = res[m][0][mask]
        assert len(fresh) == len(sub) and (fresh.entry_time.values == sub.entry_time.values).all() \
            and np.allclose(fresh.R.values, sub.post_R.values), (pair, m, len(fresh), len(sub))
    print(pair, "checks ok", flush=True)
    return res


def A(x):
    return np.asarray(x, bool)


def ALL(t):
    return np.ones(len(t), bool)


def R2O1(t):
    return A(pd.DatetimeIndex(t.signal_bar).weekday != 0)


def R1O2(t):
    return A(pd.DatetimeIndex(t.signal_bar).hour <= 10)


def CUR_O(t):
    return R2O1(t) & R1O2(t)


def o1(cut):
    return lambda t: A((t.x_pctl >= cut) | t.x_pctl.isna())


def M_O2(t):
    return A((t.x_night >= 0.14) | t.x_night.isna())


def M_S1(t):
    s = t.risk_pips / t.x_adr
    return A((s >= 0.12) | s.isna())


def M_S2(t):
    return A(t.prev_day_dir_align == 1)


def both(*f):
    return lambda t: np.logical_and.reduce([g(t) for g in f])


DATA = {p: prepare(p) for p in PAIRS}
LAST = max(pickle.load(open(OUT / f"build_{p}.pkl", "rb"))["last"] for p in PAIRS)
ALLM = {s: pd.period_range(a, min(b, LAST + D) - D, freq="M") for s, (a, b) in SPANS.items()}


def get(m, pairs, span, rule):
    trs, mats = [], []
    for p in pairs:
        tr, mat = DATA[p][m]
        mask = A(tr.period == span) & rule(tr)
        trs.append(tr[mask])
        mats.append(mat[:, mask])
    return pd.concat(trs, ignore_index=True), np.concatenate(mats, axis=1)


def stat(m, pairs, span, rule):
    tr, mat = get(m, pairs, span, rule)
    months = ALLM[span]
    R, n = tr.post_R, len(tr)
    win = tr.post_pips > 0
    aw, al = R[win].mean(), -R[~win].mean()
    ci = run_base.month_boot(tr.assign(R=R), "R", months)
    eq = np.r_[0, tr.sort_values(["post_exit_time", "entry_time"], kind="stable").post_R.cumsum().values]
    mr = tr.groupby(tr.entry_time.dt.to_period("M")).post_R.sum().reindex(months, fill_value=0)
    return {"n": n, "win": win.mean() * 100, "be": al / (aw + al) * 100, "R": R.mean(), "ci": ci,
            "R8": ((tr.gross_pips - 0.8) / tr.risk_pips).mean(), "rand": mat.mean(),
            "pct": (mat.mean(1) < R.mean()).mean() * 100, "tot": R.sum(),
            "dd": (np.maximum.accumulate(eq) - eq).max(), "wm": f"{mr.min():+.1f} ({mr.idxmin()})"}


def diff_ci(m, span, before, after):
    """after - before mean R, pooled; calendar months resampled jointly across pairs."""
    months = ALLM[span]
    cols = []
    for rule in (before, after):
        tr, _ = get(m, PAIRS, span, rule)
        g = tr.groupby(tr.entry_time.dt.to_period("M")).post_R
        cols += [g.sum().reindex(months, fill_value=0).values, g.count().reindex(months, fill_value=0).values]
    idx = np.random.default_rng(run_base.SEED).integers(0, len(months), (NBOOT, len(months)))
    s0, n0, s1, n1 = (c[idx].sum(1) for c in cols)
    d = s1 / n1 - s0 / n0
    return np.percentile(d[np.isfinite(d)], [2.5, 97.5])


def md(head, rows):
    return "\n".join(["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


# id, method, before label, before rule, after rule
C = ("ORB", "current", CUR_O)
ORIG_O, ORIG_S = ("ORB", "original", ALL), ("SWEEP", "original (= current)", ALL)
TESTS = [
    ("R2-O1 alone (skip Monday)", *ORIG_O, R2O1),
    ("R1-O2 alone (signal bar <= 10:00)", *ORIG_O, R1O2),
    ("R2-O1 + R1-O2 package", *ORIG_O, CUR_O),
    ("M-O1", *C, both(CUR_O, o1(80))),
    ("M-O2", *C, both(CUR_O, M_O2)),
    ("M-O1 + M-O2", *C, both(CUR_O, o1(80), M_O2)),
    ("M-S1", *ORIG_S, M_S1),
    ("M-S2", *ORIG_S, M_S2),
    ("M-S1 + M-S2", *ORIG_S, both(M_S1, M_S2)),
]
INFO = [
    ("info: M-O1 cut 67", *C, both(CUR_O, o1(67))),
    ("info: M-O1 cut 90", *C, both(CUR_O, o1(90))),
    ("info: M-S2 on top of M-S1", "SWEEP", "M-S1", M_S1, both(M_S1, M_S2)),
]


def cells(s):
    return [s["n"], f"{s['win']:.1f} / {s['be']:.1f} ({s['win'] - s['be']:+.1f})", f"{s['R']:+.3f}",
            f"[{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}]", f"{s['R8']:+.3f}", f"{s['rand']:+.3f}", f"{s['pct']:.0f}",
            f"{s['tot']:+.1f}", f"{s['dd']:.1f}", s["wm"]]


HEAD = ["span", "rule", "n", "win % / BE % (win-BE)", "mean R", "month boot 95", "R @0.8", "random R", "rand pctile",
        "total R", "maxDD R", "worst month R"]
summary, sections = [], []
for name, m, blab, before, after in TESTS + INFO:
    pooled, per, cnt, st = [], [], {}, {}
    for span in SPANS:
        b, a = stat(m, PAIRS, span, before), stat(m, PAIRS, span, after)
        st[span] = (b, a, diff_ci(m, span, before, after))
        pooled += [[span, f"BEFORE {blab}"] + cells(b), [span, "AFTER"] + cells(a)]
        cnt[span] = 0
        for p in PAIRS:
            b, a = stat(m, [p], span, before), stat(m, [p], span, after)
            cnt[span] += a["R"] > b["R"]
            per.append([p, span, f"{b['n']} -> {a['n']}",
                        f"{b['win']:.1f}/{b['be']:.1f} -> {a['win']:.1f}/{a['be']:.1f}",
                        f"{b['R']:+.3f} -> {a['R']:+.3f}", f"[{a['ci'][0]:+.3f}, {a['ci'][1]:+.3f}]",
                        f"{b['pct']:.0f} -> {a['pct']:.0f}", f"{b['tot']:+.1f} -> {a['tot']:+.1f}",
                        f"{b['dd']:.1f} -> {a['dd']:.1f}", f"{a['wm']}", "yes" if a["R"] > b["R"] else "no"])
    bt, at, _ = st["TRAIN"]
    be, ae, _ = st["TEST"]
    train_ok = cnt["TRAIN"] >= 4 and at["R"] > bt["R"]
    test_ok = ae["R"] >= be["R"] and ae["win"] - ae["be"] >= be["win"] - be["be"] and cnt["TEST"] >= 3
    verdict = "PASS" if train_ok and test_ok else "FAIL"
    summary.append([name, *[f"{st[s][0]['R']:+.3f} -> {st[s][1]['R']:+.3f}" for s in SPANS],
                    f"{be['win'] - be['be']:+.1f} -> {ae['win'] - ae['be']:+.1f}",
                    *[f"{cnt[s]}/5" for s in SPANS],
                    *["[{:+.3f}, {:+.3f}]".format(*st[s][2]) for s in ("TRAIN", "TEST")],
                    "yes" if train_ok else "no", "yes" if test_ok else "no",
                    "info only" if name.startswith("info") else verdict])
    sections.append(f"### {name} ({m})\n\nPooled\n\n" + md(HEAD, pooled) + "\n\nPer pair (BEFORE -> AFTER)\n\n"
                    + md(["pair", "span", "n", "win/BE %", "mean R", "after month boot 95", "rand pctile",
                          "total R", "maxDD R", "after worst month", "improved"], per))
SHEAD = ["variant", "TRAIN mean R", "TEST mean R", "LATE mean R", "TEST win-BE", "pairs TRAIN", "pairs TEST",
         "pairs LATE", "TRAIN diff boot 95", "TEST diff boot 95", "TRAIN cond", "TEST cond", "KEEP"]
text = ("### Summary (BEFORE -> AFTER, pooled mean R; cost 0.3; diff = after - before)\n\n" + md(SHEAD, summary)
        + "\n\n" + "\n\n".join(sections))
(OUT / "round1.md").write_text(text + "\n")
print(text)

# ---- compact tables + ledger section (written to out/, appended to the ledger by hand) ----
PH = ["variant", "span", "n", "win/BE %", "mean R [month boot 95]", "R @0.8", "rand pctile", "total R", "maxDD R",
      "worst month R"]
pool_rows, pair_rows = [], []
for name, m, blab, before, after in TESTS:
    for span in SPANS:
        b, a = stat(m, PAIRS, span, before), stat(m, PAIRS, span, after)
        wb = lambda s: f"{s['win']:.1f}/{s['be']:.1f}"
        pool_rows.append([name, span, f"{b['n']} -> {a['n']}", f"{wb(b)} -> {wb(a)}",
                          f"{b['R']:+.3f} -> {a['R']:+.3f} [{a['ci'][0]:+.3f}, {a['ci'][1]:+.3f}]",
                          f"{b['R8']:+.3f} -> {a['R8']:+.3f}", f"{b['pct']:.0f} -> {a['pct']:.0f}",
                          f"{b['tot']:+.1f} -> {a['tot']:+.1f}", f"{b['dd']:.1f} -> {a['dd']:.1f}",
                          f"{b['wm']} -> {a['wm']}"])
    row = [name]
    for p in PAIRS:
        cell = []
        for span in SPANS:
            b, a = stat(m, [p], span, before), stat(m, [p], span, after)
            cell.append(f"{b['R']:+.3f}>{a['R']:+.3f} ({a['n']}, {a['win']:.0f}/{a['be']:.0f}, p{a['pct']:.0f})")
        row.append(" ; ".join(cell))
    pair_rows.append(row)
compact = ("### Pooled, BEFORE -> AFTER\n\n" + md(PH, pool_rows)
           + "\n\n### Per pair: TRAIN ; TEST ; LATE, each: mean R before>after (after n, win/BE %, random pctile)\n\n"
           + md(["variant", *PAIRS], pair_rows))
(OUT / "round1_compact.md").write_text(compact + "\n")
