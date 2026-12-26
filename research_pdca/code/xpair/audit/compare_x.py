"""Compare the auditor's trade lists with the operator's (out/xpair/trades_*.csv)."""
from pathlib import Path
import numpy as np
import pandas as pd

X = Path(__file__).resolve().parents[4] / "research_pdca" / "out" / "xpair"
lines = ["| pair | method | rule | operator n | auditor n | only operator | only auditor | max abs R diff (common) | op mean R | aud mean R |", "|---|---|---|---|---|---|---|---|---|---|"]
allok = True
for pair in ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]:
    for method in ["ORB", "SWEEP"]:
        for rule in ["original", "frozen", "scaled"]:
            fo, fa = X / f"trades_{pair}_{method}_{rule}.csv", X / "audit" / f"aud_{pair}_{method}_{rule}.csv"
            if not fo.exists() or not fa.exists():
                continue
            o = pd.read_csv(fo, parse_dates=["entry_time", "exit_time"])
            a = pd.read_csv(fa, parse_dates=["entry_time", "exit_time"])
            key = ["entry_time", "side"]
            m = o.merge(a, on=key, how="outer", suffixes=("_o", "_a"), indicator=True)
            both = m[m._merge == "both"]
            d = float(np.abs(both.R_o - both.R_a).max()) if len(both) else float("nan")
            dx = int((both.exit_time_o != both.exit_time_a).sum())
            lo, ro = int((m._merge == "left_only").sum()), int((m._merge == "right_only").sum())
            ok = lo == 0 and ro == 0 and d < 1e-9 and dx == 0
            allok &= ok
            lines.append(f"| {pair} | {method} | {rule} | {len(o)} | {len(a)} | {lo} | {ro} | {d:.2e} | {o.R.mean():+.4f} | {a.R.mean():+.4f} |")
            if not ok:
                print("MISMATCH", pair, method, rule); print(m[m._merge != "both"][key + ["R_o", "R_a"]].head(10))
txt = "\n".join(lines) + f"\n\nAll identical: {allok}\n"
(X / "audit" / "compare.md").write_text(txt)
print(txt)
