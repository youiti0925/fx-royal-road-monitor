"""Verifier: independent recompute for ONE pair/timeframe (default EURUSD H1, same-pair library).
Own bars, own z-score, the EARLIER APP's own analyse() for structure, own numpy DTW, own eligibility by timestamps.
Does not import the operator's wm.py / C kernel."""
import os, sys, pickle, time
from multiprocessing import Pool
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
ROOT = "/home/user/fx-royal-road-monitor"
sys.path.insert(0, ROOT + "/research_pdca/code/xpair"); sys.path.insert(0, ROOT + "/research_pdca/code")
sys.path.insert(0, "/home/user/youiti0925/test/src")
os.environ["PDCA_OPEN_CONFIRM"] = "1"
import xlib
from xlib import data
from fx.patterns import analyse
from fx import waveform_matcher as orig

PAIR = sys.argv[1] if len(sys.argv) > 1 else "EURUSD"
RULE, DUR, HOR = "1h", np.timedelta64(60, "m"), [6, 12, 24]
W, HMAX = 60, 24
CODE = {"HH": 1, "HL": 2, "LH": 3, "LL": 4}
KW = 40

def get_bars():
    xlib.use_pair(PAIR)
    m1 = data.load_m1()
    g = m1[["bo", "bh", "bl", "bc"]].resample(RULE, label="left", closed="left")
    b = pd.DataFrame({"o": g.bo.first(), "h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "n": g.bo.count()})
    b = b[b.n > 0]
    pc = b.c.shift(1)
    tr = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1)
    tr.iloc[0] = b.h.iloc[0] - b.l.iloc[0]
    b["atr"] = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    return m1, b

def struct_of(args):
    h, l, c = args
    df = pd.DataFrame({"open": c, "high": h, "low": l, "close": c, "volume": 0.0},
                      index=pd.date_range("2000-01-01", periods=len(c), freq="h"))
    return [CODE[x] for x in analyse(df).market_structure]

def structs(b, ends):
    H, L, C = b.h.values, b.l.values, b.c.values
    with Pool(4) as p:
        lst = p.map(struct_of, [(H[e - 59:e + 1], L[e - 59:e + 1], C[e - 59:e + 1]) for e in ends], chunksize=200)
    arr = np.zeros((len(ends), KW), np.int8); cnt = np.zeros(len(ends), int)
    for i, s in enumerate(lst):
        assert len(s) <= KW
        cnt[i] = len(s)
        if s: arr[i, KW - len(s):] = s
    return arr, cnt

def zs(C, ends):
    out = np.empty((len(ends), W))
    for i, e in enumerate(ends):
        w = C[e - 59:e + 1]; s = w.std()
        out[i] = (w - w.mean()) / s if s > 0 else 0.0
    return out

def dtw_all(a, Bt):
    """a (60,), Bt (60, N) -> banded DTW distance /120 against every column."""
    N = Bt.shape[1]
    prev = np.full((W + 1, N), np.inf); prev[0] = 0.0
    for i in range(1, W + 1):
        cur = np.full((W + 1, N), np.inf)
        for j in range(max(1, i - 6), min(W, i + 6) + 1):
            cur[j] = np.abs(a[i - 1] - Bt[j - 1]) + np.minimum(np.minimum(prev[j], prev[j - 1]), cur[j - 1])
        prev = cur
    return prev[W] / (2 * W)

def one_query(k):
    n_el = G["cut"][k]
    d = dtw_all(G["qz"][k], G["lzT"][:, :n_el])
    nq = G["qn"][k]; st = np.zeros(n_el)
    if nq:
        eq = (G["ls"][:n_el] == G["qs"][k][None, :])[:, ::-1]
        cs = np.cumsum(eq, axis=1)
        kk = np.minimum(nq, G["ln"][:n_el])
        ok = kk > 0
        st[ok] = cs[np.flatnonzero(ok), kk[ok] - 1] / kk[ok]
    sc = 0.75 * np.exp(-d) + 0.25 * st
    o = np.argsort(-sc, kind="stable")[:30]
    o = o[sc[o] >= 0.55]
    return o, sc[o]

G = {}
if __name__ == "__main__":
    t0 = time.time()
    m1, b = get_bars()
    ts = b.index.values.astype("datetime64[ns]"); C = b.c.values; n = len(b)
    lib_e = np.arange(W - 1, n - HMAX, 5)
    lib_end = ts[lib_e + HMAX] + DUR                     # close time of the last outcome bar
    assert (np.diff(lib_end) > np.timedelta64(0)).all()
    q_t = np.arange(W - 1, n, 4)
    q_t = q_t[(q_t >= W + HMAX) & (ts[q_t] >= np.datetime64("2022-07-01"))]
    month = ts[q_t].astype("datetime64[M]").astype("datetime64[ns]")
    win_first = ts[q_t - (W + HMAX) + 1]                 # open of the first bar of the query's last 60+24 bars
    cutoff = np.minimum(month, win_first)
    cut = np.searchsorted(lib_end, cutoff, "right")      # library rows with outcome closed <= cutoff
    ls, ln = structs(b, lib_e); qs, qn = structs(b, q_t)
    print("structures", time.time() - t0, flush=True)
    G.update(cut=cut, qz=zs(C, q_t), lzT=np.ascontiguousarray(zs(C, lib_e).T), ls=ls, ln=ln, qs=qs, qn=qn)
    # spot-check own DTW against the earlier app's function
    for k in (0, 500, 3000):
        d = dtw_all(G["qz"][k], G["lzT"][:, :5])
        for j in range(5):
            assert abs(d[j] - orig.dtw_distance(G["qz"][k], G["lzT"][:, j])) < 1e-12
    with Pool(4) as p:
        res = p.map(one_query, range(len(q_t)), chunksize=50)
    print("search", time.time() - t0, flush=True)
    pickle.dump(dict(ts=ts, bars=b, lib_e=lib_e, lib_end=lib_end, q_t=q_t, cut=cut, nb=[r[0] for r in res], sc=[r[1] for r in res]),
                open(f"indep_{PAIR}_H1_A.pkl", "wb"))
