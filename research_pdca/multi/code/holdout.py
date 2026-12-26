"""One-shot confirmation of the FROZEN ORB rule (and the ORIGINAL) on never-seen pairs.

`python holdout.py check`  : five development pairs only; must reproduce the frozen numbers in LEDGER_MULTI.md.
`python holdout.py open`   : the single opening of data/ohlc/fxcm_m1_holdout/ (needs the check output; refuses to rerun).
"""
import pickle
import sys
from multiprocessing import Pool

from mlib import *
from build import draws

H = pd.Timedelta(hours=1)
D = pd.Timedelta(days=1)
HOLD_DIR = ROOT / "data" / "ohlc" / "fxcm_m1_holdout"
HOLD = ["USDCAD", "NZDUSD", "USDCHF", "EURGBP", "GBPJPY", "AUDJPY"]
ASIA_HOME = ["NZDUSD", "GBPJPY", "AUDJPY"]  # declared before opening
RULES = ["original", "frozen"]
NBOOT = 10000


def run_pair(pair):
    xlib.use_pair(pair)
    if pair in HOLD:
        files = sorted(HOLD_DIR.glob(f"{pair}_m1_*.csv.gz"))
        if not files or any(f.stat().st_size == 0 for f in files):
            return pair, {"skipped": f"{len(files)} files, zero-byte: {[f.name for f in files if not f.stat().st_size]}"}
        data.RAW = xlib._Glob(HOLD_DIR, pair)
        data.FETCHED = xlib._Glob(HOLD_DIR / "none", pair)
        data._load.cache_clear()
    mkt = sim.Market()
    ctx = methods.Context(mkt)
    last = pd.Timestamp(mkt.ts.max())
    last_end = last.normalize() + D
    h1r = (ctx.h1.bh - ctx.h1.bl) / sim.PIP
    st = data.load_stats()
    day = mkt.day
    wk = pd.Series(1, index=day - pd.to_timedelta(day.weekday, unit="D")).groupby(level=0).size()
    miss = [w for w in pd.date_range("2022-01-03", wk.index.max(), freq="W-MON") if w not in wk.index]
    res = {"last": last,
           "data": {"files": len(st["files"]), "rows": len(mkt.m1), "first": mkt.m1.index[0], "last": last,
                    "missing_weeks": len(miss), "near_empty_weeks": int((wk < 3000).sum()),
                    "dup": st["dropped_duplicate_ts"], "bad": st["dropped_inconsistent_ohlc"],
                    "crossed": st["crossed_open_quotes"]}}
    for rule in RULES:
        sig = methods.orb_signals(ctx) if rule == "original" else \
            methods.orb_signals(ctx, last_signal_hour=10, skip_monday=True)
        trs, mats, skips = [], [], {}
        for span, (a, b) in SPANS.items():
            tr, sk = sim.simulate(mkt, [s for s in sig if a <= s["signal_close"] < b])
            for k, v in sk.items():
                skips[k] = skips.get(k, 0) + v
            mat = draws(mkt, tr, span, last_end)
            if rule == "frozen":  # M-O1
                p = np.array([features.pct(h1r[(h1r.index >= t - 60 * D) & (h1r.index < t)].values, h1r.at[t])
                              for t in tr.signal_bar])
                keep = (p >= 80) | np.isnan(p)
                tr, mat = tr[keep], mat[:, keep]
            trs.append(tr.assign(span=span, pair=pair))
            mats.append(mat)
        res[rule] = (pd.concat(trs, ignore_index=True).drop(columns=["i_entry", "i_exit"]),
                     np.concatenate(mats, axis=1), skips)
        print(pair, rule, len(res[rule][0]), round(res[rule][0].R.mean(), 3), skips, flush=True)
    return pair, res


