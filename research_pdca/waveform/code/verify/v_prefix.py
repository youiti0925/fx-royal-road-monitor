"""Verifier: prefix test with the OPERATOR's functions. All data after T0 is deleted from the bars; library and queries are
rebuilt from the truncated bars only; every query before T0 must get exactly the stored neighbours / shares."""
import pickle, sys
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/waveform/code")
import wm
from wm import PAIRS, TFS, W
TF = "H1"; T0 = np.datetime64("2024-05-17T12:00", "ns")
res = pickle.load(open(wm.OUT / f"run_{TF}.pkl", "rb"))
dur, hor = TFS[TF]["dur"], TFS[TF]["hor"]; hmax = max(hor)
B, lib = {}, []
for p, pair in enumerate(PAIRS):
    full = res["bars"][pair]; keep = full["ts"] + dur <= T0
    b = {k: v[keep].copy() for k, v in full.items() if k != "atr"}
    b["atr"] = wm.atr14(b["h"], b["l"], b["c"])          # recomputed on truncated data
    B[pair] = b; n = len(b["c"])
    ends = np.arange(W - 1, n - hmax, wm.LIBSTEP); ends = ends[~np.isnan(b["atr"][ends])]
    s, cnt = wm.structures(b["h"], b["l"], b["c"], ends)
    lib.append(dict(pair=np.full(len(ends), p), e=ends, z=wm.zscore(wm.windows(b["c"], ends)), s=s, sn=cnt,
                    end=b["ts"][ends + hmax] + dur,
                    fa=np.stack([(b["c"][ends + h] - b["c"][ends]) / b["atr"][ends] for h in hor], 1)))
pooled = {k: np.concatenate([x[k] for x in lib]) for k in lib[0]}
o = np.argsort(pooled["end"], kind="stable"); pooled = {k: np.ascontiguousarray(v[o]) for k, v in pooled.items()}
for var in "AB":
    for p, pair in enumerate(PAIRS):
        b = B[pair]; st = res["q"][var, pair]; n = len(b["c"])
        sel = st["t"] < n
        t = st["t"][sel]
        s, cnt = wm.structures(b["h"], b["l"], b["c"], t)
        z = wm.zscore(wm.windows(b["c"], t))
        rows = np.flatnonzero(pooled["pair"] == p) if var == "A" else np.arange(len(pooled["e"]))
        L = {k: np.ascontiguousarray(v[rows]) for k, v in pooled.items()}
        month = b["ts"][t].astype("datetime64[M]").astype("datetime64[ns]")
        cut = np.searchsorted(L["end"], np.minimum(month, b["ts"][t - (W + hmax) + 1]), "right")
        oi, os_ = wm.search(z, s, cnt, cut, L["z"], L["s"], L["sn"])
        v = oi >= 0
        mine = np.where(v, L["pair"][np.where(v, oi, 0)] * 10**7 + L["e"][np.where(v, oi, 0)], -1)
        snb = st["nb"][sel]; sv = snb >= 0
        theirs = np.where(sv, res["lib_pair"][np.where(sv, snb, 0)] * 10**7 + res["lib_e"][np.where(sv, snb, 0)], -1)
        fa = np.where(v[:, :, None], L["fa"][oi], np.nan)
        up = (fa > 0).sum(1) / np.maximum(v.sum(1), 1)[:, None]
        # the last queries before T0 are the sensitive ones: report them separately
        last = t >= n - 200
        print(var, pair, "queries before T0:", len(t), "neighbour rows identical:", int((np.sort(mine, 1) == np.sort(theirs, 1)).all(1).sum()),
              "| last 200 bars:", int(last.sum()), "identical", int((np.sort(mine, 1) == np.sort(theirs, 1)).all(1)[last].sum()),
              "| up-share max diff", float(np.abs(up - st["up"][sel]).max()), "score max diff", float(np.nanmax(np.abs(os_ - st["score"][sel]))))
