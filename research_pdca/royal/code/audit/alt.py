from judge import *
for rule in ("original", "frozen"):
    t0 = T[T.rule == rule]
    for key in ("g6_1R", "g7_1R", "g7_2R"):
        x = t0[t0[f"{key}_why"].isna()].copy()
        x["R"] = x[f"{key}_R"]; x["win"] = x[f"{key}_pips"] > 0
        x["entry_time"] = pd.to_datetime(x[f"{key}_entry_time"]); x["exit_time"] = pd.to_datetime(x[f"{key}_exit_time"]); x["m"] = x.entry_time.dt.to_period("M")
        for per in ("TRAIN", "TEST", "LATE"):
            y = x[x.period == per]; b = t0[t0.period == per]
            d = d2(y, b, per)
            print(rule, key, per, fmt(st(y, per)), dd(y, per), f"diff {d[0]:+.3f}[{d[1]:+.2f},{d[2]:+.2f}]", "never", (b[f"{key}_why"] == "no_setup").sum(), "month mismatch", (y.m.map(lambda m: m not in PER[per])).sum())
