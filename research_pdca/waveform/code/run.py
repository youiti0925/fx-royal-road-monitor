"""Stage 1: neighbour search (walk-forward, monthly) and per-bar trade outcomes.  Writes out/run_<TF>.pkl."""
import pickle
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

import wm
from wm import PAIRS, TFS, W, sim


def outcome_table(args):
    """R of a 1.5 ATR stop / 1.5 ATR target trade entered after EVERY bar, both sides, every horizon."""
    pair, tf = args
    mkt = wm.load_market(pair)
    b = wm.bars(mkt, tf)
    dur, hor, n = TFS[tf]["dur"], TFS[tf]["hor"], len(b["c"])
    pip = wm.xlib.pip_of(pair)
    R = np.full((len(hor), 2, n), np.nan)
    ex = np.zeros((len(hor), 2, n), "datetime64[ns]")
    for t in range(W - 1, n - 1):
        a = b["atr"][t]
        i, why = mkt.entry_index(pd.Timestamp(b["ts"][t] + dur))
        if why is not None or not a > 0:
            continue
        for hi, h in enumerate(hor):
            if t + h >= n:
                continue
            deadline = b["ts"][t + h] + dur
            if mkt.ts[i] >= deadline:
                continue
            for si, side in enumerate((1, -1)):
                entry = mkt.entry_price(i, side)
                risk = 1.5 * a
                k, px, _ = mkt.run(i, side, entry - side * risk, entry + side * risk, deadline)
                R[hi, si, t] = (side * (px - entry) / pip - sim.COST_PIPS) / (risk / pip)
                ex[hi, si, t] = mkt.ts[k]
    return pair, R, ex


def orb_bars(pair, tf, ts):
    """Index of the bar that closes at the ORB signal close, for each ORB trade of this pair."""
    d = pd.read_csv(wm.ROOT / "research_pdca" / "out" / "xpair" / f"trades_{pair}_ORB_original.csv",
                    parse_dates=["signal_close", "signal_bar", "entry_time"])
    close = d.signal_close.values.astype("datetime64[ns]")
    return d, np.searchsorted(ts, close) - 1


def main(tf):
    t0 = time.time()
    dur, hor = TFS[tf]["dur"], TFS[tf]["hor"]
    hmax = max(hor)
    B, lib, q = {}, [], {}
    for p, pair in enumerate(PAIRS):
        b = wm.bars(wm.load_market(pair), tf)
        B[pair] = b
        n = len(b["c"])
        ends = np.arange(W - 1, n - hmax, wm.LIBSTEP)          # same stride as the earlier app (step_bars=5)
        ends = ends[~np.isnan(b["atr"][ends])]
        s, cnt = wm.structures(b["h"], b["l"], b["c"], ends)
        lib.append(dict(pair=np.full(len(ends), p), e=ends, z=wm.zscore(wm.windows(b["c"], ends)), s=s, sn=cnt,
                        end=b["ts"][ends + hmax] + dur,
                        fa=np.stack([(b["c"][ends + h] - b["c"][ends]) / b["atr"][ends] for h in hor], 1),
                        fp=np.stack([100 * (b["c"][ends + h] - b["c"][ends]) / b["c"][ends] for h in hor], 1)))
        grid = np.arange(W - 1, n, wm.QSTEP)
        _, ob = orb_bars(pair, tf, b["ts"])
        ends = np.union1d(grid, ob)
        ends = ends[(ends >= W + hmax) & (b["ts"][ends] >= wm.QSTART)]
        s, cnt = wm.structures(b["h"], b["l"], b["c"], ends)
        q[pair] = dict(t=ends, grid=np.isin(ends, grid), z=wm.zscore(wm.windows(b["c"], ends)), s=s, sn=cnt)
    pooled = {k: np.concatenate([x[k] for x in lib]) for k in lib[0]}
    o = np.argsort(pooled["end"], kind="stable")
    pooled = {k: np.ascontiguousarray(v[o]) for k, v in pooled.items()}
    res = {"lib_pair": pooled["pair"], "lib_e": pooled["e"], "bars": B, "q": {}, "libsize": {}}
    rng = np.random.default_rng(wm.SEED)
    for var in "AB":
        for p, pair in enumerate(PAIRS):
            b, Q = B[pair], q[pair]
            rows = np.flatnonzero(pooled["pair"] == p) if var == "A" else np.arange(len(pooled["e"]))
            L = {k: np.ascontiguousarray(v[rows]) for k, v in pooled.items()}
            t = Q["t"]
            month = b["ts"][t].astype("datetime64[M]").astype("datetime64[ns]")
            cutoff = np.minimum(month, b["ts"][t - (W + hmax) + 1])
            cut = np.searchsorted(L["end"], cutoff, "right")
            assert (L["end"][cut[cut > 0] - 1] <= b["ts"][t[cut > 0]]).all()
            oi, os_ = wm.search(Q["z"], Q["s"], Q["sn"], cut, L["z"], L["s"], L["sn"])
            valid = oi >= 0
            nn = valid.sum(1)
            rnd = (rng.random((len(t), wm.TOPK)) * cut[:, None]).astype(np.int64)
            fa = np.where(valid[:, :, None], L["fa"][oi], np.nan)
            fp = np.where(valid[:, :, None], L["fp"][oi], np.nan)
            with np.errstate(invalid="ignore"):
                r = dict(t=t, grid=Q["grid"], n=nn, cut=cut,
                         nb=np.where(valid, rows[np.where(valid, oi, 0)], -1), score=os_,
                         up=(fa > 0).sum(1) / np.maximum(nn, 1)[:, None],
                         dn=(fa < 0).sum(1) / np.maximum(nn, 1)[:, None],
                         bull=(fp > 0.05).sum(1) / np.maximum(nn, 1)[:, None],
                         bear=(fp < -0.05).sum(1) / np.maximum(nn, 1)[:, None],
                         mfa=np.nansum(fa, 1) / np.maximum(nn, 1)[:, None],
                         avg=np.nansum(os_, 1) / np.maximum(nn, 1), top=os_[:, 0],
                         rup=(L["fa"][rnd] > 0).mean(1), rdn=(L["fa"][rnd] < 0).mean(1))
            # distinct episodes among the neighbours: same clock time within 60 bars counts once (any pair)
            st = np.sort(np.where(valid, L["end"][np.where(valid, oi, 0)], np.datetime64("2100-01-01", "ns")), axis=1)
            r["episodes"] = 1 + ((np.diff(st, axis=1) > W * dur) & (np.arange(1, wm.TOPK)[None, :] < nn[:, None])).sum(1)
            res["q"][var, pair] = r
            res["libsize"][var, pair] = (int(cut.min()), int(np.median(cut)), int(cut.max()))
            print(tf, var, pair, len(t), res["libsize"][var, pair], f"{time.time() - t0:.0f}s", flush=True)
    for pair in PAIRS:
        res["q"]["z", pair] = q[pair]["z"]
    res["t_search"] = time.time() - t0
    with Pool(4) as pool:
        res["trade"] = {p: (R, ex) for p, R, ex in pool.map(outcome_table, [(p, tf) for p in PAIRS])}
    res["t_total"] = time.time() - t0
    with open(wm.OUT / f"run_{tf}.pkl", "wb") as f:
        pickle.dump(res, f, protocol=4)
    print(tf, "done", res["t_total"])


if __name__ == "__main__":
    main(sys.argv[1])
