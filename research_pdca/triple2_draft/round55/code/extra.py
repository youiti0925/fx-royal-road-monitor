"""55回目: 点検役の表に無い物を数える(二番底の首が2つの底の間の一番端か、抜けの足の色、底が1つの形の数)。判断の足まで。成績は計算しない。
    SW_CACHE を runall.py と同じにして  python extra.py <pickle のフォルダ>"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "small_wave/code"))
import numpy as np

import candidates as C
import data
import rules

bars = data.load_bars()
pool = pickle.loads((Path(sys.argv[1]) / "s_all.pkl").read_bytes())["pool"]
old = pickle.loads((Path(sys.argv[1]) / "s_base.pkl").read_bytes())["pool"]
for k in ("far", "near"):
    for label, d in (("前", old[k]), ("今", pool[k])):
        side = {}
        n = dict(C2=0, C2_one=0, C2_two=0, C2_not_extreme=0)
        for r in d[d.form == "C2"].to_dict("records"):
            key = (r["bar_tf"], int(r["s"]))
            if key not in side:
                side[key] = C.Side(bars[r["bar_tf"]].reset_index(drop=True), key[1])
            D = side[key]
            r.update(i=int(r["i"]), low_i=int(r["low_i"]), a1=int(r["a1"]), end_i=int(r["end_i"]))
            x = rules.second_bottom(D, r)
            n["C2"] += 1
            if x is None:
                n["C2_one"] += 1
            else:
                n["C2_two"] += 1
                n["C2_not_extreme"] += bool(D.h[x + 1:r["low_i"]].max() > D.h[r["a1"]] + 1e-9)
        print(k, label, n)
