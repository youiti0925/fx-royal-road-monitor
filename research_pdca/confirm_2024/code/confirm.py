"""usage: python -B confirm.py known | new     (rules: ../PREREG.md)
Detection, dedup and outcome walk are zone_year2/check/own.py, imported unchanged.
Only the data window differs. 'new' runs once: it refuses if tables/summary.csv exists."""
import gzip, io, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

mode = sys.argv[1]
T = pd.Timestamp
if mode == "new":
    assert not (HERE / "tables/summary.csv").exists(), "already counted once"
    own.CUT = T("2025-07-01"); own.YEARS = {1: (T("2024-02-01"), T("2025-07-01"))}

def load_new():
    """own.load() with the cut moved to 2025-07-01: reading stops at the first July 2025 row."""
    parts = []
    for y in (2022, 2023, 2024, 2025):
        buf = io.StringIO()
        with gzip.open(own.ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            buf.write(f.readline())
            for line in f:
                if (int(line[6:10]), int(line[:2])) >= (2025, 7):
                    break
                buf.write(line)
        buf.seek(0)
        parts.append(pd.read_csv(buf))
    m = pd.concat(parts)
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    m = m.sort_values("t").reset_index(drop=True)
    assert m.t.max() < T("2025-07-01")
    return m

D = own.Data(load_new() if mode == "new" else own.load())
vis = own.all_visits(D)
W = own.Walk(D)
byid = {id(v): v for v in vis}
DELAY, EXTRA, DRAWS = 1, 0.5, 1000

def table(read, delay, extra):
    d = own.rows_for(vis, "E2", read)
    t = W.table(d, delay=delay)
    t["pips"] = t.pips - extra
    t["stop_pips"] = (t.close - t.stop) * t.s / PIP
    t["target_pips"] = (t.target - t.close) * t.s / PIP
    t["R"] = t.pips / t.stop_pips
    return t.sort_values("time").reset_index(drop=True)

def drawdown(v):
    c = np.r_[0, np.cumsum(v)]
    return float((np.maximum.accumulate(c) - c).max())

def stats(t, weeks):
    x = t.dropna(subset=["pips"]); y = x.pips.values
    run = best = 0
    for q in y > 0:
        run = 0 if q else run + 1; best = max(best, run)
    return dict(n=len(t), per_week=round(len(t) / weeks, 2), wins=int((y > 0).sum()), losses=int((y <= 0).sum()),
                unresolved=int(t.pips.isna().sum()), win_pct=round(100 * (y > 0).mean(), 1),
                geometry_win_pct=round(100 * (t.stop_pips / (t.stop_pips + t.target_pips)).mean(), 1),
                total_pips=round(y.sum(), 1), total_R=round(x.R.sum(), 2), worst_pips=round(y.min(), 1),
                losing_run=best, maxdd_pips=round(drawdown(y), 1), maxdd_R=round(drawdown(x.R.values), 2),
                without_best5_pips=round(np.sort(y)[:-5].sum(), 1))

def null(t, end):
    """Random bar in the same visit, same stop/target distances (check/null.py), same fill as the main reading."""
    rng = np.random.default_rng(3); pools = []
    for r in t.dropna(subset=["pips"]).itertuples():
        v = byid[r.visit]; out = []
        for b in v["bars"][1:]:
            if not b["ok"] or b["time"] >= np.datetime64(end): continue
            q = own.entry_row(v, b)
            if not q: continue
            sd, td = abs(r.close - r.stop), abs(r.target - r.close)
            o = W.one(q["time"], r.s, q["close"] - r.s * sd, q["close"] + r.s * td, delay=DELAY)
            if np.isfinite(o["pips"]): out.append(o["pips"] - EXTRA)
        pools.append(np.array(out))
    return np.array([sum(p[rng.integers(len(p))] for p in pools) for _ in range(DRAWS)])

if mode == "known":
    for read in ("s786", "sstart"):
        for nm, dl, ex in (("next open", 0, 0), ("delay 1", 1, 0)):
            t = table(read, dl, ex)
            for y in (1, 2):
                a, b = own.YEARS[y]; s = stats(t[t.year == y], (b - a).days / 7)
                print(read, nm, "Y%d" % y, "n", s["n"], "win", s["win_pct"], "pips", round(s["total_pips"]), "R", s["total_R"])
    sys.exit()

start, end = own.YEARS[1]
weeks = (end - start).days / 7
summary, parts, trades = [], [], []
for read, name in (("s786", "main"), ("sstart", "twin")):
    for nm, dl, ex in (("main reading (1 min delay, +0.5)", DELAY, EXTRA), ("reference (next open, no extra)", 0, 0)):
        t = table(read, dl, ex)
        trades.append(t.drop(columns=["visit", "year"]).assign(row=name, reading=nm))
        summary.append(dict(row=name, reading=nm, part="all", **stats(t, weeks)))
        cuts = [("2024-02..07", "2024-02-01", "2024-08-01"), ("2024-08..2025-01", "2024-08-01", "2025-02-01"),
                ("2025-02..06", "2025-02-01", "2025-07-01")]
        sel = [(a, t[(t.time >= T(b)) & (t.time < T(c))], (T(c) - T(b)).days / 7) for a, b, c in cuts]
        sel += [("long", t[t.s > 0], weeks), ("short", t[t.s < 0], weeks)]
        for a, x, w in sel:
            if x.pips.notna().any():
                summary.append(dict(row=name, reading=nm, part=a, **stats(x, w)))
        if dl:
            rnd = null(t, end); real = t.pips.sum()
            parts.append(dict(row=name, real_total=round(real, 1), random_mean=round(rnd.mean(), 1),
                              random_p95=round(np.quantile(rnd, .95), 1), p=float((rnd >= real - 1e-9).mean())))
pd.DataFrame(summary).to_csv(HERE / "tables/summary.csv", index=False)
pd.DataFrame(parts).to_csv(HERE / "tables/random.csv", index=False)
a = pd.concat(trades); a.round(3).to_csv(HERE / "tables/trades.csv", index=False)
los = a[(a.pips <= 0) & a.reading.str.startswith("main")][["row", "time", "s", "htf", "pips", "R", "res", "exit_time"]]
los.round(3).to_csv(HERE / "tables/losses.csv", index=False)
pd.set_option("display.width", 300)
print(pd.DataFrame(summary).to_string(index=False)); print(pd.DataFrame(parts).to_string(index=False)); print(los.round(2).to_string(index=False))
m = a[(a.row == "main") & a.reading.str.startswith("main")]
ok1, ok2 = m.pips.sum() > 0, parts[0]["p"] <= 0.05
print("line1", ok1, "line2", ok2, "VERDICT", "PASS" if ok1 and ok2 else "FAIL", "| data max", D.m.t.max())
