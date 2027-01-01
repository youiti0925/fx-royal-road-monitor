"""実験。観測専用 / READY通知不可 / 売買未使用。AI(設計者): D03 の 52 行(戻り高値・押し安値が、新しい端を付けた足と同じ足の中にある行)で、足の中の順番を 1 分足で見る。勝ち負けは読まない。
端の足は入る時刻より前に閉じている足だけ。先に戻りの端(売り=高値、買い=安値)が付いていれば「今の決め」のままでよい。python -B d03_order_by_designer.py"""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; T = H / "tables"
sp = importlib.util.spec_from_file_location("ba", H / "code/step_ba_table.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
m1 = (A.A if hasattr(A, "A") else A).load()[0]; t = m1.t.to_numpy("datetime64[ns]")
D = pd.read_csv(T / "step_fp3_d03.csv", comment="#", dtype=str, keep_default_na=False); B = pd.read_csv(T / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); out = []
for r in D.itertuples():
    sg = 1 if B.at[r.id, "向き"] == "買い" else -1; e = np.datetime64(r.端の足, "ns"); w = {"M5": 5, "M15": 15}[r.K14_足]; assert r.端の足 <= B.at[r.id, "入る時刻_utc"][:16]
    s = m1[(t >= e - np.timedelta64(w, "m")) & (t < e)]; hi, lo = s.BidHigh.to_numpy(), s.BidLow.to_numpy(); ih, il = int(hi.argmax()), int(lo.argmin()); back, end = (ih, il) if sg < 0 else (il, ih)
    px = hi.max() if sg < 0 else lo.min(); assert abs(px - float(r.値段_今)) < 1.1e-3, (r.id, px, r.値段_今)
    out.append((r.id, r.組, r.K14_足, r.端の足, str(s.t.iat[back])[11:16], str(s.t.iat[end])[11:16], "戻りが先" if back < end else "端が先" if back > end else "同じ1分", r.K14_今, r.K14_前の足だけ))
X = pd.DataFrame(out, columns=["id", "組", "足", "端の足", "戻りの分", "端の分", "順番", "K14_今", "K14_前の足だけ"]); print(X.groupby(["組", "順番"]).size().to_string()); print(X[X.K14_今 != X.K14_前の足だけ].to_string())
X["K14_順番で"] = np.where(X.順番.eq("戻りが先"), X.K14_今, X.K14_前の足だけ); X.to_csv(T / "d03_order_by_designer.csv", index=False)
print("今と変わる", X[X.K14_順番で != X.K14_今].to_string())
