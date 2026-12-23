"""Trade-for-trade comparison of the auditor's trades with the operator's saved trades."""
import pandas as pd, numpy as np
from pathlib import Path
O = Path(__file__).resolve().parents[2] / "out"
pairs = [("SWEEP_final_TRAIN_closed", "trades_SWEEP_R3-S2_TRAIN.csv"), ("SWEEP_final_TEST_closed", "trades_SWEEP_R3-S2_TEST.csv"),
         ("SWEEP_baseline_TRAIN_closed", "trades_SWEEP_base_TRAIN.csv"), ("SWEEP_baseline_TEST_closed", "trades_SWEEP_base_TEST.csv"),
         ("ORB_final_TRAIN_closed", "trades_ORB_TRAIN.csv"), ("ORB_final_TEST_closed", "trades_ORB_TEST.csv"),
         ("ORB_baseline_TRAIN_closed", "trades_ORB_base_TRAIN.csv"), ("ORB_baseline_TEST_closed", "trades_ORB_base_TEST.csv"),
         ("ORB_final_TRAIN_open", "trades_ORB_TRAIN.csv"), ("ORB_final_TEST_open", "trades_ORB_TEST.csv"),
         ("ORB_baseline_TEST_open", "trades_ORB_base_TEST.csv"),
         ("ORB_final_CONFIRM_open", "confirm_trades_ORB_final.csv"), ("ORB_baseline_CONFIRM_open", "confirm_trades_ORB_baseline.csv")]
for mine, theirs in pairs:
    a = pd.read_csv(O / "audit" / f"audit_{mine}.csv", parse_dates=["entry_time", "exit_time"])
    if not (O / theirs).exists():
        print(mine, "operator file missing", theirs); continue
    b = pd.read_csv(O / theirs)
    b["entry_time"] = pd.to_datetime(b.entry_time)
    r = "post_R" if "post_R" in b else "R"
    xt = "post_exit_time" if "post_exit_time" in b else "exit_time"
    xp = "post_exit_price" if "post_exit_price" in b else "exit_price"
    m = a.merge(b, on=["entry_time", "side"], how="outer", suffixes=("", "_op"), indicator=True)
    both = m[m._merge == "both"]
    same = (np.isclose(both.R, both[r if r != "R" else "R_op"], atol=1e-9) & (pd.to_datetime(both[xt if xt != "exit_time" else "exit_time_op"]) == both.exit_time)
            & np.isclose(both.exit_price, both[xp if xp != "exit_price" else "exit_price_op"], atol=1e-9) & np.isclose(both.stop, both.stop_op, atol=1e-9)
            & np.isclose(both.target, both.target_op, atol=1e-9) & np.isclose(both.entry, both.entry_op, atol=1e-9))
    print(f"{mine:32s} mine {len(a):4d} operator {len(b):4d} identical {int(same.sum()):4d} only_mine {(m._merge=='left_only').sum()} only_operator {(m._merge=='right_only').sum()}")
