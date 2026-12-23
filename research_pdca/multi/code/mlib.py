"""Shared setup for the five development pairs.  Existing code is imported, never edited.
Only data/ohlc/fxcm_m1 is read (the holdout directory is never referenced)."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca" / "code" / "xpair"))
os.environ["PDCA_OPEN_CONFIRM"] = "1"  # LATE (2025-07..) is the third period of this stage

import numpy as np
import pandas as pd

import xlib
from xlib import data, features, methods, run_base, sim

MULTI = ROOT / "research_pdca" / "multi"
OUT = MULTI / "out"
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
METHODS = ["ORB", "SWEEP"]
SPANS = {"TRAIN": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-01-01")),
         "TEST": (pd.Timestamp("2024-01-01"), pd.Timestamp("2025-07-01")),
         "LATE": (pd.Timestamp("2025-07-01"), pd.Timestamp("2027-01-01"))}
