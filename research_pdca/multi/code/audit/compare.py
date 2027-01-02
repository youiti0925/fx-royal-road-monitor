"""Auditor: compare the independent trades (indep.py) with the operator's files, then recompute every statistic.

  python compare.py   ->  multi/out/audit/audit.md  and  multi/out/audit/audit_stats.pkl
Operator inputs (read only): multi/out/trades_<METHOD>_<PAIR>.csv, multi/out/holdout_trades_ORB_<PAIR>_<rule>.csv
"""
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "out"
AUD = OUT / "audit"
DEV = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
HOLD = ["USDCAD", "NZDUSD", "USDCHF", "EURGBP", "GBPJPY", "AUDJPY"]
SPANS = {"TRAIN": ("2022-01-01", "2024-01-01"), "TEST": ("2024-01-01", "2025-07-01"), "LATE": ("2025-07-01", "2027-01-01")}
L = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    L.append(s)


I = {p: pickle.load(open(AUD / f"indep_{p}.pkl", "rb")) for p in DEV + HOLD}
LAST = max(I[p]["last"] for p in DEV + HOLD)


def match(mine, op, r_col, exit_col, price_col, label):
    """Exact trade-list comparison on entry time, side, stop, target, exit time, exit price and R."""
    a = mine.sort_values(["entry_time", "side"]).reset_index(drop=True)
    b = op.sort_values(["entry_time", "side"]).reset_index(drop=True)
    if len(a) != len(b):
        ka, kb = set(zip(a.entry_time, a.side)), set(zip(b.entry_time, b.side))
        say(f"MISMATCH {label}: mine {len(a)} operator {len(b)}; only mine {sorted(ka - kb)[:5]}; only operator {sorted(kb - ka)[:5]}")
        return False
    ok = ((a.entry_time.values == b.entry_time.values).all() and (a.side.values == b.side.values).all()
          and np.allclose(a.stop, b.stop, atol=1e-9) and np.allclose(a.target, b.target, atol=1e-9)
          and (a.exit_time.values == pd.to_datetime(b[exit_col]).values).all()
          and np.allclose(a.exit_price, b[price_col], atol=1e-9) and np.allclose(a.R, b[r_col], atol=1e-9))
    if not ok:
        say(f"MISMATCH {label}: same count {len(a)} but fields differ; max |dR| {np.abs(a.R.values - b[r_col].values).max():.6f}")
    return ok


say("# Audit: independent recomputation of the frozen rules", "")
say("## 1. Trade lists (independent code vs operator files): entry time, side, stop, target, exit time, exit price, R", "")
say("| pair | set | method | rule | operator n | auditor n | identical |", "|---|---|---|---|---|---|---|")
allok = True
for p in DEV:
    for m in ("ORB", "SWEEP"):
        op = pd.read_csv(OUT / f"trades_{m}_{p}.csv", low_memory=False, parse_dates=["entry_time", "signal_bar", "signal_close"])
        if m == "ORB":
            sb = pd.DatetimeIndex(op.signal_bar)
            fro = op[(sb.weekday != 0) & (sb.hour <= 10) & ((op.sig_range_pctl60 >= 80) | op.sig_range_pctl60.isna())]
        else:
            fro = op[(op.stop_over_adr >= 0.12) | op.stop_over_adr.isna()]
        for rule, o in (("original", op), ("frozen", fro)):
            ok = match(I[p][m, rule], o, "post_R", "post_exit_time", "post_exit_price", f"{p} {m} {rule}")
            allok &= ok
            say(f"| {p} | development | {m} | {rule} | {len(o)} | {len(I[p][m, rule])} | {'yes' if ok else 'NO'} |")
        # span labels
        mine = I[p][m, "original"].sort_values(["entry_time", "side"])
        assert (mine.span.values == op.sort_values(["entry_time", "side"]).period.values).all(), (p, m, "span")
for p in HOLD:
    for rule in ("original", "frozen"):
        o = pd.read_csv(OUT / f"holdout_trades_ORB_{p}_{rule}.csv", parse_dates=["entry_time", "signal_bar", "signal_close"])
        ok = match(I[p]["ORB", rule], o, "R", "exit_time", "exit_price", f"{p} ORB {rule}")
        allok &= ok
        say(f"| {p} | holdout | ORB | {rule} | {len(o)} | {len(I[p]['ORB', rule])} | {'yes' if ok else 'NO'} |")
say("", f"All trade lists identical: {allok}", "")


# ---------- statistics (auditor's own) ----------
def months_of(span):
    a, b = ("2022-01-01", "2027-01-01") if span == "FULL" else SPANS[span]
    b = min(pd.Timestamp(b), LAST.normalize() + pd.Timedelta(days=1))
    return pd.period_range(a, b - pd.Timedelta(days=1), freq="M")


