"""別ルートの実験(所有者 M651、M653)。王道の検証ではない。門は通っていない。
線を引いた絵(ideal_up.png / ideal_down.png、24 回)で見えた向きの前触れ 3 つを、2 年分で数える。どれも、その時点までの足だけで決まる。入るのは足が閉じた値段。
A 平均への押し:60 分の平均が 30 分で 3 pips 以上その向きに動いていて、値段が平均の向こうから戻って初めて平均に触れた足(前 20 本の終値は平均の向こう側)。流れの向きに入る。
B 前の山谷に届かず返す:10 pips の波で決まった前の山(谷)に 3 pips 以内まで来て、越えずに、そこから 3 pips 返して閉じた足。返す向きに入る。
C 少し越えて戻る:前の山(谷)を 5 pips 以内だけ越えて、山(谷)の内側に閉じ直した足。戻る向きに入る。
結果:±10 pips のどちらに先に届くか(同じ足で両方なら負け)、+20/−10 も。費用 0.5 pips。4 期間(P1〜P4)。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].reset_index(drop=True)
T = m[tc].values; H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values; n = len(C); Tm = T.astype("datetime64[m]").astype(np.int64)
ma = pd.Series(C).rolling(60).mean().values
ev = []  # (kind, i, side)
# A
side_of = np.sign(C - ma)
for i in range(100, n - 300):
    if Tm[i] - Tm[i - 90] > 100: continue
    sl = ma[i] - ma[i - 30]
    if sl >= .03 and L[i] <= ma[i] and (side_of[i - 20:i] > 0).all(): ev.append(("A", i, 1))
    elif sl <= -.03 and H[i] >= ma[i] and (side_of[i - 20:i] < 0).all(): ev.append(("A", i, -1))
# B, C
t = .10; d = 1; ext = H[0]; ei = 0; PH = PL = None; hs = ls = None  # hs: [armed, localmax, done]
for i in range(1, n - 300):
    if d == 1:
        if H[i] > ext: ext, ei = H[i], i
        elif L[i] <= ext - t: PH = ext; hs = [False, -1, False, False]; d = -1; ext, ei = L[i], i; continue
    else:
        if L[i] < ext: ext, ei = L[i], i
        elif H[i] >= ext + t: PL = ext; ls = [False, 1e9, False, False]; d = 1; ext, ei = H[i], i; continue
    if PH is not None and hs and not hs[2]:
        if H[i] > PH + .05: hs[2] = True
        elif H[i] > PH:
            hs[3] = True
            if C[i] < PH: ev.append(("C", i, -1)); hs[2] = True
        elif hs[3]:
            if C[i] < PH: ev.append(("C", i, -1)); hs[2] = True
        elif H[i] >= PH - .03 or hs[0]:
            hs[0] = True; hs[1] = max(hs[1], H[i])
            if C[i] <= hs[1] - .03: ev.append(("B", i, -1)); hs[2] = True
    if PL is not None and ls and not ls[2]:
        if L[i] < PL - .05: ls[2] = True
        elif L[i] < PL:
            ls[3] = True
            if C[i] > PL: ev.append(("C", i, 1)); ls[2] = True
        elif ls[3]:
            if C[i] > PL: ev.append(("C", i, 1)); ls[2] = True
        elif L[i] <= PL + .03 or ls[0]:
            ls[0] = True; ls[1] = min(ls[1], L[i])
            if C[i] >= ls[1] + .03: ev.append(("B", i, 1)); ls[2] = True
def first(i, sg, tp, sl, mx=240):
    e = C[i]
    for j in range(i + 1, min(i + mx, n)):
        lo = (L[j] - e) * sg if sg == 1 else (e - H[j]); hi = (H[j] - e) if sg == 1 else (e - L[j])
        if lo <= -sl: return -sl * 100
        if hi >= tp: return tp * 100
    return (C[min(i + mx, n - 1)] - e) * sg * 100
rows = [dict(kind=k, i=i, time=T[i], side=s, r10=first(i, s, .10, .10), r20=first(i, s, .20, .10)) for k, i, s in ev]
e = pd.DataFrame(rows); e.to_csv(R + "research_pdca/v8_timing116/tables/ideal_dir_events.csv", index=False)
e["per"] = pd.cut(pd.to_datetime(e.time), pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
for k, q in e.groupby("kind"):
    print(k, len(q), "回 | ±10:", " ".join(f"{p} {len(x)}回 {(x.r10 > 0).mean():.0%} {x.r10.sum() - .5 * len(x):+.0f}" for p, x in q.groupby("per", observed=True)),
          "| +20/-10:", " ".join(f"{p} {(x.r20 >= 20).mean():.0%} {x.r20.sum() - .5 * len(x):+.0f}" for p, x in q.groupby("per", observed=True)))
