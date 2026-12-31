"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride32:1 回ごとに「損切りまでにどこまで進んだか」。作業役の表(dride32_path.csv)を、まず別の計算で照らし、
それから 3 つの降り方を並べる:(A) 元のまま持つ (B) 損切り幅の 1 倍進んだら損切りを入った値段へ動かす (C) 1 倍進んだ後、60 分足の終値が平均の反対側で降りる。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride32_30"); pic_first.require("dride30_61")
S = pd.read_csv(R + "research_pdca/v9_maride/tables/dride29_stops.csv", comment="#")
P = pd.read_csv(R + "research_pdca/v9_maride/tables/dride32_path.csv", comment="#")
d = S.merge(P, on=["row", "N"], suffixes=("", "_p")); assert len(d) == 149
d["sg"] = np.where(d.side == "BUY", 1, -1); Rr = d.stop_pips_orig
d["tp"] = (d.g1 - d.late_price) * d.sg * 100; d = d[d.tp >= 2 * Rr].copy(); Rr = d.stop_pips_orig
# --- 別の計算:一番の伸びと 1 倍に届いた時刻
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").set_index("t")
bad = 0; Bv = {}
for _, r in d.iterrows():
    x = m1.loc[pd.Timestamp(r.late_utc):pd.Timestamp(r.time_utc) + pd.Timedelta(days=10) - pd.Timedelta(minutes=1)]
    hi, lo = (x.BidHigh, x.BidLow) if r.sg > 0 else (x.AskHigh, x.AskLow)
    adv = (r.late_price - lo) * 100 if r.sg > 0 else (hi - r.late_price) * 100
    fav = (hi - r.late_price) * 100 if r.sg > 0 else (r.late_price - lo) * 100
    k = np.argmax(adv.values >= r.stop_pips_orig - 1e-6) if (adv.values >= r.stop_pips_orig - 1e-6).any() else len(x)
    mf = max(0, fav.values[:k].max()) if k else 0
    hit = fav.values[:k] >= r.stop_pips_orig
    t1 = (x.index[np.argmax(hit)] - pd.Timestamp(r.late_utc)).total_seconds() / 3600 if hit.any() else np.nan
    # (B) を自分で歩く:1 倍に届いた足の次から、入った値段へ戻れば 0、先に利確なら利確、どちらも無ければ元の結果
    b = None
    if hit.any():
        i1 = np.argmax(hit); tp = (r.g1 - r.late_price) * r.sg * 100
        for j in range(i1 + 1, len(x)):
            if adv.values[j] >= 0: b = 0.0; break          # 先に戻りを見る(不利な方)
            if fav.values[j] >= tp: b = tp; break
    Bv[r.name] = b
    if abs(mf - r.mfe_pips) > 0.15 or not (np.isnan(t1) and pd.isna(r.t_1R_hours) or abs(t1 - r.t_1R_hours) < 0.02): bad += 1
print(f"別の計算との食い違い: {bad} / {len(d)} 行")
# --- 3 つの降り方
d["A"] = (d.out_price_orig - d.late_price) * d.sg * 100
got1 = d.t_1R_hours.notna()
tgt_first = (d.reason_orig == "target") if "target" in set(d.reason_orig) else d.A > 0
d["B"] = [d.A[i] if Bv[i] is None else Bv[i] for i in d.index]
exitC = (d.ma60_exit_fill - d.late_price) * d.sg * 100
tC = pd.to_datetime(d.ma60_exit_utc); tA = pd.to_datetime(d.out_utc_orig)
d["C"] = np.where(got1 & (d.ma60_exit_kind == "ma60") & (tC < tA), exitC, d.A)
t = pd.to_datetime(d.late_utc); d["half"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], [1, 2, 3], 4)
ok = (d.ma60_side_pips > 0) & (d.ma60_slope_pips > 0)
def line(p, r):
    return f"{len(p):3d} 回 勝ち {100*(p>0).mean():3.0f}% 負け {100*(p<0).mean():3.0f}% {p.sum():+6.0f} pips {(p/r).sum():+6.1f} 倍"
print("元の結果の理由:", d.reason_orig.value_counts().to_dict())
for nm, z in (("全部", d), ("60 分足が味方 ○", d[ok]), ("× ", d[~ok])):
    print(f"\n== {nm} {len(z)} 回")
    q = z.mfe_R; print(f"  一番の伸び(損切り幅の何倍): 0.5 倍未満 {(q<0.5).sum()} / 0.5〜1 倍 {((q>=0.5)&(q<1)).sum()} / 1〜2 倍 {((q>=1)&(q<2)).sum()} / 2 倍以上 {(q>=2).sum()}")
    g = z[z.t_1R_hours.notna()]; print(f"  1 倍に届いた {len(g)} 回のうち、2 倍より先に入った値段へ戻った {g.back_after_1R.astype(str).isin(['1','1.0']).sum()} 回。1 倍までの時間のまん中 {g.t_1R_hours.median():.1f} 時間")
    for k, lab in (("A", "(A) 元のまま持つ"), ("B", "(B) 1 倍で損切りを入った値段へ"), ("C", "(C) 1 倍の後、60 分平均の反対側で降りる")):
        print(f"  {lab}: {line(z[k], z.stop_pips_orig)}")
        if nm != "全部": print("       半年ごと:", " / ".join(f"{(z[k][z.half==h]/z.stop_pips_orig[z.half==h]).sum():+.1f} 倍" for h in (1, 2, 3, 4)))
# --- 絵の感想「横ばいの帯の中で、帯より狭い損切りで入ると負ける」を列で見る(後から足した列。参考)
C = pd.read_csv(R + "research_pdca/v9_maride/tables/dride31_columns.csv", comment="#")[["row", "N", "pos24", "range24_pips"]]
e = d.merge(C, on=["row", "N"]); oke = (e.ma60_side_pips > 0) & (e.ma60_slope_pips > 0)
print("\n== 後から足した列(参考)。(A) 元のまま持つ形")
for nm, m in (("○ かつ 24 時間の幅の端 2 割で入る(帯を抜ける側)", oke & (e.pos24 >= 0.8)), ("○ かつ 帯の中", oke & (e.pos24 < 0.8)),
              ("○ かつ 損切りが 24 時間の幅の 4 割以上", oke & (e.stop_pips_orig >= 0.4 * e.range24_pips)), ("○ かつ 損切りが 24 時間の幅の 4 割未満", oke & (e.stop_pips_orig < 0.4 * e.range24_pips))):
    z = e[m]; print(f"  {nm}: {line(z.A, z.stop_pips_orig)}\n       半年ごと:", " / ".join(f"{len(z[z.half==h])} 回 {100*(z.A[z.half==h]>0).mean():.0f}% {(z.A[z.half==h]/z.stop_pips_orig[z.half==h]).sum():+.1f} 倍" for h in (1, 2, 3, 4)))
