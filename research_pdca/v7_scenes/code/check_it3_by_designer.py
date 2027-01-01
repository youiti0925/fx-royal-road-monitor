"""AI(設計)の別の計算:平均線の並び(20 本と 75 本)が入る向きと逆か。1 分足から 5 分・15 分足を作り直し、step_it3_cols の 平均線_新・理由と照らす。勝ち負けは読まない。"""
import glob, pathlib, re, sys
import numpy as np, pandas as pd
R = pathlib.Path(__file__).resolve().parents[3]; T = R / "research_pdca/v7_scenes/tables"
P = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidClose"]); d["t"] = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f")
    P.append(d.loc[d["t"] < "2024-02-01", ["t", "BidOpen", "BidClose"]])
m = pd.concat(P).drop_duplicates("t").sort_values("t").set_index("t")
B = {n: m["BidClose"].resample(f"{n}min").last().dropna() for n in (5, 15)}
def order(c):
    a, b = pd.Series(c).rolling(20).mean().to_numpy(), pd.Series(c).rolling(75).mean().to_numpy()
    d20, d75 = a[-1] - a[-11], b[-1] - b[-11]
    return 1 if d20 > 0 and d75 > 0 and a[-1] > b[-1] else -1 if d20 < 0 and d75 < 0 and a[-1] < b[-1] else 0
i = pd.read_csv(T / "step_it3_cols.csv.gz", dtype=str, keep_default_na=False, comment="#")
w = pd.read_csv(T / "step_dw7_main.csv.gz", dtype=str, keep_default_na=False, comment="#").set_index("id")
idx = m.index; cl = m["BidClose"].to_numpy(); out = {"閉じた足": [0, 0], "作りかけも": [0, 0]}; bad = []
for r in i.itertuples():
    g = re.match(r"(\d+)分足", r.平均線_理由)
    if not g: bad.append((r.id, "足が読めない", r.平均線_理由[:40])); continue
    n = int(g[1]); e = pd.Timestamp(w.at[r.id, "入る時刻_utc"]).tz_localize(None); sg = 1 if w.at[r.id, "向き"] == "買い" else -1
    b = B[n]; k = b.index.searchsorted(e.floor(f"{n}min")); closed = b.to_numpy()[max(0, k - 120):k]
    q = idx.searchsorted(e); part = closed if e == e.floor(f"{n}min") else np.append(closed, cl[q - 1])
    rev = "その逆" in r.平均線_理由
    for name, c in (("閉じた足", closed), ("作りかけも", part)):
        same = (order(c) == -sg) == rev if (rev or r.平均線_前 == "○") else None
        if same is None: continue
        out[name][0 if same else 1] += 1
        if not same and name == "閉じた足": bad.append((r.id, r.平均線_前, r.平均線_新, order(c), sg))
print("[合う, 違う]", out); print(len(bad), bad[:12])
