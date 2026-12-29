"""EXPERIMENT (実験). Shared data loading. USDJPY 2022-02-11..2024-01-31 only. Writes nothing at import."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/zone_year2/check"))
import numpy as np, pandas as pd
import own

T0, T1 = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
HOLE = (pd.Timestamp("2023-06-30"), pd.Timestamp("2023-07-10"))
PIP, SEED = 0.01, 20261229


def load():
    """M1 bid/ask rows, UTC bar start in column t."""
    m = own.load()
    m = m[(m.t >= T0) & (m.t < T1)].reset_index(drop=True)
    assert m.t.max() < T1
    return m
