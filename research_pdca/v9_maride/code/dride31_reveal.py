"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride31 / r55:元の入る時刻で、入る前だけの数字の列(作業役の表)と、元の損切り・元の利確・そのまま持つ形の結果を並べる。
予想 P1〜P4 は数える前に RESULTS_LEDGER(dride30・r54 の項)に書いた。止める条件ではなく ○× の列(M524)。引数 bb でボリンジャー(0.5 pips 引く)。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; ALT = "bb" not in sys.argv
if ALT:
    sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
    pic_first.require("dride30_61"); pic_first.require("dride29_36")
    S = pd.read_csv(R + "research_pdca/v9_maride/tables/dride29_stops.csv", comment="#")
    C = pd.read_csv(R + "research_pdca/v9_maride/tables/dride31_columns.csv", comment="#"); cost, tg, big = 0.0, "g1", 30
else:
    for f, n in (("LOOK_R54_AFTER_BY_DESIGNER.csv", 74), ("LOOK_R53_AFTER_BY_DESIGNER.csv", 24)):
        lk = pd.read_csv(R + "research_pdca/bb_playbook/tables/" + f, comment="#"); assert len(lk) >= n and lk.note.nunique() == len(lk)
    S = pd.read_csv(R + "research_pdca/bb_playbook/tables/r53_stops.csv", comment="#")
    C = pd.read_csv(R + "research_pdca/bb_playbook/tables/r55_columns.csv", comment="#"); cost, tg, big = 0.5, "target", 40
d = S.merge(C, on=["row", "N"], suffixes=("", "_c")); assert len(d) == len(S) == len(C)
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1)
d["tp"] = (d[tg] - d.late_price) * d.sg * 100
d = d[d.tp >= 2 * d.stop_pips_orig].copy()          # 2 倍に届く回だけ(決まり 33)
d["p"] = (d.out_price_orig - d.late_price) * d.sg * 100 - cost
d["u"] = d.p / d.stop_pips_orig; d["w"] = d.p > 0
t = pd.to_datetime(d.late_utc)
d["half"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], [1, 2, 3], 4)
big3 = d.news_next24h.fillna("").str.contains("CPI|FOMC|jobs")
cols = {
    "P1 60分足が味方(平均の味方側 + 傾きも味方)": (d.ma60_side_pips > 0) & (d.ma60_slope_pips > 0),
    "    60分足の平均の味方側だけ": d.ma60_side_pips > 0,
    "    4時間足の平均の味方側": d.ma4h_side_pips > 0,
    "P2 次の 24 時間に雇用統計・CPI・FOMC がない": ~big3,
    "P3 直近 24 時間の幅の、追いかける側 2 割ではない": d.pos24 < 0.8,
    "P4 1分足の直前 30 分で追いかけていない(60 分足 1 本の値幅より小さい)": d.chase30_pips < d.a60_pips,
    "    直前 6 本のうち逆へ進んだ足が 2 本以下": d.hh_ll_60 <= 2,
}
def line(z):
    return f"{len(z):3d} 回 {100*z.w.mean():3.0f}% {z.p.sum():+6.0f} pips {z.u.sum():+6.1f} 倍" if len(z) else "  0 回"
def show(z, name):
    print(f"\n== {name}: {line(z)}")
    for k, m in cols.items():
        m = m.reindex(z.index); a, b = z[m], z[~m]; ok = 0; tot = 0
        for h in (1, 2, 3, 4):
            x, y = a[a.half == h], b[b.half == h]
            if len(x) >= 3 and len(y) >= 3: tot += 1; ok += x.u.mean() > y.u.mean()
        print(f"{k}\n      ○ {line(a)}   × {line(b)}   半年ごと ○ の方が良い {ok}/{tot}")
show(d, "全部の場面"); show(d[d.stop_pips_orig >= big], f"元の損切り {big} pips 以上(大きい型)")
m = cols[list(cols)[0]] & cols[list(cols)[3]] & cols[list(cols)[4]]
print("\n== P1・P2・P3 が 3 つとも ○ の回(後から組み合わせた物。参考)")
for nm, z in (("全部", d), ("大きい型", d[d.stop_pips_orig >= big])):
    mm = m.reindex(z.index); print(f"  {nm}: ○ {line(z[mm])}   それ以外 {line(z[~mm])}")
    print("     半年ごと ○:", " / ".join(line(z[mm & (z.half == h)]) for h in (1, 2, 3, 4)))
print("\n== P1 の半年ごと(全部の場面)")
m = cols[list(cols)[0]]; m2 = cols[list(cols)[1]]
for nm, mm in (("P1", m), ("平均の味方側だけ", m2)):
    for h in (1, 2, 3, 4):
        z = d[d.half == h]; print(f"  {nm} 半年 {h}: ○ {line(z[mm.reindex(z.index)])}   × {line(z[~mm.reindex(z.index)])}")
