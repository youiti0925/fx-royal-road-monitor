"""別ルートの実験。王道の検証ではない。門は通っていない。
絵(step_d の 6 枚)で見えた事を数字で確かめる:「抜けてから、戻って返すまでが早い・浅い」方が良いか。
戻って返した時点で入ったとして(利 10 損 10 / 利 20 損 10、費用 0.5)、抜けから返すまでの本数と、その間に抜けた向きへ進んだ深さで分ける。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
l = pd.read_csv(R + "research_pdca/v7_scenes/tables/scene_lines_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
l = l[l.after_outcome == "戻って返した"].copy(); l["bars"] = l.after_bars.astype(int)
l = l.sort_values("bars").drop_duplicates(["after_back_t", "side"])      # 同じ時刻・向きは、早く返した線を代表に
rows = []
for r in l.itertuples():
    t0 = pd.Timestamp(r.time_utc); t = pd.Timestamp(r.after_back_t); sg = 1 if r.side == "買い" else -1
    w = m.loc[t:t + pd.Timedelta(minutes=240)]; b = m.loc[t0:t - pd.Timedelta(minutes=1)]
    if len(w) < 30 or len(b) < 2: continue
    p = b.BidClose.iloc[-1]; line = float(r.line_px)
    run = ((b.BidHigh.max() - line) if sg == 1 else (line - b.BidLow.min())) * 100          # 返すまでに線から進んだ深さ
    fav = ((w.BidHigh - p) if sg == 1 else (p - w.BidLow)).values * 100; adv = ((p - w.BidLow) if sg == 1 else (w.BidHigh - p)).values * 100
    d = dict(t=r.after_back_t, half="前" if r.time_jst < "2022-12-01" else "後", bars=r.bars, run=run, dist=(p - line) * sg * 100, type=r.type)
    for T, S in ((10, 10), (20, 10)):
        f = np.where(fav >= T)[0]; a = np.where(adv >= S)[0]; fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
        d[f"r{T}"] = 0.0 if fi == ai == 10**9 else (-S - .5 if ai <= fi else T - .5)
    rows.append(d)
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/retest_speed.csv", index=False)
def S(g, c): w = (g[c] > 0).sum(); x = (g[c] < 0).sum(); return f"{len(g)}回 {w/max(w+x,1):.0%} 1回{g[c].mean():+.2f}"
def show(nm, g): print(f"  {nm}: 前 利10 {S(g[g.half=='前'],'r10')} 利20 {S(g[g.half=='前'],'r20')} | 後 利10 {S(g[g.half=='後'],'r10')} 利20 {S(g[g.half=='後'],'r20')}")
show("全部", o)
print("抜けから返すまでの 5 分足の本数")
for lo, hi in ((0, 3), (3, 6), (6, 12), (12, 24), (24, 99)): show(f"{lo+1}〜{hi}", o[(o.bars > lo) & (o.bars <= hi)])
print("返すまでに線から進んだ深さ(pips)")
for lo, hi in ((-99, 5), (5, 10), (10, 20), (20, 40), (40, 999)): show(f"{lo}〜{hi}", o[(o.run > lo) & (o.run <= hi)])
print("入る値段が線から何 pips 先か")
for lo, hi in ((-99, 2), (2, 5), (5, 10), (10, 999)): show(f"{lo}〜{hi}", o[(o.dist > lo) & (o.dist <= hi)])
print("早くて浅い(6 本以内・深さ 20 以内)"); show("○", o[(o.bars <= 6) & (o.run <= 20)]); show("×", o[~((o.bars <= 6) & (o.run <= 20))])
