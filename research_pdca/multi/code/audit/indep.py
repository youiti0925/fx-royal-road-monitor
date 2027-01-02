"""Auditor's independent implementation of the FROZEN multi-pair rules (ORB and SWEEP) and of the originals.

Written from the rule text in LEDGER_MULTI.md ("FROZEN (judge, after rounds 1 and 2)").  It imports nothing from
research_pdca/code or multi/code: raw CSV -> cleaning -> bars -> signals -> minute-by-minute execution -> trades.

  python indep.py PAIR            one of the five development pairs (ORB and SWEEP, original and frozen)
  python indep.py PAIR holdout    one of the six holdout pairs (ORB only; allowed only because the ledger records
                                  the single opening of the holdout directory at 2026-12-23 11:21 UTC)
Output: multi/out/audit/indep_<PAIR>.pkl
"""
import pickle
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
DEV_DIR = ROOT / "data" / "ohlc" / "fxcm_m1"
HOLD_DIR = ROOT / "data" / "ohlc" / "fxcm_m1_holdout"   # read only in "holdout" mode (ledger: opened 11:21 UTC)
OUT = ROOT / "research_pdca" / "multi" / "out" / "audit"
NY = ZoneInfo("America/New_York")
ONE_H = np.timedelta64(1, "h")
SPANS = [("TRAIN", "2022-01-01", "2024-01-01"), ("TEST", "2024-01-01", "2025-07-01"), ("LATE", "2025-07-01", "2027-01-01")]


def span_of(ts):
    for name, a, b in SPANS:
        if pd.Timestamp(a) <= ts < pd.Timestamp(b):
            return name
    return None


def read_minutes(pair, folder):
    frames = []
    for f in sorted(folder.glob(f"{pair}_m1_*.csv.gz")):
        frames.append(pd.read_csv(f))
    raw = pd.concat(frames, ignore_index=True)
    raw["t"] = pd.to_datetime(raw["DateTime"], format="%m/%d/%Y %H:%M:%S.%f")
    names = {"BidOpen": "bo", "BidHigh": "bh", "BidLow": "bl", "BidClose": "bc",
             "AskOpen": "ao", "AskHigh": "ah", "AskLow": "al", "AskClose": "ac"}
    raw = raw.rename(columns=names)[["t"] + list(names.values())].dropna()
    raw = raw.sort_values("t", kind="stable").drop_duplicates("t", keep="first").set_index("t")
    v = raw
    broken = ((v <= 0).any(axis=1)
              | (v.bh + 1e-9 < np.maximum(np.maximum(v.bo, v.bc), v.bl)) | (v.bl - 1e-9 > np.minimum(v.bo, v.bc))
              | (v.ah + 1e-9 < np.maximum(np.maximum(v.ao, v.ac), v.al)) | (v.al - 1e-9 > np.minimum(v.ao, v.ac)))
    raw = raw[~broken]
    loc = raw.index.tz_localize("UTC").tz_convert(NY)
    wd, hr = np.asarray(loc.weekday), np.asarray(loc.hour)
    closed = (wd == 5) | ((wd == 4) & (hr >= 17)) | ((wd == 6) & (hr < 17))
    raw = raw[~closed].copy()
    for a, b in (("ao", "bo"), ("ah", "bh"), ("al", "bl"), ("ac", "bc")):   # ask never below bid
        raw[a] = np.maximum(raw[a].values, raw[b].values)
    return raw


