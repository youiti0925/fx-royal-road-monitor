"""Auditor PART 1: tag every earlier trade with trend states computed by own code.  `p1.py PAIR`"""
import sys
from alib import *

pair = sys.argv[1]
pip = xlib.pip_of(pair)


def states(m1):
    out = {}
    for name, tf, k, lvl in (("H4", "4h", 3.0, 1), ("D1", "D", 1.5, 0)):
        b = bars(m1, tf)
        h, l, c = (b[x].values.astype(float) for x in "hlc")
        atr = wilder(h, l, c)
        own = dow(c, zigzag(h, l, atr, k))[0]
        lp, _ = lib_pivots(b, pip, lvl)
        lib, libraw = dow(c, lp)
        s = pd.Series(c)
        s20, s75 = s.rolling(20).mean().values, s.rolling(75).mean().values
        sma = np.where((c > s75) & (s20 > s75), 1, np.where((c < s75) & (s20 < s75), -1, 0))
        net = np.sign(c - np.r_[np.full(30, np.nan), c[:-30]]) if name == "H4" else np.sign(c - np.r_[np.full(20, np.nan), c[:-20]])
        net = np.nan_to_num(net).astype(int)
        out[name] = (b, {"own": own, "lib": lib, "sma": sma, "net": net})
    return out


m1 = load(pair)
S = states(m1)
r = pd.read_csv(ROOT / "research_pdca/recog/out/trades_real.csv.gz", parse_dates=["signal_close", "entry_time"])
r = r[(r.pair == pair) & (r.group == 0) & (r.tg == "1R")]
o = pd.read_csv(ROOT / f"research_pdca/out/xpair/trades_{pair}_ORB_original.csv", parse_dates=["signal_close", "entry_time"])
o["pair"], o["trigger"] = pair, "ORB"
cols = ["pair", "trigger", "signal_close", "entry_time", "side", "pips", "R", "risk_pips"]
t = pd.concat([r[cols], o[cols]], ignore_index=True)
for name, (b, d) in S.items():
    i = asof(b.t_close, t.signal_close.values)
    for k, arr in d.items():
        st = np.where(i >= 0, arr[np.maximum(i, 0)], 0)
        t[f"{name}_{k}"] = np.where(st == 0, "MIXED", np.where(st == t.side.values, "WITH", "AGAINST"))
t.to_csv(HERE / f"p1_{pair}.csv", index=False)
# compare with operator B's tags
bcsv = pd.read_csv(ROOT / f"research_pdca/trendfirst/out/p1_{pair}.csv")
assert len(bcsv) == len(t)
print(pair, len(t), "match lib-vs-B H4 %.4f D1 %.4f | own-vs-B H4 %.3f D1 %.3f" % (
    (bcsv.H4.values == t.H4_lib.values).mean(), (bcsv.D1.values == t.D1_lib.values).mean(),
    (bcsv.H4.values == t.H4_own.values).mean(), (bcsv.D1.values == t.D1_own.values).mean()), flush=True)
# prefix test: states on truncated data must equal the full-data states for bars closed before the cut
for cut in ("2023-05-17 12:00", "2025-03-12 12:00", "2026-06-10 12:00"):
    cut = pd.Timestamp(cut)
    S2 = states(load(pair, cut))
    res = []
    for name in S:
        b, d = S[name]; b2, d2 = S2[name]
        n = int((b2.t_close <= cut).sum())
        assert (b.t_open.values[:n] == b2.t_open.values[:n]).all()
        res.append(name + ":" + ",".join(f"{k}={int((d[k][:n] != d2[k][:n]).sum())}" for k in d) + f" (n={n})")
    print(" prefix", cut, " ".join(res), flush=True)
