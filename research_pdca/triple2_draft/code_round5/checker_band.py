"""点検役の数え直し その2: 5分足で「半分まで下げた後」「今の終値が50〜61.8%の中」が何本あるか。
日足の決まりと78.6%の決まりは入れていない(4時間足の向きと波だけ)。作った本人のコードは使わない。
勝ち負け・その後の値動きは計算しない。先に checker_waves.py を走らせること。
"""
from pathlib import Path

import numpy as np
import pandas as pd

from checker_waves import CACHE, LOOK, m1

d = m1()
x = pd.read_pickle(CACHE / "h4.pkl")
b, st, E, PP = x["b"], x["st"], x["E"], x["PP"]
g = d.groupby(d.t.dt.floor("5min"))
m5 = pd.DataFrame({"h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
T = m5.index.values
close = T + np.timedelta64(5, "m")
# 4時間足の終わり = その足の最後の1分足より後で、次の足の最初の1分足以前。確定は「次の足の区切り」
ny = d.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
key = (ny - pd.Timedelta(hours=17)).dt.floor("4h")
first_min = d.groupby(key).t.first().values
last_min = d.groupby(key).t.last().values
# 足の区切りの終わり(UTC)。区切りの始まりからちょうど4時間後(夏時間の切り替えの足はずれるので、最後の1分+1分以上・次の足の始まり以下で近似しない)
bucket = pd.DatetimeIndex(sorted(key.unique()))
end_local = bucket + pd.Timedelta(hours=4 + 17)
end_utc = end_local.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None).values
J = np.searchsorted(end_utc, close, side="right") - 1
a5 = np.searchsorted(T, first_min, side="left")
b5 = np.searchsorted(close, end_utc, side="right")


def side(sign):
    if sign > 0:
        h4h, h4l, H, L, C = b.h.values, b.l.values, m5.h.values, m5.l.values, m5.c.values
    else:
        h4h, h4l, H, L, C = -b.l.values, -b.h.values, -m5.l.values, -m5.h.values, -m5.c.values
    want = "up" if sign > 0 else "down"
    hi5 = np.array([p + int(np.argmax(H[p:q])) if q > p else p for p, q in zip(a5, b5)])
    n = len(C)
    cnt = dict(dir=0, touched=0, inband=0, touched_deep=0, touched_shallow=0, inband_deep=0, inband_shallow=0)
    keyp, low_after = None, None
    for t in range(n):
        j = J[t]
        if j < 0 or st[j] != want:
            keyp = None
            continue
        cnt["dir"] += 1
        e = E[j]
        cnt["dir_haspush"] = cnt.get("dir_haspush", 0) + (PP[j] >= 0)
        a = max(0, e - LOOK + 1)
        start = h4l[a:e + 1].min()
        end, end5 = h4h[e], hi5[e]
        p0 = b5[j]                      # まだ確定していない4時間足の最初の5分足
        if p0 <= t:
            seg = H[p0:t + 1]
            if seg.max() > end:
                end, end5 = seg.max(), p0 + int(np.argmax(seg))
        rng = end - start
        if rng <= 0:
            continue
        k = (e, end5)
        if k != keyp:
            keyp = k
            low_after = L[end5 + 1:t + 1].min() if t > end5 else np.inf
        elif t > end5:
            low_after = min(low_after, L[t])
        l50, l618 = end - .5 * rng, end - .618 * rng
        pd_ = PP[j] >= 0 and (h4h[e] - h4l[PP[j]]) / (h4h[e] - start) >= .5
        cnt["dir_deep" if pd_ else "dir_shallow"] = cnt.get("dir_deep" if pd_ else "dir_shallow", 0) + 1
        if low_after <= l50:
            cnt["touched"] += 1
            p = PP[j]
            deep = p >= 0 and (h4h[e] - h4l[p]) / (h4h[e] - start) >= .5
            cnt["touched_deep" if deep else "touched_shallow"] += 1
            if l618 <= C[t] <= l50:
                cnt["inband"] += 1
                cnt["inband_deep" if deep else "inband_shallow"] += 1
    return cnt


for s, ja in ((1, "買い"), (-1, "売り")):
    print(ja, side(s))
