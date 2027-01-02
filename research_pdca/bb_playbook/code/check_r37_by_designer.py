"""ボリンジャー第 37 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
第 36 回で後から分けた組(2 時間後・逆戻りが損切り幅の 0.8 倍以下・3 分の 1 以上は逆へ行っていない・損切り A・2 倍以上)の 33 回。
AI 本人が入った後の絵 33 枚を見た(LOOK_R37_AFTER_BY_DESIGNER.csv)。絵で見えた事 2 つを数える:(1) 同じ動きを何回も数えている (2) 負けは入った後に進んでいない。
降り方は別ルート dride13 と同じ 6 通り + 「入って H 時間たっても損切り幅の半分も進んでいなければ降りる」(AI の仮の決め方)。費用 0.5。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
lk = pd.read_csv(B + "LOOK_R37_AFTER_BY_DESIGNER.csv", comment="#"); assert len(lk) == 33 and lk.note.nunique() == 33
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)
T = m1.t.to_numpy(); BH, BL, BC, AH, AL, AC = (m1[c].to_numpy() for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(B + "tables/r33_late.csv", comment="#"), pd.read_csv(B + "tables/r35_late.csv", comment="#")]).drop(columns=["mfe_R", "mae_R"], errors="ignore"); d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].merge(pd.read_csv(B + "tables/r36_path.csv", comment="#").drop(columns="pos_R"), on=["row", "N"], how="left")
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def sim(q, v, H=0):
    sg, e, sp = q.sg, q.late_price, q.stop_pips_A / 100; stop = e - sg * sp; tgt = e + sg * q.target_pips_A / 100
    if v == 5: tgt = e + sg * 2 * sp
    i0 = np.searchsorted(T, np.datetime64(q.t)); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC); best = 0.0; tH = np.datetime64(q.t + pd.Timedelta(hours=H)) if H else None
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if (worst - stop) * sg <= 0: return (stop - e) * sg * 100 - 0.5, T[i]
        if (fav - tgt) * sg >= 0: return (tgt - e) * sg * 100 - 0.5, T[i]
        best = max(best, (fav - e) * sg / sp); ns = stop
        if v == 1 and best >= 1: ns = e
        if v == 2 and best >= 1: ns = e + sg * (np.floor(best) - 1) * sp
        if v == 3 and best >= 1.5: ns = e + sg * 0.5 * sp
        if v == 4 and best >= 2: ns = e + sg * 1.0 * sp
        if (ns - stop) * sg > 0: stop = ns
        if v == 6 and T[i] >= tH and best < 0.5: return (cl[i] - e) * sg * 100 - 0.5, T[i]
    return (cl[i1 - 1] - e) * sg * 100 - 0.5, T[i1 - 1]
def f(a, c): r = a[c]; return f"{len(a):>3} 回 {(r>0).sum():>2} 勝 {(r<=0).sum():>2} 敗 {(r>0).mean():>4.0%} {r.sum():>+6.0f}(半年 " + " ".join(f"{a[a.h==x][c].sum():+.0f}" for x in HS) + ")"
def no(z, c):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q[c + "_to"])
    return z.loc[k]
VAR = [("V0 そのまま", 0, 0), ("V1 1 倍で入った値段へ", 1, 0), ("V2 1 倍ずつ追う", 2, 0), ("V3 1.5 倍で 0.5 倍へ", 3, 0), ("V4 2 倍で 1 倍へ", 4, 0), ("V5 利確を 2 倍ちょうど", 5, 0), ("V6 12 時間で半分進まなければ降りる", 6, 12), ("V6 24 時間で半分進まなければ降りる", 6, 24), ("V6 48 時間で半分進まなければ降りる", 6, 48)]
def table(z, lab):
    z = z.copy(); print(f"\n{lab}")
    for k, (nm, v, H) in enumerate(VAR):
        o = [sim(q, v, H) for q in z.itertuples()]; z[f"v{k}"] = [x[0] for x in o]; z[f"v{k}_to"] = [x[1] for x in o]
        if k == 0: assert abs(z.v0.sum() - ((z.out_price_A - z.late_price) * z.sg * 100 - 0.5).sum()) < 1, "V0 が元の表と合わない"
        print(f"  {nm:<20}: " + f(z, f"v{k}") + " | 重ならない " + f(no(z, f"v{k}"), f"v{k}"))
    return z
g = d[(d.N == 2) & (d.max_adverse_swing_R <= 0.8) & (d.pos_R >= -0.33)]; assert len(g) == 33
z = table(g, "第 36 回の組 33 回(2 時間後・静か・逆へ行っていない)")
z["day"] = pd.to_datetime(z.v0_to).dt.floor("D"); w = z[z.v0 > 0]; print(f"\n同じ動きの数え直し:勝ち {len(w)} 回の「降りた日」は {w.day.nunique()} 通り。負け {len(z)-len(w)} 回は {z[z.v0<=0].day.nunique()} 通り")
table(d[d.N == 2], "目で選ばない・列でも分けない形:2 時間後・損切り A・2 倍以上の全部")
