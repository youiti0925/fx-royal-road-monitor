"""ボリンジャー第 30 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
合図ですぐ入らず、損切りの線 s4 の方へ押した所(k=0.25・0.5・0.75)で待って入る。AI 本人が数える。先に LOOK_R30_BY_DESIGNER.csv(絵 24 枚)が要る。
買いは Ask で入り Bid で降りる(売りは逆)。費用 0.5。待つのは 24 時間。最長は合図から 10 日。利確が損切りの 2 倍以上の回だけ数える。作業役の表を 1 分足から計算し直して確かめる。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R30_BY_DESIGNER.csv", comment="#"); assert len(lk) == 24 and lk.note.nunique() == 24
d = pd.read_csv(B + "tables/r30_fills.csv", comment="#"); d["t"] = pd.to_datetime(d.signal_utc); d["sg"] = np.where(d.side == "buy", 1, -1)
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
def run(q):
    sg = q.sg; i = np.searchsorted(T, np.datetime64(q.t)); w = min(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(hours=24))), len(T)); j = min(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))), len(T))
    fl, tgt = ((AL, BH) if sg == 1 else (BH, AL)); f = None
    for x in range(i, w):
        if (fl[x] - q.limit_price) * sg <= 0: f = x; break
        if (tgt[x] - q.target) * sg >= 0: return "missed_target", np.nan, np.nan
    if f is None: return "expired", np.nan, np.nan
    H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(f, j):
        if ((L[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: return "filled", (q.stop - q.limit_price) * sg * 100 - 0.5, (T[x] - T[f]) / np.timedelta64(1, "h")
        if ((H[x] if sg == 1 else L[x]) - q.target) * sg >= 0: return "filled", (q.target - q.limit_price) * sg * 100 - 0.5, (T[x] - T[f]) / np.timedelta64(1, "h")
    return "filled", (C[j - 1] - q.limit_price) * sg * 100 - 0.5, (T[j - 1] - T[f]) / np.timedelta64(1, "h")
my = [run(q) for q in d.itertuples()]; d["my_status"] = [a for a, _, _ in my]; d["res"] = [b for _, b, _ in my]; d["hrs"] = [c for _, _, c in my]
wk = (d.out_price - d.limit_price) * d.sg * 100 - 0.5
print(f"作業役の表とのずれ: 状態 {(d.my_status != d.status).sum()} / {len(d)}、結果 {((wk - d.res).abs() > 0.15).sum()} / {(d.status == 'filled').sum()}")
d["tf"] = pd.to_datetime(d.fill_utc)
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.stop_pips.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("tf"); free = pd.Timestamp("2000-01-01"); k = []
    for q in z.itertuples():
        if q.tf >= free: k.append(q.Index); free = q.tf + pd.Timedelta(hours=q.hrs)
    return z.loc[k]
for k in (0.25, 0.5, 0.75):
    z = d[(d.k == k) & (d.rr >= 2)]; fz = z[z.my_status == "filled"]
    print(f"\nk={k}: 利確が 2 倍以上の合図 {len(z)}。入れた {len(fz)}、押さずに利確まで行った {(z.my_status=='missed_target').sum()}、24 時間届かず {(z.my_status=='expired').sum()}")
    print("  入れた回 全部: " + f(fz)); print("  重ならない: " + f(no(fz)))
d.drop(columns=["t", "tf"]).to_csv(B + "tables/r30_check_by_designer.csv", index=False)
