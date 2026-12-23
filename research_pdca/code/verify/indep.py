"""Independent re-implementation (verifier). Reads the raw files itself, never returns a row >= 2025-07-01.
Does not import the operator's modules."""
import glob, os
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
LOCK = pd.Timestamp("2025-07-01")
PIP = 1e-4
PER = {"TRAIN": ("2022-01-01", "2024-01-01"), "TEST": ("2024-01-01", "2025-07-01")}


def load():
    parts = []
    for y in (2022, 2023, 2024, 2025):  # 2026 is never opened
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/EURUSD_m1_{y}.csv.gz")
        d["ts"] = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f")
        d = d[d.ts < LOCK]
        parts.append(d.drop(columns="DateTime"))
    d = pd.concat(parts).sort_values("ts").drop_duplicates("ts").set_index("ts")
    ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
    wd, hr = ny.weekday, ny.hour
    closed = (wd == 5) | ((wd == 4) & (hr >= 17)) | ((wd == 6) & (hr < 17))
    d = d[~closed].copy()
    for s in ("Open", "High", "Low", "Close"):  # operator's documented choice: ask never below bid
        d["Ask" + s] = np.maximum(d["Ask" + s], d["Bid" + s])
    ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
    loc = ny.tz_localize(None)
    d["day"] = np.where(loc.hour >= 17, loc.normalize() + pd.Timedelta(days=1), loc.normalize())
    d["day"] = pd.to_datetime(d["day"])
    d["week"] = d.day - pd.to_timedelta(d.day.dt.weekday, unit="D")
    d["edge"] = ((loc.weekday == 6) & (loc.hour < 19)) | ((loc.weekday == 4) & (loc.hour >= 15))
    return d


def h1_bars(d):
    k = d.index.floor("h")
    g = d.groupby(k)
    return pd.DataFrame({"o": g.BidOpen.first(), "h": g.BidHigh.max(), "l": g.BidLow.min(),
                         "c": g.BidClose.last(), "day": g.day.first()})


def daily(d):
    g = d.groupby("day")
    x = pd.DataFrame({"h": g.BidHigh.max(), "l": g.BidLow.min(), "c": g.BidClose.last(), "n": g.size()})
    return x[x.index.weekday < 5]


def refdays(dd, D):
    """last two reference days (>= 720 minutes of quotes) strictly before D"""
    v = dd.index[(dd.n >= 720) & (dd.index < D)]
    return (v[-1] if len(v) else None), (v[-2] if len(v) > 1 else None)


def pts(x):
    return int(round(x * 1e5))


def sweep(d, h1, dd):
    out = []
    for D in dd.index:
        P, _ = refdays(dd, D)
        if P is None or (D - P).days > 4:
            continue
        ph, pl = dd.h[P], dd.l[P]
        bars = h1[(h1.day == D) & (h1.index.hour >= 7) & (h1.index.hour <= 15)]
        doneH = doneL = False
        for t, b in bars.iterrows():
            if not doneH and pts(b.h) - pts(ph) >= 12 and pts(b.c) < pts(ph):
                doneH = True
                out.append(dict(sig=t + pd.Timedelta(hours=1), side=-1, stop=b.h + 2 * PIP, target=(ph + pl) / 2, kind="SWEEP"))
            if not doneL and pts(pl) - pts(b.l) >= 12 and pts(b.c) > pts(pl):
                doneL = True
                out.append(dict(sig=t + pd.Timedelta(hours=1), side=1, stop=b.l - 2 * PIP, target=(ph + pl) / 2, kind="SWEEP"))
    return sorted(out, key=lambda s: (s["sig"], s["side"]))


def orb(d, h1, dd):
    out = []
    for date, bars in h1.groupby(h1.index.normalize()):
        asia = bars[bars.index.hour <= 6]
        if len(asia) < 5 or date not in dd.index:
            continue
        P, PP = refdays(dd, date)
        if PP is None or (date - P).days > 4 or (P - PP).days > 4:
            continue
        pdir = np.sign(pts(dd.c[P]) - pts(dd.c[PP]))
        hi, lo = asia.h.max(), asia.l.min()
        for t, b in bars[(bars.index.hour >= 7) & (bars.index.hour <= 11)].iterrows():
            side = 1 if pts(b.c) > pts(hi) else -1 if pts(b.c) < pts(lo) else 0
            if side:
                if side == pdir:
                    out.append(dict(sig=t + pd.Timedelta(hours=1), side=side, stop=(hi + lo) / 2, rr=1.0,
                                    deadline=date + pd.Timedelta(hours=16), kind="ORB"))
                break
    return out


