"""別ルートの実験。王道の検証ではない。入った後の道筋を確率にする(所有者 M645「伸びそうならもつ伸びないなら利確」)。
(1) n 分後の含み損益の組ごとに、その先の動きの平均(でたらめなら 0)。(2) +5・+10 に届いた速さの組ごとに、その先へ伸びる割合(でたらめなら 2/3、1/2)。"""
import pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; d = pd.read_csv(R + "research_pdca/v8_timing116/tables/wave_halfyear.csv")
A, B = d[d.half == "前"], d[d.half == "後"]
bins = [-999, -10, -5, -2, 2, 5, 10, 999]; lab = ["-10以下", "-10〜-5", "-5〜-2", "-2〜+2", "+2〜+5", "+5〜+10", "+10以上"]
print("(1) 今の含み損益の組 → その先の動きの平均 pips(前の半分 / 後ろの半分)")
for a, b in ((3, 15), (5, 30), (10, 30), (15, 60), (30, 60), (30, 120), (60, 240)):
    print(f" {a}分後 → {b}分後")
    for i, nm in enumerate(lab):
        x = [g[(g[f'c{a}'] > bins[i]) & (g[f'c{a}'] <= bins[i + 1])] for g in (A, B)]
        v = [(g[f'c{b}'] - g[f'c{a}']) for g in x]
        mark = " ★" if min(len(v[0]), len(v[1])) >= 150 and np.sign(v[0].mean()) == np.sign(v[1].mean()) and min(abs(v[0].mean()), abs(v[1].mean())) >= 1.0 else ""
        print(f"   {nm}: 前 {len(v[0])}回 {v[0].mean():+.2f} / 後 {len(v[1])}回 {v[1].mean():+.2f}{mark}")
print("(2) +5 に −5 より先に届いた回。届くまでの分 → +10 に −5 より先に届く割合(でたらめ 67%)と、+20 に −5 より先(でたらめ 40%)")
for lo, hi in ((0, 1), (1, 3), (3, 6), (6, 12), (12, 30), (30, 9998)):
    s = []
    for g in (A, B):
        x = g[(g.tf5 < g.ta5) & (g.tf5 >= lo) & (g.tf5 < hi)]; s.append(f"{len(x)}回 +10:{(x.tf10 < x.ta5).mean():.0%} +20:{(x.tf20 < x.ta5).mean():.0%}")
    print(f"   {lo}〜{hi}分: 前 {s[0]} / 後 {s[1]}")
print("(3) +10 に −10 より先に届いた回。届くまでの分 → +20 に 0(入った値段)… の代わりに −10 より先に届く割合(でたらめ 67%)、+30(でたらめ 50%)")
for lo, hi in ((0, 2), (2, 5), (5, 10), (10, 20), (20, 45), (45, 9998)):
    s = []
    for g in (A, B):
        x = g[(g.tf10 < g.ta10) & (g.tf10 >= lo) & (g.tf10 < hi)]; s.append(f"{len(x)}回 +20:{(x.tf20 < x.ta10).mean():.0%} +30:{(x.tf30 < x.ta10).mean():.0%}")
    print(f"   {lo}〜{hi}分: 前 {s[0]} / 後 {s[1]}")
print("(4) 最初に −5 へ行った回(+5 より先)。行くまでの分 → その後 +5 に −15 より先に届く割合(でたらめ 67%)")
for lo, hi in ((0, 1), (1, 3), (3, 6), (6, 12), (12, 30), (30, 9998)):
    s = []
    for g in (A, B):
        x = g[(g.ta5 < g.tf5) & (g.ta5 >= lo) & (g.ta5 < hi)]; s.append(f"{len(x)}回 {(x.tf5 < x.ta15).mean():.0%}")
    print(f"   {lo}〜{hi}分: 前 {s[0]} / 後 {s[1]}")
