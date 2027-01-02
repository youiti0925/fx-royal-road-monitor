"""別ルート dride58(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride57 と同じ 139 回(絵 139 枚は全部開いた)に、入るタイミングの列を付けて並べる。止める条件ではなく、比べるだけ。"""
import sys, csv, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride57_look")
T = B + "research_pdca/v9_maride/tables/"; K = ["row", "N", "side", "attempt", "in_utc"]
s = pd.read_csv(T + "dride57_state.csv", comment="#").merge(pd.read_csv(T + "dride58_timing.csv", comment="#"), on=K, suffixes=("", "_t")).merge(pd.read_csv(T + "dride57_key.csv", comment="#"), on=K)
assert len(s) == 139
L = {r["picture"].split("/")[-1][:-4]: r["note"].split("。")[0].replace("【分け】", "") for r in csv.DictReader(open(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv")) if r["count"] == "dride57_look"}
s["cat"] = s.name.map(L); s["yr"] = s.in_utc.str[:4]
def line(tag, x):
    if len(x) == 0: print(f"  {tag}: 0 回"); return
    p = x.base_real_pips; w = (p > 0).sum(); y = x.groupby("yr").base_real_pips.sum()
    print(f"  {tag}: {len(x)} 回 {w} 勝 {len(x)-w} 敗({w/len(x)*100:.0f}%){p.sum():+.0f} pips / 2022 {y.get('2022',0):+.0f}・2023 {y.get('2023',0):+.0f} / タイミング負け {(x.cat=='タイミング').sum()}")
def cut(col, edges):
    print(col)
    for lo, hi in zip(edges[:-1], edges[1:]): line(f"{lo}〜{hi}", s[(s[col] >= lo) & (s[col] < hi)])
cut("pos60", [-9, 0.5, 0.8, 0.95, 9]); cut("pos240", [-9, 0.5, 0.8, 0.95, 9]); cut("pos1440", [-9, 0.5, 0.8, 0.95, 9])
cut("ext5_R", [-9, 0.25, 0.5, 1, 99]); cut("last5_body_R", [-99, 0, 0.15, 0.4, 99]); cut("last15_move_R", [-99, 0, 0.3, 0.8, 99])
cut("h1_range24_R", [0, 2, 4, 8, 999]); cut("bars_since_5m_low", [-1, 15, 30, 45, 999]); cut("spike60", [0, 1, 2])
print("入った後の最初の 60 分(入る条件には使えない。降りる所のヒント)")
cut("mfe60_R", [-9, 0.25, 0.5, 1, 99]); cut("mae60_R", [-9, 0.25, 0.5, 0.9, 99])
print("絵の分けごとの、列のまん中")
print(s.groupby("cat")[["pos60", "pos240", "pos1440", "ext5_R", "last5_body_R", "last15_move_R", "h1_range24_R", "bars_since_5m_low", "mfe60_R", "mae60_R"]].median().round(2).to_string())
