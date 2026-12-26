"""TRAIN-only loader for round-1 cause search (multi-pair). Never reads TEST/LATE rows into analysis."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path(__file__).resolve().parents[2] / "out"
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
def load(method):
    fs = []
    for p in PAIRS:
        d = pd.read_csv(OUT / f"trades_{method}_{p}.csv", low_memory=False)
        fs.append(d[d.period == "TRAIN"])   # TEST and LATE rows are dropped here
    t = pd.concat(fs, ignore_index=True)
    for c in ("signal_close", "entry_time", "signal_bar", "day", "post_exit_time"):
        t[c] = pd.to_datetime(t[c])
    t["R"] = t.post_R; t["win"] = (t.R > 0).astype(int); t["ym"] = t.entry_time.dt.to_period("M")
    return t
