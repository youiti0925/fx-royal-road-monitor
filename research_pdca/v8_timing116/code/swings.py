"""別ルートの実験(所有者 M649「波形の動きからヒントが見つかれば、エントリーも利確も損切りも…確率的にね」)。王道の検証ではない。門は通っていない。
線も場面も使わず、波そのものを数える。1 分足の高値・安値で、θ pips 逆へ動いたら山谷が決まる波(ジグザグ)を作る。
谷(山)が決まった時点 = 押し(戻り)が終わったと分かった時点で、そこまでの形を記録する:
  A = 直前の押す波の大きさ、B = 押しの深さ、r = B/A、同じ向きに高値・安値を切り上げ(下げ)た段の数 n、押す波と押しにかかった分。
その後:前の端(A の先)を、押しの底を割るより先に越えるか。でたらめなら「底までの距離 ÷(底まで + 端まで)」の割合で越える(期待)。
入る=決まった時点の値段、利確=前の端、損切り=押しの底、費用 0.5 pips としての 1 回あたり pips も出す。後の足は使っていない(形は決まった時点までの物)。
期間:2022-02-11〜2024-01-31(形を探してよい期間の全部、所有者 M627)。"""
import glob, sys, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")]
T = m[tc].values; H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values; Tm = T.astype("datetime64[m]").astype(np.int64)
rows = []
for th in (5, 10, 20, 40):
    t = th / 100; piv = []            # (index, price, kind) kind=+1 山, -1 谷。conf = 決まった足
    d = 1; ext = H[0]; ei = 0
    for i in range(1, len(C)):
        if d == 1:
            if H[i] > ext: ext, ei = H[i], i
            elif L[i] <= ext - t: piv.append((ei, ext, 1, i)); d = -1; ext, ei = L[i], i
        else:
            if L[i] < ext: ext, ei = L[i], i
            elif H[i] >= ext + t: piv.append((ei, ext, -1, i)); d = 1; ext, ei = H[i], i
    for k in range(4, len(piv)):
        pi, pp, pk, ci = piv[k]                      # 今決まった山谷(押しの底なら pk=-1 → 買い)
        qi, qp, _, _ = piv[k - 1]; ri, rp, _, _ = piv[k - 2]   # q = 前の端、r = 押す波の始まり
        sg = -pk; A = (qp - rp) * sg * 100; B = (qp - pp) * sg * 100
        if A <= 0 or Tm[ci] - Tm[ri] > 3 * 1440: continue
        n = 0
        for j in range(k, 3, -2):                    # 同じ向きに切り上げ(下げ)た段
            if (piv[j][1] - piv[j - 2][1]) * sg > 0 and (piv[j - 1][1] - piv[j - 3][1]) * sg > 0: n += 1
            else: break
        e = pp + sg * t; up = (qp - e) * sg * 100; dn = th   # 入る値段=底から θ 戻った所。端まで up、底まで dn(=θ)
        if up <= 0.5: continue
        res = None
        for i in range(ci + 1, min(ci + 3 * 1440, len(C))):
            lo_hit = (L[i] <= pp) if sg == 1 else (H[i] >= pp); hi_hit = (H[i] >= qp) if sg == 1 else (L[i] <= qp)
            if lo_hit: res = 0; break
            if hi_hit: res = 1; break
        if res is None: continue
        rows.append(dict(th=th, time=T[ci], side=sg, A=A, B=B, r=B / A, n=n, tA=Tm[qi] - Tm[ri], tB=Tm[pi] - Tm[qi], up=up, dn=dn, win=res, exp=dn / (dn + up), pips=(up if res else -dn) - 0.5))
d = pd.DataFrame(rows); d.to_csv(R + "research_pdca/v8_timing116/tables/swings.csv.gz", index=False); print(d.groupby("th").size().to_dict())
