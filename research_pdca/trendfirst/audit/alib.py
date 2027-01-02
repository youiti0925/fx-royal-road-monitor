"""Auditor's own helpers. Shares only: the M1 loader/cleaner (data.py), the M1 simulator is NOT used (own one below),
and optionally the repo zigzag (fx_monitor.structure.waves) for the 'lib' variant."""
import os, sys
from pathlib import Path
sys.dont_write_bytecode = True
os.environ["PDCA_OPEN_CONFIRM"] = "1"
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "research_pdca/code"), str(ROOT / "research_pdca/code/xpair"), str(ROOT / "src")]
import numpy as np, pandas as pd
import xlib, data

PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
PER = {"2022-23": ("2022-01-01", "2024-01-01"), "2024-25H1": ("2024-01-01", "2025-07-01"), "2025H2-end": ("2025-07-01", "2027-01-01")}
HERE = Path(__file__).resolve().parent


def per_of(t):
    for k, (a, b) in PER.items():
        if pd.Timestamp(a) <= t < pd.Timestamp(b):
            return k


def load(pair, cut=None):
    xlib.use_pair(pair)
    m1 = data.load_m1()
    return m1 if cut is None else m1[m1.index < cut]


def bars(m1, tf):
    """bid OHLC with open/close time. tf in '1h','4h','D'."""
    if tf == "D":
        day = data.trading_day(m1.index)
        g = m1.groupby(day)
        d = pd.DataFrame({"o": g.bo.first(), "h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "n": g.size()})
        d = d[(d.index.weekday < 5) & (d.n >= 720)]
        end = (d.index + pd.Timedelta(hours=17)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
        d["t_open"], d["t_close"] = end - pd.Timedelta(hours=24), end
    else:
        g = m1.resample(tf, label="left", closed="left")
        d = pd.DataFrame({"o": g.bo.first(), "h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "n": g.bo.count()})
        d = d[d.n > 0]
        d["t_open"], d["t_close"] = d.index, d.index + pd.Timedelta(tf)
    return d.reset_index(drop=True)


def wilder(h, l, c, n=14):
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))
    out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    out[n] = tr[1:n + 1].mean()
    for i in range(n + 1, len(c)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def zigzag(h, l, atr, k):
    """Own ATR zigzag. A high is confirmed at the first bar whose low is k*ATR below it (mirror).
    Returns list of (i, price, kind, conf)."""
    piv = []
    start = int(np.flatnonzero(~np.isnan(atr))[0]) if (~np.isnan(atr)).any() else len(h)
    if start >= len(h):
        return piv
    d = 0
    hi_i = lo_i = start
    for i in range(start, len(h)):
        th = k * atr[i]
        if d >= 0 and h[i] > h[hi_i]:
            hi_i = i
        if d <= 0 and l[i] < l[lo_i]:
            lo_i = i
        if d == 0:
            if h[hi_i] - l[i] >= th and hi_i < i:
                piv.append((hi_i, h[hi_i], "H", i)); d = -1; lo_i = i
            elif h[i] - l[lo_i] >= th and lo_i < i:
                piv.append((lo_i, l[lo_i], "L", i)); d = 1; hi_i = i
        elif d > 0:
            if h[hi_i] - l[i] >= th and hi_i < i:
                piv.append((hi_i, h[hi_i], "H", i)); d = -1; lo_i = i
        else:
            if h[i] - l[lo_i] >= th and lo_i < i:
                piv.append((lo_i, l[lo_i], "L", i)); d = 1; hi_i = i
    return piv


def lib_pivots(b, pip, level):
    """Repo zigzag (not Operator B's code): pivots (i, price, kind, conf) and its ATR."""
    from fx_monitor.market.bars import BarArray
    from fx_monitor.structure.waves import WaveParams, compute_waves
    sec = lambda x: x.values.astype("datetime64[s]").astype(np.int64)
    ba = BarArray("X", sec(b.t_open), sec(b.t_close), b.o.values.astype(float), b.h.values.astype(float),
                  b.l.values.astype(float), b.c.values.astype(float), b.n.values.astype(np.int32))
    ws = compute_waves(ba, pip, WaveParams(atr_valid_from=15, max_gap_s=100 * 3600))
    return [(p.i, p.price, p.kind, int(cf)) for p, cf in zip(ws.by_level[level], ws.conf_by_level[level])], ws.atr_w


def dow(c, piv, need=2):
    """Per-bar Dow state from pivots known at each bar: +1/-1/0, and the same without the break rule."""
    n = len(c)
    st_arr, raw = np.zeros(n, int), np.zeros(n, int)
    ev = sorted(piv, key=lambda p: p[3])
    k, H, L, st, brk = 0, [], [], 0, False
    for i in range(n):
        got = False
        while k < len(ev) and ev[k][3] <= i:
            (H if ev[k][2] == "H" else L).append(ev[k]); k += 1; got = True
        if got:
            st = 0
            if len(H) >= need and len(L) >= need:
                hs = [p[1] for p in sorted(H[-need:])]; ls = [p[1] for p in sorted(L[-need:])]
                if all(np.diff(hs) > 0) and all(np.diff(ls) > 0):
                    st = 1
                elif all(np.diff(hs) < 0) and all(np.diff(ls) < 0):
                    st = -1
            brk = False
            if st:
                ref = (L if st > 0 else H)[-1]
                brk = bool((st * (c[ref[0] + 1:i + 1] - ref[1]) < 0).any())
        elif st and not brk:
            ref = (L if st > 0 else H)[-1]
            brk = st * (c[i] - ref[1]) < 0
        raw[i] = st
        st_arr[i] = 0 if brk else st
    return st_arr, raw


def asof(t_close, t):
    return np.searchsorted(t_close.values.astype("datetime64[ns]"), np.asarray(t, dtype="datetime64[ns]"), "right") - 1


def boot(tr, months, f, n=2000, seed=7):
    """Month-block bootstrap. f(sum_by_month dict of arrays, idx) -> statistic."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(months), (n, len(months)))
    return idx


def mean_ci(x, months, n=2000, seed=7):
    m = x.entry_time.dt.to_period("M")
    s = x.groupby(m).R.sum().reindex(months, fill_value=0).values
    c = x.groupby(m).R.size().reindex(months, fill_value=0).values
    idx = np.random.default_rng(seed).integers(0, len(months), (n, len(months)))
    num, den = s[idx].sum(1), c[idx].sum(1)
    ok = den > 0
    return np.percentile(num[ok] / den[ok], [2.5, 97.5]) if ok.any() else (np.nan, np.nan)


def diff_ci(a, b, months, n=2000, seed=7):
    def ag(x):
        m = x.entry_time.dt.to_period("M")
        return (x.groupby(m).R.sum().reindex(months, fill_value=0).values, x.groupby(m).R.size().reindex(months, fill_value=0).values)
    (s1, c1), (s2, c2) = ag(a), ag(b)
    idx = np.random.default_rng(seed).integers(0, len(months), (n, len(months)))
    ok = (c1[idx].sum(1) > 0) & (c2[idx].sum(1) > 0)
    if not ok.any():
        return np.nan, np.nan
    d = s1[idx].sum(1)[ok] / c1[idx].sum(1)[ok] - s2[idx].sum(1)[ok] / c2[idx].sum(1)[ok]
    return np.percentile(d, [2.5, 97.5])
