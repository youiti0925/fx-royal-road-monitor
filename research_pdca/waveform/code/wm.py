"""Port of the earlier app's waveform matching (src/fx/waveform_matcher.py, patterns.py swings) to numpy + a C kernel."""
import ctypes as ct
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "research_pdca" / "code" / "xpair"))
sys.path.insert(0, str(ROOT / "research_pdca" / "code"))
os.environ["PDCA_OPEN_CONFIRM"] = "1"   # permitted by the task: no rule is tuned on 2025-07..end
import xlib  # noqa: E402
from xlib import data, sim  # noqa: E402

PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
TFS = {"H1": dict(rule="1h", dur=np.timedelta64(60, "m"), hor=[6, 12, 24]),
       "M15": dict(rule="15min", dur=np.timedelta64(15, "m"), hor=[8, 16, 32])}
W, K, LIBSTEP, QSTEP, TOPK, KPRE, MIN_SCORE = 60, 110, 5, 4, 30, 100, 0.55
QSTART = np.datetime64("2022-07-01", "ns")
SEED = 20261223


def windows(x, ends):
    return np.lib.stride_tricks.sliding_window_view(x, W)[ends - W + 1]


def zscore(c):
    """normalize_window(method='z_score'), row-wise."""
    m, s = c.mean(1, keepdims=True), c.std(1, keepdims=True)
    return np.where(s > 0, (c - m) / np.where(s > 0, s, 1), 0.0)


def cosine_similarity(a, b):
    """(cos+1)/2; 0.5 if either vector is zero.  Ported; selection uses the DTW composite, the earlier app's default."""
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return 0.5 if na == 0 or nb == 0 else 0.5 * (float(np.clip(np.dot(a, b) / (na * nb), -1, 1)) + 1)


def correlation_similarity(a, b):
    """(Pearson r+1)/2; 0.5 if either is flat.  Identical to the cosine one on z-scored input."""
    if a.std() == 0 or b.std() == 0:
        return 0.5
    r = float(np.corrcoef(a, b)[0, 1])
    return 0.5 if np.isnan(r) else 0.5 * (r + 1)


def structures(h, lo, c, ends):
    """patterns.analyse(window).market_structure for every window, vectorised.  Returns right-aligned codes, counts."""
    n = len(ends)
    H, L, C = windows(h, ends), windows(lo, ends), windows(c, ends)
    tr = H - L
    tr[:, 1:] = np.maximum(tr[:, 1:], np.maximum(np.abs(H[:, 1:] - C[:, :-1]), np.abs(L[:, 1:] - C[:, :-1])))
    atr = tr.copy()
    for i in range(1, W):
        atr[:, i] = (13 / 14) * atr[:, i - 1] + (1 / 14) * tr[:, i]
    atr[:, :13] = 0.0
    codes = np.zeros((n, K), np.int8)
    cnt = np.zeros(n, np.int64)
    last_h, last_l = np.full(n, np.nan), np.full(n, np.nan)
    rows = np.arange(n)
    for i in range(3, W - 3):
        wh, wl = H[:, i - 3:i + 4].max(1), L[:, i - 3:i + 4].min(1)
        th = np.maximum(0.3 * atr[:, i], 1e-9)
        for is_h in (True, False):
            if is_h:
                m = (H[:, i] == wh) & (H[:, i] - wl >= th)
                p, last, up, dn = H[:, i], last_h, 1, 3   # HH=1 LH=3
            else:
                m = (L[:, i] == wl) & (wh - L[:, i] >= th)
                p, last, up, dn = L[:, i], last_l, 2, 4   # HL=2 LL=4
            app = m & ~np.isnan(last)
            codes[rows[app], cnt[app]] = np.where(p[app] > last[app], up, dn)
            cnt[app] += 1
            last[m] = p[m]
    assert cnt.max() <= K
    right = np.zeros((n, K), np.int8)
    for k in np.unique(cnt):
        if k:
            sel = cnt == k
            right[sel, K - k:] = codes[sel, :k]
    return right, cnt.astype(np.int32)


def atr14(h, lo, c):
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - lo, np.maximum(np.abs(h - pc), np.abs(lo - pc)))
    return pd.Series(tr).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy()


def load_market(pair):
    xlib.use_pair(pair)
    return sim.Market()


def bars(mkt, tf):
    b = data.resample(mkt.m1, TFS[tf]["rule"])
    d = {"ts": b.index.values.astype("datetime64[ns]"), "h": b.bh.values, "l": b.bl.values, "c": b.bc.values}
    d["atr"] = atr14(d["h"], d["l"], d["c"])
    return d


def f32(z):
    out = np.zeros((len(z), 64), np.float32)
    out[:, :W] = z
    return out


_lib = None


def kernel():
    global _lib
    if _lib is None:
        so = OUT / "wm_core.so"
        subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(HERE / "wm_core.c"),
                        "-o", str(so), "-lm"], check=True)
        _lib = ct.CDLL(str(so))
        _lib.wm_dtw.restype = ct.c_double
    return _lib


def ptr(a, t):
    assert a.flags.c_contiguous and a.dtype == t
    return a.ctypes.data_as(ct.c_void_p)


def search(qz, qs, qn, cut, lz, ls, ln, kpre=KPRE):
    nq = len(qz)
    oi = np.empty((nq, TOPK), np.int32)
    os_ = np.empty((nq, TOPK))
    qz, lz = np.ascontiguousarray(qz), np.ascontiguousarray(lz)
    qf, lf = f32(qz), f32(lz)
    cut = np.ascontiguousarray(cut, np.int32)
    kernel().wm_search(ct.c_int(nq), ptr(qz, np.float64), ptr(qf, np.float32), ptr(qs, np.int8), ptr(qn, np.int32),
                       ptr(cut, np.int32), ptr(lz, np.float64), ptr(lf, np.float32), ptr(ls, np.int8),
                       ptr(ln, np.int32), ct.c_int(K), ct.c_int(kpre), ct.c_int(TOPK), ct.c_double(MIN_SCORE),
                       ptr(oi, np.int32), ptr(os_, np.float64))
    return oi, os_
