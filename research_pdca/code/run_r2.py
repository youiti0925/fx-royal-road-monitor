"""PDCA round 2: R2-S1, R2-S2 (alternatives), R2-O1, R2-O2 and R2-O1+O2 against the current rules (TRAIN, TEST).

Current rules = baseline + R1-S1 (SWEEP), baseline + R1-O2 (ORB).  trades_<METHOD>_<PERIOD>.csv = current rules;
trades_<METHOD>_base_<PERIOD>.csv = unchanged baseline; candidates = trades_<METHOD>_<variant>_<PERIOD>.csv.
"""
import pandas as pd

from data import OUT, PERIODS, confirm_open
from features import FeatureBuilder
from methods import METHODS, Context
from run_base import evaluate, md_table
from sim import Market

CURRENT = {"SWEEP": {"min_risk_pips": 12.0}, "ORB": {"last_signal_hour": 10}}
VARIANTS = {
    "SWEEP": {"R2-S1": {"pdir_filter": "with"}, "R2-S2": {"pdir_filter": "with_or_noon"}},
    "ORB": {"R2-O1": {"skip_monday": True}, "R2-O2": {"target_r": 1.5},
            "R2-O1+O2": {"skip_monday": True, "target_r": 1.5}},
}


def quarters(tr):
    g = tr.groupby(tr.entry_time.dt.to_period("Q")).R.mean()
    return f"{int((g > 0).sum())}/{len(g)}"


def main():
    assert not confirm_open()
    mkt = Market()
    ctx = Context(mkt)
    fb = FeatureBuilder(ctx)
    sections = []
    for name, variants in VARIANTS.items():
        res = {}
        runs = {"base": {}, "current": CURRENT[name]} | {v: CURRENT[name] | p for v, p in variants.items()}
        for v, params in runs.items():
            signals = METHODS[name](ctx, **params)
            for period in PERIODS:
                tr, st = evaluate(mkt, signals, period)
                st["quarters with mean R > 0"] = quarters(tr)
                res[v, period] = st
                table = fb.table(tr)
                if v == "base":
                    old = pd.read_csv(OUT / f"trades_{name}_base_{period}.csv")
                    assert len(old) == len(table) and ((old.post_R.values - table.post_R.values).__abs__() < 1e-9).all(), \
                        f"baseline not reproduced: {name} {period}"
                    continue
                table.to_csv(OUT / (f"trades_{name}_{period}.csv" if v == "current"
                                    else f"trades_{name}_{v}_{period}.csv"), index=False)
        for v in variants:
            cols = {f"{p} {lab}": res[k, p] for p in PERIODS for lab, k in (("before", "current"), (f"after {v}", v))}
            sections.append(f"### {name}: {v} vs current rules, cost 0.3 pips unless stated\n\n" + md_table(cols))
        cols = {f"{p} {k}": res[k, p] for p in PERIODS for k in ["current", *variants]}
        sections.append(f"### {name}: round 2 side by side\n\n" + md_table(cols))
    body = "\n\n".join(sections)
    (OUT / "r2_tables.md").write_text(body + "\n")
    print(body)


if __name__ == "__main__":
    main()
