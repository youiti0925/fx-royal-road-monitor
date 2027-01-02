"""実験。観測専用。K54 の目印を越えていた行で、目印を終値でも割った(越えた)かを元の足で確かめる。code/ で python3 -B - < step_wd11_mark.py。勝ち負けは読まない。
目印を付けた 1 分足(端が目印と同じ。step_wd4_k54mark と同じ探し方)より後で、入る時刻までに閉じた 5 分足の終値を見る。"""
import importlib.util, sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
sp = importlib.util.spec_from_file_location("cv", "step_cv_build.py"); CV = importlib.util.module_from_spec(sp); sp.loader.exec_module(CV)
m1 = CV.A.load()[0]; m1 = m1[m1.t < pd.Timestamp("2024-02-01")]
t = m1.t.values.astype("datetime64[ns]"); lo = m1.BidLow.values; hi = m1.BidHigh.values
b5 = m1.groupby(m1.t.dt.floor("5min")).agg(c=("BidClose", "last")); end5 = (b5.index + pd.Timedelta("5min")).values.astype("datetime64[ns]"); c5 = b5.c.values
main = pd.read_csv("../tables/step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
out = []
for r in pd.read_csv("../tables/step_wd4_k54mark.csv", comment="#", dtype=str, keep_default_na=False).itertuples():
    x = main.loc[r.id]; sg = 1 if x.向き == "買い" else -1; px = lo if sg > 0 else hi; mark, end = float(r.目印), float(r.一番端)
    T = np.datetime64(x.入る時刻_utc, "ns"); n = int(np.searchsorted(t, T - np.timedelta64(1, "m"), "right"))
    for j in np.flatnonzero(np.abs(px[:n] - mark) < 5e-4)[::-1]:
        seg = px[j + 1:n]; br = np.flatnonzero(sg * (mark - seg) > 5e-4) if len(seg) else []
        if len(br) and abs((seg.min() if sg > 0 else seg.max()) - end) < 5e-4: break
    else: raise SystemExit(f"目印の足が無い {r.id}")
    a = np.searchsorted(end5, t[j] + np.timedelta64(5, "m"), "right"); b = np.searchsorted(end5, T, "right")
    over = np.flatnonzero(sg * (mark - c5[a:b]) > 5e-4)
    out.append(dict(id=r.id, 目印=r.目印, 向き=x.向き, 終値で割った="○" if len(over) else "×", 最初の足の終わり_utc=str(end5[a + over[0]])[:16] if len(over) else "", 終値=f"{c5[a + over[0]]:.3f}" if len(over) else ""))
o = pd.DataFrame(out); o.to_csv("../tables/step_wd11_mark.csv", index=False); print(len(o), o.終値で割った.value_counts().to_dict())
