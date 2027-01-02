import csv, datetime as dt
from pathlib import Path
import numpy as np
from fx_monitor.market import bars as B, clock
from fx_monitor.structure import waves as W
from fx_monitor.structure.indicators_series import sma, ema
from fx_monitor.research.costs import COST_AUTO, spread_pips

CSV = Path("/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv")
CUT = int(dt.datetime(2025,7,1,tzinfo=dt.timezone.utc).timestamp())
PIP = 1e-4
OUT = Path("/tmp/claude-0/s/297670254253/scratchpad/explore_ma")

def load():
    rows=[]
    with open(CSV, newline="") as f:
        for r in csv.DictReader(f):
            if int(dt.datetime.fromisoformat(r["t_utc"]).timestamp()) >= CUT:
                break  # rows are time ordered: later data are never parsed further
            rows.append((r["t_utc"],r["open"],r["high"],r["low"],r["close"]))
    b = B._from_rows("H1", rows)
    assert b.t.max() < CUT
    return b

def atr14(b):
    return W.wilder_atr14(b, W.gap_flags(b))
