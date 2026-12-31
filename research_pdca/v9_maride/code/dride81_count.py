"""別ルート dride81(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
2023-01-01〜2024-01-31 に入った 75 回(dride72 の 40 回 + dride80 の 35 回。新しく数え直した回ではない)。
入った後まで描いた絵 75 枚を AI 本人が全部開き、抜けた後に値段が何をしたかを 1 回ずつ分けた(LOOKED_ALT.csv の dride81_look)。
結果が見える絵で言った事なので、全部「後から見た感想」。ここでは、その分け方を係の表(dride81_key.csv)の数字と照らすだけ。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride81_look")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride81_key.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride81_look"].copy()
L["no"] = L.picture.str.extract(r"(W\d\d)\.png"); L["cat"] = L.note.str.extract(r"\[([A-Z]):")
d = k.merge(L[["no", "enter", "cat", "note"]], on="no", how="left")
print(f"回数 {len(d)}。絵を開いて書いた {int(d.cat.notna().sum())}")
d["mfe_R"] = d.mfe_pips / d.R_pips; d["back_R"] = d.after_stop_24h_back_pips / d.R_pips
def line(tt, x):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x.a_pips > 0).sum(); l = (x.a_pips < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w/n*100:.0f}% {x.a_pips.sum():+.0f} pips(1 回 {x.a_pips.mean():+.1f})")
line("全部", d); print(" 終わり方:", d.a_reason.value_counts().to_dict())
NM = {"W": "勝ち", "A": "底や天井で入りすぐ反対へ", "B": "箱の端で進まず戻された", "C": "進んだが利確に届かず戻された", "S": "損切りの後で利確の値段まで行った", "N": "急変"}
print("--- 絵で分けた組(後から見た感想)と表の数字 ---")
for c in "WABCSN":
    x = d[d.cat == c]
    print(f" {NM[c]}: {len(x)} 回 {x.a_pips.sum():+.0f} pips。損切り幅まん中 {x.R_pips.median():.1f}、線から先 まん中 {x.past_line_pips.median():+.1f}、"
          f"一番進んだ所 まん中 {x.mfe_R.median():.2f} 倍、終わるまで まん中 {x.a_minutes.median():.0f} 分")
print("--- 絵の分け方は表と合うか ---")
print(" 勝ちと書いた回で a が + でない:", d[(d.cat == "W") & ~(d.a_pips > 0)].no.tolist(), " 負けと書いた回で a が +:", d[(d.cat != "W") & (d.a_pips > 0)].no.tolist())
s = d[d.cat == "S"]
print(f" 「損切りの後で利確の値段まで行った」{len(s)} 回のうち、表で 24 時間以内に損切りから 3 倍以上戻った: {int((s.back_R >= 3).sum())}"
      f"(足りない: {s[~(s.back_R >= 3)][['no','R_pips','after_stop_24h_back_pips']].values.tolist()})")
lost = d[(d.a_reason == "stop")]
print(f" 損切り {len(lost)} 回のうち、表で 24 時間以内に損切りから 3 倍以上戻った(= 利確の値段まで行った): {int((lost.back_R >= 3).sum())}。"
      f"そのうち絵で S と書いた {int(((lost.back_R >= 3) & (lost.cat == 'S')).sum())}")
c_ = d[d.cat == "C"]; print(f" 「進んだが届かず」{len(c_)} 回の一番進んだ所: {sorted(c_.mfe_R.round(2).tolist())}")
b_ = d[d.cat.isin(["A", "B"])]; print(f" 「すぐ反対・進まず」{len(b_)} 回の一番進んだ所(倍): まん中 {b_.mfe_R.median():.2f}、0.5 倍以上 {int((b_.mfe_R >= .5).sum())} 回")
print("--- 負けの数字(表だけから)---")
ls = d[d.a_pips < 0]
print(f" 負け {len(ls)} 回:一度も 0.5 倍進まなかった {int((ls.mfe_R < .5).sum())}、0.5〜1 倍 {int(((ls.mfe_R >= .5) & (ls.mfe_R < 1)).sum())}、1 倍以上 {int((ls.mfe_R >= 1).sum())}")
print(f" 負け {len(ls)} 回:5 分足の終値が箱の中へ戻った {int(ls.back_in_box_minutes.notna().sum())}、戻るまで まん中 {ls.back_in_box_minutes.median():.0f} 分")
w = d[d.a_pips > 0]; print(f" 勝ち {len(w)} 回:途中で 5 分足の終値が箱の中へ戻った {int(w.back_in_box_minutes.notna().sum())}")
print("--- 損切りの幅ごと ---")
for lo, hi in [(0, 10), (10, 20), (20, 35), (35, 999)]:
    x = d[(d.R_pips >= lo) & (d.R_pips < hi)]; line(f" 損切り {lo}〜{hi} pips", x)
    print(f"    組: {x.cat.value_counts().to_dict()}")
print("--- 線からどれだけ先で入ったか ---")
for lo, hi in [(-99, 0), (0, 5), (5, 15), (15, 999)]:
    x = d[(d.past_line_pips >= lo) & (d.past_line_pips < hi)]; line(f" {lo}〜{hi} pips", x); print(f"    組: {x.cat.value_counts().to_dict()}")
print("--- 後から見て「入る・入らない」と書いた答え(結果を知った後。予想ではない)---")
for e in ["yes", "no"]: line(f" {e}", d[d.enter == e])
print("--- 向き・月 ---")
for sd in ["BUY", "SELL"]: line(f" {sd}", d[d.side == sd])
d["ym"] = d.in_utc.str[:7]
for ym, x in d.groupby("ym"): line(f" {ym}", x)
d.drop(columns=["ym"]).to_csv(T + "dride81_trades.csv", index=False)
