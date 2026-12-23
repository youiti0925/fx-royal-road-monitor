"""PDCA round 3 (Do): R3-S1, R3-S2 (alone and stacked) and R3-O1 against the current rules (TRAIN, TEST).

Current rules = baseline + R1-S1 + R2-S2 (SWEEP), baseline + R1-O2 + R2-O1 (ORB).
trades_<METHOD>_<PERIOD>.csv = current rules; trades_<METHOD>_base_<PERIOD>.csv = unchanged baseline (checked, not
rewritten); candidates = trades_<METHOD>_<variant>_<PERIOD>.csv.
"""
import numpy as np
import pandas as pd

from data import OUT, PERIODS, confirm_open
from features import FeatureBuilder
from methods import METHODS, Context
from run_base import evaluate, md_table
from run_r2 import quarters
from sim import Market

CURRENT = {"SWEEP": {"min_risk_pips": 12.0, "pdir_filter": "with_or_noon"},
           "ORB": {"last_signal_hour": 10, "skip_monday": True}}
S1, S2 = {"trend_filter": "against_d1_sma20"}, {"last_bar_hour": 14}
VARIANTS = {"SWEEP": {"R3-S1": S1, "R3-S2": S2, "R3-S1+S2": S1 | S2}, "ORB": {"R3-O1": {"lock": (0.75, 0.25)}}}
SAVED_CURRENT = {"SWEEP": "R2-S2", "ORB": "R2-O1"}


def same(path, table):
    old = pd.read_csv(path)
    return len(old) == len(table) and bool((np.abs(old.post_R.values - table.post_R.values) < 1e-9).all())


def main():
    assert not confirm_open()
    mkt = Market()
    ctx = Context(mkt)
    fb = FeatureBuilder(ctx)
    sections = []
    for name, variants in VARIANTS.items():
        res, tabs = {}, {}
        runs = {"base": {}, "current": CURRENT[name]} | {v: CURRENT[name] | p for v, p in variants.items()}
        for v, params in runs.items():
            signals = METHODS[name](ctx, **params)
            for period in PERIODS:
                tr, st = evaluate(mkt, signals, period)
                st["quarters with mean R > 0"] = quarters(tr)
                st["exits target/stop/lock/time/week"] = "/".join(
                    str(int((tr.exit_reason == r).sum())) for r in ("target", "stop", "lock", "time", "week_end"))
                res[v, period] = st
                table = tabs[v, period] = fb.table(tr)
                if v == "base":
                    assert same(OUT / f"trades_{name}_base_{period}.csv", table), f"baseline changed: {name} {period}"
                    continue
                if v == "current":
                    assert same(OUT / f"trades_{name}_{SAVED_CURRENT[name]}_{period}.csv", table), \
                        f"round-2 result not reproduced: {name} {period}"
                table.to_csv(OUT / (f"trades_{name}_{period}.csv" if v == "current"
                                    else f"trades_{name}_{v}_{period}.csv"), index=False)
        if name == "SWEEP":  # R3-S1 must equal the current trades cut on the feature column d1_sma20_slope
            for period in PERIODS:
                cur = tabs["current", period]
                slope = cur.d1_sma20_slope
                keep = cur[slope.isna() | (cur.side * slope < 0)]
                got = tabs["R3-S1", period]
                assert list(keep.entry_time) == list(got.entry_time) and list(keep.side) == list(got.side)
                print(f"check {period}: R3-S1 = feature cut ({len(got)} trades, unknown slope {int(slope.isna().sum())})")
        for v in variants:
            cols = {f"{p} {lab}": res[k, p] for p in PERIODS for lab, k in (("before", "current"), (f"after {v}", v))}
            sections.append(f"### {name}: {v} vs current rules, cost 0.3 pips unless stated\n\n" + md_table(cols))
        if len(variants) > 1:
            cols = {f"{p} {k}": res[k, p] for p in PERIODS for k in ["current", *variants]}
            sections.append(f"### {name}: round 3 side by side\n\n" + md_table(cols))
    body = "\n\n".join(sections)
    (OUT / "r3_tables.md").write_text(body + "\n")
    print(body)


if __name__ == "__main__":
    main()
