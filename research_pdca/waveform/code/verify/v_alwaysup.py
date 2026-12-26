"""Verifier addition: 'always up' on the SAME queries as each bias bucket (the operator only gave it over all queries)."""
import pickle, sys
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/waveform/code")
import wm, analyze
for tf in ("H1", "M15"):
    res = pickle.load(open(wm.OUT / f"run_{tf}.pkl", "rb"))
    for var in "AB":
        for hi, h in enumerate(wm.TFS[tf]["hor"]):
            q = analyze.queries(res, tf, var, hi, h); q = q[q.grid]
            out = []
            for th in (0.5, 0.6, 0.65, 0.7):
                s = q[(q.side1 >= th - 1e-9) & (q.dir != 0) & (q.act != 0)]
                out.append(f"{100*(np.sign(s.act)==s.dir).mean():.1f}/{100*(s.act>0).mean():.1f}/{100*(s.dir>0).mean():.0f}")
            print(tf, var, h, "bias hit / always-up hit / share of bias=up  [maj,60,65,70]:", "  ".join(out), flush=True)
