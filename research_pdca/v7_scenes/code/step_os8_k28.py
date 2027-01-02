"""実験。観測専用 / 売買未使用。手順OS8: K28(抜け)の条件を、主の全行で 5 分足を 1 分足の生の値から作り直して数える。勝ち負けは読まない。
条件(資料 K28): 終値が線から普段の値幅の 0.3 本分以上外、次の足の終値がさらに先、どちらの足も入る時刻までに閉じている。
自分で作る物 = 5 分足・普段の値幅(Wilder 14、2022-02-11 から)・条件の判定。借りる物 = 線の値と抜けの始まり(作り手の部品と表)。"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("os8_fr6", H / "code/step_fr6_cols.py"); F = importlib.util.module_from_spec(s); s.loader.exec_module(F)
DATA = H.parents[1] / "data/ohlc"
END = pd.Timestamp("2024-02-01")

files = [DATA / f"fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [DATA / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
X = pd.concat([pd.read_csv(f, usecols=["DateTime", "BidHigh", "BidLow", "BidClose"]) for f in files if f.exists()])
X["t"] = pd.to_datetime(X.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
X = X[(X.t >= "2022-02-11") & (X.t < END)].drop_duplicates("t").sort_values("t")
B = X.groupby(X.t.dt.floor("5min")).agg(h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
end = (B.index + pd.Timedelta("5min")).values.astype("datetime64[ns]")
h, l, c = B.h.values, B.l.values, B.c.values
pc = np.r_[c[:1], c[:-1]]
atr = pd.Series(np.maximum(h, pc) - np.minimum(l, pc)).ewm(alpha=1 / 14, adjust=False).mean().values

E = F.env()
M = E["M"]; main = M[M["組_合わせ"] == "主"]
table = F.rd("step_ck_items3.csv.gz").set_index("id")
bad, failed, same = [], 0, 0
fr7 = F.rd("step_fr7_cols.csv.gz").set_index("id")
for i, r in main.iterrows():
    sg = 1 if r["向き"] == "買い" else -1
    T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    line = F.line_for(E, i, sg)                                   # 作り手の足の番号で引く -> 時刻で合わせる
    old_end = E["J"].b5["end"]
    at = lambda k: line(int(np.searchsorted(old_end, end[k])))
    k0 = int(np.searchsorted(end, np.datetime64(E["br"].at[i, "抜けの始まり"], "ns")))
    n = int((end <= T).sum())
    got = None
    for j in range(k0, n - 1):
        if sg * (c[j] - at(j)) >= 0.3 * atr[j] - 1e-9:
            if sg * (c[j + 1] - c[j]) > 1e-9: got = j; break
            failed += 1
    if got is None: bad.append((i, r["形"], "0.3 本分外で閉じ、次の足もさらに先、の組が入る時刻までに無い"))
    elif i in fr7.index and fr7.at[i, "確かめた足"]:
        same += str(end[got + 1])[:16] == fr7.at[i, "確かめた足"][:16]
if __name__ == "__main__":
    print("主", len(main), "| 満たさない行", len(bad), "| 確かめた足が表と同じ", same, "| 主の中で、0.3 本分外で閉じたのに次の足が続かず見送った足", failed, "回")
    print("表の K28(主):", table.reindex(main.index).K28.value_counts().to_dict(), "| c の行:", table[table["形"] == "c"].K28.value_counts().to_dict())
    for x in bad[:40]: print("  ", *x)
    import hashlib
    pd.DataFrame([dict(主=len(main), 満たさない行=len(bad), 確かめた足が同じ=same, 見送った足=failed, まだ=int((table.K28 == "まだ").sum()), 主のまだ=int((table.reindex(main.index).K28 == "まだ").sum()),
                       表の指紋=hashlib.sha256((H / "tables/step_ck_items3.csv.gz").read_bytes()).hexdigest()[:16])]).to_csv(H / "draft_count/K28_CHECK_v2.csv", index=False)
