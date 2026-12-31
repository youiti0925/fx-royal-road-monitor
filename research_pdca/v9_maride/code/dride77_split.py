"""別ルート dride77:77 回を、入る前・入った後の様子で分けて並べる(実験。王道の検証ではない)。
絵 77 枚を全部開いて LOOKED_ALT.csv に書いた後だけ動く。"""
import sys, pathlib
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/v8_timing116/code"))
import pic_first
pic_first.require("dride77_blind")
T = ROOT / "research_pdca/v9_maride/tables"
tr = pd.read_csv(T / "dride77_trades.csv")
ft = pd.read_csv(T / "dride77_features.csv", comment="#")
d = tr.merge(ft, on=["side", "in_utc"], validate="1:1")
assert len(d) == 77

def line(label, s):
    n = len(s); w = int((s > 0).sum())
    print(f"  {label}: {n} 回 {w} 勝 {n-w} 敗 {round(100*w/n) if n else 0}% {s.sum():+.0f} pips")

# 目で「降りる」と書いた回は、15 分後の値段で降りる(15 分より前に終わっていた回は元の結果)
ended = d.a_minutes <= 15
d["eye_pips"] = d.a_pips.where((d.enter == "yes") | ended, d.prog15_pips)
print("目で決めて、降りる回は 15 分後の値段で降りる"); line("全部", d.eye_pips)
print(f"  (15 分より前に終わっていた回 {int(ended.sum())})")
print("--- 入る前に分かる事 ---")
for name, m in [("箱の中で入った", d.in_box == 1), ("箱の外で入った", d.in_box == 0),
                ("損切り 10 未満", d.stop_pips < 10), ("損切り 10〜30", (d.stop_pips >= 10) & (d.stop_pips < 30)),
                ("損切り 30 以上", d.stop_pips >= 30),
                ("線から 10 未満", d.line_to_entry_pips.abs() < 10), ("線から 10 以上", d.line_to_entry_pips.abs() >= 10),
                ("入る足の実体 5 未満", d.body5_pips < 5), ("入る足の実体 5 以上", d.body5_pips >= 5)]:
    line(name + " a", d.a_pips[m])
print("--- 入った後 15 分で分かる事 ---")
for name, m in [("15分後 +3 以上", d.prog15_pips >= 3), ("15分後 0〜+3", (d.prog15_pips >= 0) & (d.prog15_pips < 3)),
                ("15分後 マイナス", d.prog15_pips < 0),
                ("良い側の1分足 8 本以上", d.better_bars15 >= 8), ("良い側の1分足 7 本以下", d.better_bars15 < 8)]:
    line(name + " a", d.a_pips[m])
    print("    目の答え:", dict(d.enter[m].value_counts()))
# 機械で同じ事:15 分後 +3 以上なら持つ、それ以外は 15 分後の値段で降りる
mech = d.a_pips.where((d.prog15_pips >= 3) | ended, d.prog15_pips)
print("機械:15分後 +3 以上なら持つ、ほかは 15 分後の値段で降りる"); line("全部", mech)
print("--- 目の答えと機械が違う回 ---")
x = d[(d.enter == "yes") != (d.prog15_pips >= 3)]
print(x[["name", "enter", "prog15_pips", "a_pips", "stop_pips"]].to_string(index=False))
d.to_csv(T / "dride77_split.csv", index=False)
