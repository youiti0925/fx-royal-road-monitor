"""判断の足より後の足を作り物にしても、どの列も変わらないことを確かめる。先に marks.py を動かす。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import marks as M

m1 = pd.read_pickle(M.CACHE / "m1.pkl")
e = pd.read_pickle(M.CACHE / "entries.pkl")
full = M.Levels(m1)
rng = np.random.default_rng(65)
bad = 0
picks = sorted(rng.choice(len(e), 12, replace=False))
for n, i in enumerate(picks):
    row = e.iloc[i]
    fake = m1.copy()
    after = (fake.t + pd.Timedelta("1min") > row.time).values
    if n % 2:          # 後ろを消す
        fake = fake[~after].reset_index(drop=True)
    else:              # 後ろを乱数にする
        x = rng.uniform(50, 250, after.sum())
        fake.loc[after, "o"] = x
        fake.loc[after, "c"] = x
        fake.loc[after, "h"] = x + 5
        fake.loc[after, "l"] = x - 5
    a, sa = M.columns(full, row)
    b, sb = M.columns(M.Levels(fake), row)
    diff = [k for k in a if not (a[k] == b[k] or (a[k] != a[k] and b[k] != b[k]))]
    bad += bool(diff or sa != sb)
    print(row.time, "cut" if n % 2 else "random", len(a), "diff:", diff)
print("changed entries:", bad, "of", len(picks))
assert bad == 0
