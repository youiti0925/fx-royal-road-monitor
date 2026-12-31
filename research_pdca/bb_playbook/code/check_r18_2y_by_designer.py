"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 17 回の入り方(流れに付いて行く)を、決まりを変えずに 2 年分(2022-02-11〜2024-01-31)で、作業役のコードを使わずに 1 分足から出す(AI 本人。M615・M627)。
絵は第 17 回の 24 枚(LOOK_R17_BLIND_BY_DESIGNER.csv)を見てある事を確かめてから。出し方は check_r17_by_designer.py と同じ(最長 6 時間、費用 0.5、同じ足なら損切りが先)。
半年ごと(4 つ)に分けて出す。列でも比べる(止めていない):60 分足が 1σ の外で続いた本数、押しの深さ。2024-02-01 以降の行は読んだ直後に捨てる。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R17_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r18_entries_2y.csv", comment="#"); e = e[e.entry_utc < "2024-01-31"].copy()
def run(q, tp):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc))); j = min(np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc) + pd.Timedelta(hours=6))), len(T))
    if not (tp - q.entry) * sg > 0 or j <= i: return np.nan
    Hs, Ls, Cs = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((Ls[x] if sg == 1 else Hs[x]) - q.stop) * sg <= 0: return (q.stop - q.entry) * sg * 100 - .5
        if ((Hs[x] if sg == 1 else Ls[x]) - tp) * sg >= 0: return (tp - q.entry) * sg * 100 - .5
    return (Cs[j - 1] - q.entry) * sg * 100 - .5
for n in "abc": e["p" + n] = [run(q, getattr(q, "target_" + n)) for q in e.itertuples()]
W = e.with_trend.astype(str).isin(["True", "1", "○"]); B = e.ok2x_b.astype(str).isin(["True", "○"])
e["half"] = pd.cut(pd.to_datetime(e.entry_utc), pd.to_datetime(["2022-01-01", "2022-08-01", "2023-02-01", "2023-08-01", "2024-02-01"]), labels=["22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1"])
def show(lab, z):
    print(lab + ": " + " | ".join(f"{h} {len(g)} 回 b 勝 {(g.pb>0).mean():.0%} 計 {g.pb.sum():+.0f} 1回 {g.pb.mean():+.1f}・a 計 {g.pa.sum():+.0f}・c 計 {g.pc.sum():+.0f}" for h, g in e[z].groupby("half", observed=True)))
show("付いて行く・b が 2 倍以上", W & B); show("付いて行く・全部", W); show("流れなし・逆(比べる用)", ~W)
show("付いて行く・2 倍以上・60 分足が 1σ の外で 3 本以上続く", W & B & (e.walk_h1_close_1s >= 3)); show("付いて行く・2 倍以上・続いていない(0〜2 本)", W & B & (e.walk_h1_close_1s < 3))
for dp in e.depth_m5.dropna().unique(): show(f"付いて行く・2 倍以上・押しの深さ {dp}", W & B & (e.depth_m5 == dp))
e.to_csv(R + "research_pdca/bb_playbook/tables/r18_check_2y_by_designer.csv", index=False)
