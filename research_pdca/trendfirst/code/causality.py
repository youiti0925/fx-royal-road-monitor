"""Truncation test (all pairs): signals, rejected candidates and states on data cut at CUT must equal the full-data ones."""
from lib import *  # noqa: F403
import entries as E


def sigs(pair, cut, upto):
    orig = data.load_m1
    xlib.use_pair(pair)
    cur = sim.load_m1
    if cut is not None:
        sim.load_m1 = lambda: cur()[lambda x: x.index < cut]
    p = Pair(pair)
    sim.load_m1 = cur
    cx = E.Ctx(p)
    s = E.pullback(cx) + E.break_retest(cx) + E.reversal(cx)[0]
    key = lambda xs: {(x["type"], x["signal_close"], x["side"], round(float(x["stop"]), 7), round(float(x["tph"]), 7)) for x in xs
                      if x["signal_close"] < upto}
    st = [pd.Series(a, index=tf.t_close)[:upto] for tf, a in ((p.h1, cx.gate), (p.h4, cx.q4.state), (p.d1, cx.qd.state))]
    return key(s), key(cx.rejects.values()), st


for cut in (pd.Timestamp("2024-06-28 12:00"), pd.Timestamp("2026-02-27 12:00")):
    for pair in PAIRS:
        upto = cut - pd.Timedelta(days=1)
        a, ar, sa = sigs(pair, None, upto)
        b, br, sb = sigs(pair, cut, upto)
        print(cut.date(), pair, "signals", len(a), len(b), "diff", len(a ^ b), "| rejected", len(ar), len(br), "diff", len(ar ^ br),
              "| state diff", [int((x.values != y.values).sum()) for x, y in zip(sa, sb)], flush=True)