def md(head, rows):
    return "\n".join(["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def bounds(span, last):
    if span == "FULL":
        a, b = pd.Timestamp("2022-01-01"), pd.Timestamp("2027-01-01")
    elif span in SPANS:
        a, b = SPANS[span]
    else:
        a, b = pd.Timestamp(f"{span}-01-01"), pd.Timestamp(f"{int(span) + 1}-01-01")
    return a, min(b, last + D)


class Book:
    def __init__(self, res):
        self.res = res
        self.last = max(r["last"] for r in res.values())

    def get(self, rule, pairs, span):
        trs, mats = [], []
        a, b = bounds(span, self.last)
        for p in pairs:
            tr, mat, _ = self.res[p][rule]
            m = np.asarray((tr.signal_close >= a) & (tr.signal_close < b))
            trs.append(tr[m])
            mats.append(mat[:, m])
        return pd.concat(trs, ignore_index=True), np.concatenate(mats, axis=1), pd.period_range(a, b - D, freq="M")

    def stat(self, rule, pairs, span):
        tr, mat, months = self.get(rule, pairs, span)
        n = len(tr)
        if not n:
            return None
        win = tr.pips > 0
        aw, al = tr.R[win].mean(), -tr.R[~win].mean()
        eq = np.r_[0, tr.sort_values(["exit_time", "entry_time"], kind="stable").R.cumsum().values]
        mr = tr.groupby(tr.entry_time.dt.to_period("M")).R.sum().reindex(months, fill_value=0)
        return {"n": n, "tpm": n / len(months), "tppm": n / len(months) / len(pairs),
                "win": win.mean() * 100, "be": al / (aw + al) * 100, "R": tr.R.mean(),
                "ci": run_base.month_boot(tr, "R", months), "R8": ((tr.gross_pips - 0.8) / tr.risk_pips).mean(),
                "rand": mat.mean(), "pct": (mat.mean(1) < tr.R.mean()).mean() * 100, "tot": tr.R.sum(),
                "dd": (np.maximum.accumulate(eq) - eq).max(), "wm": f"{mr.min():+.1f} ({mr.idxmin()})"}

    def diff(self, pairs, span):
        cols = []
        for rule in RULES:
            tr, _, months = self.get(rule, pairs, span)
            g = tr.groupby(tr.entry_time.dt.to_period("M")).R
            cols += [g.sum().reindex(months, fill_value=0).values, g.count().reindex(months, fill_value=0).values]
        idx = np.random.default_rng(run_base.SEED).integers(0, len(months), (NBOOT, len(months)))
        s0, n0, s1, n1 = (c[idx].sum(1) for c in cols)
        d = s1 / n1 - s0 / n0
        lo, hi = np.percentile(d[np.isfinite(d)], [2.5, 97.5])
        return cols[2].sum() / cols[3].sum() - cols[0].sum() / cols[1].sum(), lo, hi


HEAD = ["pair(s)", "rule", "span", "n", "trades/month", "win %", "BE %", "win-BE", "mean R", "month boot 95", "R @0.8",
        "random R", "rand pctile", "total R", "maxDD R", "worst month R"]


def row(book, label, rule, pairs, span):
    s = book.stat(rule, pairs, span)
    if s is None:
        return [label, rule, span, 0] + ["-"] * 12
    return [label, rule, span, s["n"], f"{s['tpm']:.1f}", f"{s['win']:.1f}", f"{s['be']:.1f}",
            f"{s['win'] - s['be']:+.1f}", f"{s['R']:+.3f}", f"[{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}]", f"{s['R8']:+.3f}",
            f"{s['rand']:+.3f}", f"{s['pct']:.0f}", f"{s['tot']:+.1f}", f"{s['dd']:.1f}", s["wm"]]


def tables(book, groups):
    out = []
    years = sorted({y for p in book.res for y in book.res[p]["original"][0].signal_close.dt.year})
    for title, items in groups:
        out.append(f"### {title}\n\n" + md(HEAD, [row(book, l, r, ps, s) for l, ps in items
                                                 for s in ("FULL", *SPANS) for r in RULES]))
        out.append(f"### {title}, per year\n\n" + md(HEAD, [row(book, l, r, ps, str(y)) for l, ps in items
                                                           for y in years for r in RULES]))
    return out


def main(mode):
    if mode == "check":
        with Pool(4) as pool:
            res = dict(pool.map(run_pair, PAIRS))
        book = Book(res)
        for p in PAIRS:  # same trades as the judged ones
            ref = pd.read_csv(OUT / f"trades_ORB_{p}.csv", parse_dates=["entry_time", "signal_bar"])
            f = ref[(ref.signal_bar.dt.weekday != 0) & (ref.signal_bar.dt.hour <= 10)
                    & ((ref.sig_range_pctl60 >= 80) | ref.sig_range_pctl60.isna())]
            for rule, x in (("original", ref), ("frozen", f)):
                tr = res[p][rule][0]
                assert len(tr) == len(x) and (tr.entry_time.values == x.entry_time.values).all() \
                    and np.allclose(tr.R.values, x.post_R.values), (p, rule, len(tr), len(x))
        print("check: trades equal the judged ones for all five pairs, both rules")
        print(md(HEAD, [row(book, "DEV5", r, PAIRS, s) for s in ("FULL", *SPANS) for r in RULES]))
        with open(OUT / "holdout_check_dev.pkl", "wb") as f:
            pickle.dump(res, f)
        return
    assert mode == "open"
    assert not (OUT / "holdout_res.pkl").exists(), "holdout already run once"
    dev = pickle.load(open(OUT / "holdout_check_dev.pkl", "rb"))
    with Pool(3) as pool:
        res = dict(pool.map(run_pair, HOLD))
    with open(OUT / "holdout_res.pkl", "wb") as f:
        pickle.dump(res, f)
    skipped = {p: r["skipped"] for p, r in res.items() if "skipped" in r}
    res = {p: r for p, r in res.items() if "skipped" not in r}
    hp = [p for p in HOLD if p in res]
    for p in hp:
        for rule in RULES:
            res[p][rule][0].to_csv(OUT / f"holdout_trades_ORB_{p}_{rule}.csv", index=False)
    book = Book(res)
    both_ = Book(dev | res)
    out = ["# ORB confirmation on the holdout pairs (single run, frozen text, cost 0.3 unless stated)",
           f"Pairs run: {', '.join(hp)}. Skipped: {skipped or 'none'}. Months counted to the last quote; months inside "
           "the missing weeks count as zero-trade months (same convention as the development tables).",
           "### Data\n\n" + md(["pair", *res[hp[0]]["data"], "skips original", "skips frozen"],
                               [[p, *res[p]["data"].values(), res[p]["original"][2], res[p]["frozen"][2]] for p in hp])]
    out += tables(book, [("Holdout pooled", [("HOLDOUT", hp)])])
    out += tables(book, [("Holdout per pair", [(p, [p]) for p in hp])])
    d_rows = []
    for label, b, ps in [("HOLDOUT", book, hp), ("ALL11", both_, PAIRS + hp)]:
        for s in ("FULL", *SPANS):
            d, lo, hi = b.diff(ps, s)
            better = sum(b.stat("frozen", [p], s)["R"] > b.stat("original", [p], s)["R"] for p in ps)
            pos = sum(b.stat("frozen", [p], s)["R"] > 0 for p in ps)
            d_rows.append([label, s, f"{d:+.3f}", f"[{lo:+.3f}, {hi:+.3f}]", f"{better}/{len(ps)}", f"{pos}/{len(ps)}"])
    out.append("### Frozen minus original (pooled mean R; months resampled jointly)\n\n"
               + md(["pairs", "span", "difference", "month boot 95", "pairs frozen > original", "pairs frozen mean R > 0"], d_rows))
    out += tables(book, [("Holdout split by home session (declared before opening)",
                          [("ASIA-HOME " + "+".join(p for p in ASIA_HOME if p in hp), [p for p in ASIA_HOME if p in hp]),
                           ("OTHER " + "+".join(p for p in hp if p not in ASIA_HOME), [p for p in hp if p not in ASIA_HOME])])])
    out += tables(both_, [("Portfolio of all eleven pairs (five development + holdout), with the five for reference",
                           [(f"ALL{5 + len(hp)}", PAIRS + hp), ("DEV5", PAIRS)])])
    text = "\n\n".join(out) + "\n"
    (OUT / "holdout.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
