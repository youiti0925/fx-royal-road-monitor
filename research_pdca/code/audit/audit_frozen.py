"""Auditor's independent implementation of the FROZEN SWEEP and ORB rules (written from the FROZEN text,
no import from the operator's code).  Plain loops on purpose.

  python audit_frozen.py                      TRAIN and TEST for SWEEP and ORB (lock closed)
  PDCA_OPEN_CONFIRM=1 python audit_frozen.py  additionally ORB (frozen and baseline) on CONFIRM.
                                              SWEEP is never evaluated on CONFIRM (the ledger did not open it).
Writes research_pdca/out/audit/*.csv and audit_summary.json.
"""
import glob
import json
import os
import sys
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUTDIR = ROOT / "research_pdca" / "out" / "audit"
PIP = 1e-4
EPS = 1e-9
LOCK = pd.Timestamp("2025-07-01")
OPEN = os.environ.get("PDCA_OPEN_CONFIRM") == "1"
NY = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")
SEED = 777


# ---------------------------------------------------------------- data
def load():
    frames = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/EURUSD_m1_*.csv.gz"))):
        year = int(f.split("_")[-1][:4])
        if not OPEN and year > 2025:
            continue
        x = pd.read_csv(f)
        x["ts"] = pd.to_datetime(x["DateTime"], format="%m/%d/%Y %H:%M:%S.%f")
        if not OPEN:
            x = x[x.ts < LOCK]
        frames.append(x.drop(columns="DateTime"))
    d = pd.concat(frames).dropna().sort_values("ts", kind="stable").drop_duplicates("ts").set_index("ts")
    if not OPEN:
        assert d.index.max() < LOCK, "locked rows present"
    d.columns = ["bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"]
    ok = (d > 0).all(axis=1) & (d.bh >= d[["bo", "bc", "bl"]].max(axis=1) - EPS) & (d.bl <= d[["bo", "bc"]].min(axis=1) + EPS) \
        & (d.ah >= d[["ao", "ac", "al"]].max(axis=1) - EPS) & (d.al <= d[["ao", "ac"]].min(axis=1) + EPS)
    d = d[ok]
    # trading-day label: the New York date on which the 17:00-to-17:00 day ends
    ny = d.index.tz_localize("UTC").tz_convert(NY)
    label = pd.DatetimeIndex(ny.tz_localize(None).normalize()) + pd.to_timedelta((ny.hour >= 17).astype(int), unit="D")
    keep = label.weekday < 5
    d, label = d[keep].copy(), label[keep]
    for a, b in (("ao", "bo"), ("ah", "bh"), ("al", "bl"), ("ac", "bc")):
        d[a] = np.maximum(d[a], d[b])
    d["label"] = label
    return d


def ny_to_utc(naive):
    return pd.Timestamp(naive.to_pydatetime().replace(tzinfo=NY).astimezone(UTC).replace(tzinfo=None))


