"""別ルートの実験。王道の検証ではない。門は通っていない。
1 分足の絵(116 回)で見えた事を数字にする:(A) 入って 5 分後に進んでいる回は、その後も勝つか。進んでいなければ降りる形はどうか。
(B) 勝った回は何分で +10 に届き、その後 60 分以内に入った値段まで戻るか(利確のタイミング)。費用 0.5。半年分のすぐ入る場面。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
rows = []
for r in s.itertuples():
    t = pd.Timestamp(r.time_utc); w = m.loc[t:t + pd.Timedelta(minutes=240)]
    if len(w) < 60: continue
    sg = 1 if r.side == "買い" else -1; e = float(r.close)
    c = (w.BidClose.values - e) * sg * 100; fav = ((w.BidHigh.values - e) if sg == 1 else (e - w.BidLow.values)) * 100; adv = ((e - w.BidLow.values) if sg == 1 else (w.BidHigh.values - e)) * 100
    f = np.where(fav >= 10)[0]; a = np.where(adv >= 10)[0]; fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
    base = 0.0 if fi == ai == 10**9 else (-10.5 if ai <= fi else 9.5)
    d = dict(half="前" if r.time_jst < "2022-12-01" else "後", base=base, t_win=fi if base > 0 else np.nan)
    for N in (3, 5, 10):
        early = min(fi, ai) < N; p = c[N - 1]
        d[f"p{N}"] = np.nan if early else p
        d[f"cut{N}"] = base if early or p > 0 else p - 0.5          # N 分後にプラスでなければ降りる
        d[f"hold{N}"] = np.nan if early or p <= 0 else base           # N 分後にプラスだった回だけの、その後
    if base > 0:
        k = fi; back = np.where(c[k:k + 60] <= 0)[0]; d["back60"] = len(back) > 0; d["more20"] = bool((fav[k:k + 60] >= 20).any())
    rows.append(d)
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/after_entry_halfyear.csv", index=False)
for hf, g in o.groupby("half"):
    w = (g.base > 0).sum(); l = (g.base < 0).sum()
    print(f"{hf}の 3 か月 {len(g)}回  そのまま: {w/(w+l):.0%} 1回{g.base.mean():+.2f}")
    for N in (3, 5, 10):
        h = g[f"hold{N}"].dropna(); x = g[g[f"p{N}"] <= 0]
        print(f"  {N}分後にプラスの回 {len(h)}回 → その後 {(h>0).sum()/max((h!=0).sum(),1):.0%} 1回{h.mean():+.2f} | マイナスの回 {len(x)}回 → そのまま持つと {(x.base>0).sum()/max((x.base!=0).sum(),1):.0%} | プラスでなければ降りる形 全体 1回{g[f'cut{N}'].mean():+.2f}")
    v = g[g.base > 0]; print(f"  勝った回:+10 まで真ん中 {v.t_win.median():.0f}分(4 分の 3 は {v.t_win.quantile(.75):.0f}分以内)、届いた後 60 分で入った値段まで戻る {v.back60.mean():.0%}、+20 まで伸びる {v.more20.mean():.0%}")
