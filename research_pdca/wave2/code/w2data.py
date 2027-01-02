"""Data access for wave2 (import-only use of research_pdca/code). Bid bars are labelled by open time, UTC."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
WAVE2 = ROOT / "research_pdca" / "wave2"
OUT = WAVE2 / "out"
for p in (ROOT / "research_pdca" / "code" / "xpair", ROOT / "research_pdca" / "code", ROOT / "src"):
    sys.path.insert(0, str(p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import data  # noqa: E402
import xlib  # noqa: E402

PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
TF_SEC = {"M15": 900, "M30": 1800, "H1": 3600, "H2": 7200, "H4": 14400}
RULE = {"M15": "15min", "M30": "30min", "H1": "1h", "H2": "2h", "H4": "4h"}
SPLITS = {"TRAIN": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-01-01")),
          "TEST": (pd.Timestamp("2024-01-01"), pd.Timestamp("2025-07-01")),
          "LATE": (pd.Timestamp("2025-07-01"), pd.Timestamp("2100-01-01"))}
SEED = 20261223
pip_of = xlib.pip_of


def load_m1(pair):
    xlib.use_pair(pair)
    return data.load_m1()


class Bars:
    """Bid OHLC arrays of one timeframe."""

    def __init__(self, o, h, l, c, t, tf="H1", pair="SYN", pip=0.0001, n_src=None):
        self.o, self.h, self.l, self.c = (np.asarray(x, dtype=np.float64) for x in (o, h, l, c))
        self.t = np.asarray(t, dtype=np.int64)  # open time, epoch seconds
        self.tf, self.pair, self.pip = tf, pair, pip
        self.n_src = np.ones(len(self.t), np.int32) if n_src is None else np.asarray(n_src, np.int32)

    def __len__(self):
        return len(self.t)

    def cut(self, a, b):
        return Bars(self.o[a:b], self.h[a:b], self.l[a:b], self.c[a:b], self.t[a:b], self.tf, self.pair,
                    self.pip, self.n_src[a:b])


def bars(pair, tf="H1", offset=None, m1=None):
    m1 = load_m1(pair) if m1 is None else m1
    how = {"bo": "first", "bh": "max", "bl": "min", "bc": "last"}
    g = m1.resample(RULE[tf], label="left", closed="left", offset=offset)
    d = g.agg(how)
    d["n"] = g["bo"].count()
    d = d[d.n > 0]
    t = d.index.values.astype("datetime64[s]").astype(np.int64)
    return Bars(d.bo.values, d.bh.values, d.bl.values, d.bc.values, t, tf, pair, pip_of(pair), d.n.values)
