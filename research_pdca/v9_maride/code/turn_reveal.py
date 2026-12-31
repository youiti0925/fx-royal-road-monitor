"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
向きが変わったのを確かめてから入る形(ma_turn.py の表。way=first/hl/m5)の結果を、AI 本人が 1 分足から出す。先に絵 24 枚の答え(LOOKED_ALT.csv の turn24)が要る。
買いは Ask で入って Bid で降りる、売りは Bid で入って Ask で降りる(費用は値段の差に入っているので、別に 0.5 は引かない)。同じ足なら損切りが先。
降り方:b=損切りか利確 b か時間切れ(120 分)。c=10 分たって +3 pips 未満なら降りる。a=5 分足の終値が 20 本平均を逆へ越えたら降りる。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("turn24")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
f5 = m.set_index(tc).BidClose.resample("5min", label="right", closed="right").last().dropna(); s20 = f5.rolling(20).mean()
A5 = pd.Series(np.sign(f5 - s20).values, index=f5.index)   # 5 分足の終値が 20 本平均の上か下か(その足が閉じた時刻)
e = pd.read_csv(R + "research_pdca/v9_maride/tables/turn_entries.csv"); e["t"] = pd.to_datetime(e.time)
def run(q, hold, use_a, use_c):
    sg = 1 if q.side == "BUY" else -1; i = np.searchsorted(T, np.datetime64(q.t)) + 1; j = np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(minutes=hold)))
    H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC); ok = False
    for x in range(i, max(j, i)):
        if ((L[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: return (q.stop - q.entry) * sg * 100
        if q.gain_b_pips > 0 and ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: return (q.target_b - q.entry) * sg * 100
        g = (C[x] - q.entry) * sg * 100; ts = pd.Timestamp(T[x]) + pd.Timedelta(minutes=1)
        if use_c and x - i == 9 and g < 3: return g
        if use_a and ts in A5.index:
            a = A5[ts] * sg
            if a > 0: ok = True
            elif ok and a < 0: return g
    return (C[max(j, i + 1) - 1] - q.entry) * sg * 100
V = {"b": (120, 0, 0), "b_c": (120, 0, 1), "b_a": (120, 1, 0), "b360": (360, 0, 0), "b360_a": (360, 1, 0)}
for n, (h, a, c) in V.items(): e[n] = [run(q, h, a, c) for q in e.itertuples()]
p = pd.read_csv(R + "research_pdca/v9_maride/tables/turn_pics.csv", comment="#"); k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "turn24"].set_index("panel").enter
d = e.loc[p.row.values].reset_index(drop=True); d["pic"] = p.picture.str[:3].values; d["enter"] = d.pic.map(k).values   # turn_pics.csv の row は 0 から
print(d[["pic", "time", "side", "way", "enter", "risk_pips", "gain_b_pips", "b", "b_c", "b_a", "b360"]].round(1).to_string(index=False))
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | b 勝 {(g.b>0).sum()} 負 {(g.b<=0).sum()} {g.b.sum():+.1f} | b_c {g.b_c.sum():+.1f} | b_a {g.b_a.sum():+.1f} | b360 {g.b360.sum():+.1f}")
e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); B = e.ok2x_b == 1
e["step"] = np.where(e.side == "BUY", e.l2_price - e.entry + e.entry_from_edge_pips / 100, 0)   # 使わない(下で山谷の差を出す)
def show(lab, z):
    print(f"{lab}({int(z.sum())} 回)"); [print(f"  {n}: " + " | ".join(f"{h} {len(g)} 回 {(g[n]>0).mean():.0%} {g[n].sum():+.0f}" for h, g in e[z].groupby("h")) + f" | 合計 {e[z][n].sum():+.0f} 1 回 {e[z][n].mean():+.2f}") for n in V]
for w in ("first", "hl", "m5"):
    W = e.way == w; show(f"{w}:全部", W); show(f"{w}:2 倍以上", W & B); show(f"{w}:2 倍以上・入る時も 2 本の平均の向きがそろう", W & B & (e.flow_still_at_entry == 1)); show(f"{w}:2 倍以上・60 分足も同じ向き", W & B & (e.same_60m == 1))
e.drop(columns=["t", "step"]).to_csv(R + "research_pdca/v9_maride/tables/turn_result.csv", index=False)
