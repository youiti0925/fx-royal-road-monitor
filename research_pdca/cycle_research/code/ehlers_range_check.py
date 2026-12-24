"""点検: 測れる上限を 48 本から 96, 160 本に広げると、日足の「約45本」がどうなるか。成績は計算しない。
上限の数字は AI の仮定。再実行: python3 ehlers_range_check.py"""
import inspect, json
import numpy as np, pandas as pd
from scipy.signal import lfilter
import measure as M


def variant(pmax):
    s = inspect.getsource(M.ehlers)
    for a, b in (("/ 48)", f"/ {pmax})"), ("49))", f"{pmax + 1}))"), ("range(3, 49)", f"range(3, {pmax + 1})"),
                 ("rolling(48)", f"rolling({pmax})"), ("arange(10, 49)", f"arange(10, {pmax + 1})")):
        assert a in s, a
        s = s.replace(a, b)
    ns = dict(np=np, pd=pd, lfilter=lfilter)
    exec(s, ns)
    return ns["ehlers"]


if __name__ == "__main__":
    m = M.load()
    x = M.bars(m, "D1")
    p, o0 = M.to_parts(x)
    out = {}
    for pmax in (48, 96, 160):
        f = variant(pmax)
        dc = f(x.Close.to_numpy())
        sm = []
        for i in range(200):
            c = M.from_parts(M.surrogate(p, "sign", np.random.default_rng(i)), o0)[2]
            sm.append(np.median(f(np.exp(c))))
        out[pmax] = dict(median=float(np.nanmedian(dc)), p25=float(np.nanpercentile(dc, 25)), p75=float(np.nanpercentile(dc, 75)),
                         chance_median=float(np.median(sm)), percentile=float(M.pct(np.nanmedian(dc), sm)))
        print(pmax, out[pmax])
    (M.OUT / "ehlers_range_check.json").write_text(json.dumps(out, indent=1))