class World:
    def __init__(self, d):
        self.d = d
        self.ts = d.index.values
        self.a = {c: d[c].values for c in ["bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"]}
        self.label = d.label.values
        lab = pd.DatetimeIndex(d.label)
        self.monday = (lab - pd.to_timedelta(lab.weekday, unit="D")).values
        # last bar index of each week
        self.week_last = {}
        for i, m in enumerate(self.monday):
            self.week_last[m] = i
        # daily table
        g = d.groupby("label")
        day = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "n": g.size()})
        self.days = list(day.index)
        valid = day[day.n >= 720]
        vlist = list(valid.index)
        self.ref = {}  # day -> (ph, pl, pdir)
        for dday in self.days:
            k = np.searchsorted(valid.index.values, np.datetime64(dday)) - 1  # last valid strictly before
            if k < 0:
                continue
            p = vlist[k]
            if (dday - p).days > 4:
                continue
            pdir = np.nan
            if k >= 1 and (p - vlist[k - 1]).days <= 4:
                pdir = float(np.sign(valid.c.iloc[k] - valid.c.iloc[k - 1]))
            self.ref[dday] = (valid.h.iloc[k], valid.l.iloc[k], pdir)
        # H1 bid bars
        hr = d.index.floor("h")
        g = d.groupby(hr)
        self.h1 = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "label": g.label.first()})

    # ---- execution
    def entry(self, sig_close):
        i = int(np.searchsorted(self.ts, np.datetime64(sig_close)))
        if i >= len(self.ts):
            return None
        t = pd.Timestamp(self.ts[i])
        if t - sig_close > pd.Timedelta(minutes=60):
            return None
        mon = pd.Timestamp(self.monday[i])
        w_open = ny_to_utc(mon - timedelta(days=1) + timedelta(hours=17))
        w_close = ny_to_utc(mon + timedelta(days=4, hours=17))
        if not (w_open + pd.Timedelta(hours=2) <= t < w_close - pd.Timedelta(hours=2)):
            return None
        return i

    def walk(self, i, side, stop, target, deadline):
        """minute by minute from the entry bar; returns (k, price, reason)"""
        a = self.a
        wl = self.week_last[self.monday[i]]
        dl = np.datetime64(deadline)
        for k in range(i, wl + 1):
            if self.ts[k] >= dl:
                return k, (a["bo"][k] if side > 0 else a["ao"][k]), "time"
            if side > 0:
                if a["bl"][k] <= stop:
                    return k, min(stop, a["bo"][k]), "stop"
                if a["bh"][k] >= target:
                    return k, target, "target"
            else:
                if a["ah"][k] >= stop:
                    return k, max(stop, a["ao"][k]), "stop"
                if a["al"][k] <= target:
                    return k, target, "target"
        return wl, (a["bc"][wl] if side > 0 else a["ac"][wl]), "week_end"

    def walk_fast(self, i, side, stop, target, deadline):
        """vectorised twin of walk (used for the random-entry control; checked equal on the real trades)"""
        a = self.a
        wl = self.week_last[self.monday[i]]
        j = int(np.searchsorted(self.ts, np.datetime64(deadline)))
        end = min(j, wl + 1)
        if side > 0:
            hs, ht = a["bl"][i:end] <= stop, a["bh"][i:end] >= target
        else:
            hs, ht = a["ah"][i:end] >= stop, a["al"][i:end] <= target
        n = end - i
        ks = int(hs.argmax()) if n > 0 and hs.any() else n
        kt = int(ht.argmax()) if n > 0 and ht.any() else n
        if ks < n and ks <= kt:
            k = i + ks
            return k, (min(stop, a["bo"][k]) if side > 0 else max(stop, a["ao"][k])), "stop"
        if kt < n:
            return i + kt, target, "target"
        if j <= wl:
            return j, (a["bo"][j] if side > 0 else a["ao"][j]), "time"
        return wl, (a["bc"][wl] if side > 0 else a["ac"][wl]), "week_end"


# ---------------------------------------------------------------- rules
def sweep_frozen(w: World, cost=0.3, baseline=False):
    h1 = w.h1
    last_hour = 15 if baseline else 14
    trades, skipped = [], {}
    win = h1[(h1.index.hour >= 7) & (h1.index.hour <= last_hour)]
    for day, bars in win.groupby("label"):
        if day not in w.ref:
            continue
        ph, pl, pdir = w.ref[day]
        for side, level in ((-1, ph), (1, pl)):
            first = None
            for t, b in bars.iterrows():
                if side < 0 and b.h >= level + 1.2 * PIP - EPS and b.c < level - EPS:
                    first = (t, b)
                    break
                if side > 0 and b.l <= level - 1.2 * PIP + EPS and b.c > level + EPS:
                    first = (t, b)
                    break
            if first is None:
                continue
            t, b = first
            if not baseline:
                if not (pdir == 1 or pdir == -1):
                    skipped["no_pdir"] = skipped.get("no_pdir", 0) + 1
                    continue
                if side != pdir and t.hour not in (12, 13, 14):
                    skipped["against_pdir_morning"] = skipped.get("against_pdir_morning", 0) + 1
                    continue
            stop = b.h + 2 * PIP if side < 0 else b.l - 2 * PIP
            sig_close = t + pd.Timedelta(hours=1)
            i = w.entry(sig_close)
            if i is None:
                skipped["no_entry"] = skipped.get("no_entry", 0) + 1
                continue
            fill = w.a["ao"][i] if side > 0 else w.a["bo"][i]
            risk = side * (fill - stop)
            if risk <= EPS:
                skipped["beyond_stop"] = skipped.get("beyond_stop", 0) + 1
                continue
            if not baseline and risk < 12.0 * PIP - EPS:
                skipped["stop_under_12"] = skipped.get("stop_under_12", 0) + 1
                continue
            target = (ph + pl) / 2
            if side * (target - fill) < 0.5 * risk - EPS:
                skipped["target_too_close"] = skipped.get("target_too_close", 0) + 1
                continue
            te = pd.Timestamp(w.ts[i])
            deadline = te + pd.Timedelta(hours=24)
            k, px, why = w.walk(i, side, stop, target, deadline)
            assert (k, px, why) == w.walk_fast(i, side, stop, target, deadline)
            gross = side * (px - fill) / PIP
            trades.append(dict(method="SWEEP", signal_bar=t, signal_close=sig_close, entry_time=te, exit_time=pd.Timestamp(w.ts[k]),
                               side=side, entry=fill, stop=stop, target=target, exit_price=px, exit_reason=why,
                               risk_pips=risk / PIP, gross_pips=gross, pips=gross - cost, R=(gross - cost) / (risk / PIP),
                               rule="24h"))
    return pd.DataFrame(trades).sort_values("signal_close").reset_index(drop=True), skipped


