"""Cut the data early and confirm the entry scenes before the cut do not change."""
import sys
sys.dont_write_bytecode = True
from lib import *

full = Data()
load = own.load
for cut in ("2022-09-15 13:07", "2023-06-20 08:33"):
    c = np.datetime64(cut)
    own.load = lambda: load().query("t < @c").reset_index(drop=True)
    short = Data()
    for name, d in [("middle", {})] + [(f"{k}={v}", {k: v}) for k, vs in ALT.items() for v in vs if k in ("chan", "strength", "tl", "day")]:
        cfg = dict(MID, **d)
        key = lambda D: [(x["i"], x["s"], round(x["line"], 6)) for x in D.scenes(cfg)[0] if x["i"] < short.N - 10]
        a, b = key(full), key(short)
        print(cut, name, len(a), "same" if a == b else f"DIFF {len(set(a) ^ set(b))}")