def pick(pairs, m, rule, span):
    trs, dr = [], []
    for p in pairs:
        t = I[p][m, rule]
        k = np.ones(len(t), bool) if span == "FULL" else (t.span == span).values
        trs.append(t[k])
        if (m, rule, "draws") in I[p]:
            d = I[p][m, rule, "draws"]
            dr.append(d[:min(200, len(d))][:, k])
    return pd.concat(trs, ignore_index=True), (np.concatenate(dr, axis=1) if dr else None)


def boot(tr, months, col="R", n=5000, seed=4242):
    """Calendar months resampled with replacement; all pairs of a month move together."""
    mm = tr.entry_time.dt.to_period("M")
    s = tr.groupby(mm)[col].sum().reindex(months, fill_value=0).values
    c = tr.groupby(mm)[col].size().reindex(months, fill_value=0).values
    ix = np.random.default_rng(seed).integers(0, len(months), (n, len(months)))
    num, den = s[ix].sum(1), c[ix].sum(1)
    return np.percentile(num[den > 0] / den[den > 0], [2.5, 97.5])


def stats(pairs, m, rule, span):
    tr, dr = pick(pairs, m, rule, span)
    months = months_of(span)
    n = len(tr)
    if n == 0:
        return None
    w = tr.R > 0  # R > 0 is the same as net pips > 0
    aw, al = tr.R[w].mean(), -tr.R[~w].mean()
    o = tr.sort_values(["exit_time", "entry_time"], kind="stable")
    eq = np.r_[0, o.R.cumsum().values]
    mr = tr.groupby(tr.entry_time.dt.to_period("M")).R.sum().reindex(months, fill_value=0)
    dayr = tr.groupby(tr.entry_time.dt.normalize()).R.sum()
    # longest run of losing trades in exit order
    run = best = 0
    for x in o.R.values:
        run = run + 1 if x <= 0 else 0
        best = max(best, run)
    lo, hi = boot(tr, months)
    return {"n": n, "per_month": n / len(months), "win": w.mean() * 100, "be": al / (aw + al) * 100, "R": tr.R.mean(),
            "lo": lo, "hi": hi, "R08": tr.R08.mean(), "tot": tr.R.sum(),
            "rand": np.nan if dr is None else np.nanmean(dr),
            "pct": np.nan if dr is None else (np.nanmean(dr, axis=1) < tr.R.mean()).mean() * 100,
            "dd": (np.maximum.accumulate(eq) - eq).max(), "wm": mr.min(), "wm_when": str(mr.idxmin()),
            "neg_months": int((mr < 0).sum()), "months": len(months), "worst_trade": tr.R.min(),
            "worst_day": dayr.min(), "worst_day_when": str(dayr.idxmin().date()), "streak": best,
            "below_m12": int((tr.R < -1.2).sum())}


S = {}
say("## 2. Statistics recomputed by the auditor (cost 0.3 pips; own month bootstrap, own random-entry draws: 200 per trade)", "")
say("| pairs | method | rule | span | n | per month | win % | BE % | mean R | month boot 95 | R @0.8 | random R | rand pctile | total R | maxDD R | worst month R | worst day R | longest losing run |",
    "|" + "---|" * 18)
GROUPS = [("DEV5", DEV, ["ORB", "SWEEP"]), ("HOLDOUT6", HOLD, ["ORB"]), ("ALL11", DEV + HOLD, ["ORB"])] \
    + [(p, [p], ["ORB", "SWEEP"]) for p in DEV] + [(p, [p], ["ORB"]) for p in HOLD]
for label, pairs, methods in GROUPS:
    for m in methods:
        for rule in ("original", "frozen"):
            for span in ("TRAIN", "TEST", "LATE", "FULL"):
                s = stats(pairs, m, rule, span)
                S[label, m, rule, span] = s
                if s is None:
                    continue
                say(f"| {label} | {m} | {rule} | {span} | {s['n']} | {s['per_month']:.1f} | {s['win']:.1f} | {s['be']:.1f} | {s['R']:+.3f} | "
                    f"[{s['lo']:+.3f}, {s['hi']:+.3f}] | {s['R08']:+.3f} | {s['rand']:+.3f} | {s['pct']:.0f} | {s['tot']:+.1f} | {s['dd']:.1f} | "
                    f"{s['wm']:+.1f} ({s['wm_when']}) | {s['worst_day']:+.1f} ({s['worst_day_when']}) | {s['streak']} |")

