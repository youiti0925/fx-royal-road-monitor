"""Independent re-implementation (auditor) of ORB and SWEEP, original / frozen / frozen-scaled, any pair.

Written from the FROZEN text and the 'choices' list of LEDGER.md only; imports nothing from research_pdca/code.
Usage: python indep_x.py PAIR   -> out/xpair/audit/aud_<PAIR>_<METHOD>_<rule>.csv
EURUSD: SWEEP is computed on rows < 2025-07-01 only (rows after that are dropped before anything else).
"""
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
RAW = ROOT / "data" / "ohlc" / "fxcm_m1"
OUT = ROOT / "research_pdca" / "out" / "xpair" / "audit"
NY = ZoneInfo("America/New_York")
LOCK = pd.Timestamp("2025-07-01")
EPS = 1e-9


def pip_size(pair):
    return 0.01 if pair[3:] == "JPY" else 0.0001


def load(pair, before=None):
    fr = []
    for f in sorted(RAW.glob(f"{pair}_m1_*.csv.gz")):
        fr.append(pd.read_csv(f))
    d = pd.concat(fr, ignore_index=True)
    d["ts"] = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f")
    d = d.drop(columns="DateTime")
    if before is not None:
        d = d[d.ts < before]
    d = d.dropna().sort_values("ts", kind="stable").drop_duplicates("ts", keep="first").set_index("ts")
    d.columns = ["bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"]
    bad = ((d <= 0).any(axis=1) | (d.bh < d[["bo", "bc", "bl"]].max(axis=1) - EPS) | (d.bl > d[["bo", "bc"]].min(axis=1) + EPS)
           | (d.ah < d[["ao", "ac", "al"]].max(axis=1) - EPS) | (d.al > d[["ao", "ac"]].min(axis=1) + EPS))
    d = d[~bad]
    loc = d.index.tz_localize("UTC").tz_convert(NY)
    wd, hr = np.asarray(loc.weekday), np.asarray(loc.hour)
    d = d[~((wd == 5) | ((wd == 4) & (hr >= 17)) | ((wd == 6) & (hr < 17)))].copy()
    for a, b in ("ao", "bo"), ("ah", "bh"), ("al", "bl"), ("ac", "bc"):
        d[a] = np.maximum(d[a].values, d[b].values)
    return d


def tday(idx):
    """Trading-day label: NY local date on which the 17:00-to-17:00 day ends."""
    loc = idx.tz_localize("UTC").tz_convert(NY).tz_localize(None)
    return (loc + pd.Timedelta(hours=7)).normalize()


