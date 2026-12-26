"""M1 loading (guarded), bar building, ATR, pivots, Dow state. Causal only."""
import os
import numpy as np
import pandas as pd

ROOT = "/home/user/fx-royal-road-monitor"
BASE = ROOT + "/research_pdca/triple"
RAW = ROOT + "/data/ohlc/fxcm_m1"
CACHE = BASE + "/cache"
OUT = BASE + "/out"
PAIRS = ["USDJPY", "EURUSD", "GBPUSD", "AUDUSD", "EURJPY"]
YEARS = [2022, 2023, 2024, 2025]
T_MIN = np.datetime64("2022-01-01T00:00:00", "s").astype(np.int64)
T_MAX = np.datetime64("2025-07-01T00:00:00", "s").astype(np.int64)
FIELDS = ["ts", "o", "h", "l", "c", "bc", "ac"]
TF_SEC = {"M5": 300, "M15": 900, "H1": 3600, "H4": 14400, "D1": 86400, "W1": 7 * 86400}
UP, DOWN, RANGE, BROKEN, UNKNOWN = "UP", "DOWN", "RANGE", "BROKEN", "UNKNOWN"


def load_m1(pair):
    """Mid OHLC plus bid/ask close. Never opens anything at or after 2025-07-01."""
    assert pair in PAIRS
    path = f"{CACHE}/{pair}_m1.npz"
    if not os.path.exists(path):
        parts = []
        for y in YEARS:
            f = f"{RAW}/{pair}_m1_{y}.csv.gz"
            assert os.path.dirname(f) == RAW and y <= 2025
            d = pd.read_csv(f)
            t = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f")
            d["ts"] = t.values.astype("datetime64[s]").astype(np.int64)
            parts.append(d[(d.ts >= T_MIN) & (d.ts < T_MAX)])
        d = pd.concat(parts).drop_duplicates("ts").sort_values("ts")
        a = {"ts": d.ts.values,
             "o": (d.BidOpen.values + d.AskOpen.values) / 2,
             "h": (d.BidHigh.values + d.AskHigh.values) / 2,
             "l": (d.BidLow.values + d.AskLow.values) / 2,
             "c": (d.BidClose.values + d.AskClose.values) / 2,
             "bc": d.BidClose.values, "ac": d.AskClose.values}
        os.makedirs(CACHE, exist_ok=True)
        np.savez(path + ".tmp.npz", **a)
        os.replace(path + ".tmp.npz", path)
    z = np.load(path)
    m = {k: z[k] for k in FIELDS}
    assert m["ts"].min() >= T_MIN and m["ts"].max() < T_MAX
    return m


def truncate(m, t0):
    """Only M1 bars that have closed by t0."""
    n = np.searchsorted(m["ts"], t0 - 60, side="right")
    r = {k: v[:n] for k, v in m.items()}
    assert n == 0 or r["ts"][-1] + 60 <= t0
    return r


def ny_shift(ts):
    """UTC seconds -> (New York wall clock + 7h) seconds, so 17:00 NY is midnight."""
    idx = pd.DatetimeIndex(ts.astype("datetime64[s]")).tz_localize("UTC")
    loc = idx.tz_convert("America/New_York").tz_localize(None)
    return loc.values.astype("datetime64[s]").astype(np.int64) + 7 * 3600


def build_bars(m, tf, now, forming=False):
    """Bars of tf from M1. Completed bars only (end <= now) unless forming=True."""
    ts = m["ts"]
    sec = TF_SEC[tf]
    if tf in ("M5", "M15", "H1"):
        key = ts // sec * sec
        first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        start = key[first]
        end = start + sec
    else:
        loc = ny_shift(ts)
        off = loc - ts
        if tf == "W1":
            monday = 4 * 86400  # 1970-01-05
            key = (loc - monday) // sec * sec + monday
            length = 5 * 86400
        else:
            key = loc // sec * sec
            length = sec
        first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        start = key[first] - off[first]
        end = key[first] + length - off[first]
    last = np.r_[first[1:], len(ts)] - 1
    b = {"start": start, "end": end,
         "o": m["o"][first], "h": np.maximum.reduceat(m["h"], first),
         "l": np.minimum.reduceat(m["l"], first), "c": m["c"][last],
         "bc": m["bc"][last], "ac": m["ac"][last]}
    if not forming:
        n = np.searchsorted(end, now, side="right")
        b = {k: v[:n] for k, v in b.items()}
    return b