def orb(w: World, cost=0.3, baseline=False, need_asia_bars=5):
    h1 = w.h1
    last_hour = 11 if baseline else 10
    trades = []
    for date, bars in h1.groupby(h1.index.normalize()):
        asia = bars[bars.index.hour <= 6]
        if len(asia) < max(need_asia_bars, 1):
            continue
        if date not in w.ref:
            continue
        if not baseline and date.weekday() == 0:
            continue
        hi, lo = asia.h.max(), asia.l.min()
        mid = (hi + lo) / 2
        sig = None
        for t, b in bars[(bars.index.hour >= 7) & (bars.index.hour <= last_hour)].iterrows():
            if b.c > hi + EPS:
                sig = (t, 1)
                break
            if b.c < lo - EPS:
                sig = (t, -1)
                break
        if sig is None:
            continue
        t, side = sig
        if w.ref[date][2] != side:
            continue
        sig_close = t + pd.Timedelta(hours=1)
        i = w.entry(sig_close)
        if i is None:
            continue
        fill = w.a["ao"][i] if side > 0 else w.a["bo"][i]
        risk = side * (fill - mid)
        if risk <= EPS:
            continue
        target = fill + side * risk
        deadline = date + pd.Timedelta(hours=16)
        te = pd.Timestamp(w.ts[i])
        if te >= deadline:
            continue
        k, px, why = w.walk(i, side, mid, target, deadline)
        assert (k, px, why) == w.walk_fast(i, side, mid, target, deadline)
        gross = side * (px - fill) / PIP
        trades.append(dict(method="ORB", signal_bar=t, signal_close=sig_close, entry_time=te, exit_time=pd.Timestamp(w.ts[k]),
                           side=side, entry=fill, stop=mid, target=target, exit_price=px, exit_reason=why,
                           risk_pips=risk / PIP, gross_pips=gross, pips=gross - cost, R=(gross - cost) / (risk / PIP),
                           rule="16utc"))
    return pd.DataFrame(trades).sort_values("signal_close").reset_index(drop=True)


# ---------------------------------------------------------------- statistics
def wilson(k, n):
    z = 1.959964
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return 100 * (mid - half), 100 * (mid + half)


def boot(tr, col, months, rng):
    key = tr.entry_time.dt.to_period("M")
    blocks = [tr[col][key == m].values for m in months]
    out = []
    for _ in range(2000):
        pick = rng.integers(0, len(blocks), len(blocks))
        v = np.concatenate([blocks[p] for p in pick])
        if len(v):
            out.append(v.mean())
    return [float(x) for x in np.percentile(out, [2.5, 97.5])]


def random_control(w: World, tr, a, b, cost=0.3, n=1000):
    rng = np.random.default_rng(SEED)
    dates = pd.date_range(a, b - pd.Timedelta(days=1), freq="B")
    pools = {}
    sims = np.zeros((n, len(tr)))
    for c, t in enumerate(tr.itertuples(index=False)):
        hour = t.entry_time.hour
        if hour not in pools:
            pools[hour] = [i for i in (w.entry(dd + pd.Timedelta(hours=hour)) for dd in dates) if i is not None]
        pool = pools[hour]
        sd, td = abs(t.entry - t.stop), abs(t.target - t.entry)
        pick = rng.integers(0, len(pool), n)
        cache = {}
        for u in set(pick.tolist()):
            i = pool[u]
            e = w.a["ao"][i] if t.side > 0 else w.a["bo"][i]
            te = pd.Timestamp(w.ts[i])
            dl = te + pd.Timedelta(hours=24) if t.rule == "24h" else te.normalize() + pd.Timedelta(hours=16)
            if te >= dl:
                dl = te + pd.Timedelta(minutes=1)
            _, px, _ = w.walk_fast(i, t.side, e - t.side * sd, e + t.side * td, dl)
            cache[u] = (t.side * (px - e) / PIP - cost) / (sd / PIP)
        sims[:, c] = [cache[u] for u in pick.tolist()]
    m = sims.mean(axis=1)
    return float(m.mean()), float((m < tr.R.mean()).mean() * 100)