class World:
    def __init__(self, pair, before=None):
        self.pair, self.pip = pair, pip_size(pair)
        m = self.m = load(pair, before)
        self.ts = m.index.values
        self.day = tday(m.index)
        self.A = {c: m[c].values for c in m.columns}
        # weeks: Monday label of the trading day
        wk = (self.day - pd.to_timedelta(self.day.weekday, unit="D")).values
        self.wk = wk
        chg = np.flatnonzero(wk[1:] != wk[:-1])
        ends = np.r_[chg, len(wk) - 1]
        self.week_last = np.repeat(ends, np.diff(np.r_[-1, ends]))
        # daily bid bars, valid = weekday and >= 720 minutes
        g = m.groupby(self.day)
        dd = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "n": g.size()})
        dd = dd[(dd.index.weekday < 5) & (dd.n >= 720)]
        self.valid = dd
        self.vdays = dd.index.values
        # hourly bid bars
        hk = m.index.floor("h")
        gh = m.groupby(hk)
        self.h1 = pd.DataFrame({"h": gh.bh.max(), "l": gh.bl.min(), "c": gh.bc.last()})
        self.h1["tday"] = tday(self.h1.index)

    def prev(self, day):
        """(prev high, prev low, pdir) for trading day `day`, or None.  pdir nan if unknown."""
        k = np.searchsorted(self.vdays, np.datetime64(day)) - 1  # last valid day strictly before
        if k < 0:
            return None
        p = pd.Timestamp(self.vdays[k])
        if (day - p).days > 4:
            return None
        v = self.valid
        pdir = np.nan
        if k >= 1:
            q = pd.Timestamp(self.vdays[k - 1])
            if (p - q).days <= 4:
                pdir = float(np.sign(v.c.iat[k] - v.c.iat[k - 1]))
        return v.h.iat[k], v.l.iat[k], pdir

    def entry(self, sclose):
        t = np.datetime64(sclose, "ns")
        i = int(np.searchsorted(self.ts, t))
        if i >= len(self.ts) or (self.ts[i] - t) > np.timedelta64(60, "m"):
            return None
        d = self.day[i]
        mon = d - pd.Timedelta(days=d.weekday())
        wopen = (mon - pd.Timedelta(days=1) + pd.Timedelta(hours=17)).tz_localize(NY).tz_convert("UTC").tz_localize(None)
        wclose = (mon + pd.Timedelta(days=4, hours=17)).tz_localize(NY).tz_convert("UTC").tz_localize(None)
        te = pd.Timestamp(self.ts[i])
        if te < wopen + pd.Timedelta(hours=2) or te >= wclose - pd.Timedelta(hours=2):
            return None
        return i

    def walk(self, i, side, stop, target, deadline):
        """Minute by minute from the entry bar.  Returns exit index, price, reason."""
        A, ts = self.A, self.ts
        wl = int(self.week_last[i])
        dl = np.datetime64(deadline, "ns")
        k = i
        while True:
            if ts[k] >= dl:
                return k, (A["bo"][k] if side > 0 else A["ao"][k]), "time"
            if side > 0:
                if A["bl"][k] <= stop:
                    return k, min(stop, A["bo"][k]), "stop"
                if A["bh"][k] >= target:
                    return k, target, "target"
            else:
                if A["ah"][k] >= stop:
                    return k, max(stop, A["ao"][k]), "stop"
                if A["al"][k] <= target:
                    return k, target, "target"
            if k == wl:
                return k, (A["bc"][k] if side > 0 else A["ac"][k]), "week_end"
            k += 1


def sweep(w, rule, kscale=1.0, cost=0.3):
    pip = w.pip
    frozen = rule != "original"
    k = kscale if rule == "scaled" else 1.0
    pierce, buf, minstop = 1.2 * k * pip, 2.0 * k * pip, (12.0 * k * pip if frozen else 0.0)
    last_hour = 14 if frozen else 15
    h1 = w.h1[(w.h1.index.hour >= 7) & (w.h1.index.hour <= last_hour)]
    rows = []
    for day, bars in h1.groupby("tday"):
        if day.weekday() >= 5:
            continue
        pv = w.prev(day)
        if pv is None:
            continue
        ph, pl, pdir = pv
        for side, level in ((-1, ph), (1, pl)):
            hit = None
            for t, b in bars.iterrows():
                if side < 0 and b.h >= level + pierce - EPS and b.c < level - EPS:
                    hit = (t, b); break
                if side > 0 and b.l <= level - pierce + EPS and b.c > level + EPS:
                    hit = (t, b); break
            if hit is None:
                continue
            t, b = hit
            if frozen:
                if pdir not in (1.0, -1.0):
                    continue
                if side != pdir and t.hour < 12:
                    continue
            stop = b.h + buf if side < 0 else b.l - buf
            sclose = t + pd.Timedelta(hours=1)
            i = w.entry(sclose)
            if i is None:
                continue
            e = w.A["ao"][i] if side > 0 else w.A["bo"][i]
            risk = side * (e - stop)
            if risk <= EPS or risk < minstop - EPS:
                continue
            target = (ph + pl) / 2
            if side * (target - e) < 0.5 * risk - EPS:
                continue
            te = pd.Timestamp(w.ts[i])
            x, px, why = w.walk(i, side, stop, target, te + pd.Timedelta(hours=24))
            gross = side * (px - e) / pip
            rows.append(dict(signal_bar=t, signal_close=sclose, entry_time=te, exit_time=pd.Timestamp(w.ts[x]), side=side,
                             entry=e, stop=stop, target=target, exit_price=px, exit_reason=why, risk_pips=risk / pip,
                             gross_pips=gross, pips=gross - cost, R=(gross - cost) / (risk / pip)))
    return pd.DataFrame(rows).sort_values("signal_close", kind="stable").reset_index(drop=True)


