"""After build.py for all five pairs: co-signal features, trade CSVs, baseline tables, regime tables, ledger."""
import pickle

from mlib import *

B = {p: pickle.load(open(OUT / f"build_{p}.pkl", "rb")) for p in PAIRS}
LAST = max(B[p]["last"] for p in PAIRS)
HALVES = [f"{y}H{h}" for y in range(2022, 2027) for h in (1, 2)]
PRIOR, LATEH = HALVES[:7], HALVES[7:]  # 2025H2 onwards
NBOOT = 2000


def half(idx):
    idx = pd.DatetimeIndex(idx)
    return pd.Index([f"{y}H{1 if m <= 6 else 2}" for y, m in zip(idx.year, idx.month)])


def md(head, rows):
    return "\n".join(["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def exposure(pair, side):
    return {pair[:3]: side, pair[3:]: -side}


# ---- co-signals and CSVs ------------------------------------------------
checks = []
for m in METHODS:
    for p in PAIRS:
        tr = B[p][m, "trades"]
        conf, opp, names = [], [], []
        others = {q: B[q][m, "signals"] for q in PAIRS if q != p}
        for t in tr.itertuples(index=False):
            c = o = 0
            who = []
            mine = exposure(p, t.side)
            for q, s in others.items():
                x = s[(s.signal_close >= t.signal_close.normalize()) & (s.signal_close <= t.signal_close)]
                dots = [sum(mine.get(k, 0) * v for k, v in exposure(q, sd).items()) for sd in x.side]
                if any(d > 0 for d in dots):
                    c += 1
                    who.append(q)
                if any(d < 0 for d in dots):
                    o += 1
            conf.append(c)
            opp.append(o)
            names.append("+".join(who))
        tr["cosig_confirm_n"], tr["cosig_oppose_n"], tr["cosig_confirm_pairs"] = conf, opp, names
        tr.drop(columns=["atr14_atr", "prev_range_prevr", "asia_width_asiar"], errors="ignore", inplace=True)  # constant 1
        post = [c for c in tr.columns if c.startswith("post_")]
        tr[[c for c in tr.columns if c not in post] + post].to_csv(OUT / f"trades_{m}_{p}.csv", index=False)
        ref = pd.read_csv(ROOT / "research_pdca" / "out" / "xpair" / f"trades_{p}_{m}_original.csv", parse_dates=["entry_time"])
        x = tr[tr.entry_time <= ref.entry_time.max()]
        same = len(x) == len(ref) and (x.entry_time.values == ref.entry_time.values).all() and np.allclose(x.R.values if "R" in x else x.post_R.values, ref.R.values)
        checks.append(f"{m} {p}: {len(ref)} earlier xpair trades reproduced={same} (now {len(tr)})")
        assert same, checks[-1]
print("\n".join(checks))

# ---- baseline -----------------------------------------------------------
ALLM = {s: pd.period_range(a, min(b, LAST + pd.Timedelta(days=1)) - pd.Timedelta(days=1), freq="M") for s, (a, b) in SPANS.items()}
ALLM["ALL"] = pd.period_range("2022-01", LAST, freq="M")


def get(m, pairs, span):
    trs, mats = [], []
    for p in pairs:
        tr = B[p][m, "trades"]
        mask = np.ones(len(tr), bool) if span == "ALL" else (tr.period == span).values
        trs.append(tr[mask])
        mats.append(B[p][m, "draws"][:, mask])
    return pd.concat(trs, ignore_index=True), np.concatenate(mats, axis=1)


def stat(tr, mat, months):
    tr = tr.assign(R=tr.post_R)
    n = len(tr)
    win = tr.post_pips > 0
    lo, hi = run_base.wilson(int(win.sum()), n)
    aw, al = tr.R[win].mean(), -tr.R[~win].mean()
    ci = run_base.month_boot(tr, "R", months)
    eq = np.r_[0, tr.sort_values(["post_exit_time", "entry_time"], kind="stable").R.cumsum().values]
    mr = tr.groupby(tr.entry_time.dt.to_period("M")).R.sum().reindex(months, fill_value=0)
    pct = (mat.mean(1) < tr.R.mean()).mean() * 100
    return [n, f"{win.mean() * 100:.1f}", f"{al / (aw + al) * 100:.1f}", f"{win.mean() * 100 - al / (aw + al) * 100:+.1f}",
            f"{tr.R.mean():+.3f}", f"[{ci[0]:+.3f}, {ci[1]:+.3f}]", f"{((tr.gross_pips - 0.8) / tr.risk_pips).mean():+.3f}",
            f"{mat.mean():+.3f}", f"{pct:.0f}", f"{tr.R.sum():+.1f}",
            f"{(np.maximum.accumulate(eq) - eq).max():.1f}", f"{mr.min():+.1f} ({mr.idxmin()})"]


HEAD = ["method", "pairs", "span", "n", "win %", "BE %", "win-BE", "mean R", "month boot 95", "R @0.8", "random R",
        "rand pctile", "total R", "maxDD R", "worst month R"]
pooled_rows, pair_rows = [], []
for m in METHODS:
    for s in [*SPANS, "ALL"]:
        pooled_rows.append([m, "POOLED", s] + stat(*get(m, PAIRS, s), ALLM[s]))
        for p in PAIRS:
            pair_rows.append([m, p, s] + stat(*get(m, [p], s), ALLM[s]))
pair_rows.sort(key=lambda r: (METHODS.index(r[0]), PAIRS.index(r[1])))
base = ("### Pooled (equal risk, 1R per trade; month bootstrap drawn jointly across pairs)\n\n" + md(HEAD, pooled_rows)
        + "\n\n### Per pair\n\n" + md(HEAD, pair_rows))
(OUT / "baseline.md").write_text("# Baseline: ORB and SWEEP original, five development pairs\n\n" + base + "\n")

# ---- regime -------------------------------------------------------------
days = {p: B[p]["days"].assign(half=lambda d: half(d.index)) for p in PAIRS}
for p, d in days.items():
    tr_ = d[d.index < SPANS["TRAIN"][1]]
    d["range_idx"] = d.range / tr_.range.median()
    d["asia_idx"] = d.asia / tr_.asia.median()
    d["gap_frac"] = d.gap_night / tr_.range.median()
    d["spread_frac"] = d.spread / tr_.range.median()
    d["agree"] = d.dir * d.dir_prev


def ac(g):
    x = g[["dir", "dir_prev"]].dropna()
    return x.dir.corr(x.dir_prev) if len(x) > 20 else np.nan


METRICS = [  # title, per-half function, format
    ("Valid trading days (coverage)", lambda g: len(g), "{:.0f}"),
    ("Median daily range, pips", lambda g: g.range.median(), "{:.1f}"),
    ("Median daily range, bp of price", lambda g: g.range_bp.median(), "{:.1f}"),
    ("Median Asian-range width, pips", lambda g: g.asia.median(), "{:.1f}"),
    ("Median per-day Asian/daily ratio", lambda g: g.asia_ratio.median(), "{:.3f}"),
    ("London morning (07-12 UTC) continues previous day's direction, share", lambda g: g.london_cont.mean(), "{:.3f}"),
    ("Days with an H1 close outside the Asian range (07-11), share", lambda g: g.has_break.mean(), "{:.3f}"),
    ("Asian-range breaks reaching 1R before the midpoint (by 16:00), share", lambda g: g.brk_1r.mean(), "{:.3f}"),
    ("Asian-range breaks returning to the midpoint first, share", lambda g: g.brk_back.mean(), "{:.3f}"),
    ("1R-before-midpoint share, breaks WITH previous-day direction", lambda g: g.brk_1r_withpdir.mean(), "{:.3f}"),
    ("Lag-1 autocorrelation of daily direction", ac, "{:+.3f}"),
    ("Mean absolute overnight move, previous 17:00 NY close to 07:00 UTC, pips", lambda g: g.gap_night.mean(), "{:.2f}"),
    ("Mean absolute weekend gap, pips", lambda g: g.gap_weekend.mean(), "{:.1f}"),
    ("Median London-hours (07-16 UTC) spread, pips (median of daily medians)", lambda g: g.spread.median(), "{:.2f}"),
]
out, changes = [], []
for title, fn, fmt in METRICS:
    vals = {p: {h: fn(g) for h, g in days[p].groupby("half")} for p in PAIRS}
    rows = [[p] + [fmt.format(vals[p][h]) if h in vals[p] else "-" for h in HALVES] for p in PAIRS]
    out.append(f"### {title}\n\n" + md(["pair", *HALVES], rows))
    if title.startswith("Valid"):
        continue
    cells = []
    for p in PAIRS:
        pv = [vals[p][h] for h in PRIOR if h in vals[p]]
        lv = [vals[p][h] for h in LATEH if h in vals[p]]
        hi = sum(v > max(pv) for v in lv)
        lo = sum(v < min(pv) for v in lv)
        cells.append(f"{fmt.format(min(pv))}..{fmt.format(max(pv))} / {', '.join(fmt.format(v) for v in lv)}"
                     + (f" ({hi} above)" if hi else "") + (f" ({lo} below)" if lo else ""))
    changes.append([title, *cells])

# pooled LATE minus prior, month bootstrap
rng = np.random.default_rng(run_base.SEED)
pool = pd.concat([d.assign(pair=p) for p, d in days.items()])
pool["month"] = pool.index.to_period("M")
POOLED = [("Daily range / own TRAIN median", "range_idx"), ("Asian width / own TRAIN median", "asia_idx"),
          ("Asian/daily ratio", "asia_ratio"), ("London continues previous day", "london_cont"),
          ("Break day share", "has_break"), ("Break reaches 1R first", "brk_1r"), ("Break returns to mid first", "brk_back"),
          ("1R first, with previous-day direction", "brk_1r_withpdir"), ("Daily direction agreement dir*dir_prev", "agree"),
          ("Overnight move / own TRAIN median range", "gap_frac"), ("London spread / own TRAIN median range", "spread_frac")]
late_m = pool.month >= pd.Period("2025-07")


def diff_ci(frame, col, is_late):
    res = []
    for part in (frame[~is_late], frame[is_late]):
        g = part.groupby("month")[col]
        s, c = g.sum().values, g.count().values
        idx = rng.integers(0, len(s), (NBOOT, len(s)))
        res.append((s.sum() / c.sum(), s[idx].sum(1) / c[idx].sum(1)))
    d = res[1][1] - res[0][1]
    lo, hi = np.percentile(d, [2.5, 97.5])
    return res[0][0], res[1][0], res[1][0] - res[0][0], lo, hi


prow = []
for title, col in POOLED:
    a, b, d, lo, hi = diff_ci(pool, col, late_m)
    per = [np.sign(days[p][col][days[p].index >= "2025-07-01"].mean() - days[p][col][days[p].index < "2025-07-01"].mean()) for p in PAIRS]
    prow.append([title, f"{a:.4f}", f"{b:.4f}", f"{d:+.4f}", f"[{lo:+.4f}, {hi:+.4f}]",
                 f"{sum(x > 0 for x in per)} up / {sum(x < 0 for x in per)} down", "yes" if lo > 0 or hi < 0 else "no"])
for m in METHODS:
    tr, _ = get(m, PAIRS, "ALL")
    tr = tr.assign(month=tr.entry_time.dt.to_period("M"), win=(tr.post_pips > 0).astype(float))
    for title, col in ((f"{m} mean R", "post_R"), (f"{m} win rate", "win")):
        is_late = (tr.period == "LATE")
        a, b, d, lo, hi = diff_ci(tr, col, is_late)
        per = [np.sign(tr[(tr.pair == p) & is_late][col].mean() - tr[(tr.pair == p) & ~is_late][col].mean()) for p in PAIRS]
        prow.append([title, f"{a:.4f}", f"{b:.4f}", f"{d:+.4f}", f"[{lo:+.4f}, {hi:+.4f}]",
                     f"{sum(x > 0 for x in per)} up / {sum(x < 0 for x in per)} down", "yes" if lo > 0 or hi < 0 else "no"])
pooled_change = md(["measure (pooled)", "2022-01..2025-06", "2025-07..end", "difference", "month boot 95", "pairs", "interval excludes 0"], prow)
per_change = md(["measure: prior 7 half-years min..max / 2025H2, 2026H1, 2026H2", *PAIRS], changes)

res_tables = []
for m in METHODS:
    tr, _ = get(m, PAIRS, "ALL")
    tr = tr.assign(half=half(tr.entry_time), R=tr.post_R)
    rows = []
    for p in [*PAIRS, "POOLED"]:
        x = tr if p == "POOLED" else tr[tr.pair == p]
        cells = []
        for h in HALVES:
            g = x[x.half == h]
            if not len(g):
                cells.append("-")
                continue
            w = g.post_pips > 0
            aw, al = g.R[w].mean(), -g.R[~w].mean()
            cells.append(f"{g.R.mean():+.3f} ({len(g)}, {w.mean() * 100:.0f}/{al / (aw + al) * 100:.0f})")
        rows.append([p, *cells])
    res_tables.append(f"### {m} original by half-year: mean R (n, win % / break-even %)\n\n" + md(["pair", *HALVES], rows))
    rows = []
    for h in HALVES:
        g = tr[tr.half == h]
        if len(g):
            ms = pd.period_range(g.entry_time.min(), g.entry_time.max(), freq="M")
            ci = run_base.month_boot(g, "R", ms)
            rows.append([h, len(g), f"{g.R.mean():+.3f}", f"[{ci[0]:+.3f}, {ci[1]:+.3f}]", f"{g.R.sum():+.1f}"])
    res_tables.append(f"{m} pooled by half-year:\n\n" + md(["half", "n", "mean R", "month boot 95", "total R"], rows))

STATEMENT = OUT / "statement.md"
reg = ["# Regime tables, five development pairs, half-years",
       f"Data to {LAST}. 2026H1 holds about January to early May only, 2026H2 from August (missing weeks); 2025H2 and later = LATE.",
       "## What changed from 2025-07 and what did not", STATEMENT.read_text() if STATEMENT.exists() else "(pending)",
       "### Pooled difference, LATE minus everything before (bootstrap of calendar months, pairs together)", pooled_change,
       "### Per pair: is a LATE half-year outside the range of the seven earlier half-years?", per_change,
       "## Method results by half-year", *res_tables, "## Market measures by half-year", *out]
(OUT / "regime.md").write_text("\n\n".join(reg) + "\n")
print(base)
print("\n\n".join([pooled_change, per_change, *res_tables, *out]))
