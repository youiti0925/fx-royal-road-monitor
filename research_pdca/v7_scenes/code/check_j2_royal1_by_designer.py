"""実験。観測専用 / READY通知不可 / 売買未使用。王道を 1 回数えた後の確かめ(AI 設計者が別に書いた)。
1) J2(最後の谷・山から何本たったか ÷ ふだんの間隔)を 1 分足から作り直して、固定した表と照らす。
2)「先に得」(入る値段から損切り幅と同じだけ、得と損のどちらへ先に着いたか)を作り直して照らす。
3) J2 の 3 つの組ごとに、先に得の割合と、利確・損切りまで持った本当の成績を、年を分けて並べる(後から見た並べ。判定は step_fq2.py)。"""
import numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
import sys; sys.path.insert(0, str(ROOT / "scripts")); import study_gate; study_gate.require(ROOT / "research_pdca/oudo1")      # 2027-01-02 に 1 回、この行が無いまま動かした(F854)。登録に名前が無いので、今は止まる
TAB = ROOT / "research_pdca/v7_scenes/tables"
def m1():
    L = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz"); d["t"] = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f")
        L.append(d[d.t < "2024-02-01"])
    return pd.concat(L).sort_values("t").drop_duplicates("t").reset_index(drop=True)
M = m1(); T = M.t.to_numpy("datetime64[ns]"); bo, bh, bl, ah, al = (M[c].to_numpy(float) for c in ("BidOpen", "BidHigh", "BidLow", "AskHigh", "AskLow"))
d = pd.read_csv(TAB / "ROYAL1_TRADES.csv.gz", comment="#"); d = d[d["組"] == "主"].set_index("id")
main = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#").set_index("id").loc[d.index]
h = pd.read_csv(TAB / "step_hj_ways2.csv.gz", comment="#").set_index("id").loc[d.index]; fq = pd.read_csv(TAB / "step_fq_first_real.csv").set_index("id").loc[d.index]
buy = main["向き"].eq("買い"); when = pd.to_datetime(main["入る時刻_utc"]).dt.tz_localize(None) if pd.to_datetime(main["入る時刻_utc"]).dt.tz is not None else pd.to_datetime(main["入る時刻_utc"])
out = {}
for i in d.index:
    k = int(np.searchsorted(T, np.datetime64(when[i], "ns"))); e, w = main.at[i, "入る値段"], abs(main.at[i, "入る値段"] - main.at[i, "損切り"]); r = "分からない"
    for a in range(k, len(T), 2000):
        s = slice(a, a + 2000); g, b = ((bh[s] >= e + w - 1e-6, bl[s] <= e - w + 1e-6) if buy[i] else (al[s] <= e - w + 1e-6, ah[s] >= e + w - 1e-6))
        q = np.flatnonzero(g | b)
        if len(q): r = "×" if b[q[0]] else "○"; break
    out[i] = r
mine = pd.Series(out); known = fq["先に得"] != "分からない"
print("先に得 照らし", int(known.sum()), "違い", int((mine[known] != fq["先に得"][known]).sum()), "分からない", int((~known).sum()))
bars = {}
for tf, n in (("M5", 5), ("M15", 15), ("H1", 60)):
    g = M.groupby(M.t.dt.floor(f"{n}min")); bars[tf] = (g["BidHigh"].max(), g["BidLow"].min(), n)
bad = seen = 0; tfs = h["tf"].value_counts().to_dict()
for i in d.index:
    if pd.isna(pd.to_numeric(h.at[i, "J2"], errors="coerce")) or h.at[i, "tf"] not in bars: continue
    H, L, n = bars[h.at[i, "tf"]]; j = H.index.searchsorted(when[i] - pd.Timedelta(minutes=n), side="right")      # 入る時刻までに閉じた足
    x = (L.to_numpy()[max(0, j - 400):j] if buy[i] else -H.to_numpy()[max(0, j - 400):j]); last = pd.Timestamp(h.at[i, "J2_最後の山谷の時刻"]); seen += 1
    tt = H.index[max(0, j - 400):j]; pos = [p for p in range(len(tt)) if tt[p] == last or tt[p] + pd.Timedelta(minutes=n) == last]
    if not pos or all(abs((len(tt) - 1 - p) - float(h.at[i, "J2_たった本数"])) > 1 for p in pos) or not any(x[p] <= x[max(0, p - 2):p + 3].min() + 1e-9 for p in pos): bad += 1
print("J2 最後の谷・山と本数 照らし", seen, "違い", bad, "足", tfs)
J = pd.to_numeric(h["J2"], errors="coerce"); print("J2 = 本数÷まん中", int((abs(pd.to_numeric(h["J2_たった本数"], errors="coerce") / pd.to_numeric(h["J2_間隔のまん中本"], errors="coerce") - J) > 0.002).sum()), "違い")
s = np.where(buy, 1, -1); pips = (d["出た値段"] - d["入る値段"]) * s * 100; W = (main["入る値段"] - main["損切り"]).abs() * 100; R = pips / W; y1 = when < "2023-02-01"
lo, hi = J[y1].quantile([1 / 3, 2 / 3]); print("区切り(前の年の 3 分の 1)", round(lo, 3), round(hi, 3)); win = fq["先に得"].eq("○"); fair = (W - fq["差_pips"]) / (2 * W)
for name, g in (("早い", J <= lo), ("中", (J > lo) & (J <= hi)), ("遅い", J > hi), ("全部", J.notna())):
    for yn, yy in (("前の年", y1), ("後の年", ~y1), ("両方", y1 | True)):
        q = g & yy & known; r = g & yy
        print(f"{name} {yn}: 先に得 {win[q].sum()}/{q.sum()} = {win[q].mean():.1%}(五分の見込み {fair[q].mean():.1%}) | 利確・損切りまで {r.sum()} 回 {(pips[r] > 0).sum()} 勝 {(pips[r] > 0).mean():.1%} {pips[r].sum():+.0f} pips 平均 {R[r].mean():+.3f}")