# ---------- half-years and years ----------
say("", "## 3. Frozen ORB by half-year: mean R (n)", "")
hy = lambda t: t.entry_time.dt.year.astype(str).str[2:] + "H" + ((t.entry_time.dt.month > 6) + 1).astype(str)
for label, pairs in (("DEV5", DEV), ("HOLDOUT6", HOLD)):
    for rule in ("original", "frozen"):
        t, _ = pick(pairs, "ORB", rule, "FULL")
        g = t.groupby(hy(t)).R.agg(["mean", "size"])
        say(f"- {label} {rule}: " + ", ".join(f"{k} {v['mean']:+.3f} ({int(v['size'])})" for k, v in g.iterrows()))
        S[label, "ORB", rule, "halfyears"] = g

# ---------- frozen minus original, paired month bootstrap ----------
say("", "## 4. Frozen minus original (ORB; pooled mean R; months resampled jointly)", "")
for label, pairs in (("DEV5", DEV), ("HOLDOUT6", HOLD)):
    for span in ("TRAIN", "TEST", "LATE", "FULL"):
        months = months_of(span)
        cols = []
        for rule in ("original", "frozen"):
            t, _ = pick(pairs, "ORB", rule, span)
            g = t.groupby(t.entry_time.dt.to_period("M")).R
            cols += [g.sum().reindex(months, fill_value=0).values, g.size().reindex(months, fill_value=0).values]
        ix = np.random.default_rng(77).integers(0, len(months), (5000, len(months)))
        s0, n0, s1, n1 = (c[ix].sum(1) for c in cols)
        d = s1 / n1 - s0 / n0
        lo, hi = np.percentile(d[np.isfinite(d)], [2.5, 97.5])
        pt = cols[2].sum() / cols[3].sum() - cols[0].sum() / cols[1].sum()
        better = sum(S[p, "ORB", "frozen", span]["R"] > S[p, "ORB", "original", span]["R"] for p in pairs)
        pos = sum(S[p, "ORB", "frozen", span]["R"] > 0 for p in pairs)
        S[label, "diff", span] = (pt, lo, hi, better, pos)
        say(f"- {label} {span}: {pt:+.3f} [{lo:+.3f}, {hi:+.3f}]; pairs frozen > original {better}/{len(pairs)}; pairs frozen > 0: {pos}/{len(pairs)}")

# ---------- what each kept ORB countermeasure does on the holdout (auditor's extra, descriptive) ----------
say("", "## 5. ORB steps, pooled mean R (n): original -> + skip Monday + signal bar <= 10:00 -> + M-O1 (= frozen)", "")
for label, pairs in (("DEV5", DEV), ("HOLDOUT6", HOLD)):
    for span in ("TRAIN", "TEST", "LATE", "FULL"):
        parts = []
        for rule in ("original", "frozen_noMO1", "frozen"):
            t, _ = pick(pairs, "ORB", rule, span)
            parts.append(f"{t.R.mean():+.3f} ({len(t)})")
            S[label, "steps", rule, span] = (t.R.mean(), len(t))
        say(f"- {label} {span}: " + " -> ".join(parts))

# ---------- worst cases of the frozen ORB portfolio, and a forward-looking drawdown ----------
say("", "## 6. Worst cases, frozen ORB, 1R per trade (portfolio of all pairs in the group)", "")
rng = np.random.default_rng(5)
for label, pairs in (("DEV5", DEV), ("HOLDOUT6", HOLD), ("ALL11", DEV + HOLD)):
    s = S[label, "ORB", "frozen", "FULL"]
    t, _ = pick(pairs, "ORB", "frozen", "FULL")
    # drawdown expected over the next 200 trades: whole calendar months resampled (keeps same-day clustering)
    mm = t.entry_time.dt.to_period("M")
    blocks = [g.sort_values("exit_time").R.values for _, g in t.groupby(mm)]
    dds = []
    for _ in range(4000):
        seq = []
        while len(seq) < 200:
            seq.extend(blocks[rng.integers(len(blocks))])
        e = np.r_[0, np.cumsum(seq[:200])]
        dds.append((np.maximum.accumulate(e) - e).max())
    q50, q95 = np.percentile(dds, [50, 95])
    S[label, "worst"] = dict(s, dd200_50=q50, dd200_95=q95)
    say(f"- {label}: worst trade {s['worst_trade']:+.2f}R; trades below -1.2R: {s['below_m12']}; worst day {s['worst_day']:+.1f}R ({s['worst_day_when']}); "
        f"worst month {s['wm']:+.1f}R ({s['wm_when']}); losing months {s['neg_months']}/{s['months']}; longest losing run {s['streak']}; "
        f"max drawdown {s['dd']:.1f}R; drawdown within the next 200 trades (month-block resampling): median {q50:.1f}R, 95th percentile {q95:.1f}R")

pickle.dump(S, open(AUD / "audit_stats.pkl", "wb"))
(AUD / "audit.md").write_text("\n".join(L) + "\n")