class Mkt:
    def __init__(self, pair, folder):
        self.pair = pair
        self.pip = 0.01 if pair.endswith("JPY") else 0.0001
        m = read_minutes(pair, folder)
        self.m = m
        self.t = m.index.values.astype("datetime64[ns]")
        self.bo, self.bh, self.bl, self.bc = (m[c].values for c in ("bo", "bh", "bl", "bc"))
        self.ao, self.ah, self.al, self.ac = (m[c].values for c in ("ao", "ah", "al", "ac"))
        # trading day: ends 17:00 New York, labelled by the date on which it ends
        ny = m.index.tz_localize("UTC").tz_convert(NY).tz_localize(None)
        self.tday = (ny + pd.Timedelta(hours=7)).normalize()
        monday = self.tday - pd.to_timedelta(self.tday.weekday, unit="D")
        self.week = monday.values
        chg = np.flatnonzero(self.week[1:] != self.week[:-1])
        ends = np.r_[chg, len(self.week) - 1]
        self.week_last = ends[np.searchsorted(ends, np.arange(len(self.week)))]
        # nominal week open/close in UTC for every bar
        mon = pd.DatetimeIndex(monday)
        op = (mon - pd.Timedelta(days=1) + pd.Timedelta(hours=17)).tz_localize(NY).tz_convert("UTC").tz_localize(None)
        cl = (mon + pd.Timedelta(days=4, hours=17)).tz_localize(NY).tz_convert("UTC").tz_localize(None)
        self.ok_from = (op + pd.Timedelta(hours=2)).values
        self.ok_until = (cl - pd.Timedelta(hours=2)).values
        # H1 bid bars on UTC hours
        g = m.groupby(m.index.floor("h"))
        self.h1 = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last()})
        self.h1["tday"] = pd.Series(np.asarray(self.tday), index=m.index).groupby(m.index.floor("h")).first()
        # daily bars per trading day (weekdays; valid = at least 720 minutes)
        gd = m.groupby(np.asarray(self.tday))
        d = pd.DataFrame({"h": gd.bh.max(), "l": gd.bl.min(), "c": gd.bc.last(), "n": gd.size()})
        d = d[d.index.weekday < 5]
        self.days_all = d
        self.valid = d[d.n >= 720]

    def prev_day(self, day):
        """(prev high, prev low, pdir) from the last valid trading day strictly before `day`; None if stale/missing."""
        v = self.valid
        k = v.index.searchsorted(day)  # number of valid days strictly before
        if k == 0:
            return None
        p = v.index[k - 1]
        if (day - p).days > 4:
            return None
        pdir = np.nan
        if k >= 2 and (p - v.index[k - 2]).days <= 4:
            pdir = np.sign(v.c.iat[k - 1] - v.c.iat[k - 2])
        return v.h.iat[k - 1], v.l.iat[k - 1], pdir

    def adr20(self, day):
        v = self.valid
        k = v.index.searchsorted(day)
        r = (v.h.values - v.l.values)[max(0, k - 20):k]
        return r.mean() if len(r) >= 15 else np.nan

    def enter(self, signal_close):
        t = np.datetime64(signal_close, "ns")
        i = int(np.searchsorted(self.t, t))
        if i >= len(self.t) or self.t[i] - t > ONE_H:
            return None
        if not (self.ok_from[i] <= self.t[i] < self.ok_until[i]):
            return None
        return i

    def walk(self, i, side, stop, target, deadline):
        """Minute by minute from bar i.  Returns (index, price, reason)."""
        j = int(np.searchsorted(self.t, np.datetime64(deadline, "ns")))
        wl = int(self.week_last[i])
        end = min(j, wl + 1)
        for k in range(i, end):
            if side > 0:
                if self.bl[k] <= stop:
                    return k, min(stop, self.bo[k]), "stop"
                if self.bh[k] >= target:
                    return k, target, "target"
            else:
                if self.ah[k] >= stop:
                    return k, max(stop, self.ao[k]), "stop"
                if self.al[k] <= target:
                    return k, target, "target"
        if j <= wl:
            return j, (self.bo[j] if side > 0 else self.ao[j]), "time"
        return wl, (self.bc[wl] if side > 0 else self.ac[wl]), "week_end"

    def walk_fast(self, i, side, stop, target, deadline):
        """Same as walk, vectorised (used for the random-entry draws; checked against walk on real trades)."""
        j = int(np.searchsorted(self.t, np.datetime64(deadline, "ns")))
        wl = int(self.week_last[i])
        end = min(j, wl + 1)
        if side > 0:
            s, g = self.bl[i:end] <= stop, self.bh[i:end] >= target
        else:
            s, g = self.ah[i:end] >= stop, self.al[i:end] <= target
        hit = s | g
        if hit.any():
            k = int(hit.argmax())
            if s[k]:
                return i + k, (min(stop, self.bo[i + k]) if side > 0 else max(stop, self.ao[i + k])), "stop"
            return i + k, target, "target"
        if j <= wl:
            return j, (self.bo[j] if side > 0 else self.ao[j]), "time"
        return wl, (self.bc[wl] if side > 0 else self.ac[wl]), "week_end"

    def trade(self, method, sig_bar, side, stop, target_price=None, timeout_h=None, deadline=None, extra=None):
        sc = sig_bar + pd.Timedelta(hours=1)
        i = self.enter(sc)
        if i is None:
            return None
        entry = self.ao[i] if side > 0 else self.bo[i]
        risk = side * (entry - stop)
        if risk <= 1e-9:
            return None
        if target_price is None:
            target = entry + side * risk
        else:
            target = target_price
            if side * (target - entry) < 0.5 * risk - 1e-9:
                return None
        et = pd.Timestamp(self.t[i])
        if deadline is not None and et >= deadline:
            return None
        dl = et + pd.Timedelta(hours=timeout_h) if timeout_h else deadline
        k, px, why = self.walk(i, side, stop, target, dl)
        k2, px2, why2 = self.walk_fast(i, side, stop, target, dl)
        assert (k, px, why) == (k2, px2, why2)
        gross = side * (px - entry) / self.pip
        rp = risk / self.pip
        row = {"pair": self.pair, "method": method, "signal_bar": sig_bar, "signal_close": sc, "entry_time": et,
               "exit_time": pd.Timestamp(self.t[k]), "side": side, "entry": entry, "stop": stop, "target": target,
               "exit_price": px, "reason": why, "risk_pips": rp, "gross_pips": gross,
               "R": (gross - 0.3) / rp, "R08": (gross - 0.8) / rp, "span": span_of(sc), "tday_entry": self.tday[i]}
        row.update(extra or {})
        return row