class Sim:
    def __init__(self, d):
        self.ts = d.index.values
        self.c = {k: d[k].values for k in d.columns if k[:3] in ("Bid", "Ask")}
        self.week = d.week.values
        self.edge = d.edge.values

    def trade(self, s, cost=0.3, i=None, stop_d=None, tgt_d=None):
        ts, c = self.ts, self.c
        if i is None:
            i = int(np.searchsorted(ts, np.datetime64(s["sig"]), "left"))
            if i >= len(ts) or (ts[i] - np.datetime64(s["sig"])) > np.timedelta64(60, "m"):
                return None
        if self.edge[i]:
            return None
        side = s["side"]
        entry = c["AskOpen"][i] if side > 0 else c["BidOpen"][i]
        if stop_d is not None:
            stop, target = entry - side * stop_d, entry + side * tgt_d
        else:
            stop = s["stop"]
            risk = side * (entry - stop)
            if risk <= 1e-9:
                return None
            if s["kind"] == "ORB":
                target = entry + side * s["rr"] * risk
            else:
                target = s["target"]
                if side * (target - entry) < 0.5 * risk - 1e-9:
                    return None
        risk = side * (entry - stop)
        t0 = pd.Timestamp(ts[i])
        dl = t0 + pd.Timedelta(hours=24) if s["kind"] == "SWEEP" else t0.normalize() + pd.Timedelta(hours=16)
        if s["kind"] == "ORB" and t0 >= dl:
            return None
        dl = np.datetime64(dl)
        O, Hh, L, C = (c["BidOpen"], c["BidHigh"], c["BidLow"], c["BidClose"]) if side > 0 else \
                      (c["AskOpen"], c["AskHigh"], c["AskLow"], c["AskClose"])
        j = i
        n = len(ts)
        while True:
            if ts[j] >= dl:
                px, why = O[j], "time"; break
            hit_s = L[j] <= stop if side > 0 else Hh[j] >= stop
            hit_t = Hh[j] >= target if side > 0 else L[j] <= target
            if hit_s:
                px = (min(stop, O[j]) if side > 0 else max(stop, O[j])); why = "stop"; break
            if hit_t:
                px, why = target, "target"; break
            if j + 1 >= n or self.week[j + 1] != self.week[j]:
                px, why = C[j], "week_end"; break
            j += 1
        gross = side * (px - entry) / PIP
        return dict(kind=s["kind"], entry_time=t0, exit_time=pd.Timestamp(ts[j]), side=side, entry=entry, stop=stop,
                    target=target, exit_price=px, why=why, risk=risk / PIP, gross=gross,
                    pips=gross - cost, R=(gross - cost) / (risk / PIP), i=i)


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / 2 / n) / den
    hw = z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / den
    return 100 * (mid - hw), 100 * (mid + hw)


def stats(tr, period, seed=7):
    tr = tr.sort_values("entry_time")
    n = len(tr); w = tr.pips > 0
    a, b = PER[period]
    months = pd.period_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="M")
    lo, hi = wilson(w.sum(), n)
    aw, al = tr.R[w].mean(), -tr.R[~w].mean()
    rng = np.random.default_rng(seed)
    mp = tr.entry_time.dt.to_period("M")
    boot = {}
    for col in ("R", "pips"):
        res = []
        groups = [tr[col][mp == m].values for m in months]
        for _ in range(2000):
            pick = rng.integers(0, len(months), len(months))
            v = np.concatenate([groups[p] for p in pick])
            if len(v):
                res.append(v.mean())
        boot[col] = np.percentile(res, [2.5, 97.5])
    ls = cur = 0
    for x in w:
        cur = 0 if x else cur + 1; ls = max(ls, cur)
    eq = np.concatenate([[0], tr.R.cumsum().values])
    dd = (np.maximum.accumulate(eq) - eq).max()
    o = {"n": n, "tpm": round(n / len(months), 1), "win": round(100 * w.mean(), 1), "wilson": (round(lo, 1), round(hi, 1)),
         "breakeven": round(100 * al / (aw + al), 1), "avgW": round(aw, 2), "avgL": round(al, 2),
         "meanR": round(tr.R.mean(), 3), "R_ci": tuple(np.round(boot["R"], 3)),
         "meanpips": round(tr.pips.mean(), 2), "pips_ci": tuple(np.round(boot["pips"], 2)),
         "totR": round(tr.R.sum(), 1), "PFpips": round(tr.pips[tr.pips > 0].sum() / -tr.pips[tr.pips <= 0].sum(), 2),
         "PF_R": round(tr.R[tr.R > 0].sum() / -tr.R[tr.R <= 0].sum(), 2),
         "streak": ls, "worst": round(tr.R.min(), 2), "maxDD": round(dd, 1), "lt-1.2": int((tr.R < -1.2).sum()),
         "exits": tr.why.value_counts().to_dict()}
    for y, g in tr.groupby(tr.entry_time.dt.year):
        o[f"y{y}"] = (len(g), round(g.R.mean(), 3), round(g.pips.mean(), 2))
    for nm, sd in (("long", 1), ("short", -1)):
        g = tr[tr.side == sd]
        o[nm] = (len(g), round(100 * (g.pips > 0).mean(), 1), round(g.R.mean(), 3))
    for cst in (0.0, 0.8):
        p = tr.gross - cst
        o[f"cost{cst}"] = (round((p / tr.risk).mean(), 3), round(p.mean(), 2))
    return o


