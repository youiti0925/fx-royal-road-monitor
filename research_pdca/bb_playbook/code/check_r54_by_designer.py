"""実験 / 売買未使用。r54: 型が大きい場面 74 回の、負けの 4 分類(所有者の決まり 34)を数える。
結果が描いてある絵を見た後の分類なので「後から見た感想」。成績ではない。"""
import os, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
T = R + "research_pdca/bb_playbook/tables/"
L = pd.read_csv(T + "LOOK_R54_AFTER_BY_DESIGNER.csv", comment="#").fillna("")
assert len(L) == 74 and L.note.nunique() == 74
assert all(os.path.exists(R + p) for p in L.picture)
K = pd.read_csv(T + "r54_key.csv", comment="#")
S = pd.read_csv(T + "r53_stops.csv", comment="#")
d = L.merge(K, on="name").merge(S, on=["row", "N"], suffixes=("", "_s"))
assert len(d) == 74
sgn = d.side.str.lower().map({"buy": 1, "sell": -1})
d["pips"] = (d.out_price_orig - d.late_price) * sgn * 100 - 0.5
d["units"] = d.pips / d.stop_pips_orig
assert ((d.reason_orig == "stop") == (d.loser_class != "")).all(), "分類は損切りの回だけ"
print("絵 74 枚のうち 74 枚を開いた(結果が見える絵。後から見た感想)")
print(f"全部 {len(d)} 回: 勝ち {(d.pips>0).sum()} 負け {(d.pips<=0).sum()} 合計 {d.pips.sum():+.0f} pips / {d.units.sum():+.1f} 倍")
for c, g in d[d.loser_class != ""].groupby("loser_class"):
    print(f"  負け {c}: {len(g)} 回 {g.pips.sum():+.0f} pips  損切りまでの時間のまん中 "
          f"{((pd.to_datetime(g.out_utc_orig)-pd.to_datetime(g.late_utc)).dt.total_seconds()/3600).median():.1f} 時間")
# 同じ動きに何回も入っている: 入ってから出るまでの時間が重なる回をまとめる
d = d.sort_values("late_utc"); cl = []; end = None; cid = 0
for a, b in zip(pd.to_datetime(d.late_utc), pd.to_datetime(d.out_utc_orig)):
    if end is None or a > end: cid += 1; end = b
    else: end = max(end, b)
    cl.append(cid)
d["cl"] = cl; g = d.groupby("cl").pips.sum()
print(f"時間が重なる回をまとめると {len(g)} かたまり: 黒字 {(g>0).sum()} 赤字 {(g<=0).sum()}")
print("一番大きいかたまり 3 つ:", [f"{v:+.0f}" for v in g.sort_values(ascending=False).head(3)], "pips")
