"""Baseline SWEEP and ORB: statistics on TRAIN and TEST, feature tables, LEDGER baseline section.

The statistics functions (`stats`, `random_pct`, `evaluate`) are meant to be reused by every countermeasure.
"""
import sys
import time

import numpy as np
import pandas as pd

from data import OUT, PERIODS, PIP, ROOT
from features import FeatureBuilder
from methods import METHODS, Context
from sim import COST_PIPS, Market, simulate

SEED = 20261223


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def month_boot(tr, col, months, n=2000):
    m = tr.entry_time.dt.to_period("M")
    s = tr.groupby(m)[col].sum().reindex(months, fill_value=0).values
    c = tr.groupby(m)[col].size().reindex(months, fill_value=0).values
    idx = np.random.default_rng(SEED).integers(0, len(months), (n, len(months)))
    num, den = s[idx].sum(1), c[idx].sum(1)
    return np.percentile(num[den > 0] / den[den > 0], [2.5, 97.5])


def random_pct(mkt, tr, period, cost=COST_PIPS, n=1000):
    """Random entries matched on hour, side, stop and target distance and exit rule, same period."""
    a, b = PERIODS[period]
    days = pd.DatetimeIndex(sorted(set(mkt.m1.index.normalize())))
    days = days[(days >= a) & (days < b) & (days.weekday < 5)]
    rng = np.random.default_rng(SEED)
    cache, draws = {}, np.zeros((n, len(tr)))
    for col, t in enumerate(tr.itertuples(index=False)):
        hour, side = t.entry_time.hour, t.side
        sd, td = abs(t.entry - t.stop), abs(t.target - t.entry)
        if hour not in cache:
            found = (mkt.entry_index(d + pd.Timedelta(hours=hour))[0] for d in days)
            cache[hour] = [(i, pd.Timestamp(mkt.ts[i])) for i in found if i is not None]
        pool = cache[hour]
        picks = rng.integers(0, len(pool), n)
        uniq = np.unique(picks)
        res = np.full(len(pool), np.nan)
        for u in uniq:
            i, ts = pool[u]
            deadline = ts + pd.Timedelta(hours=24) if t.method == "SWEEP" else ts.normalize() + pd.Timedelta(hours=16)
            e = mkt.entry_price(i, side)
            lock = (t.lock_trigger_r, t.lock_r) if hasattr(t, "lock_r") else None
            _, px, _ = mkt.run(i, side, e - side * sd, e + side * td, deadline, lock)
            res[u] = (side * (px - e) / PIP - cost) / (sd / PIP)
        draws[:, col] = res[picks]
    means = draws.mean(1)
    return float((means < tr.R.mean()).mean() * 100), float(means.mean())


def stats(tr: pd.DataFrame, period: str) -> dict:
    a, b = PERIODS[period]
    months = pd.period_range(a, b - pd.Timedelta(days=1), freq="M")
    tr = tr.sort_values("entry_time")
    n = len(tr)
    if n == 0:
        return {"n": 0}
    win = tr.pips > 0
    k = int(win.sum())
    lo, hi = wilson(k, n)
    aw, al = tr.R[win].mean(), -tr.R[~win].mean()
    streak = best = 0
    for w in win:
        streak = 0 if w else streak + 1
        best = max(best, streak)
    eq = np.r_[0, tr.R.cumsum().values]
    rci, pci = month_boot(tr, "R", months), month_boot(tr, "pips", months)

    def pf(x):
        return x[x > 0].sum() / -x[x <= 0].sum() if (x <= 0).any() else np.inf
    out = {"n": n, "trades/month": f"{n / len(months):.1f}",
           "win rate % [Wilson 95]": f"{k / n * 100:.1f} [{lo * 100:.1f}, {hi * 100:.1f}]",
           "break-even win rate %": f"{al / (aw + al) * 100:.1f}",
           "avg win R / avg loss R": f"{aw:.2f} / {al:.2f}",
           "mean R [month boot 95]": f"{tr.R.mean():+.3f} [{rci[0]:+.3f}, {rci[1]:+.3f}]",
           "mean pips [month boot 95]": f"{tr.pips.mean():+.2f} [{pci[0]:+.2f}, {pci[1]:+.2f}]",
           "total R": f"{tr.R.sum():+.1f}",
           "profit factor (pips) / (R)": f"{pf(tr.pips):.2f} / {pf(tr.R):.2f}",
           "max losing streak": best, "worst trade R": f"{tr.R.min():.2f}",
           "max drawdown R": f"{(np.maximum.accumulate(eq) - eq).max():.1f}",
           "trades < -1.2R": int((tr.R < -1.2).sum()),
           "median stop pips": f"{tr.risk_pips.median():.1f}",
           "exits stop/target/time/week": "/".join(str(int((tr.exit_reason == r).sum()))
                                                    for r in ("stop", "target", "time", "week_end"))}
    for y in sorted({m.year for m in months}):
        g = tr[tr.entry_time.dt.year == y]
        out[f"year {y}: n, mean R, mean pips"] = f"{len(g)}, {g.R.mean():+.3f}, {g.pips.mean():+.2f}"
    for name, s in (("long", 1), ("short", -1)):
        g = tr[tr.side == s]
        out[f"{name}: n, win %, mean R"] = f"{len(g)}, {(g.pips > 0).mean() * 100:.1f}, {g.R.mean():+.3f}"
    return out


