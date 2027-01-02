"""Proof that the wrapper leaves EURUSD unchanged: every trade and R against the saved tables of the EURUSD work."""
import pickle

import numpy as np
import pandas as pd

from xlib import OUT, data

SAVED = {("SWEEP", "original"): "trades_SWEEP_base_{}.csv", ("SWEEP", "frozen"): "trades_SWEEP_R3-S2_{}.csv",
         ("ORB", "original"): "trades_ORB_base_{}.csv", ("ORB", "frozen"): "trades_ORB_{}.csv"}
CONFIRM = {"original": "confirm_trades_ORB_baseline.csv", "frozen": "confirm_trades_ORB_final.csv"}

res = pickle.load(open(OUT / "res_EURUSD.pkl", "rb"))
lines = ["| method | rule | period | saved n / mean R | wrapper n / mean R | entry times and R identical |", "|---|---|---|---|---|---|"]


def check(method, rule, period, path, rcol, span):
    old = pd.read_csv(data.OUT / path, parse_dates=["entry_time"])
    new = res[method, rule, span]["tr"]
    same = list(old.entry_time) == list(new.entry_time) and np.allclose(old[rcol].values, new.R.values, atol=1e-9)
    lines.append(f"| {method} | {rule} | {period} | {len(old)} / {old[rcol].mean():+.3f} | {len(new)} / {new.R.mean():+.3f} | {same} |")
    return same


ok = []
for (method, rule), pat in SAVED.items():
    for period, span in (("TRAIN", "2022-23"), ("TEST", "2024-25H1")):
        ok.append(check(method, rule, period, pat.format(period), "post_R", span))
for rule, path in CONFIRM.items():
    cols = pd.read_csv(data.OUT / path, nrows=1).columns
    ok.append(check("ORB", rule, "CONFIRM", path, "post_R" if "post_R" in cols else "R", "2025H2-end"))
txt = "\n".join(lines) + "\n"
(OUT / "verify_eurusd.md").write_text(txt)
print(txt)
assert all(ok), "EURUSD results changed"
