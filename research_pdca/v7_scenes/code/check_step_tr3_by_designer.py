"""実験・観測専用。設計した AI の別計算:利確の前後 3 pips に、まだ越えられていない 1 時間足の山谷(左右 5 本)があるか(決め 57)。
係のコードは使わず、1 分足から 1 時間足と 5 分足を自分で作る。勝ち負けは読まない。最後の 20 場面は除く。
python3 -B code/check_step_tr3_by_designer.py [表の名前]"""
import glob, re, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; T = H / "tables"; R = H.parents[1]; LOOK = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
rd = lambda n: pd.read_csv(T / n, dtype=str, keep_default_na=False, comment="#").set_index("id")


def bars():
    out = []
    for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        d = pd.read_csv(f); k = d.columns[0]; d[k] = pd.to_datetime(d[k], format="%m/%d/%Y %H:%M:%S.%f"); d = d[d[k] < "2024-02-01"]
        if len(d): out.append(d.set_index(k)[["BidHigh", "BidLow", "BidClose"]])
    d = pd.concat(out).sort_index(); d = d[~d.index.duplicated()]
    return [pd.DataFrame(dict(h=g.BidHigh.max(), l=g.BidLow.min(), c=g.BidClose.last())).dropna() for g in (d.resample(r, label="right", closed="left") for r in ("1h", "5min"))]


h1, m5 = bars(); m = rd("step_dw7_main.csv.gz"); k = rd("step_tr_k57.csv.gz"); last20 = set(re.findall(r"[XR]\d{4}|BL\d{4}", (H / "FINAL32.md").read_text(encoding="utf-8"))[-20:]) if (H / "FINAL32.md").exists() else set()
ht, mt = h1.index.values, m5.index.values; mc = m5.c.values; hit = {}
for i, r in m.iterrows():
    if i[:6].rstrip("_") in last20 or k.at[i, "K57"] != "×": continue
    t = np.datetime64(r["入る時刻_utc"][:16]); s = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"]); n = np.searchsorted(ht, t, "right"); a = max(0, n - LOOK); x = (h1.h if s > 0 else h1.l).values[a:n] * s; got = []
    for j in np.flatnonzero(np.abs(np.round(x * s, 3) - tp) <= .03 + 1e-9):
        if j < 5 or j + 5 >= len(x) or not (x[j] > x[j - 5:j].max() and x[j] >= x[j + 1:j + 6].max()): continue
        b = mc[np.searchsorted(mt, ht[a + j], "right"):np.searchsorted(mt, t, "right")]      # 山谷の足が閉じた後の 5 分足の終値
        if len(b) and (s * b - x[j]).max() >= .01 - 1e-9: continue
        got.append(round(float(x[j] * s), 3))
    if got: hit[i] = got
g = m["組_合わせ"]; print("× の行のうち、1 時間足の山谷が前後 3 pips にある行", len(hit), "主", sum(g[i] == "主" for i in hit)); print(list(hit.items())[:8])
if len(sys.argv) > 1 and sys.argv[1] != "-":
    w = rd(sys.argv[1]); up = {i for i in m.index if k.at[i, "K57"] == "×" and w.at[i, "K57"] == "○" and i[:6].rstrip("_") not in last20}; print("係の表で ×→○", len(up), "私だけ", sorted(set(hit) - up), "係だけ", sorted(up - set(hit)))
