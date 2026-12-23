"""Auditor: quote convention of bar opens; tp8/sl30 form of the USDJPY rule."""
import sys, io, contextlib, datetime as dt
sys.argv = ["x", "USDJPY", "fxcm_m1"]
import importlib.util, os
src = open(os.path.dirname(os.path.abspath(__file__)) + "/audit_flows.py").read().replace("main(*sys.argv[1:])", "")
exec(src)
import numpy as np
for f, y0, y1, lo, hi in (("fxcm_m1_old", 2015, 2021, dt.date(2015,1,5), dt.date(2021,12,31)), ("fxcm_m1", 2022, 2026, dt.date(2022,1,3), dt.date(2026,12,18))):
    q = load("USDJPY", f); W = sorted(d for d in cal(y0, y1)[0] if lo <= d <= hi)
    same = [q[k][1] == q[k-1][4] for k in q if k-1 in q]; print(f, "BidOpen equals previous BidClose: %.1f%%" % (100*np.mean(same)))
    R, Y, amb = [], [], 0
    for d in W:
        i, j = at(q, d, "09:55", TK, 2), at(q, d, "11:55", TK, 5)
        if i is None or j is None: continue
        e = float(q[i][1]); r = None
        for k in range(i, j):
            x = q.get(k)
            if not x: continue
            s, t = float(x[6]) >= e+.3-1e-9, float(x[7]) <= e-.08+1e-9
            if s and t: amb += 1
            if s: r = -max(30, (float(x[5])-e)/.01); break
            if t: r = 8.; break
        if r is None: r = (e-float(q[j][5]))/.01
        R.append(round(r, 6)); Y.append(d.year)
    R, Y = np.array(R), np.array(Y)
    for c in (.3, .8, 1.5):
        s = R-c; w, l = s[s > 0].mean(), -s[s <= 0].mean(); cs = np.r_[0, s.cumsum()]
        print("tp8/sl30", f, "cost", c, "n", len(s), "win %.1f BE %.1f mean %+.2f t %.2f dd %.0f worst %.1f" % (100*(s > 0).mean(), 100*l/(l+w), s.mean(), s.mean()/s.std(ddof=1)*len(s)**.5, (np.maximum.accumulate(cs)-cs).max(), s.min()), {y: round((R[Y == y]-c).sum()) for y in sorted(set(Y))} if c == .3 else "", "ambiguous", amb)
