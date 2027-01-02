"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride4:損切りに掛かったら降り、60 分足の終値が最初に入った値段を越えて戻ったら入り直す(所有者 M671)。AI 本人が数える。
先に絵 24 枚(LOOKED_ALT.csv の dride4_24。この絵は結果まで描いてあるので、書いた事は「後から見た感想」)。
作業役の表の出口を、1 分足から自分で計算し直してから数える。買いは Ask で入り Bid で降りる(売りは逆)。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride4_24")
V = R + "research_pdca/v9_maride/tables/"
L = pd.read_csv(V + "dride4_legs.csv", comment="#"); E = pd.read_csv(V + "dride2_entries.csv", comment="#")
L = L[L.out_reason != "skipped_not2x"].copy(); L["g1"] = L.campaign.map(E.g1); L["t"] = pd.to_datetime(L.in_utc); L["sg"] = np.where(L.side.str.upper() == "BUY", 1, -1)
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
def run(q):
    sg = q.sg; i = np.searchsorted(T, np.datetime64(q.t), side="left" if q.leg_no == 1 else "right"); j = min(np.searchsorted(T, np.datetime64(pd.Timestamp(q.life_end_utc))), len(T)); H, Lo, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((Lo[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: return "stop", q.stop
        if ((H[x] if sg == 1 else Lo[x]) - q.g1) * sg >= 0: return "target", q.g1
    return "life_end", C[j - 1]
mine = [run(q) for q in L.itertuples()]; L["my_reason"] = [a for a, _ in mine]; L["my_out"] = [b for _, b in mine]
bad = L[(L.my_reason != L.out_reason) | ((L.my_out - L.out_price).abs() > 0.0015)]
print(f"作業役の表と私の計算のずれ: {len(bad)} / {len(L)} 行"); print(bad[["campaign", "leg_no", "out_reason", "my_reason", "out_price", "my_out"]].head(10).to_string(index=False) if len(bad) else "")
L["pips"] = (L.my_out - L.in_price) * L.sg * 100
c0 = L[L.leg_no == 1].set_index("campaign"); L["t0"] = L.campaign.map(c0.t)
L["h"] = np.select([L.t0 < "2022-08-01", L.t0 < "2023-02-01", L.t0 < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return f"{len(a)} 回 {(a.pips>0).sum()} 勝 {(a.pips<=0).sum()} 敗 勝率 {(a.pips>0).mean():.0%} " + " ".join(f"{a[a.h==x].pips.sum():+.0f}" for x in HS) + f" = {a.pips.sum():+.0f}"
for nm, mx in (("入り直さない(1 回目だけ)", 1), ("入り直し 1 回まで", 2), ("入り直し 3 回まで", 4)):
    a = L[L.leg_no <= mx]; c = a.groupby("campaign").agg(pips=("pips", "sum"), h=("h", "first"), t0=("t0", "first"), end=("life_end_utc", "first"))
    print(f"{nm}: 出入り " + f(a)); print(f"   場面ごと(同じ合図の出入りを足す): " + f(c))
    c = c.sort_values("t0"); free = pd.Timestamp("2000-01-01"); k = []
    for q in c.itertuples():
        if q.t0 >= free: k.append(q.Index); free = pd.Timestamp(q.end)
    print(f"   重ならない場面: " + f(c.loc[k]))
for n in (2, 3): a = L[L.leg_no == n]; print(f"{n} 回目の出入りだけ: " + f(a) + f"(損切りのまん中 {a.stop_pips.median():.0f} pips)")
a = L[L.leg_no >= 2].copy(); a["w"] = pd.cut(a.stop_pips, [0, 40, 70, 999], labels=["〜40 pips", "40〜70", "70〜"])
for v, g in a.groupby("w", observed=True): print(f"  入り直しの損切り {v}: " + f(g))
pc = pd.read_csv(V + "dride4_pics.csv", comment="#"); k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "dride4_24"].set_index("panel").enter
pc["enter"] = pc.picture.str[:3].map(k); pc["later"] = pc.campaign.map(L[L.leg_no >= 2].groupby("campaign").pips.sum())
for v, g in pc.groupby("enter"): print(f"絵(後から見た感想)入り直しは良い所か={v}: {len(g)} 枚 入り直しの合計 {g.later.sum():+.0f}(黒字 {(g.later>0).sum()} 枚)")
L.drop(columns=["t", "t0"]).to_csv(V + "dride4_result.csv", index=False)
