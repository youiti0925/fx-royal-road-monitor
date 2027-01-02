"""288本の版で新しく、誰も見ていなくて、30枚に入らなかった2場面の絵。"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import core as C
import run as R
import run4 as F

raw = C.load_raw()
d, s, _ = F.build(raw)
for n, t in ((31, "2023-11-21 19:25"), (32, "2025-02-06 06:15")):
    r = next(a for a in s if R.jst(a["time"]).strftime("%Y-%m-%d %H:%M") == t)
    png = R.draw(d, r, n)
    x = d["x"].copy()
    x.iloc[r["i"] + 1:] = 999.0
    assert R.draw(dict(d, x=x), r, n) == png
    (C.BUILD / "pics" / f"C{n}.png").write_bytes(png)
