"""python build.py PAIR -> out/build_PAIR.pkl (all trades of both rules with grounds and G6/G7 variants)."""
import pickle
import sys

from grounds import *


def one(mkt, s):
    tr, skip = sim.simulate(mkt, [s])
    if len(tr):
        r = tr.iloc[0]
        return {"R": r.R, "pips": r.pips, "exit_time": r.exit_time, "entry_time": r.entry_time, "why": ""}
    return {"why": next(iter(skip))}


def main(pair):
    p = Pair(pair)
    rows = []
    for rule in RULES:
        for s in p.signals(rule):
            span = next((k for k, (a, b) in SPANS.items() if a <= s["signal_close"] < b), None)
            if span is None:
                continue
            base = one(p.mkt, s)
            if base["why"]:
                continue
            row = {"pair": pair, "rule": rule, "period": span, "signal_close": s["signal_close"], "side": s["side"],
                   **{k: base[k] for k in ("R", "pips", "entry_time", "exit_time")}, **p.grounds(s)}
            for name, sig, trs in (("g6", p.retest(s), (1,)), ("g7", p.m15_confirm(s), (1, 2))):
                for tr in trs:
                    key = f"{name}_{tr}R"
                    v = {"why": "no_setup"} if sig is None else one(p.mkt, sig | {"target_r": float(tr)})
                    row |= {f"{key}_{k}": v.get(k) for k in ("R", "pips", "entry_time", "exit_time", "why")}
            rows.append(row)
        print(pair, rule, sum(r["rule"] == rule for r in rows), flush=True)
    with open(OUT / f"build_{pair}.pkl", "wb") as f:
        pickle.dump({"rows": pd.DataFrame(rows), "last": pd.Timestamp(p.mkt.ts.max())}, f)


if __name__ == "__main__":
    main(sys.argv[1])