def stats(w, tr, a, b):
    tr = tr.sort_values("entry_time")
    months = list(pd.period_range(a, b - pd.Timedelta(days=1), freq="M"))
    n = len(tr)
    win = (tr.pips > 0).values
    k = int(win.sum())
    aw, al = tr.R[win].mean(), -tr.R[~win].mean()
    streak = worst_streak = 0
    for x in win:
        streak = 0 if x else streak + 1
        worst_streak = max(worst_streak, streak)
    eq, peak, dd = 0.0, 0.0, 0.0
    for r in tr.R:
        eq += r
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    rng = np.random.default_rng(SEED)
    lo, hi = wilson(k, n)
    rmean, rpct = random_control(w, tr, a, b)
    s = dict(n=n, per_month=round(n / len(months), 1), win=round(100 * k / n, 1), wilson=[round(lo, 1), round(hi, 1)],
             breakeven=round(100 * al / (aw + al), 1), avg_win=round(aw, 2), avg_loss=round(al, 2),
             meanR=round(tr.R.mean(), 3), ciR=[round(x, 3) for x in boot(tr, "R", months, rng)],
             mean_pips=round(tr.pips.mean(), 2), ci_pips=[round(x, 2) for x in boot(tr, "pips", months, rng)],
             totalR=round(tr.R.sum(), 1), pf_R=round(tr.R[tr.R > 0].sum() / -tr.R[tr.R <= 0].sum(), 2),
             streak=worst_streak, worstR=round(tr.R.min(), 2), maxdd=round(dd, 1), below_1p2=int((tr.R < -1.2).sum()),
             exits={r: int((tr.exit_reason == r).sum()) for r in ("stop", "target", "time", "week_end")},
             years={int(y): [len(g), round(g.R.mean(), 3)] for y, g in tr.groupby(tr.entry_time.dt.year)},
             long=[int((tr.side > 0).sum()), round(tr.R[tr.side > 0].mean(), 3)],
             short=[int((tr.side < 0).sum()), round(tr.R[tr.side < 0].mean(), 3)],
             cost0=round(((tr.gross_pips) / tr.risk_pips).mean(), 3), cost08=round(((tr.gross_pips - 0.8) / tr.risk_pips).mean(), 3),
             random_mean=round(rmean, 3), random_pct=round(rpct))
    return s


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    d = load()
    w = World(d)
    end = pd.Timestamp(w.ts.max()).normalize() + pd.Timedelta(days=1)
    periods = {"TRAIN": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-01-01")), "TEST": (pd.Timestamp("2024-01-01"), LOCK)}
    runs = {}
    if OPEN:
        periods["CONFIRM"] = (LOCK, end)
        runs = {"ORB_final": orb(w), "ORB_baseline": orb(w, baseline=True), "ORB_final_noAsiaBarRule": orb(w, need_asia_bars=0)}
        tag = "open"
    else:
        sw, skipped = sweep_frozen(w)
        swb, _ = sweep_frozen(w, baseline=True)
        runs = {"SWEEP_final": sw, "SWEEP_baseline": swb, "ORB_final": orb(w), "ORB_baseline": orb(w, baseline=True),
                "ORB_final_noAsiaBarRule": orb(w, need_asia_bars=0)}
        print("SWEEP skips", skipped)
        tag = "closed"
    summary = {"data_last": str(pd.Timestamp(w.ts.max())), "rows": len(d)}
    for name, tr in runs.items():
        for p, (a, b) in periods.items():
            if OPEN and name.startswith("SWEEP"):
                raise SystemExit("SWEEP must not be evaluated with the lock open")
            g = tr[(tr.signal_close >= a) & (tr.signal_close < b)]
            g.to_csv(OUTDIR / f"audit_{name}_{p}_{tag}.csv", index=False)
            summary[f"{name} {p}"] = stats(w, g, a, b)
            print(name, p, json.dumps(summary[f"{name} {p}"]))
            sys.stdout.flush()
    (OUTDIR / f"audit_summary_{tag}.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
