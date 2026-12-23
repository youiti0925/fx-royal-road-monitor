"""Test (d): real-data measurement. usage: python trade.py TRAIN|TEST|LATE"""
import hashlib
import json
import os
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

import det_geo
import det_pip
import ensemble
import old_port
import skeleton
import w2data
from events import FAMILIES, REVERSAL, dedupe
from trade_util import old_retest
import sim
import xlib

TFS = ("H1", "M15", "H4")
DETS = ("A82", "A70", "B", "C", "E")
TARGETS = ("wave", "R1.0", "R1.5")
N_PLACEBO = 5
CACHE = Path(os.environ.get("W2_CACHE", w2data.OUT / "cache"))
PRIMARY = {"det": "E", "tf": "H1", "level": "1", "entry": "E2", "fam": "reversal4", "target": "wave"}


def events_for(pair, tf, period):
    """All events of all detectors on bars up to the end of the period (causal; no P&L)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"ev_{pair}_{tf}_{period}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    m1 = w2data.load_m1(pair)
    m1 = m1[m1.index < w2data.SPLITS[period][1]]
    b = w2data.bars(pair, tf, m1=m1)
    ws = skeleton.compute(b)
    geo, near, loose = det_geo.detect(b, ws, extras=True)
    pip = det_pip.detect(b, ws.atr_w)
    a = old_port.detect(b, retest=True)
    ev = {"A82": a[0.82], "A70": a[0.70], "B": geo, "C": pip, "E": ensemble.combine(geo, pip), "NEAR": near,
          "LOOSE": loose}
    res = (b, np.asarray(ws.atr_w), ev)
    f.write_bytes(pickle.dumps(res))
    return res


def signals_of(pair, tf, det, evs, b, lo, hi):
    """One row per (event, entry) with signal time inside [lo, hi)."""
    sec = w2data.TF_SEC[tf]
    out = []
    for k, e in enumerate(evs):
        if e.family not in FAMILIES or not e.side:
            continue
        for entry, i in (("E1", e.t_broken), ("E2", e.t_retest)):
            if i is None or not np.isfinite(e.stop) or not np.isfinite(e.target):
                continue
            close_t = int(b.t[i]) + sec
            if not lo <= close_t < hi:
                continue
            out.append({"pair": pair, "tf": tf, "det": det, "eid": k, "entry_kind": entry, "family": e.family,
                        "level": e.level, "i_sig": i, "close_t": close_t, "side": e.side, "stop": float(e.stop),
                        "target": float(e.target), "atr": e.atr, "width": e.width, "quality": e.quality,
                        "deadline_s": 3 * e.width * sec})
    return out


def placebos(rng, rows, b, atr, busy, lo, hi, tf):
    """P1 (5 time-shifted copies) and P3 (mirrored side) of each signal."""
    sec = w2data.TF_SEC[tf]
    close_t = b.t + sec
    how = (b.t // 3600 + 3 * 24) % 168  # hour of week, Monday 0
    wd, hr = how // 24, how % 24
    cum = np.r_[0, np.cumsum(busy)]
    n = len(b)
    out, short = [], 0
    for r in rows:
        i, s, w = r["i_sig"], r["side"], int(r["width"])
        d_stop = s * (b.c[i] - r["stop"]) / r["atr"]
        d_tg = s * (r["target"] - b.c[i]) / r["atr"]
        a = int(np.searchsorted(close_t, max(lo, close_t[i] - 28 * 86400)))
        z = int(np.searchsorted(close_t, min(hi, close_t[i] + 28 * 86400)))
        cand = np.arange(a, z)
        cand = cand[(wd[cand] == wd[i]) & (np.abs(hr[cand] - hr[i]) <= 1) & (atr[cand] > 0)]
        free = (cum[np.minimum(n, cand + w + 1)] - cum[np.maximum(0, cand - w)]) == 0
        cand = cand[free]
        if len(cand) > N_PLACEBO:
            cand = rng.choice(cand, N_PLACEBO, replace=False)
        short += len(cand) < N_PLACEBO
        base = {k: r[k] for k in ("pair", "tf", "det", "eid", "entry_kind", "family", "level", "width", "quality",
                                  "deadline_s")}
        for j in cand.tolist():
            out.append(dict(base, group="P1", i_sig=j, close_t=int(close_t[j]), side=s,
                            stop=b.c[j] - s * d_stop * atr[j], target=b.c[j] + s * d_tg * atr[j], atr=atr[j]))
        out.append(dict(base, group="P3", i_sig=i, close_t=r["close_t"], side=-s,
                        stop=b.c[i] + s * d_stop * r["atr"], target=b.c[i] - s * d_tg * r["atr"], atr=r["atr"]))
    return out, short


def simulate_rows(mkt, rows):
    if not rows:
        return pd.DataFrame()
    frames = []
    for target in TARGETS:
        sigs = []
        for r in rows:
            sc = pd.Timestamp(r["close_t"], unit="s")
            s = {"signal_close": sc, "side": r["side"], "stop": r["stop"],
                 "deadline": sc + pd.Timedelta(seconds=r["deadline_s"]),
                 "meta": {k: r[k] for k in ("pair", "tf", "det", "group", "eid", "entry_kind", "family", "level",
                                             "width", "quality")}}
            if target == "wave":
                s.update(target=r["target"], min_rr=1.0)
            else:
                s["target_r"] = float(target[1:])
            sigs.append(s)
        tr, _ = sim.simulate(mkt, sigs, sim.COST_PIPS)
        if len(tr):
            tr["target_kind"] = target
            frames.append(tr)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def one_pair(args):
    pair, period = args
    t0 = time.time()
    lo, hi = (int(x.timestamp()) for x in (w2data.SPLITS[period][0], min(w2data.SPLITS[period][1],
                                                                          pd.Timestamp("2040-01-01"))))
    xlib.use_pair(pair)
    m1 = w2data.load_m1(pair)
    m1 = m1[m1.index < w2data.SPLITS[period][1]]
    mkt = sim.Market(m1)
    frames, info = [], {}
    for tf in TFS:
        b, atr, ev = events_for(pair, tf, period)
        xlib.use_pair(pair)
        busy = np.zeros(len(b), int)
        for d in ("B", "C", "E"):
            for e in ev[d]:
                busy[e.t_forming] = 1
                if e.t_broken is not None:
                    busy[e.t_broken] = 1
        for det in DETS + ("LOOSE",):
            rows = signals_of(pair, tf, det, ev[det], b, lo, hi)
            for r in rows:
                r["group"] = "real" if det != "LOOSE" else "P2"
            if det != "LOOSE":
                rng = np.random.default_rng([w2data.SEED, w2data.PAIRS.index(pair), TFS.index(tf), DETS.index(det)])
                pl, short = placebos(rng, rows, b, atr, busy, lo, hi, tf)
                info[f"{tf}_{det}"] = {"signals": len(rows), "p1_short": short}
                rows = rows + pl
            tr = simulate_rows(mkt, rows)
            if len(tr):
                frames.append(tr)
    print(pair, period, "done", round(time.time() - t0), "s", flush=True)
    d = pd.concat(frames, ignore_index=True)
    return d, info


def longest_loss(r):
    best = run = 0
    for x in r:
        run = run + 1 if x <= 0 else 0
        best = max(best, run)
    return best


def block_boot(real, rw, plc, pw, rng, n=10000):
    """95% interval of mean(real) - mean(placebo), resampling ISO weeks."""
    weeks, inv = np.unique(np.r_[rw, pw], return_inverse=True)
    k = len(weeks)
    if k < 5 or not len(real) or not len(plc):
        return np.nan, np.nan
    a, c = inv[:len(rw)], inv[len(rw):]
    s1, n1 = np.bincount(a, real, k), np.bincount(a, minlength=k).astype(float)
    s2, n2 = np.bincount(c, plc, k), np.bincount(c, minlength=k).astype(float)
    ix = rng.integers(0, k, (n, k))
    with np.errstate(invalid="ignore", divide="ignore"):
        d = s1[ix].sum(1) / n1[ix].sum(1) - s2[ix].sum(1) / n2[ix].sum(1)
    d = d[np.isfinite(d)]
    return tuple(np.percentile(d, [2.5, 97.5]))


def stats(g, target, p1, p2, p3, rng, boot=True):
    r = g.R.values
    n = len(r)
    w, l = r[r > 0], r[r <= 0]
    if target == "wave":
        aw, al = (w.mean() if len(w) else 0), (-l.mean() if len(l) else 0)
        be = al / (aw + al) if aw + al else np.nan
    else:
        be = 1 / (1 + float(target[1:]))
    out = {"n": n, "win": float(np.mean(r > 0)), "breakeven": be, "mean_R": float(r.mean()), "total_R": float(r.sum()),
           "PF": float(w.sum() / -l.sum()) if l.sum() < 0 else np.inf, "max_losing_run": longest_loss(r),
           "P1_n": len(p1), "P1_mean_R": float(p1.R.mean()) if len(p1) else np.nan}
    out["real_minus_P1"] = out["mean_R"] - out["P1_mean_R"]
    lo, hi = block_boot(r, g.week.values, p1.R.values, p1.week.values, rng) if boot else (np.nan, np.nan)
    out["ci_lo"], out["ci_hi"] = lo, hi
    out["P2_mean_R"] = float(p2.R.mean()) if len(p2) else np.nan
    out["P3_mean_R"] = float(p3.R.mean()) if len(p3) else np.nan
    return out


def aggregate(tr, period):
    iso = tr.signal_close.dt.isocalendar()
    tr["week"] = (iso.year * 100 + iso.week).astype(int)
    rng = np.random.default_rng([w2data.SEED, 99])
    rows = []
    for (tf, det, entry, target), g in tr[tr.det != "LOOSE"].groupby(["tf", "det", "entry_kind", "target_kind"]):
        loose = tr[(tr.det == "LOOSE") & (tr.tf == tf) & (tr.entry_kind == entry) & (tr.target_kind == target)]
        levels = ["all"] + [str(x) for x in sorted(g.level.unique())]
        for lv in levels:
            gl = g if lv == "all" else g[g.level == int(lv)]
            lo_ = loose if lv == "all" or det not in ("B", "E") else loose[loose.level == int(lv)]
            for fam in ["all7", "reversal4"] + FAMILIES:
                gf = gl if fam == "all7" else gl[gl.family.isin(REVERSAL if fam == "reversal4" else [fam])]
                if not len(gf):
                    continue
                for pair in ["ALL"] + (w2data.PAIRS if fam in ("all7", "reversal4") else []):
                    q = gf if pair == "ALL" else gf[gf.pair == pair]
                    lp = lo_ if pair == "ALL" else lo_[lo_.pair == pair]
                    real = q[q.group == "real"].sort_values(["entry_time", "pair"])
                    key = ["pair", "signal_close", "side"]
                    real = real.drop_duplicates(key)  # same entry from several levels / scales counts once
                    if not len(real):
                        continue
                    ids = set(zip(real.pair, real.eid))
                    pl = q[q.group != "real"]
                    pl = pl[[x in ids for x in zip(pl.pair, pl.eid)]]
                    p2 = lp[lp.family.isin(set(real.family))]
                    boot = fam in ("all7", "reversal4") or pair == "ALL"
                    rows.append({"period": period, "tf": tf, "det": det, "level": lv, "entry": entry,
                                 "target": target, "fam": fam, "pair": pair,
                                 **stats(real, target, pl[pl.group == "P1"], p2, pl[pl.group == "P3"], rng, boot)})
    return pd.DataFrame(rows)


MEASURE = ("w2data.py", "skeleton.py", "events.py", "old_port.py", "templates_old.py", "cwave.py", "cwave.c",
           "det_geo.py", "det_pip.py", "templates_pip.py", "ensemble.py", "trade.py", "trade_util.py")


def code_hashes():
    here = Path(__file__).parent
    return {n: hashlib.sha256((here / n).read_bytes()).hexdigest() for n in MEASURE}


def freeze():
    f = w2data.OUT / "FREEZE.json"
    tab = pd.read_csv(w2data.OUT / "real_TRAIN.csv")
    n_cfg = len(tab[["tf", "det", "level", "entry", "target", "fam"]].drop_duplicates())
    obj = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "parameters": {"det_geo": det_geo.PARAMS, "pip": {"windows": det_pip.WINDOWS, "min_score": det_pip.MIN_SCORE,
                                                             "snap": det_pip.SNAP},
                          "old": {"scales": old_port.SCALES, "thresholds": [0.70, 0.82]},
                          "cost_pips": sim.COST_PIPS, "placebo_n": N_PLACEBO, "seed": w2data.SEED,
                          "splits": {k: [str(a), str(b)] for k, (a, b) in w2data.SPLITS.items()}},
           "thresholds_source": "design defaults; owner labels not yet available; no threshold chosen from P&L",
           "primary_hypothesis": PRIMARY, "configurations_tried": int(n_cfg), "code_sha256": code_hashes()}
    f.write_text(json.dumps(obj, indent=1, default=list))


def main(period):
    if period != "TRAIN" and not (w2data.OUT / "FREEZE.json").exists():
        raise SystemExit("FREEZE.json is required")
    if period == "LATE" and os.environ.get("PDCA_OPEN_CONFIRM") != "1":
        raise SystemExit("LATE needs PDCA_OPEN_CONFIRM=1")
    if period != "TRAIN":
        frozen = json.loads((w2data.OUT / "FREEZE.json").read_text())["code_sha256"]
        changed = [k for k, v in code_hashes().items() if frozen.get(k) != v]
        if changed:
            raise SystemExit(f"code changed after freeze: {changed}")
        if (w2data.OUT / f"real_{period}.csv").exists():
            raise SystemExit(f"{period} already run once")
    t0 = time.time()
    with Pool(4) as p:
        res = p.map(one_pair, [(x, period) for x in w2data.PAIRS], chunksize=1)
    tr = pd.concat([r[0] for r in res], ignore_index=True)
    info = {x: r[1] for x, r in zip(w2data.PAIRS, res)}
    tab = aggregate(tr, period)
    tab.round(4).to_csv(w2data.OUT / f"real_{period}.csv", index=False)
    (w2data.OUT / f"real_{period}_info.json").write_text(json.dumps(info, indent=1))
    CACHE.mkdir(parents=True, exist_ok=True)
    tr.to_pickle(CACHE / f"trades_{period}.pkl")
    tr[(tr.det == "E") & (tr.group == "real")].to_csv(w2data.OUT / f"trades_E_{period}.csv", index=False)
    if period == "TRAIN":
        freeze()
    q = tab[(tab.tf == "H1") & (tab.entry.isin(["E1", "E2"])) & (tab.level == "all") & (tab.fam == "reversal4")
            & (tab.target == "wave") & (tab.pair == "ALL")]
    print(q.round(3).to_string(index=False))
    print(f"{period}: {time.time() - t0:.0f}s, trades {len(tr)}")


if __name__ == "__main__":
    main(sys.argv[1])
