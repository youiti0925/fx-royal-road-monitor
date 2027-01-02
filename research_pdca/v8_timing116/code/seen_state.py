"""別ルートの実験。王道の検証ではない。門は通っていない。
116 回の絵を全部見て見えた事を数字にする:入る前 4 時間が「階段(一方向)」か「箱(横ばい)」か × 入る向き・箱の中の位置。
階段 = 4 時間の正味の動き ÷ 4 時間の高安の幅 が 0.6 以上(AI の仮の数字)。箱の位置 = 買いなら下から、売りなら上から何割の所で入るか。"""
import glob, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
h = pd.read_csv(R + "research_pdca/v8_timing116/tables/hints.csv")[["id", "day", "win"]].merge(s, on="id")
rows = []
for r in h.itertuples():
    t = pd.Timestamp(r.time_utc); w = m.loc[t - pd.Timedelta(minutes=240):t - pd.Timedelta(minutes=1)]
    if len(w) < 120: continue
    sg = 1 if r.side == "買い" else -1; hi, lo, e = w.BidHigh.max(), w.BidLow.min(), float(r.close)
    eff = (e - w.BidOpen.iloc[0]) / (hi - lo); pos = (e - lo) / (hi - lo) if sg == 1 else (hi - e) / (hi - lo)
    st = "階段・流れと同じ向き" if eff * sg >= .6 else "階段・流れと逆" if eff * sg <= -.6 else ("箱・端へ向かう(7 割より先)" if pos >= .7 else "箱・端から内へ(3 割より手前)" if pos <= .3 else "箱・まん中")
    rows.append(dict(id=r.id, day=r.day, win=r.win, state=st, eff=eff, pos=pos))
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/seen_state.csv", index=False)
for nm, g in (("2/10", o[o.day == "2023-02-10"]), ("ほかの 4 日", o[o.day != "2023-02-10"])):
    print(nm)
    for k, x in g.groupby("state"): print(f"  {k}: {len(x)}回 {int(x.win.sum())}勝{int((1-x.win).sum())}敗 {x.win.mean():.0%}")