def orb(mk, last_hour, skip_monday, bar_filter):
    h1 = mk.h1
    rng = (h1.h - h1.l)
    hours = h1.index.hour
    out = []
    for date, bars in h1.groupby(h1.index.normalize()):
        asia = bars[bars.index.hour <= 6]
        if len(asia) < 5:
            continue
        if skip_monday and date.weekday() == 0:
            continue
        hi, lo = asia.h.max(), asia.l.min()
        win = bars[(bars.index.hour >= 7) & (bars.index.hour <= last_hour)]
        first = None
        for t, b in win.iterrows():
            if b.c > hi + 1e-9:
                first = (t, 1)
                break
            if b.c < lo - 1e-9:
                first = (t, -1)
                break
        if first is None:
            continue
        t, side = first
        pv = mk.prev_day(date)
        if pv is None or not (pv[2] == side):
            continue
        # break-bar size percentile against the pair's own H1 ranges of the previous 60 calendar days
        a, b_ = h1.index.searchsorted(t - pd.Timedelta(days=60)), h1.index.searchsorted(t)
        hist = rng.values[a:b_]
        pctl = float((hist <= rng.at[t]).mean() * 100) if len(hist) >= 20 else np.nan
        if bar_filter and not (np.isnan(pctl) or pctl >= 80):
            continue
        row = mk.trade("ORB", t, side, (hi + lo) / 2, deadline=date + pd.Timedelta(hours=16), extra={"pctl": pctl})
        if row:
            out.append(row)
    return pd.DataFrame(out)


