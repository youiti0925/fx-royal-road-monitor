"""Auditor's pooled statistics from the auditor's own trade lists (out/xpair/audit/aud_*.csv)."""
import itertools, json
import numpy as np
import pandas as pd
from indep_x import OUT, LOCK

NEW = ["GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
END = pd.Timestamp("2026-12-19")
SPANS = {"2022-end": (pd.Timestamp("2022-01-01"), END), "2022-23": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-01-01")),
         "2024-01..2025-06": (pd.Timestamp("2024-01-01"), LOCK), "2025-07..end": (LOCK, END)}


def load(pair, method, rule):
    t = pd.read_csv(OUT / f"aud_{pair}_{method}_{rule}.csv", parse_dates=["entry_time", "exit_time", "signal_close"])
    t["pair"] = pair
    t["col"] = np.arange(len(t))
    return t


def boot(tr, months, n=5000, seed=11):
    m = tr.entry_time.dt.to_period("M")
    s = tr.groupby(m).R.sum().reindex(months, fill_value=0).values
    c = tr.groupby(m).R.size().reindex(months, fill_value=0).values
    idx = np.random.default_rng(seed).integers(0, len(months), (n, len(months)))
    num, den = s[idx].sum(1), c[idx].sum(1)
    r = num[den > 0] / den[den > 0]
    return np.percentile(r, [2.5, 97.5]), float((r <= 0).mean())


def run_len(flags):
    b = c = 0
    for f in flags:
        c = c + 1 if f else 0
        b = max(b, c)
    return b


def pooled(pairs, method, rule, span):
    a, b = SPANS[span]
    parts = [load(p, method, "frozen" if (rule == "scaled" and p == "EURUSD") else rule) for p in pairs]
    tr = pd.concat(parts, ignore_index=True)
    tr = tr[(tr.signal_close >= a) & (tr.signal_close < b)]
    months = pd.period_range(a, b - pd.Timedelta(days=1), freq="M")
    ci, p0 = boot(tr, months)
    win = tr.pips > 0
    aw, al = tr.R[win].mean(), -tr.R[~win].mean()
    py = tr.groupby(["pair", tr.entry_time.dt.year]).R.sum()
    ex = tr.sort_values(["exit_time", "entry_time"], kind="stable")
    eq = np.r_[0, ex.R.cumsum().values]
    dd = np.maximum.accumulate(eq) - eq
    mr = tr.groupby(tr.entry_time.dt.to_period("M")).R.sum().reindex(months, fill_value=0)
    dr = tr.groupby(tr.entry_time.dt.normalize()).R.sum()
    wr = tr.groupby(tr.entry_time.dt.to_period("W")).R.sum()
    # max simultaneous open positions
    ev = sorted([(t, 1) for t in tr.entry_time] + [(t, -1) for t in tr.exit_time], key=lambda x: (x[0], x[1]))
    cur = mx = 0
    for _, d in ev:
        cur += d; mx = max(mx, cur)
    # pooled random percentile (auditor's draws)
    pct = rmean = None
    try:
        tot = np.zeros(1000); cnt = 0
        for p in pairs:
            r = "frozen" if (rule == "scaled" and p == "EURUSD") else rule
            d = np.load(OUT / f"rand_{p}_{method}_{r}.npy")
            cols = tr.col[tr.pair == p].values
            tot += d[:, cols].sum(1); cnt += len(cols)
        pct, rmean = float((tot / cnt < tr.R.mean()).mean() * 100), float((tot / cnt).mean())
    except FileNotFoundError:
        pass
    r8 = ((tr.gross_pips - 0.8) / tr.risk_pips).mean()
    return {"n": len(tr), "per_month_cal": len(tr) / len(months), "win": win.mean() * 100, "be": al / (aw + al) * 100,
            "meanR": tr.R.mean(), "ci": [float(ci[0]), float(ci[1])], "boot_p_le0": p0, "meanR08": float(r8), "totalR": tr.R.sum(),
            "py_pos": int((py > 0).sum()), "py_n": len(py), "maxDD": float(dd.max()), "worst_month": float(mr.min()),
            "worst_month_at": str(mr.idxmin()), "lose_months_run": run_len(mr.values < 0), "months_pos": int((mr > 0).sum()),
            "months": len(mr), "worst_day": float(dr.min()), "worst_week": float(wr.min()), "max_open": mx,
            "lose_streak": run_len(~(tr.sort_values('entry_time').pips > 0).values), "worst_trade": float(tr.R.min()),
            "lt_m12": int((tr.R < -1.2).sum()), "rand_pct": pct, "rand_mean": rmean,
            "pair_meanR": {p: float(g.R.mean()) for p, g in tr.groupby("pair")}, "pair_n": {p: int(len(g)) for p, g in tr.groupby("pair")}}


res = {}
for name, pairs, methods in (("new4", NEW, ["ORB", "SWEEP"]), ("all5", ["EURUSD"] + NEW, ["ORB"])):
    for method in methods:
        for rule in ["original", "frozen"] + (["scaled"] if method == "SWEEP" else []):
            for span in SPANS:
                r = pooled(pairs, method, rule, span)
                res[f"{name}|{method}|{rule}|{span}"] = r
                print(f"{name:5s} {method:5s} {rule:8s} {span:17s} n {r['n']:5d} meanR {r['meanR']:+.3f} [{r['ci'][0]:+.3f},{r['ci'][1]:+.3f}] p<=0 {r['boot_p_le0']:.3f} "
                      f"win {r['win']:.1f} be {r['be']:.1f} @0.8 {r['meanR08']:+.3f} py {r['py_pos']}/{r['py_n']} DD {r['maxDD']:.1f} wm {r['worst_month']:+.1f}({r['worst_month_at']}) "
                      f"lrun {r['lose_months_run']} m+ {r['months_pos']}/{r['months']} wday {r['worst_day']:+.1f} wweek {r['worst_week']:+.1f} open {r['max_open']} "
                      f"rand {r['rand_mean'] if r['rand_mean'] is None else round(r['rand_mean'],3)} pct {r['rand_pct']}")
json.dump(res, open(OUT / "pooled_audit.json", "w"), indent=1)
# correlation, ORB, five pairs
for rule in ("original", "frozen"):
    tr = pd.concat([load(p, "ORB", rule) for p in ["EURUSD"] + NEW])
    m = tr.groupby([tr.entry_time.dt.to_period("M"), "pair"]).R.sum().unstack().fillna(0)
    c = m.corr()
    off = [c.loc[a, b] for a, b in itertools.combinations(c.columns, 2)]
    print("ORB", rule, "months", len(m), "mean offdiag", round(float(np.mean(off)), 3), "min", round(min(off), 2), "max", round(max(off), 2))