def cost_sensitivity(tr):
    out = {}
    for c in (0.0, 0.3, 0.8):
        pips = tr.gross_pips - c
        out[f"cost {c}: mean R / mean pips / win %"] = (
            f"{(pips / tr.risk_pips).mean():+.3f} / {pips.mean():+.2f} / {(pips > 0).mean() * 100:.1f}")
    return out


def evaluate(mkt, signals, period):
    a, b = PERIODS[period]
    sig = [s for s in signals if a <= s["signal_close"] < b]
    tr, skips = simulate(mkt, sig)
    st = stats(tr, period) | cost_sensitivity(tr)
    p, rm = random_pct(mkt, tr, period)
    st["random entries: mean R / percentile of actual"] = f"{rm:+.3f} / {p:.0f}"
    st["signals -> skipped"] = f"{len(sig)} -> {skips}"
    return tr, st


def md_table(cols: dict) -> str:
    keys = []
    for c in cols.values():
        keys += [k for k in c if k not in keys]
    # years differ between periods
    lines = ["| statistic | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for k in keys:
        lines.append(f"| {k} | " + " | ".join(str(c.get(k, "-")) for c in cols.values()) + " |")
    return "\n".join(lines)


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    mkt = Market()
    ctx = Context(mkt)
    fb = FeatureBuilder(ctx)
    sections = []
    for name, make in METHODS.items():
        signals = make(ctx)
        cols = {}
        for period in PERIODS:
            tr, cols[period] = evaluate(mkt, signals, period)
            fb.table(tr).to_csv(OUT / f"trades_{name}_{period}.csv", index=False)
        sections.append(f"### {name} baseline (cost 0.3 pips unless stated)\n\n" + md_table(cols))
    body = "\n\n".join(sections)
    (OUT / "baseline_tables.md").write_text(body + "\n")
    print(body)
    ledger = ROOT / "research_pdca" / "LEDGER.md"
    if "--write-ledger" in sys.argv and not ledger.exists():
        ledger.write_text(LEDGER_HEAD + body + "\n")
    print(f"\nruntime {time.time() - t0:.0f}s")


LEDGER_HEAD = """# PDCA ledger: SWEEP and ORB (EURUSD)

Every countermeasure ever tried (kept or dropped) is appended here with cause, TRAIN and TEST numbers
before/after, and the decision.  TRAIN 2022-2023 (causes searched only here), TEST 2024-01..2025-06
(re-measure), CONFIRM 2025-07.. (locked, not opened).

Countermeasures tried so far: 0

## Baseline (reproduced unchanged; `python research_pdca/code/run_base.py`)

Choices where the specification was silent:

- Previous day = previous 17:00 NY day with data, only if at most 4 calendar days earlier (no reference across a missing week).
- Previous close-to-close direction = sign(close D-1 minus close D-2), bid; zero or unknown = no ORB trade.
- SWEEP: first qualifying event per level per day, searched inside 07:00-15:59 UTC only; both levels may trade; positions may overlap.
- SWEEP target distance must be >= 0.5 x risk measured from the actual entry quote; ORB target = entry +/- 1R from the actual entry quote.
- ORB: the first H1 close outside the range decides; if it disagrees with the previous day there is no trade that day. Needs >= 5 Asian H1 bars.
- Entry skipped if the next 1-minute bar is more than 60 min after the signal close, or the fill is already beyond the stop.
- Timeouts exit at the open of the first bar at/after the deadline; week end exits at the close of the week's last bar.
- Target fills at the target price (no gap improvement). Trading week = Sunday 17:00 to Friday 17:00 NY.
- Win = net pips > 0. Profit factor, drawdown and streaks are in trade entry order. R includes the cost.
- Random baseline: same period, hour, side, stop/target distances and exit rule; 1000 draws.

"""

if __name__ == "__main__":
    main()