def sweep(mk, min_stop_adr):
    h1 = mk.h1
    win = h1[(h1.index.hour >= 7) & (h1.index.hour <= 15)]
    out = []
    for day, bars in win.groupby("tday"):
        if day.weekday() >= 5:
            continue
        pv = mk.prev_day(day)
        if pv is None:
            continue
        ph, pl, _ = pv
        for side, level in ((-1, ph), (1, pl)):
            hit = None
            for t, b in bars.iterrows():
                if side < 0 and b.h >= level + 1.2 * mk.pip - 1e-9 and b.c < level - 1e-9:
                    hit = (t, b.h + 2 * mk.pip)
                    break
                if side > 0 and b.l <= level - 1.2 * mk.pip + 1e-9 and b.c > level + 1e-9:
                    hit = (t, b.l - 2 * mk.pip)
                    break
            if hit is None:
                continue
            t, stop = hit
            row = mk.trade("SWEEP", t, side, stop, target_price=(ph + pl) / 2, timeout_h=24,
                           deadline=t + pd.Timedelta(hours=26))
            if not row:
                continue
            adr = mk.adr20(row["tday_entry"])
            row["stop_over_adr"] = row["risk_pips"] * mk.pip / adr if np.isfinite(adr) else np.nan
            if min_stop_adr and np.isfinite(row["stop_over_adr"]) and row["stop_over_adr"] < min_stop_adr:
                continue
            out.append(row)
    return pd.DataFrame(out).sort_values("signal_close", kind="stable").reset_index(drop=True)


def random_draws(mk, tr, n=400, seed=991):
    """Auditor's own random-entry benchmark: for each trade, n random weekdays of the SAME span and pair, entry at the
    same UTC hour, same side, same stop and target distance, same exit rule, same cost.  Returns (n, trades)."""
    rng = np.random.default_rng(seed)
    last = pd.Timestamp(mk.t[-1]).normalize()
    out = np.full((n, len(tr)), np.nan)
    pools = {}
    for c, r in enumerate(tr.itertuples(index=False)):
        key = (r.span, r.entry_time.hour)
        if key not in pools:
            a, b = [(pd.Timestamp(x), pd.Timestamp(y)) for nm, x, y in SPANS if nm == r.span][0]
            days = pd.date_range(a, min(b - pd.Timedelta(days=1), last), freq="B")
            idx = [mk.enter(d + pd.Timedelta(hours=r.entry_time.hour)) for d in days]
            pools[key] = [i for i in idx if i is not None]
        pool = pools[key]
        sd, td = abs(r.entry - r.stop), abs(r.target - r.entry)
        pick = rng.integers(0, len(pool), n)
        memo = {}
        for u in np.unique(pick):
            i = pool[u]
            et = pd.Timestamp(mk.t[i])
            dl = et + pd.Timedelta(hours=24) if r.method == "SWEEP" else et.normalize() + pd.Timedelta(hours=16)
            e = mk.ao[i] if r.side > 0 else mk.bo[i]
            _, px, _ = mk.walk_fast(i, r.side, e - r.side * sd, e + r.side * td, dl)
            memo[u] = (r.side * (px - e) / mk.pip - 0.3) / (sd / mk.pip)
        out[:, c] = [memo[u] for u in pick]
    return out


def main():
    pair = sys.argv[1]
    hold = len(sys.argv) > 2 and sys.argv[2] == "holdout"
    mk = Mkt(pair, HOLD_DIR if hold else DEV_DIR)
    res = {"pair": pair, "last": pd.Timestamp(mk.t[-1]), "rows": len(mk.t)}
    res["ORB", "original"] = orb(mk, 11, False, False)
    res["ORB", "frozen"] = orb(mk, 10, True, True)
    res["ORB", "frozen_noMO1"] = orb(mk, 10, True, False)
    for k in ("original", "frozen"):
        res["ORB", k, "draws"] = random_draws(mk, res["ORB", k])
    if not hold:
        res["SWEEP", "original"] = sweep(mk, None)
        res["SWEEP", "frozen"] = sweep(mk, 0.12)
        res["SWEEP", "frozen", "draws"] = random_draws(mk, res["SWEEP", "frozen"], n=200)
    OUT.mkdir(parents=True, exist_ok=True)
    pickle.dump(res, open(OUT / f"indep_{pair}.pkl", "wb"))
    print(pair, {k: len(v) for k, v in res.items() if isinstance(v, pd.DataFrame)}, flush=True)


if __name__ == "__main__":
    main()