def random_pct(sim, d, tr, period, n=1000, seed=11):
    a, b = PER[period]
    rng = np.random.default_rng(seed)
    idx = d.index
    inper = (idx >= a) & (idx < b)
    draws = np.zeros((n, len(tr)))
    pools = {}
    for col, t in enumerate(tr.itertuples()):
        h = t.entry_time.hour
        if h not in pools:  # first minute bar at/after hh:00 on each UTC weekday date (within 60 min)
            m = inper & (idx.hour == h) & (idx.weekday < 5)
            first = pd.Series(np.flatnonzero(m)).groupby(idx[m].normalize()).first().values
            pools[h] = [i for i in first if not sim.edge[i]]
        pool = pools[h]
        picks = rng.integers(0, len(pool), n)
        cache = {}
        for u in np.unique(picks):
            r = sim.trade(dict(side=t.side, kind=t.kind), i=pool[u], stop_d=abs(t.entry - t.stop), tgt_d=abs(t.target - t.entry))
            cache[u] = r["R"]
        draws[:, col] = [cache[p] for p in picks]
    means = draws.mean(1)
    return round(float(means.mean()), 3), round(float((means < tr.R.mean()).mean() * 100))


if __name__ == "__main__":
    assert os.environ.get("PDCA_OPEN_CONFIRM") is None
    d = load()
    assert d.index.max() < LOCK
    h1, dd = h1_bars(d), daily(d)
    sim = Sim(d)
    out = Path(__file__).parent / "out"; out.mkdir(exist_ok=True)
    for name, sig in (("SWEEP", sweep(d, h1, dd)), ("ORB", orb(d, h1, dd))):
        for period, (a, b) in PER.items():
            ss = [s for s in sig if pd.Timestamp(a) <= s["sig"] < pd.Timestamp(b)]
            tr = pd.DataFrame([r for r in (sim.trade(s) for s in ss) if r])
            tr.to_csv(out / f"indep_{name}_{period}.csv", index=False)
            st = stats(tr, period)
            st["random"] = random_pct(sim, d, tr, period)
            st["signals"] = len(ss)
            print(name, period); [print("  ", k, v) for k, v in st.items()]
            op = pd.read_csv(ROOT / f"research_pdca/out/trades_{name}_{period}.csv", parse_dates=["entry_time", "post_exit_time"])
            m = tr.merge(op, on=["entry_time", "side"], how="outer", indicator=True, suffixes=("", "_op"))
            print("   MATCH both/left/right:", (m._merge == "both").sum(), (m._merge == "left_only").sum(), (m._merge == "right_only").sum())
            bo = m[m._merge == "both"]
            for x, y in (("entry", "entry_op"), ("stop", "stop_op"), ("target", "target_op"), ("exit_price", "post_exit_price"), ("R", "post_R"), ("pips", "post_pips")):
                print(f"   max|diff| {x}: {np.abs(bo[x] - bo[y]).max():.2e}", end=";")
            print("\n   exit_time mismatches:", (bo.exit_time != bo.post_exit_time).sum(), "reason mismatches:", (bo.why != bo.post_exit_reason).sum())
