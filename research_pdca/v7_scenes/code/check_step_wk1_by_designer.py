"""実験。観測専用 / 売買未使用。AI 設計者の確かめ(決め 69)。step_wk1 の部品を使わず、生の 1 分足から 5 分足を作り直し、水平の線の場面で K24 を付け直す。勝ち負けは読まない。
戻りの始まり・確かめた足・帯の幅・線の値段は step_fr7_cols から借りる。python3 -B code/check_step_wk1_by_designer.py"""
import re, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; E = 1e-6
rd = lambda f: pd.read_csv(H / "tables" / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
f, w = rd("step_fr7_cols.csv.gz"), rd("step_wk1_cols.csv.gz"); P = []
for y in (2022, 2023, 2024):
    x = pd.read_csv(R / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz"); x.columns = [c.strip() for c in x.columns]
    x["t"] = pd.to_datetime(x["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); P.append(x[x.t < "2024-02-01"][["t", "BidOpen", "BidHigh", "BidLow", "BidClose"]])
m = pd.concat(P).sort_values("t"); m = m[m.t >= "2022-02-11"].drop_duplicates("t"); m.columns = ["t", "o", "h", "l", "c"]
b = m.groupby(m.t.dt.floor("5min")).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); e = (b.index + pd.Timedelta("5min")).values
o, h, l, c = (b[k].values for k in "ohlc"); pc = np.r_[c[0], c[:-1]]; END = {"M5": e, "M15": (m.groupby(m.t.dt.floor("15min")).c.last().index + pd.Timedelta("15min")).values}; tr = np.maximum(h, pc) - np.minimum(l, pc); tr[0] = h[0] - l[0]; A = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
B = []; G = rd("step_ee_line.csv.gz"); num = lambda t: (np.datetime64(t) - np.datetime64("2022-01-01")) / np.timedelta64(1, "m")
def line_at(i, flat, j):
    """斜め・首の線は、線の 2 点の間の「足の本数」で値段を出す(足の無い時間は数えない)。"""
    if i not in G.index: return flat                          # 後で足した 4 行。R0625 は右上がりの線(19:10 で 145.88 付近)なので、平らと見るこの計算では違いに出る。表が正しい
    r = G.loc[i]
    if r["種類"] == "水平" or not r["時刻2"]: return flat
    a, z = (int(np.searchsorted(END[r["tf"]], np.datetime64(r[k]))) for k in ("時刻1", "時刻2")); at = np.searchsorted(END[r["tf"]], e[j], "right") - 1; v1, v2 = float(r["値段1"]), float(r["値段2"])
    return v1 + (v2 - v1) * (at - a) / (z - a)

for i, r in f.iterrows():
    g = re.search(r"^線 ([\d.]+) を .*?帯\(±([\d.]+) pips\)", r["K24_理由"])
    if not r["戻りの始まり"] or not g or r["形"] != "e2": continue
    line, band = float(g[1]), float(r["帯の幅_pips"]) / 100; sg = 1 if r["向き"] == "買い" else -1; T = np.datetime64(r["入る時刻_utc"])
    a = int(np.searchsorted(e, np.datetime64(r["戻りの始まり"][:16]))); z = int(np.searchsorted(e, T, "right")); hit = []
    for j in range(a, z):
        body = abs(c[j] - o[j]); lo, up = min(o[j], c[j]) - l[j], h[j] - max(o[j], c[j]); q, other = (lo, up) if sg > 0 else (up, lo); near = l[j] if sg > 0 else h[j]; line = line_at(i, float(g[1]), j); big = q >= .5 * A[j] - E
        touch = sg * (near - line) <= band + E
        if touch and sg * (c[j] - line) > band + E and big and q >= .5 * body - E and q > E: hit.append("a")
        if touch and big and q > body + E and q > other + E: hit.append("p")
    B.append((i, w.at[i, "K24"], w.at[i, "K24_足"], "".join(sorted(set(hit)))))
q = pd.DataFrame(B, columns="id K24 足 hit".split()); wicky = q["足"].str.contains("ひげの足|ピンバー")
print("見た行", len(q)); print("表は ひげの足で○ なのに、別計算で無い", int((wicky & (q.hit == "")).sum()), q[wicky & (q.hit == "")].id[:8].tolist())
print("表は × なのに、別計算でひげの足がある", int(((q.K24 == "×") & (q.hit != "")).sum()), q[(q.K24 == "×") & (q.hit != "")].id[:12].tolist())
L = rd("step_ee_line.csv.gz")["種類"].reindex(q.id).values; D = (wicky & (q.hit == "")) | ((q.K24 == "×") & (q.hit != "")); flat = L == "水平"
print("水平の線の場面", int(flat.sum()), "違い", int((D & flat).sum()), q[D & flat][["id", "K24", "足", "hit"]].values.tolist()[:12]); print("ほかの線", int((~flat).sum()), "違い", int((D & ~flat).sum()))