def orb(w, rule, cost=0.3):
    pip = w.pip
    frozen = rule != "original"
    last_hour = 10 if frozen else 11
    h1 = w.h1
    rows = []
    for date, bars in h1.groupby(h1.index.normalize()):
        asia = bars[bars.index.hour <= 6]
        if len(asia) < 5:
            continue
        if frozen and date.weekday() == 0:
            continue
        if date.weekday() >= 5:
            continue
        hi, lo = asia.h.max(), asia.l.min()
        sig = None
        for t, b in bars[(bars.index.hour >= 7) & (bars.index.hour <= last_hour)].iterrows():
            if b.c > hi + EPS:
                sig = (t, 1); break
            if b.c < lo - EPS:
                sig = (t, -1); break
        if sig is None:
            continue
        t, side = sig
        pv = w.prev(date)  # 07:00-11:59 UTC always lies in the trading day labelled with the same date
        if pv is None or pv[2] != side:
            continue
        stop = (hi + lo) / 2
        sclose = t + pd.Timedelta(hours=1)
        i = w.entry(sclose)
        if i is None:
            continue
        e = w.A["ao"][i] if side > 0 else w.A["bo"][i]
        risk = side * (e - stop)
        if risk <= EPS:
            continue
        te = pd.Timestamp(w.ts[i])
        dl = date + pd.Timedelta(hours=16)
        if te >= dl:
            continue
        target = e + side * risk
        x, px, why = w.walk(i, side, stop, target, dl)
        gross = side * (px - e) / pip
        rows.append(dict(signal_bar=t, signal_close=sclose, entry_time=te, exit_time=pd.Timestamp(w.ts[x]), side=side,
                         entry=e, stop=stop, target=target, exit_price=px, exit_reason=why, risk_pips=risk / pip,
                         gross_pips=gross, pips=gross - cost, R=(gross - cost) / (risk / pip)))
    return pd.DataFrame(rows)


def median_range(pair):
    w = World(pair, before=pd.Timestamp("2024-01-05"))
    v = w.valid[(w.valid.index.year >= 2022) & (w.valid.index.year <= 2023)]
    return float(((v.h - v.l) / w.pip).median())


if __name__ == "__main__":
    pair = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    k = median_range(pair) / median_range("EURUSD")
    print(pair, "pip", pip_size(pair), "k", round(k, 4), flush=True)
    if pair == "EURUSD":
        w = World(pair, before=LOCK)          # SWEEP never sees rows from 2025-07-01 on
        assert w.m.index.max() < LOCK
        for rule in ("original", "frozen"):
            sweep(w, rule).to_csv(OUT / f"aud_{pair}_SWEEP_{rule}.csv", index=False)
        w = World(pair)                        # ORB: CONFIRM already opened
        for rule in ("original", "frozen"):
            orb(w, rule).to_csv(OUT / f"aud_{pair}_ORB_{rule}.csv", index=False)
    else:
        w = World(pair)
        for rule in ("original", "frozen", "scaled"):
            sweep(w, rule, k).to_csv(OUT / f"aud_{pair}_SWEEP_{rule}.csv", index=False)
        for rule in ("original", "frozen"):
            orb(w, rule).to_csv(OUT / f"aud_{pair}_ORB_{rule}.csv", index=False)
    print(pair, "done", w.m.index.min(), w.m.index.max(), flush=True)
