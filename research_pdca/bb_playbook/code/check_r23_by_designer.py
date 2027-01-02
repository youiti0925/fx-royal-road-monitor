"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。資料に無い、AI の仮の形。
第 23 回:第 22 回の一番良かった形(損切り s4・利確 b・2 倍以上)で、「勢いが無い時の降り方」を並べる。AI 本人が 1 分足から出す。
先に LOOK_R23_BLIND_BY_DESIGNER.csv(39 回の絵を全部見た記録)が要る。降り方は、39 回の結果の絵を見た後で決めた(後から見た形。同じ 39 回で選んでいる)。
買いは Ask で入り Bid で降りる、売りは逆。費用 0.5。最長 10 日。同じ足なら損切りが先。
base=そのまま/be_X=含み益が X pips に届いたら損切りを入った値段へ/lock_X=X に届いたら損切りを入った値段 +X の半分へ/mid_X=X に届いた後、60 分足の終値が真ん中の線(21 本)を逆へ越えたら降りる/t24=24 時間たって含み損なら降りる"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R23_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 39 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 39: sys.exit("先に絵 39 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
h = m.set_index(tc).BidClose.resample("60min", label="right", closed="left").last().dropna(); MIDS = pd.Series(np.sign(h - h.rolling(21).mean()).values, index=h.index)
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r22_stops.csv", comment="#"); e["t"] = pd.to_datetime(e.entry_utc); e = e[e.ok2x_b_s4 == "○"].sort_values("t").reset_index(drop=True)
e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def run(q, kind, X):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    st = q.s4; hit = False
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100 - .5, (x - i) / 60
        if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: return (q.target_b - q.entry) * sg * 100 - .5, (x - i) / 60
        if kind != "base" and kind != "t24" and not hit and ((H[x] if sg == 1 else L[x]) - q.entry) * sg * 100 >= X:
            hit = True
            if kind == "be": st = q.entry
            if kind == "lock": st = q.entry + sg * X / 200
        if kind == "mid" and hit:
            ts = pd.Timestamp(T[x]) + pd.Timedelta(minutes=1)
            if ts.minute == 0 and ts in MIDS.index and MIDS[ts] * sg < 0: return (C[x] - q.entry) * sg * 100 - .5, (x - i) / 60
        if kind == "t24" and x - i == 1440 and (C[x] - q.entry) * sg < 0: return (C[x] - q.entry) * sg * 100 - .5, (x - i) / 60
    return (C[j - 1] - q.entry) * sg * 100 - .5, (j - i) / 60
V = [("base", 0)] + [(a, x) for a in ("be", "lock", "mid") for x in (30, 50, 70, 100)] + [("t24", 0)]
print(f"損切り s4・利確 b・2 倍以上の全部 {len(e)} 回")
for kind, X in V:
    n = f"{kind}_{X}" if X else kind; r = [run(q, kind, X) for q in e.itertuples()]; e[n] = [a for a, _ in r]; e["hrs_" + n] = [b for _, b in r]
    free = pd.Timestamp("2000-01-01"); keep = []
    for q in e.itertuples():
        if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, "hrs_" + n))
    z = e.loc[keep]; cum = z[n].cumsum()
    print(f"{n:9s} 重ならない {len(z)} 回 勝率 {(z[n]>0).mean():.0%} " + " ".join(f"{g[n].sum():+.0f}" for _, g in z.groupby("h")) + f" = {z[n].sum():+.0f}(1 回 {z[n].mean():+.1f}、続けて負けた最大 {(cum-cum.cummax()).min():.0f}、負けの平均 {z[n][z[n]<=0].mean():.0f})| 重なりを許す {len(e)} 回 勝率 {(e[n]>0).mean():.0%} " + " ".join(f"{g[n].sum():+.0f}" for _, g in e.groupby("h")) + f" = {e[n].sum():+.0f}")
e.drop(columns="t").to_csv(R + "research_pdca/bb_playbook/tables/r23_check_by_designer.csv", index=False)
