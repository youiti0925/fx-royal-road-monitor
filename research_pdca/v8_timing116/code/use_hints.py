"""別ルートの実験(所有者 M647「別ルートの情報を使ったらどこまで変わる？利益優先で」)。王道の検証ではない。門は通っていない。
半年分の場面(すぐ入る、費用 0.5)で、ヒントを使わない形と使う形の合計 pips を並べる。ヒントは同じ半年から見つけた物なので、甘く出る。
出方 X0 = +10 で利確・−10 で損切り(240 分で時間切れ)。
出方 X1 = −10 で損切りはいつも。最初の 5 分は利確しない。5 分後の終値が +2〜+10 なら、そこで利確。+10 以上なら 30 分後まで持つ。
          +2 未満なら、そこから +10 で利確・−10 で損切り(240 分で時間切れ)。1 分足を順に見て決める。同じ足で両方に届いた時は損切りを先にする。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; d = pd.read_csv(R + "research_pdca/v8_timing116/tables/wave_halfyear.csv")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc)
T = m[tc].values.astype("datetime64[m]").astype(np.int64); H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False).set_index("id")
x0, x1 = [], []
for r in d.itertuples():
    t = np.datetime64(pd.Timestamp(s.time_utc[r.id]), "m").astype(np.int64); i = np.searchsorted(T, t); e = float(s.close[r.id]); P = 100 if r.side == "買い" else -100
    hi = (H[i:i + 240] - e) * P; lo = (L[i:i + 240] - e) * P; fav = np.maximum(hi, lo); adv = np.minimum(hi, lo); c = (C[i:i + 240] - e) * P
    def walk(a, b, tp=True):
        for k in range(a, b):
            if adv[k] <= -10: return -10.5
            if tp and fav[k] >= 10: return 9.5
        return None
    v = walk(0, 240); x0.append(c[-1] - .5 if v is None else v)
    v = walk(0, 5, tp=False)
    if v is None:
        if c[4] >= 10: v = walk(5, 30, tp=False); v = c[29] - .5 if v is None else v
        elif c[4] >= 2: v = c[4] - .5
        else: v = walk(5, 240); v = c[-1] - .5 if v is None else v
    x1.append(v)
d["x0"], d["x1"] = x0, x1; d[["id", "x0", "x1"]].to_csv(R + "research_pdca/v8_timing116/tables/use_hints.csv", index=False)
d["day"] = d.jst.str[:10]; a = (d.eff240 > .37) & (d.eff240 <= .67); q = d.act15 <= .85; ext = d.eff240 > .67
S = {"ヒントなし(全部入る)": d.index == d.index, "伸びきりを見送る": ~ext, "流れ中くらい or 静か だけ": a | q, "流れ中くらい かつ 静か": a & q}
nd = d.day.nunique()
for nm, k in S.items():
    for x in ("x0", "x1"):
        o = []
        for h in ("前", "後"):
            g = d[k & (d.half == h)]; o.append(f"{h} {len(g)}回 勝率{(g[x] > 0).mean():.0%} 合計{g[x].sum():+.0f} 1回{g[x].mean():+.2f}")
        g = d[k]; dd = g.groupby("day")[x].sum(); mm = g.groupby(g.jst.str[:7])[x].sum().round(0).astype(int).tolist()
        print(f"{nm} / {x}: {' | '.join(o)} | 1日{len(g)/nd:.0f}回 プラスの日 {(dd > 0).sum()}/{nd} 月ごと {mm}")
