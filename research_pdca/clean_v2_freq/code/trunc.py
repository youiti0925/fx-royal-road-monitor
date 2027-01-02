"""python -B trunc.py : look-ahead check of the combined version by truncating the data. Data < 2024-02-01."""
import freq, own, pandas as pd
CFG = dict(dirs=("wave", "H4"), depth=0.382, frames=("H4", "H2", "H1", "M30"), ef="M5")
load = own.load
full = freq.World().run(CFG)[0]
for cut in ("2022-09-07 11:07", "2023-06-14 03:22"):
    own.load = lambda: load().pipe(lambda m: m[m.t < pd.Timestamp(cut)].reset_index(drop=True))
    part = freq.World().run(CFG)[0]; c = pd.Timestamp(cut) - pd.Timedelta("20D")
    A = {(t, s, h) for t, s, h in zip(full.time, full.s, full.htf) if t < c}
    B = {(t, s, h) for t, s, h in zip(part.time, part.s, part.htf) if t < c}
    print("cut", cut, len(A), len(B), "differ", len(A ^ B))
