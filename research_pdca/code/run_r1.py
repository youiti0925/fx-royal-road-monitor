"""PDCA round 1: measure R1-S1, R1-S2, R1-O1, R1-O2 alone and together against the baseline (TRAIN, TEST).

Writes out/r1_tables.md and trade/feature tables.  Current rules = baseline (nothing kept yet), so
trades_<METHOD>_<PERIOD>.csv and trades_<METHOD>_base_<PERIOD>.csv are the same baseline trades.
Candidate versions are saved as trades_<METHOD>_<variant>_<PERIOD>.csv.
"""
import pandas as pd

from data import OUT, PERIODS, confirm_open
from features import FeatureBuilder
from methods import METHODS, Context
from run_base import evaluate, md_table
from sim import Market

VARIANTS = {
    "SWEEP": {"base": {}, "R1-S1": {"min_risk_pips": 12.0}, "R1-S2": {"pierce_pips": 7.0},
              "R1-S1+S2": {"min_risk_pips": 12.0, "pierce_pips": 7.0}},
    "ORB": {"base": {}, "R1-O1": {"stop_mode": "far"}, "R1-O2": {"last_signal_hour": 10},
            "R1-O1+O2": {"stop_mode": "far", "last_signal_hour": 10}},
}


def main():
    assert not confirm_open()
    mkt = Market()
    ctx = Context(mkt)
    fb = FeatureBuilder(ctx)
    sections = []
    for name, variants in VARIANTS.items():
        res = {}
        for v, params in variants.items():
            signals = METHODS[name](ctx, **params)
            for period in PERIODS:
                tr, res[v, period] = evaluate(mkt, signals, period)
                table = fb.table(tr)
                table.to_csv(OUT / f"trades_{name}_{v}_{period}.csv", index=False)
                if v == "base":
                    table.to_csv(OUT / f"trades_{name}_{period}.csv", index=False)
        for v in list(variants)[1:]:
            cols = {f"{p} {lab}": res[k, p] for p in PERIODS for lab, k in (("before", "base"), (f"after {v}", v))}
            sections.append(f"### {name}: {v} vs current rules (baseline), cost 0.3 pips unless stated\n\n" + md_table(cols))
    body = "\n\n".join(sections)
    (OUT / "r1_tables.md").write_text(body + "\n")
    print(body)


if __name__ == "__main__":
    main()
