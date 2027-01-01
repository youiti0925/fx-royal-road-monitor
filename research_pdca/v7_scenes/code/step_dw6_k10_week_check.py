"""実験。観測専用 / READY通知不可 / 売買未使用。K10 の壁に使った昔の週足の山谷を、昔の 1 分足(data/ohlc/fxcm_m1_old、Bid)の高値・安値と 1 つずつ照らす。
python -B step_dw6_k10_week_check.py(step_dw6_k10.py build の後)"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; ROOT = CODE.parents[2]
sp = importlib.util.spec_from_file_location("k10", CODE / "step_dw6_k10.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
CY = K._load("k10wcy", "step_cy_build.py"); d = CY.A.load()[2]
done = pickle.loads((K.WORK / "k10w_step_dw5_main.pkl").read_bytes())
walls = sorted({w for o in done.values() for w in o["_w"]}, key=lambda w: (w[1], w[0]))
years = sorted({int(day[:4]) for _p, day in walls} | {int(day[:4]) - 1 for _p, day in walls if day[5:7] == "01"})
m = pd.concat([pd.read_csv(ROOT / f"data/ohlc/fxcm_m1_old/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidHigh", "BidLow"]) for y in years if 2015 <= y <= 2021])
t = pd.to_datetime(m.DateTime, format="%m/%d/%Y %H:%M:%S.%f").values.astype("datetime64[ns]"); hi, lo = m.BidHigh.values, m.BidLow.values
end = d.end["W"]; days = np.array([str(e)[:10] for e in end]); bad = []
for px, day in walls:
    q = int(np.flatnonzero(days == day)[0]); a = end[q - 1] if q else end[q] - np.timedelta64(7, "D")
    k = (t >= a) & (t < end[q]); h, l = float(hi[k].max()), float(lo[k].min())
    ok = min(abs(h - px), abs(l - px)) < 5e-4
    print(day, px, "高値" if abs(h - px) < 5e-4 else "安値" if abs(l - px) < 5e-4 else "違う", f"(1分足 高 {h} 安 {l} 本数 {int(k.sum())})")
    if not ok: bad.append((day, px))
print("昔の週足の壁", len(walls), "値段が違う", len(bad), bad)
