"""別ルート dride51(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
入るのは元の値段のまま。T 分たっても、終値が「入値 + 損切り幅の X 倍」まで行かなければ、そこで降りる。行った回は元のまま持つ。
絵を見た 224 回。実際の売り買いの差を引いた pips。0.3 倍・30 分で降りた 40 回のうち 40 回を、降りた後まで描いた絵で開いた(後から見た感想)。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride51_look")
T = B + "research_pdca/v9_maride/tables/"
d = pd.read_csv(T + "dride51_timeexit.csv", comment="#"); assert len(d) == 1344
def line(n, x): print(f"  {n}: {len(x)} 回 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips")
o = d[(d.X == 0.3) & (d["T"] == 30)]; print("224 回"); line("合図ですぐ入って持つ(元)", o.real_orig_pips)
for (X, t), g in d.groupby(["X", "T"]):
    print(f"X={X} 倍・{t} 分:", g.reason.value_counts().to_dict()); line("全部", g.real_pips)
    e = g[g.reason == "time_exit"]; line("時間で降りた回", e.real_pips); line("その回を持っていた時", e.real_orig_pips)
    print("   降りた回のその後: 利確に届いた", (e.later_target == "yes").sum(), " 損切り", (e.later_stop == "yes").sum(), " どちらでもない", ((e.later_target != "yes") & (e.later_stop != "yes")).sum())
    c = g[g.confirmed == "yes"]; line("確かめが出て持った回", c.real_pips)
    for y, x in g.groupby(pd.to_datetime(g.entry_utc).dt.year): line(f"   {y} 年", x.real_pips)
