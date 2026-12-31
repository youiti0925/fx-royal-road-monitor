"""別ルート dride56(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
得した後の守り方 6 通りを、同じ 321 回で並べる。入り・元の損切り・元の利確は同じ。降りる所を描いた絵 24 枚を開いてから数える。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride56_look")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
a = pd.read_csv(T + "dride56_exits.csv", comment="#"); assert len(a) == 321
s = pd.read_csv(T + "dride53_state97.csv", comment="#") if False else None
N = {"X0": "元のまま", "B10": "1 倍で建値へ", "B15": "1.5 倍で建値へ", "B20": "2 倍で建値へ", "H10": "1 倍で半分降りる", "T5": "1 倍の後 5 分の山谷へ追う", "L10": "1 倍の後 0.5 倍の得を守る"}
a["half"] = pd.to_datetime(a.entry_utc).dt.to_period("6M").astype(str); a["yr"] = a.entry_utc.str[:4]
def line(tag, x):
    for v, n in N.items():
        p = x[v + "_pips"]; w = (p > 0.5).sum(); z = (p.abs() <= 0.5).sum(); l = (p < -0.5).sum()
        print(f"  {tag} {n}: 得 {w}・±0 {z}・損 {l}(得 {w/len(x)*100:.0f}%){p.sum():+.0f} pips / 倍で {(p/x.stop_pips).sum():+.1f} / 出るまでまん中 {x[v+'_min'].median():.0f} 分")
print("321 回全部"); line("", a)
for y, x in a.groupby("yr"): print(y, len(x), "回:", " ".join(f"{v} {x[v+'_pips'].sum():+.0f}" for v in N))
for g, x in a.groupby("group"): print(g, len(x), "回:", " ".join(f"{v} {x[v+'_pips'].sum():+.0f}" for v in N))
print("元の勝ち(利確)", (a.X0_reason == "target").sum(), "回のうち、建値へ上げて切られた:", ((a.X0_reason == "target") & (a.B10_reason == "be_stop")).sum(), "/ 1.5 倍:", ((a.X0_reason == "target") & (a.B15_reason == "be_stop")).sum(), "/ 2 倍:", ((a.X0_reason == "target") & (a.B20_reason == "be_stop")).sum())
print("元の損切り", (a.X0_reason == "stop").sum(), "回のうち、建値で助かった:", ((a.X0_reason == "stop") & (a.B10_reason == "be_stop")).sum(), "/ 1.5 倍:", ((a.X0_reason == "stop") & (a.B15_reason == "be_stop")).sum(), "/ 2 倍:", ((a.X0_reason == "stop") & (a.B20_reason == "be_stop")).sum())
