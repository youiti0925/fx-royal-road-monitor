"""python -B scenes.py WTF... : scene4 line scenes (no outcomes)."""
from base import *
B = all_bars()
for wtf in sys.argv[1:]:
    wb, rb = B[wtf], B[RT[wtf]]
    sc = detect(wb, rb, wave_states(wb, "V2")[0], "new")
    pickle.dump(sc, open(SCRATCH / f"rs_{wtf}.pkl", "wb"))
    print(wtf, len(sc), flush=True)
