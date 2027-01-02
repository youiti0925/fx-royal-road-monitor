"""別ルート dride54(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride53 の悪い組(4 時間足の平均の傾きが強く入る向き)40 回の「入った後」を、絵 40 枚を全部開いてから数える。後から見た分け方。"""
import sys, csv, re, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride54_look")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
a = pd.read_csv(T + "dride54_after.csv", comment="#").merge(pd.read_csv(T + "dride54_key.csv", comment="#"), on=k); assert len(a) == 40
L = {x["picture"].split("/")[-1][:-4]: re.match("【(.*?)】", x["note"]).group(1) for x in csv.DictReader(open(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv")) if x["count"] == "dride54_look"}
a["kind"] = a["name"].map(L); assert a.kind.notna().all(); a["p"] = a.real_pips
def line(n, x): print(f"  {n}: {len(x)} 回 {(x.p>0).sum()} 勝 {(x.p<=0).sum()} 敗 {x.p.sum():+.0f} pips / 損切りまん中 {x.stop_pips.median():.1f} / 出るまでまん中 {x.minutes_to_exit.median():.0f} 分 / 入る前 180 分の走りまん中 {x.pre_entry_run180_pips.median():.0f}")
line("全部", a); [line(v, x) for v, x in a.groupby("kind")]
s = a[a.reason == "stop"]; print("損切り", len(s), "回のうち")
print("  その後 8 時間のうちに入った値段へ戻った:", (s.returned_to_entry_after_max == "yes").sum(), " 損切りが無ければ利確に届いた:", (s.would_reach_target_if_no_stop == "yes").sum())
for m in (10, 30, 60, 120): print(f"  {m} 分以内に損切り: {(s.minutes_to_exit <= m).sum()}")
for x in (1.5, 2, 3): print(f"  一番逆が損切り幅の {x} 倍以内: {(s.max_against_pips_8h <= x * s.stop_pips).sum()}")
print("  入る前 180 分の走り 20 pips 以上:", (a.pre_entry_run180_pips >= 20).sum(), "回", f"{a[a.pre_entry_run180_pips >= 20].p.sum():+.0f}", "/ 未満:", (a.pre_entry_run180_pips < 20).sum(), "回", f"{a[a.pre_entry_run180_pips < 20].p.sum():+.0f}")
