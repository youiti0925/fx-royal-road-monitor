"""Verifier: leakage proof on every stored neighbour (timestamps), and comparison of the independent chain with the operator's."""
import pickle, sys
import numpy as np, pandas as pd
TF = sys.argv[1]
OUT = "/home/user/fx-royal-road-monitor/research_pdca/waveform/out/"
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
DUR = np.timedelta64(60 if TF == "H1" else 15, "m"); HOR = [6, 12, 24] if TF == "H1" else [8, 16, 32]; HMAX = max(HOR); W = 60
res = pickle.load(open(OUT + f"run_{TF}.pkl", "rb"))
B = res["bars"]; lp, le = res["lib_pair"], res["lib_e"]
# absolute times of every library row, from the bars
l_first = np.empty(len(le), "datetime64[ns]"); l_winend = l_first.copy(); l_outend = l_first.copy()
for p, pair in enumerate(PAIRS):
    m = lp == p; ts = B[pair]["ts"]
    l_first[m] = ts[le[m] - 59]; l_winend[m] = ts[le[m]] + DUR; l_outend[m] = ts[le[m] + HMAX] + DUR
    assert (np.diff(ts) > np.timedelta64(0, "ns")).all()
print("library rows", len(le), "sorted by outcome end:", bool((np.diff(l_outend) >= np.timedelta64(0, "ns")).all()))
tot = 0
for var in "AB":
    for p, pair in enumerate(PAIRS):
        r = res["q"][var, pair]; ts = B[pair]["ts"]; t = r["t"]; nb = r["nb"]; v = nb >= 0
        qt_close = ts[t] + DUR                       # decision time
        q_first = ts[t - (W + HMAX) + 1]             # open of first bar of last 60+hmax bars
        month = ts[t].astype("datetime64[M]").astype("datetime64[ns]")
        oe = np.where(v, l_outend[np.where(v, nb, 0)], np.datetime64("1900-01-01", "ns"))
        bad_future = (oe > qt_close[:, None]).sum()
        bad_overlap = (oe > q_first[:, None]).sum()
        bad_month = (oe > month[:, None]).sum()
        bad_pair = ((lp[np.where(v, nb, 0)] != p) & v).sum() if var == "A" else 0
        gap = (q_first[:, None] - oe)[v].min() / np.timedelta64(1, "h")
        # recompute neighbour up-share with own outcomes
        mx = 0.0
        for hi, h in enumerate(HOR):
            fwd = np.zeros(nb.shape)
            for p2, pr2 in enumerate(PAIRS):
                m = v & (lp[np.where(v, nb, 0)] == p2); e = le[nb[m]]; c = B[pr2]["c"]
                fwd[m] = c[e + h] - c[e]
            up = ((fwd > 0) & v).sum(1) / np.maximum(v.sum(1), 1)
            mx = max(mx, np.abs(up - r["up"][:, hi]).max())
        tot += v.sum()
        print(TF, var, pair, "queries", len(t), "neigh", int(v.sum()), "outcome-after-decision", int(bad_future), "overlap(60+hmax)", int(bad_overlap),
              "after-month-start", int(bad_month), "other-pair-in-A", int(bad_pair), f"min gap h {gap:.2f}", f"up-share max diff {mx:.1e}",
              "n<20:", int((r['n'] < 20).sum()), "n<30:", int((r['n'] < 30).sum()))
print("neighbours checked", tot)
