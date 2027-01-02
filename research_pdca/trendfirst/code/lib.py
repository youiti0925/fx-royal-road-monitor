"""Shared definitions (fixed before any result was looked at)."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PDCA_OPEN_CONFIRM"] = "1"
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "research_pdca" / "code"), str(ROOT / "research_pdca" / "code" / "xpair"), str(ROOT / "src")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import xlib  # noqa: E402
import data, sim, run_base  # noqa: E402,E401
from fx_monitor.market.bars import BarArray  # noqa: E402
from fx_monitor.structure.waves import WaveParams, compute_waves  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "out"
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
PERIODS = {"2022-23": ("2022-01-01", "2024-01-01"), "2024-25H1": ("2024-01-01", "2025-07-01"),
           "2025H2-end": ("2025-07-01", "2027-01-01")}
H = pd.Timedelta(hours=1)
WP = WaveParams(atr_valid_from=15, max_gap_s=100 * 3600)
LV_H4, LV_D1, LV_H1TOP, LV_H1SWING, LV_H1RALLY = 1, 0, 2, 1, 0  # zigzag levels: 0=1.5ATR 1=3ATR 2=6ATR
NAME = {1: "UP", -1: "DOWN", 0: "MIXED"}


def period_of(t):
    for k, (a, b) in PERIODS.items():
        if pd.Timestamp(a) <= t < pd.Timestamp(b):
            return k


class TF:
    """One timeframe: bid bars, zigzag, Dow state per bar (causal)."""

    def __init__(self, df, t_open, t_close, pip, name):
        self.df, self.t_open, self.t_close = df, pd.DatetimeIndex(t_open), pd.DatetimeIndex(t_close)
        self.tc = self.t_close.values.astype("datetime64[ns]")
        self.o, self.h, self.l, self.c = (df[x].values.astype(float) for x in ("bo", "bh", "bl", "bc"))
        sec = lambda x: x.values.astype("datetime64[s]").astype(np.int64)
        self.bars = BarArray(name, sec(self.t_open), sec(self.t_close), self.o, self.h, self.l, self.c,
                             df.n_min.values.astype(np.int32))
        self.ws = compute_waves(self.bars, pip, WP)
        self.atr = self.ws.atr_w

    def pivots(self, i, level, n=8):
        """Last n pivots confirmed at or before bar i, in pivot order."""
        k = int(np.searchsorted(self.ws.conf_by_level[level], i, side="right"))
        return sorted(self.ws.by_level[level][max(0, k - n):k], key=lambda p: (p.i, p.kind))

    def states(self, level):
        """(with break rule, strict two-highs-two-lows) per bar; +1 UP, -1 DOWN, 0 MIXED/unknown.
        Break rule: an UP state is MIXED once any close after the last confirmed swing low is below it (mirror)."""
        n = len(self.c)
        out, raw = np.zeros(n, int), np.zeros(n, int)
        conf, seq = self.ws.conf_by_level[level], self.ws.by_level[level]
        k, hs, ls, st, broken = 0, [], [], 0, False
        for i in range(n):
            new = False
            while k < len(seq) and conf[k] <= i:
                (hs if seq[k].kind == "H" else ls).append(seq[k])
                k += 1
                new = True
            if new:
                st = 0
                if len(hs) >= 2 and len(ls) >= 2:
                    (h1, h2), (l1, l2) = sorted(hs[-2:], key=lambda p: p.i), sorted(ls[-2:], key=lambda p: p.i)
                    st = 1 if h2.price > h1.price and l2.price > l1.price else \
                        -1 if h2.price < h1.price and l2.price < l1.price else 0
                broken = False
                if st:
                    ref = (ls if st > 0 else hs)[-1]
                    seg = self.c[ref.i + 1:i + 1]
                    broken = bool(len(seg)) and bool((st * (seg - ref.price) < 0).any())
            elif st and not broken:
                ref = (ls if st > 0 else hs)[-1]
                broken = st * (self.c[i] - ref.price) < 0
            raw[i], out[i] = st, 0 if broken else st
        return out, raw

    def asof(self, t):
        """Index of the last bar closed at or before time t (-1 if none)."""
        return int(np.searchsorted(self.tc, np.datetime64(t, "ns"), "right")) - 1


class Pair:
    def __init__(self, pair):
        xlib.use_pair(pair)
        self.pair, self.pip = pair, xlib.pip_of(pair)
        self.mkt = sim.Market()
        m1 = self.mkt.m1
        a = data.resample(m1, "1h")
        self.h1 = TF(a, a.index, a.index + H, self.pip, "H1")
        b = data.resample(m1, "4h")
        self.h4 = TF(b, b.index, b.index + 4 * H, self.pip, "H4")
        g = m1.groupby(data.trading_day(m1.index))
        d = pd.DataFrame({"bo": g.bo.first(), "bh": g.bh.max(), "bl": g.bl.min(), "bc": g.bc.last(), "n_min": g.size()})
        d = d[(d.index.weekday < 5) & (d.n_min >= 720)]
        end = (d.index + pd.Timedelta(hours=17)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
        self.d1 = TF(d, end - 24 * H, end, self.pip, "D1")
        self.s4, self.s4raw = self.h4.states(LV_H4)
        self.sd, self.sdraw = self.d1.states(LV_D1)
        self.s1, self.s1raw = self.h1.states(LV_H1TOP)
        self.sma4 = pd.Series(self.h4.c).rolling(20).mean().values

    def state(self, tf, arr, t):
        i = tf.asof(t)
        return int(arr[i]) if i >= 0 else 0


def month_index(a, b, last=pd.Timestamp("2026-12-31")):
    return pd.period_range(a, min(pd.Timestamp(b) - pd.Timedelta(days=1), last), freq="M")


def boot_diff(a, b, months, n=2000):
    """Month-block bootstrap of mean R(a) - mean R(b)."""
    def agg(t):
        g = t.groupby(t.entry_time.dt.to_period("M")).R
        return g.sum().reindex(months, fill_value=0).values, g.size().reindex(months, fill_value=0).values
    (s1, c1), (s2, c2) = agg(a), agg(b)
    i = np.random.default_rng(run_base.SEED).integers(0, len(months), (n, len(months)))
    ok = (c1[i].sum(1) > 0) & (c2[i].sum(1) > 0)
    if not ok.any():
        return np.nan, np.nan
    d = s1[i].sum(1)[ok] / c1[i].sum(1)[ok] - s2[i].sum(1)[ok] / c2[i].sum(1)[ok]
    return tuple(np.percentile(d, [2.5, 97.5]))


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows]) + "\n"
