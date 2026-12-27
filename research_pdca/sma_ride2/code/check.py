"""python -B check.py : E1-E3 again with a plain bar-by-bar loop; wanted side must be identical."""
from ride2 import *
W = World2(); bad = 0
for tf in FR:
    x, b = W.S[tf], W.B[tf]; c, m = x["c"], x["s20"]
    for v in VARS[1:]:
        cross = pos = run = 0; want = []; tr = []
        for k in range(len(c)):
            tr.append(b["h"][k] - b["l"][k] if k == 0 else max(b["h"][k] - b["l"][k], abs(b["h"][k] - c[k - 1]), abs(b["l"][k] - c[k - 1])))
            d = 0.0 if np.isnan(m[k]) else round(c[k] - m[k], 8)
            s = 1 if d > 0 else -1 if d < 0 else cross
            if s != cross: cross, pos, run = s, 0, 0
            run = run + 1 if d * s > 0 else 0
            if s and d * s > 0:
                if v == "E1": ok = len(tr) >= 14 and d * s >= sum(tr[-14:]) / 14
                elif v == "E2": ok = run >= 3
                else: ok = k >= 3 and not np.isnan(m[k - 3]) and round(m[k] - m[k - 3], 8) * s > 0
                if ok: pos = s
            want.append(pos)
        diff = int((np.array(want) != W.want(tf, v)).sum()); bad += diff
        print(tf, v, "bars differing:", diff, "of", len(c))
print("total", bad)
