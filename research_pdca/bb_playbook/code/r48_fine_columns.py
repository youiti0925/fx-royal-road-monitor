"""experiment only / Bollinger route (観測専用 / READY通知不可 / 売買未使用; AI-assumed): r48, context columns for the fine-version rows of r40 (record only)."""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent
TABLES = CODE.parent / "tables"

# run only r46's definitions and data loading (everything before its table building), so r46 writes nothing
src = (CODE / "r46_context_late.py").read_text()
head, sep, _ = src.partition("\nlate = []\n")
assert sep
r46 = {"__file__": str(CODE / "r46_context_late.py"), "__name__": "r46_defs"}
exec(compile(head, r46["__file__"], "exec"), r46)
context, closed, main, PIP = r46["context"], r46["closed"], r46["main"], r46["PIP"]

x = pd.read_csv(TABLES / "r40_fine_late.csv", comment="#",
                usecols=["row", "side", "N_min", "alive", "late_utc", "late_price", "stop_pips_A", "stop_pips_C"])
x = x[x.alive == 1].sort_values(["row", "N_min"])
assert not x.duplicated(["row", "N_min"]).any()

COLS = ["row", "N_min", "side", "late_utc", "d_atr", "atr14d_pips", "range24_pips",
        "stop_per_range24_A", "stop_per_range24_C", "pos_in_range24"]
rows = []
for r in x.itertuples(index=False):
    c = context(pd.Series({"row": r.row, "side": r.side, "N": r.N_min, "source": "r40_fine_late", "late_utc": r.late_utc,
                           "late_price": r.late_price, "stop_pips_A": r.stop_pips_A}))
    day = closed(main, "1min", pd.Timestamp(r.late_utc)).iloc[-1440:]
    rng = day.h.max() - day.l.min()
    rows.append({"row": r.row, "N_min": r.N_min, "side": r.side, "late_utc": r.late_utc, "d_atr": c["d_atr"],
                 "atr14d_pips": c["atr14d_pips"], "range24_pips": round(rng / PIP, 1),
                 "stop_per_range24_A": c.get("stop_per_range24", ""),
                 "stop_per_range24_C": "" if np.isnan(r.stop_pips_C) else round(r.stop_pips_C * PIP / rng, 3),
                 "pos_in_range24": c["pos_in_range24"]})

NOTE = ("# experiment only / alt route / not traded / record only / AI-assumed. One line per (row, N_min) with alive=1 in r40_fine_late.csv. "
        "Same definitions, data loading and warm-up as r46_context_late.py. Reference time = late_utc, reference price = late_price; rows >= 2024-02-01 discarded at load; "
        "direction: BUY +1, SELL -1. d_atr: (late_price - daily SMA20) x direction / 14-day ATR (closed Bid daily bars). "
        "atr14d_pips: simple mean true range of last 14 daily bars. range24_pips: max high - min low of the last 1440 one-minute Bid bars "
        "closed at or before late_utc (bars, not clock hours), pips. stop_per_range24_A/C: (stop_pips_A or C /100) / that range; blank if that stop is blank. "
        "pos_in_range24: (late_price - low)/range for BUY, (high - late_price)/range for SELL; may fall outside 0..1.")
with open(TABLES / "r48_fine_columns.csv", "w", newline="") as f:
    f.write(NOTE + "\n")
    wr = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
print("rows", len(rows), "blank_A", int(x.stop_pips_A.isna().sum()), "blank_C", int(x.stop_pips_C.isna().sum()))