def atr14(b):
    h, l, c = b["h"], b["l"], b["c"]
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    out = np.full(len(tr), np.nan)
    if len(tr) >= 14:
        cs = np.r_[0.0, np.cumsum(tr)]
        out[13:] = (cs[14:] - cs[:-14]) / 14
    return out


def pivot_mask(x, left, right, high=True):
    """Pivot at i: strictly beyond the left bars, at least equal to the right bars (ties: older)."""
    n = len(x)
    res = np.zeros(n, bool)
    if n < left + right + 1:
        return res
    y = x if high else -x
    w = np.lib.stride_tricks.sliding_window_view(y, left + right + 1)
    mid = w[:, left]
    res[left:n - right] = (mid > w[:, :left].max(1)) & (mid >= w[:, left + 1:].max(1))
    return res


def alt_add(lst, piv):
    """Alternating pivot list: same type keeps the more extreme one. Returns True if changed."""
    idx, typ, price = piv
    if not lst or lst[-1][1] != typ:
        lst.append(piv)
        return True
    if (typ == "H" and price > lst[-1][2]) or (typ == "L" and price < lst[-1][2]):
        lst[-1] = piv
        return True
    return False


class Alternator:
    """Feeds 5-5 pivots into the alternating list in order of confirmation."""

    def __init__(self, b):
        self.h, self.l = b["h"], b["l"]
        self.ph = pivot_mask(b["h"], 5, 5, True)
        self.pl = pivot_mask(b["l"], 5, 5, False)
        self.lst = []

    def step(self, k):
        """Add the pivots that become confirmed at the close of bar k."""
        i = k - 5
        if i < 0:
            return False
        new = []
        if self.ph[i]:
            new.append((i, "H", self.h[i]))
        if self.pl[i]:
            new.append((i, "L", self.l[i]))
        if len(new) == 2 and self.lst and self.lst[-1][1] == "H":
            new.reverse()
        changed = False
        for p in new:
            changed |= alt_add(self.lst, p)
        return changed


def dow_states(b):
    """Per-bar Dow state and, for H4, leg-anchor candidates (low, preceding high) as of that bar."""
    n = len(b["c"])
    st = np.empty(n, dtype=object)
    cands = [()] * n
    a = Alternator(b)
    base, lb, hb, broken, cur = UNKNOWN, None, None, False, ()
    for k in range(n):
        if a.step(k):
            hs = [p for p in a.lst[-6:] if p[1] == "H"][-2:]
            ls = [p for p in a.lst[-6:] if p[1] == "L"][-2:]
            broken = False
            if len(hs) < 2 or len(ls) < 2:
                base = UNKNOWN
            elif hs[1][2] > hs[0][2] and ls[1][2] > ls[0][2]:
                base = UP
            elif hs[1][2] < hs[0][2] and ls[1][2] < ls[0][2]:
                base = DOWN
            else:
                base = RANGE
            hb = hs[-1][2] if hs else None
            lb = ls[-1][2] if ls else None
            c = []
            L = a.lst
            for i in range(len(L) - 1, 0, -1):
                if L[i][1] == "L":
                    c.append((L[i][0], L[i][2], L[i - 1][2]))
                    if len(c) == 6:
                        break
            cur = tuple(c)
        if base == UP and b["c"][k] < lb:
            broken = True
        if base == DOWN and b["c"][k] > hb:
            broken = True
        st[k] = BROKEN if broken else base
        cands[k] = cur
    return st, cands


def orient(b, s):
    """s=+1 buy view; s=-1 mirrors prices so every rule can be written for the buy side."""
    if s == 1:
        r = dict(b)
        r["px"] = b["ac"]
        return r
    r = {"start": b["start"], "end": b["end"], "o": -b["o"], "h": -b["l"], "l": -b["h"], "c": -b["c"]}
    r["px"] = -b["bc"]
    r["bc"], r["ac"] = b["bc"], b["ac"]
    return r
