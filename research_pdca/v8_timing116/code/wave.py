"""別ルートの実験(所有者 M645「チャート波形で細かく…確率で見る…先入観捨てろ…新しい角度…伸びそうならもつ伸びないなら利確」)。
王道の検証ではない。門は通っていない。半年分の場面(すぐ入る)1 回ごとに、入る前の波形の数字(後の足は使わない)と、入った後の道筋を表にする。
出力: tables/wave_halfyear.csv(大きいので git に入れない)。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc)
T = m[tc].values.astype("datetime64[m]").astype(np.int64); O, H, L, C = (m[c].values for c in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
rows = []
for r in s.itertuples():
    t = np.datetime64(pd.Timestamp(r.time_utc), "m").astype(np.int64); i = np.searchsorted(T, t)          # i = 入った後の最初の 1 分足
    if i < 300 or i + 245 > len(T) or T[i] - T[i - 240] > 260 or T[i + 240] - T[i] > 260: continue
    sg = 1 if r.side == "買い" else -1; e = float(r.close); P = 100 * sg
    h, l, c, o = H[i - 240:i], L[i - 240:i], C[i - 240:i], O[i - 240:i]
    def rng(n): return (h[-n:].max() - l[-n:].min()) * 100
    def run(n): return (e - o[-n]) * P
    lines = [float(x) for x in r.line_px.split(" / ") if x]; ln = min(lines, key=lambda x: abs(x - e)) if lines else e
    hi, lo = h.max(), l.min(); h5 = h.reshape(48, 5).max(1); l5 = l.reshape(48, 5).min(1); o5 = o.reshape(48, 5)[:, 0]; c5 = c.reshape(48, 5)[:, -1]
    body = (c5[-1] - o5[-1]) * P; r5 = (h5 - l5) * 100; atr5 = r5[-25:-1].mean()
    touch = int(((l5[:-3] <= ln + .02) & (h5[:-3] >= ln - .02)).sum())
    far = (hi - e) * 100 if sg == 1 else (e - lo) * 100                              # 入る向きの先、4 時間の端までの残り
    rn = (np.ceil(e * 2) / 2 - e) * 100 if sg == 1 else (e - np.floor(e * 2) / 2) * 100   # 先の 00・50 の値段まで
    stair = 0
    for k in range(1, 12):
        if (l5[-k] > l5[-k - 1]) if sg == 1 else (h5[-k] < h5[-k - 1]): stair += 1
        else: break
    d = dict(id=r.id, jst=r.time_jst, half="前" if r.time_jst < "2022-12-01" else "後", side=r.side, types=r.types, n_lines=int(r.n_lines), min_nth=r.min_nth,
             fresh=r.any_fresh, t123=r.has_type123, h4_same=r.h4_same, d_same=r.d_same, swing=r.max_swing_pips, hour=int(r.time_jst[11:13]),
             rng240=rng(240), sq30=rng(30) / max(rng(240), .1), sq10=rng(10) / max(rng(60), .1), act15=rng(15) / max(np.median((h.reshape(16, 15).max(1) - l.reshape(16, 15).min(1)) * 100), .1),
             run3=run(3), run10=run(10), run30=run(30), run60=run(60), run240=run(240), eff240=run(240) / max(rng(240), .1),
             pos240=((e - lo) if sg == 1 else (hi - e)) / max(hi - lo, 1e-4), far=far, round=rn, dist=(e - ln) * P,
             body=body, body_atr=body / max(atr5, .1), wick_back=((h5[-1] - c5[-1]) if sg == 1 else (c5[-1] - l5[-1])) * 100,
             prev_body=(c5[-2] - o5[-2]) * P, touch=touch, stair=stair, atr5=atr5,
             upshare=float((((c[-10:] - o[-10:]) * sg) > 0).mean()), last1=(c[-1] - o[-1]) * P)
    c2 = (C[i:i + 240] - e) * P; fav = ((H[i:i + 240] - e) if sg == 1 else (e - L[i:i + 240])) * 100; adv = ((e - L[i:i + 240]) if sg == 1 else (H[i:i + 240] - e)) * 100
    def first(a, x): k = np.where(a >= x)[0]; return int(k[0]) if len(k) else 9999
    for x in (3, 5, 10, 15, 20, 30): d[f"tf{x}"] = first(fav, x); d[f"ta{x}"] = first(adv, x)
    for n in (1, 2, 3, 5, 10, 15, 30, 60, 120, 240): d[f"c{n}"] = c2[n - 1]
    d["mfe60"] = fav[:60].max(); d["mae60"] = adv[:60].max(); d["mfe240"] = fav.max(); d["mae240"] = adv.max()
    rows.append(d)
pd.DataFrame(rows).to_csv(R + "research_pdca/v8_timing116/tables/wave_halfyear.csv", index=False); print(len(rows))
