import sys,pickle,numpy as np,pandas as pd
import v; v.MODE_GAPTR=1; v.WARM=69; v.FRI17=1
full=v.prep(v.load()); cf,thr,_,_=v.run(full)
for cut in ["2024-11-13T07:00:00Z","2025-03-20T15:00:00Z"]:
    d=v.prep(v.load(cut)); n=len(d)
    # indicator columns identical on the prefix
    cols=["atr","sma","pmax","pmin","er24","er48","spr","hin"]
    eq=all(np.array_equal(d[c].to_numpy(),full[c].to_numpy()[:n],equal_nan=True) for c in cols)
    ct,thr2,_,_=v.run(d)   # thresholds recomputed from P1 inside the prefix
    bad=0;tot=0
    for key in ct:
        a=cf[key]; a=a[a.x<n-1].reset_index(drop=True)   # trades fully resolved inside the prefix
        b=ct[key]; b=b[b.x<n-1].reset_index(drop=True)
        tot+=len(a)
        if len(a)!=len(b) or not np.allclose(a[["k","s","P","x"]].to_numpy(float),b[["k","s","P","x"]].to_numpy(float)): bad+=1
    print(cut,"rows",n,"indicators identical:",eq,"thr same:",thr==thr2,"cells differing:",bad,"trades compared:",tot)
