"""別ルートの実験(所有者 M630〜M634)。王道の検証ではない。門は通っていない。
線の抜けの向きは効いていなかったので、線を使わず、値動きだけで同じ形を半年分から全部拾う。
 形(買い):直前 60 分の高値から d pips 以上落ち、その安値が直前 3 本の中にあり、1 分足の終値が 1 本前の高値を上回った。
 入る = その足の終値。損切り = その安値の 0.5 pips 先。1 つの安値につき 1 回。売りは上下を逆にした同じ形。
 入る時点までの値動きも記録する(勝ちと負けの違いを探すため)。費用 0.5 pips。先の足は使わない。"""
import glob, sys, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"; COST = 0.5
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.loc["2022-08-25":"2023-03-01"]
idx = m.index; rows = []
gap = np.r_[0, (np.diff(idx.values).astype("timedelta64[m]").astype(int) > 5).cumsum()]   # 足が 5 分以上あいたら別の組(週末など)
for sg in (1, -1):
    H, L, C, O = (m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.BidOpen.values) if sg == 1 else (-m.BidLow.values, -m.BidHigh.values, -m.BidClose.values, -m.BidOpen.values)
    last_low = None
    for i in range(300, len(C) - 245):
        if C[i] <= H[i - 1]: continue
        if gap[i - 300] != gap[i + 241]: continue
        j0 = i - 2 + int(np.argmin(L[i - 2:i + 1])); low = L[j0]
        if low > L[i - 10:i + 1].min(): continue
        hh = i - 60 + int(np.argmax(H[i - 60:j0 + 1])) if j0 >= i - 60 else None
        if hh is None: continue
        drop = (H[hh] - low) * 100
        if drop < 5 or last_low == j0: continue
        last_low = j0; p = C[i]; stop = low - 0.005; risk = (p - stop) * 100
        h2, l2 = H[i + 1:i + 241], L[i + 1:i + 241]
        a = np.where(l2 <= stop)[0]; ai = a[0] if len(a) else 10**9
        d = dict(t=idx[i], side="買い" if sg == 1 else "売り", px=abs(p), drop=drop, drop_min=j0 - hh, risk=risk,
                 speed=drop / max(j0 - hh, 1), bounce=(p - low) * 100, turn_body=(C[i] - O[i]) * 100,
                 mv240=(p - C[i - 240]) * 100, mv60_before=(H[hh] - C[max(hh - 60, 0)]) * 100,
                 rng240=(H[i - 240:i].max() - L[i - 240:i].min()) * 100,
                 new_low240=int(low <= L[i - 240:j0].min()) if j0 > i - 240 else 0,
                 hour=(idx[i] + pd.Timedelta(hours=9)).hour, mfe=((h2[:ai].max() - p) * 100 if ai > 0 else 0.0))
        for T in (5, 10, 15, 20):
            f = np.where(h2 >= p + T / 100)[0]; fi = f[0] if len(f) else 10**9
            d[f"T{T}"] = 0.0 if fi == ai == 10**9 else (-risk - COST if ai <= fi else T - COST)
        rows.append(d)
o = pd.DataFrame(rows).sort_values("t"); o = o[(o.t >= "2022-09-01") & (o.t < "2023-03-01")]
o.to_csv(R + "research_pdca/v8_timing116/tables/dip_halfyear.csv", index=False); print(len(o))
