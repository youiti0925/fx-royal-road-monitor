"""python -B truncation.py <scratch dir with frames.pkl> : rebuild on data cut at two dates; entries before the cut must match."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import entry2 as run
import v2, own
import pandas as pd

full = pd.read_pickle(Path(sys.argv[1]) / "frames.pkl")
load = own.load
for cut in (pd.Timestamp("2022-10-12 13:07"), pd.Timestamp("2023-07-05 02:41")):
    own.load = lambda cut=cut: (lambda m: m[m.t < cut].reset_index(drop=True))(load())
    _, F = run.candidates(v2.World())
    diff = {}
    for n in run.NAMES:
        key = lambda d: {(r.s, r.time, round(r.inval, 3), round(r.ext, 3)) for r in d.itertuples() if r.time < cut - pd.Timedelta("1h")}
        a, b = key(full[n]), key(F[n])
        diff[n] = (len(a), len(a ^ b))
    print(cut, "(entries, differences)", diff)
