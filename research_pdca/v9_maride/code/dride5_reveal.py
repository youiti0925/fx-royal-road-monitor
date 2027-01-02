"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride5:入り方は dride2(損切り p4、利確が 2 倍以上の 321 回)のまま、降り方を 6 通り並べる。AI 本人が数える。
先に絵 24 枚(LOOKED_ALT.csv の dride5_24。結果まで描いた絵なので、書いた事は後から見た感想。enter=yes は「早く降りた方が良かった」)。
X0 と X5 は 1 分足から自分で計算し直す。買いは Ask で入り Bid で降りる(売りは逆)。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride5_24")
V = R + "research_pdca/v9_maride/tables/"
d = pd.read_csv(V + "dride5_exits.csv", comment="#"); d["t"] = pd.to_datetime(d.in_utc); d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1)
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
def run(q, tg):
    sg = q.sg; i = np.searchsorted(T, np.datetime64(q.t)); j = min(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))), len(T)); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - q.p4) * sg <= 0: return q.p4
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return tg
    return C[j - 1]
for k, tg in (("x0", d.g1), ("x5", d.entry + d.sg * 2 * (d.entry - d.p4).abs())):
    d["tg"] = tg; my = np.array([run(q, q.tg) for q in d.itertuples()]); print(f"{k}: 作業役の表と私の計算のずれ {(np.abs(my - d[k + '_out_price']) > 0.0015).sum()} / {len(d)}")
NAME = {"x0": "X0 そのまま持つ(損切りか利確か 10 日)", "x1": "X1 損切り幅ぶん進んだら、損切りを入った値段へ", "x2": "X2 損切り幅の 2 倍進んだら、損切りを入った値段へ", "x3": "X3 2 倍進んだ後、60 分足が 20 本平均を割ったら降りる", "x4": "X4 進んだ後、一番良い値段から損切り幅の 2 倍戻ったら降りる", "x5": "X5 損切り幅の 2 倍で利確"}
for k in NAME: d[k] = (d[k + "_out_price"] - d.entry) * d.sg * 100; d[k + "_hrs"] = (pd.to_datetime(d[k + "_out_utc"]) - d.t) / pd.Timedelta(hours=1)
def f(a, k): return f"{len(a)} 回 {(a[k]>0.05).sum()} 勝 {(a[k]<-0.05).sum()} 敗 {(a[k].abs()<=0.05).sum()} 分け 勝率 {(a[k]>0.05).mean():.0%} " + " ".join(f"{a[a.h==x][k].sum():+.0f}" for x in HS) + f" = {a[k].sum():+.0f}"
def no(z, k):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
    for q in z.itertuples():
        if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, k + "_hrs"))
    return z.loc[keep]
for nm, z in (("全部(321 回)", d), ("押しが長い回(141 回)", d[d.long_pull == 1])):
    print("\n" + nm)
    for k in NAME: print(f"  {NAME[k]}: " + f(z, k)); print("      重ならない: " + f(no(z, k), k))
z = d[d.long_pull == 1]; print(f"\n押しが長い回:損切り幅の 1 倍まで進んだ回 {(z.mfe_R>=1).sum()}、2 倍 {(z.mfe_R>=2).sum()}、3 倍 {(z.mfe_R>=3).sum()}、5 倍 {(z.mfe_R>=5).sum()}(141 回のうち)。損切り幅のまん中 {z.R_pips.median():.0f} pips")
pc = pd.read_csv(V + "dride5_pics.csv", comment="#"); k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "dride5_24"].set_index("panel").enter
pc["early"] = pc.picture.str[:3].map(k); pc = pc.merge(d[["row", "x0", "x5", "x3", "x4"]], on="row")
for v, g in pc.groupby("early"): print(f"絵(後から見た感想)早く降りた方が良い={v}: {len(g)} 枚 X0 {g.x0.sum():+.0f} X5 {g.x5.sum():+.0f} X3 {g.x3.sum():+.0f} X4 {g.x4.sum():+.0f}")
d.drop(columns=["t", "tg"]).to_csv(V + "dride5_result.csv", index=False)
