"""別ルート dride34 / ボリンジャー r58(実験)。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
4 時間足の列(作業役の表)で ○× を分けて並べる。止める条件にはしない。引数 bb でボリンジャー。
数える前に見本の絵 12 枚のうち 12 枚(先を隠した絵)を開いた。数える前に書いた予想:
P5 4 時間足の平均が入る向きに動いている(h4_slope>0)○ は × より良い。P6 損切りが 60 分の帯の幅の 0.4 倍以上 ○ は × より良い。
P7 4 時間足で入る側の端に近い(h4_pos20>=0.6)○ は × より悪い(伸びた後)。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; bb = len(sys.argv) > 1 and sys.argv[1] == "bb"
def line(p, r): return f"{len(p):3d} 回 {100*(p>0).mean():3.0f}% {p.sum():+6.0f} pips {(p/r).sum():+6.1f} 倍" if len(p) else "  0 回"
if bb:
    T = B + "research_pdca/bb_playbook/tables/"; S = pd.read_csv(T + "r53_stops.csv", comment="#"); C = pd.read_csv(T + "r58_columns.csv", comment="#"); W = pd.read_csv(T + "r57_turn.csv", comment="#")
    d = S.merge(C.drop(columns=[c for c in C.columns if c in S.columns and c not in ("row","N")]), on=["row", "N"]).merge(W[["row", "N", "entry_utc", "entry_price", "stop_price", "stop_pips", "rr", "out_price"]], on=["row", "N"], suffixes=("", "_w")); assert len(d) == 99
    sg = np.where(d.side == "buy", 1, -1)
    forms = {"元の形": ((d.out_price_orig - d.late_price) * sg * 100 - 0.5, d.stop_pips_orig, (d.target - d.late_price) * sg * 100 >= 2 * d.stop_pips_orig, "_a", d.stopx_over_band_a),
             "最初の切り返し(r57)": ((d.out_price - d.entry_price) * sg * 100 - 0.5, d.stop_pips, d.rr >= 2, "_b", d.stopx_over_band_b)}
    t = pd.to_datetime(d.late_utc)
else:
    sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride32_30"); pic_first.require("dride30_61")
    T = B + "research_pdca/v9_maride/tables/"; S = pd.read_csv(T + "dride29_stops.csv", comment="#"); C = pd.read_csv(T + "dride34_columns.csv", comment="#"); C1 = pd.read_csv(T + "dride31_columns.csv", comment="#")
    d = S.merge(C, on=["row", "N"], suffixes=("", "_c")).merge(C1[["row", "N", "ma60_side_pips", "ma60_slope_pips"]], on=["row", "N"]); assert len(d) == 149
    sg = np.where(d.side == "BUY", 1, -1); d["o60"] = (d.ma60_side_pips > 0) & (d.ma60_slope_pips > 0)
    forms = {"元の形": ((d.out_price_orig - d.late_price) * sg * 100, d.stop_pips_orig, d.rr_orig >= 2, "", d.stop_over_band)}
    t = pd.to_datetime(d.late_utc)
half = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], [1, 2, 3], 4)
for nm, (p, r, ok, sf, sob) in forms.items():
    print(f"== {nm}: 全部 {line(p[ok], r[ok])}")
    cols = {"P5 4時間平均が味方向きに動く": d["h4_slope_pips" + sf] > 0, "   4時間平均の味方側にいる": d["h4_side_pips" + sf] > 0, "P6 損切りが帯の0.4倍以上": sob >= 0.4, "P7 4時間で入る側の端に近い(0.6以上)": d["h4_pos20" + sf] >= 0.6, "   直近3本の4時間足が2本以上味方": d["h4_last3" + sf] >= 2}
    if not bb: cols["   60分が味方○ かつ 4時間平均が味方向き"] = d.o60 & (d.h4_slope_pips > 0); cols["   60分が味方○ かつ 損切りが帯の0.4倍以上"] = d.o60 & (sob >= 0.4)
    for cn, c in cols.items():
        print(f" {cn}: ○ {line(p[ok & c], r[ok & c])} | × {line(p[ok & ~c], r[ok & ~c])}")
        print("     半年ごとの勝率 ○/×:", " ".join(f"{100*(p[ok&c&(half==h)]>0).mean():.0f}/{100*(p[ok&~c&(half==h)]>0).mean():.0f}({(ok&c&(half==h)).sum()},{(ok&~c&(half==h)).sum()})" for h in (1, 2, 3, 4)))
