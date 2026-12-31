"""別ルート dride57(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
大きく動く形(dride26 の 139 回、元の降り方)を、絵 139 枚を全部開いてから数える。入り直しの売り買いの差も引く。"""
import sys, csv, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride57_look")
T = B + "research_pdca/v9_maride/tables/"
s = pd.read_csv(T + "dride57_state.csv", comment="#"); k = pd.read_csv(T + "dride57_key.csv", comment="#")
assert len(s) == 139
s = s.merge(k, on=["row", "N", "side", "attempt", "in_utc"]); assert len(s) == 139
L = {r["picture"].split("/")[-1][:-4]: r["note"].split("。")[0].replace("【分け】", "") for r in csv.DictReader(open(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv")) if r["count"] == "dride57_look"}
s["cat"] = s.name.map(L); assert s.cat.notna().all()
def line(tag, x):
    p = x.base_real_pips; w = (p > 0).sum()
    print(f"  {tag}: {len(x)} 回 {w} 勝 {len(x)-w} 敗({w/len(x)*100:.0f}%){p.sum():+.0f} pips(元の数え方 {x.base_pips_dride26.sum():+.0f})/ 倍で {(p/x.R_pips).sum():+.1f}")
print("全部"); line("139 回", s)
print("年"); [line(y, x) for y, x in s.groupby(s.in_utc.str[:4])]
print("売り買い"); [line(y, x) for y, x in s.groupby("side")]
print("何回目"); [line(str(y), x) for y, x in s.groupby("attempt")]
print("4 時間足の平均の傾き(入る向きを正)")
for lo, hi in [(-999, -10), (-10, 0), (0, 10), (10, 999)]: line(f"{lo}〜{hi}", s[(s.h4_sma20_slope_pips >= lo) & (s.h4_sma20_slope_pips < hi)])
print("日足の平均の傾き"); [line(n, x) for n, x in [("向きと逆", s[s.d1_sma20_slope_pips < 0]), ("向きと同じ", s[s.d1_sma20_slope_pips >= 0])]]
print("入る前 180 分に逆へ来た幅"); [line(n, x) for n, x in [("10 未満", s[s.pre_run180_pips < 10]), ("10〜25", s[(s.pre_run180_pips >= 10) & (s.pre_run180_pips < 25)]), ("25 以上", s[s.pre_run180_pips >= 25])]]
print("損切り幅"); [line(n, x) for n, x in [("25 未満", s[s.R_pips < 25]), ("25〜40", s[(s.R_pips >= 25) & (s.R_pips < 40)]), ("40 以上", s[s.R_pips >= 40])]]
print("絵で分けた負け"); [line(c, x) for c, x in s.groupby("cat")]
l = s[s.base_real_pips <= 0]
print("負け", len(l), "回: 出るまでまん中", l.base_min.median(), "分 / 切られる前に 1 倍以上 得:", (l.mf_over_R >= 1).sum(), "/ 2 倍以上:", (l.mf_over_R >= 2).sum(), "/ 60 分以内:", (l.base_min <= 60).sum(), "/ 240 分以内:", (l.base_min <= 240).sum())
w = s[s.base_real_pips > 0]; print("勝ち", len(w), "回: 出るまでまん中", w.base_min.median() / 60, "時間 / 1 回目", (w.attempt == 1).sum(), "2 回目", (w.attempt == 2).sum(), "3 回目", (w.attempt == 3).sum())
print("一番大きい勝ち 5 回を抜くと:", round(s.base_real_pips.sum() - w.base_real_pips.nlargest(5).sum()))
