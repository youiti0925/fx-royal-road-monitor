"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。勝ち負けの合計は出さない(損切りの後の値動きを数えるだけ)。
流れに付いて行く入り(第 18 回 2 年分、流れと同じ向き・利確 b が 2 倍以上の 1,503 回)で損切りに掛かった回について、損切りの後、入ってから 6 時間以内に値段が元の利確 b まで行ったかを数える(AI 本人)。
「向きは合っていて、入るタイミングか損切りの置き方が悪い」回がどれだけあるかを知るため。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, AH, AL = m[tc].values, m.BidHigh.values, m.BidLow.values, m.AskHigh.values, m.AskLow.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r20_after20.csv", comment="#"); out = []
for q in e.itertuples():
    sg = 1 if q.side == "buy" else -1; t0 = pd.Timestamp(q.entry_utc); i = np.searchsorted(T, np.datetime64(t0)); j = np.searchsorted(T, np.datetime64(t0 + pd.Timedelta(hours=6)))
    H, L = (BH, BL) if sg == 1 else (AH, AL); st = None; res = "time"
    for x in range(i, j):
        if st is None:
            if ((L[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: st = x; res = "stop"; continue
            if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: res = "target"; break
        elif ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: res = "stop_then_target"; break
    worst = np.nan
    if st is not None:   # 損切りの後、いちばん逆へ行った所(利確に届いた回は届くまで)。損切りから何 pips 先か
        seg = (L if sg == 1 else H)[st:(x + 1 if res == "stop_then_target" else j)]; worst = ((q.stop - (seg.min() if sg == 1 else seg.max())) * sg * 100)
    out.append((res, (st - i) if st is not None else np.nan, worst))
e["res"] = [o[0] for o in out]; e["min_to_stop"] = [o[1] for o in out]; e["beyond_stop"] = [o[2] for o in out]
t = pd.to_datetime(e.entry_utc); e["h"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
print(e.res.value_counts().to_string()); print(pd.crosstab(e.h, e.res).to_string())
s = e[e.res == "stop_then_target"]; print(f"損切りの後で利確まで行った {len(s)} 回:損切りまでの分 真ん中 {s.min_to_stop.median():.0f}、損切りの先へ行った幅 真ん中 {s.beyond_stop.median():.1f} pips(4 分の 3 が {s.beyond_stop.quantile(.75):.1f} 以内)、損切り幅 真ん中 {s.stop_pips.median():.1f}")
a = e[e.res.isin(["stop", "stop_then_target"])]; a20 = a[a.min_to_stop < 20]; print(f"損切り全部 {len(a)} 回のうち後で利確まで {len(s)}({len(s)/len(a):.0%})。20 分以内の損切り {len(a20)} 回のうち {int((a20.res=='stop_then_target').sum())}({(a20.res=='stop_then_target').mean():.0%})")
e.to_csv(R + "research_pdca/bb_playbook/tables/r20b_after_stop_by_designer.csv", index=False)
