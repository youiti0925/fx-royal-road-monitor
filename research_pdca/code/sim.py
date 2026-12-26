"""1-minute execution on real quotes: long buys ask / sells bid, short sells bid / buys ask.

Both stop and target in one bar -> stop.  Gap through stop fills at the worse open.  Target fills at the
target price.  Optional profit lock (trigger_r, lock_r): after a bar's favourable extreme reaches
entry + trigger_r * R, the stop is at entry + lock_r * R from the NEXT bar on (exit reason "lock").  Extra cost (markup) is subtracted per round trip, default 0.3 pips.
"""
import numpy as np
import pandas as pd

from data import PIP, guard, load_m1, trading_day, week_bounds

COST_PIPS = 0.3
MAX_ENTRY_DELAY = np.timedelta64(60, "m")


class Market:
    def __init__(self, m1: pd.DataFrame | None = None):
        m1 = load_m1() if m1 is None else m1
        guard(m1.index)
        self.m1 = m1
        self.ts = m1.index.values.astype("datetime64[ns]")
        for c in m1.columns:
            setattr(self, c, m1[c].values)
        self.day = trading_day(m1.index)
        week = (self.day - pd.to_timedelta(self.day.weekday, unit="D")).values
        last = np.r_[np.flatnonzero(week[1:] != week[:-1]), len(week) - 1]
        self.week_last = np.repeat(last, np.diff(np.r_[-1, last]))
        self._bounds = {}

    def entry_index(self, signal_close):
        """First 1-minute bar at/after the signal bar's close; None if not allowed (reason returned)."""
        t = np.datetime64(signal_close, "ns")
        i = int(np.searchsorted(self.ts, t))
        if i >= len(self.ts) or self.ts[i] - t > MAX_ENTRY_DELAY:
            return None, "no_bar"
        day = self.day[i]
        if day not in self._bounds:
            o, c = week_bounds(day)
            self._bounds[day] = (np.datetime64(o + pd.Timedelta(hours=2), "ns"),
                                 np.datetime64(c - pd.Timedelta(hours=2), "ns"))
        lo, hi = self._bounds[day]
        if not (lo <= self.ts[i] < hi):
            return None, "week_edge"
        return i, None

    def run(self, i, side, stop, target, deadline, lock=None):
        """Enter at bar i's open. Returns (exit_index, exit_price, reason)."""
        deadline = np.datetime64(deadline, "ns")
        j = int(np.searchsorted(self.ts, deadline))
        wl = int(self.week_last[i])
        end = min(j, wl + 1)
        if side > 0:
            hs, ht = self.bl[i:end] <= stop, self.bh[i:end] >= target
        else:
            hs, ht = self.ah[i:end] >= stop, self.al[i:end] <= target
        n = end - i
        ks = int(hs.argmax()) if n and hs.any() else n
        kt = int(ht.argmax()) if n and ht.any() else n
        if lock is not None:
            entry = self.entry_price(i, side)
            risk = side * (entry - stop)
            trigger, moved = entry + side * lock[0] * risk, entry + side * lock[1] * risk
            reach = (self.bh[i:end] >= trigger - 1e-9) if side > 0 else (self.al[i:end] <= trigger + 1e-9)
            kl = int(reach.argmax()) if n and reach.any() else n
            if kl < n and kl < ks and kl < kt:  # still open after the trigger bar
                a = i + kl + 1
                hm = self.bl[a:end] <= moved if side > 0 else self.ah[a:end] >= moved
                km = kl + 1 + int(hm.argmax()) if len(hm) and hm.any() else n
                if km < n and km <= kt:
                    k = i + km
                    return k, (min(moved, self.bo[k]) if side > 0 else max(moved, self.ao[k])), "lock"
                ks = n  # the original stop lies beyond the moved one: it cannot be hit first
        if ks < n and ks <= kt:
            k = i + ks
            px = min(stop, self.bo[k]) if side > 0 else max(stop, self.ao[k])
            return k, px, "stop"
        if kt < n:
            return i + kt, target, "target"
        if j <= wl:
            return j, (self.bo[j] if side > 0 else self.ao[j]), "time"
        reason = "data_end" if wl == len(self.ts) - 1 else "week_end"
        return wl, (self.bc[wl] if side > 0 else self.ac[wl]), reason

    def entry_price(self, i, side):
        return self.ao[i] if side > 0 else self.bo[i]


def simulate(mkt: Market, signals: list, cost: float = COST_PIPS):
    """signals: dicts with signal_close, side, stop, deadline, and either target (price; needs min_rr)
    or target_r.  Returns (trades DataFrame, skip-reason counts)."""
    rows, skips = [], {}
    for s in signals:
        i, why = mkt.entry_index(s["signal_close"])
        if why is None:
            side, stop = s["side"], s["stop"]
            entry = mkt.entry_price(i, side)
            risk = side * (entry - stop)
            if risk <= 1e-9:
                why = "beyond_stop"
            elif risk < s.get("min_risk_pips", 0.0) * PIP - 1e-9:
                why = "stop_too_close"
            else:
                if "target_r" in s:
                    target = entry + side * s["target_r"] * risk
                else:
                    target = s["target"]
                    if side * (target - entry) < s["min_rr"] * risk - 1e-9:
                        why = "target_too_close"
            if why is None and mkt.ts[i] >= np.datetime64(s["deadline"], "ns"):
                why = "after_deadline"
        if why is not None:
            skips[why] = skips.get(why, 0) + 1
            continue
        deadline = s["deadline"]
        if "timeout_h" in s:
            deadline = pd.Timestamp(mkt.ts[i]) + pd.Timedelta(hours=s["timeout_h"])
        k, px, reason = mkt.run(i, side, stop, target, deadline, s.get("lock"))
        gross = side * (px - entry) / PIP
        risk_pips = risk / PIP
        rows.append({**s.get("meta", {}), "signal_close": s["signal_close"],
                     "entry_time": pd.Timestamp(mkt.ts[i]), "exit_time": pd.Timestamp(mkt.ts[k]),
                     "i_entry": i, "i_exit": k, "side": side, "entry": entry, "stop": stop, "target": target,
                     "exit_price": px, "exit_reason": reason, "risk_pips": risk_pips,
                     **({"lock_trigger_r": s["lock"][0], "lock_r": s["lock"][1]} if "lock" in s else {}),
                     "gross_pips": gross, "pips": gross - cost, "R": (gross - cost) / risk_pips})
    return pd.DataFrame(rows), skips
