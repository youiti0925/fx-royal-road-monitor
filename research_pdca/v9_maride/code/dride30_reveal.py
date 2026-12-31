"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride30: 型が大きい場面 61 回の、負けの 4 分類(所有者の決まり 34)を数える。
結果が描いてある絵を見た後の分類なので「後から見た感想」。成績ではない。"""
import sys, re, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride30_61")
L = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride30_61"].copy()
assert len(L) == 61
L["cls"] = [m.group(1) if (m := re.search("負けの分類=([^。]+)。", s)) else "" for s in L.note]
K = pd.read_csv(R + "research_pdca/v9_maride/tables/dride30_key.csv", comment="#")
S = pd.read_csv(R + "research_pdca/v9_maride/tables/dride29_stops.csv", comment="#")
d = L.merge(K, left_on="panel", right_on="name").merge(S, on=["row", "N"], suffixes=("", "_s"))
assert len(d) == 61
sgn = d.side.str.upper().map({"BUY": 1, "SELL": -1})
d["pips"] = (d.out_price_orig - d.late_price) * sgn * 100
d["units"] = d.pips / d.stop_pips_orig
assert ((d.reason_orig == "stop") == (d.cls != "")).all(), "分類は損切りの回だけ"
print("絵 61 枚のうち 61 枚を開いた(結果が見える絵。後から見た感想)")
print(f"全部 {len(d)} 回: 勝ち {(d.pips>0).sum()} 負け {(d.pips<=0).sum()} 合計 {d.pips.sum():+.0f} pips / {d.units.sum():+.1f} 倍")
for c, g in d[d.cls != ""].groupby("cls"):
    print(f"  負け {c}: {len(g)} 回 {g.pips.sum():+.0f} pips  損切りまでの時間のまん中 "
          f"{((pd.to_datetime(g.out_utc_orig)-pd.to_datetime(g.late_utc)).dt.total_seconds()/3600).median():.1f} 時間")
d = d.sort_values("late_utc"); cl = []; end = None; cid = 0
for a, b in zip(pd.to_datetime(d.late_utc), pd.to_datetime(d.out_utc_orig)):
    if end is None or a > end: cid += 1; end = b
    else: end = max(end, b)
    cl.append(cid)
d["cl"] = cl; g = d.groupby("cl").pips.sum()
print(f"時間が重なる回をまとめると {len(g)} かたまり: 黒字 {(g>0).sum()} 赤字 {(g<=0).sum()}")
print("一番大きいかたまり 3 つ:", [f"{v:+.0f}" for v in g.sort_values(ascending=False).head(3)], "pips")
