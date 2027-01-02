"""python -B run.py MODE WTF : scenes and 'enter here' points, MODE = old (scene3 rule) | new (F1). No outcomes."""
import sys, pickle, os
from scene import *

mode, wtf = sys.argv[1], sys.argv[2]
rtf = {w: r for w, r, _ in COMBOS}[wtf]
B = all_bars(); wb, rb = B[wtf], B[rtf]
st, _ = wave_states(wb, "V2")
sc = detect(wb, rb, st, mode); en = entries(sc, wb, rb)
pickle.dump((sc, en), open(SCRATCH / f"s4_{mode}_{wtf}.pkl", "wb"))
print(mode, wtf, len(sc), len(en), sum(p["short"] > 0 for p in en))
