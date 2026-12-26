"""Round-1 analysis helpers. TRAIN ONLY: the 1-minute frame is cut at 2024-01-01 before anything is computed."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import PIP, load_m1, OUT, PERIODS  # noqa
from sim import Market, COST_PIPS  # noqa
from methods import Context, sweep_signals, orb_signals  # noqa
TRAIN_END = pd.Timestamp("2024-01-01")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 50)

def train_market():
    m1 = load_m1()
    return Market(m1[m1.index < TRAIN_END])

def load_trades(method):
    d = pd.read_csv(OUT / f"trades_{method}_TRAIN.csv", parse_dates=["entry_time", "signal_bar", "post_exit_time", "day"])
    d["year"] = d.entry_time.dt.year
    return d

def summ(R, pips=None, years=None, label=""):
    R = np.asarray(R, float); ok = np.isfinite(R); R = R[ok]
    n = len(R)
    if n == 0: return {"rule": label, "n": 0}
    w = R > 0
    aw = R[w].mean() if w.any() else np.nan; al = -R[~w].mean() if (~w).any() else np.nan
    out = {"rule": label, "n": n, "per_mo": n / 24, "win%": w.mean() * 100, "BE%": al / (aw + al) * 100 if n else np.nan,
           "avgW": aw, "avgL": al, "meanR": R.mean(), "sumR": R.sum()}
    if pips is not None: out["pips"] = np.asarray(pips, float)[ok].mean()
    if years is not None:
        y = np.asarray(years)[ok]
        for yy in (2022, 2023):
            out[f"R{yy}"] = R[y == yy].mean() if (y == yy).any() else np.nan
    eq = np.r_[0, np.cumsum(R)]; out["maxDD"] = (np.maximum.accumulate(eq) - eq).max()
    return out

def show(rows):
    print(pd.DataFrame(rows).round(3).to_string(index=False))
