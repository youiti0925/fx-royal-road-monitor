"""round27 の打ち切り試験: 判断の足より後の1分足を読まずに作り直し、その時までの場面の行が全部同じかを見る。
python check_cut.py <番号 0-7>"""
import os
import pickle
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd
import pair as PR
import report as R

# 手法, 通貨, その通貨の場面の何番目(時刻順の割合)
PLAN = [("big", "USDJPY", .5), ("big", "EURJPY", .8), ("big", "GBPUSD", .6), ("msa", "EURUSD", .7), ("msa", "AUDUSD", .5),
        ("small", "USDJPY", .7), ("small", "EURUSD", .5), ("small", "GBPUSD", .8)]


def rows(m, res):
    if m == "msa":
        return {k: R.msa_frame(res[k]) for k in ("base", "base50")}
    return {"base": res["base"].reset_index(drop=True)}


k = int(sys.argv[1])
m, p, q = PLAN[k]
full = rows(m, R.load(m, p))
times = lambda d: d.utc if m == "msa" else d.time
pick = times(full["base"]).iloc[int(q * (len(full["base"]) - 1))]
env = dict(os.environ, PAIR=p, CUT=pick, PYTHONDONTWRITEBYTECODE="1")
subprocess.run([sys.executable, str(HERE / f"run_{m}.py"), "base"], env=env, check=True, stdout=subprocess.DEVNULL)
tag = "_cut_" + pick.replace(" ", "_").replace(":", "")
cut = rows(m, R.load(m, p, tag))
n, same, has = 0, True, False
for key, d in full.items():
    old = d[times(d) <= pick].reset_index(drop=True)
    new = cut[key].reset_index(drop=True)
    n += len(old)
    has |= bool((times(old) == pick).any())
    try:
        pd.testing.assert_frame_equal(new, old, check_dtype=False, rtol=1e-9, atol=1e-9)
    except AssertionError as e:
        same = False
        print(key, e)
out = dict(test=k + 1, method=m, pair=p, decision_utc=pick, rows_up_to_decision=n, decision_scene_present=has, same=same)
pd.DataFrame([out]).to_csv(PR.SCRATCH / f"cutres_{k}.csv", index=False)
print(out)
