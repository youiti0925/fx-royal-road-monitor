"""python -B outcome.py : what happened after each of the 20 decision times. Writes ONLY ../tables/outcomes_KEEP_FROM_READERS.csv. 実験.
Readers who mark the sheets must not open that file. Nothing is summed or printed per scene."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(HERE / "code"))
import conditions_gate
conditions_gate.require(HERE)
import numpy as np, pandas as pd
import gen

CAP = 2880   # M5 bars, as eye_test2


def main():
    m = gen.load_m1()
    sp = np.maximum(m.AskOpen - m.BidOpen, 0.004) - (m.AskOpen - m.BidOpen)          # spread floor 0.4 pip
    g = pd.DataFrame(dict(bh=m.BidHigh, bl=m.BidLow, bo=m.BidOpen, ah=m.AskHigh + sp, al=m.AskLow + sp, ao=m.AskOpen + sp, t=m.t))
    g = g.groupby(g.t.dt.floor("5min")).agg(bh=("bh", "max"), bl=("bl", "min"), bo=("bo", "first"), ah=("ah", "max"), al=("al", "min"), ao=("ao", "first"))
    fx = pd.read_csv(HERE / "tables/facts.csv").set_index("id")
    key = pd.read_csv(ROOT / "research_pdca/eye_test2/answers/score_all/answers_all_rows.csv").set_index("time_utc")
    rows = []
    for S in gen.scenes():
        f = fx.loc[S["id"]]; sg = 1 if S["side"] == "buy" else -1; T = pd.Timestamp(S["decision_utc"])
        x = g[g.index >= T].iloc[:CAP]
        r = dict(id=S["id"])
        for name in ("target1", "target2"):
            tgt = f[name]
            if pd.isna(tgt): r.update({f"{name}_result": "no target"}); continue
            if sg * (tgt - S["entry"]) <= 0: r.update({f"{name}_result": "target not beyond entry"}); continue
            stop_hit = np.asarray((x.bl <= f.stop) if sg > 0 else (x.ah >= f.stop))
            tp_hit = np.asarray((x.bh >= tgt) if sg > 0 else (x.al <= tgt))
            i = int(np.argmax(stop_hit)) if stop_hit.any() else CAP
            j = int(np.argmax(tp_hit)) if tp_hit.any() else CAP
            if min(i, j) == CAP:
                k = len(x) - 1; how = "neither"; px = (x.bo if sg > 0 else x.ao).iloc[k]
            elif i <= j:                                     # both in one bar = stop
                k = i; how = "stop"; o = (x.bo if sg > 0 else x.ao).iloc[k]; px = min(f.stop, o) if sg > 0 else max(f.stop, o)
            else:
                k = j; how = "target"; px = tgt
            r.update({f"{name}_result": how, f"{name}_time_utc": str(x.index[k]), f"{name}_pips_after_0.5": round(float(sg * (px - S["entry"]) * 100 - 0.5), 1)})
        old = key.loc[S["decision_utc"]]
        r.update(old_exit_utc=old.mech_exit_utc, old_exit_how=old.mech_how, old_pips=old.mech_pips)
        rows.append(r)
    pd.DataFrame(rows).to_csv(HERE / "tables/outcomes_KEEP_FROM_READERS.csv", index=False)
    print("written", len(rows), "rows (not shown)")


main()
