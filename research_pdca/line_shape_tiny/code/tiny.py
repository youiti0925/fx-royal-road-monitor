"""EXPERIMENT (study gate not passed). line_shape_small's slots() with bars one more step down; no rule is rewritten. Rules: ../PREREG.md"""
import pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/line_shape_small/code"))
import small as SM                                            # noqa: E402
from small import (slots, trades, ends, set_wl, m5_bars, load_bars, W2, L0, M, K, WL, watch_lines, band_states, retest, PIP, MID_Y, own)  # noqa: E402,F401
import numpy as np, pandas as pd

CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/tiny_world.pkl")


def m1_bars():
    """small.m5_bars with a 1-minute floor (same source, only the duration replaced)."""
    import inspect
    src = inspect.getsource(m5_bars)
    assert src.count('pd.Timedelta("5min")') == 1
    ns = dict(SM.__dict__)
    exec(src.replace('pd.Timedelta("5min")', 'pd.Timedelta("1min")'), ns)
    return ns["m5_bars"]()


def load():
    with open(CACHE, "rb") as f: W = pickle.load(f)
    set_wl(W.B["H4"], W.B["D"])
    return W
