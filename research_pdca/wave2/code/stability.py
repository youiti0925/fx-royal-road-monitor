"""Test (b) B1..B6 on real TRAIN H1 (five pairs) and B4 / offset on synthetic positives."""
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

import bench_gen as G
import det_geo
import det_pip
import ensemble
import old_port
import skeleton
import w2data
from events import FAMILIES, same_place
from trade_util import old_retest

TRAIN_END = 1704067200  # 2024-01-01
OFFSETS = (1, 3, 7, 20, 50)
N_CUT_GEO, N_CUT_PIP, N_CUT_A = 500, 50, 10
WARM = 500


def run(b, dets=("A82", "B", "C", "E"), ws=None):
    ws = ws or skeleton.compute(b)
    out = {}
    geo = det_geo.detect(b, ws)
    pip = det_pip.detect(b, ws.atr_w) if ("C" in dets or "E" in dets) else []
    out["B"], out["C"], out["E"] = geo, pip, ensemble.combine(geo, pip)
    if "A82" in dets:
        out["A82"] = [old_retest(e, b) for e in old_port.detect(b, thrs=(0.82,))[0.82] if e.family in FAMILIES]
    return out


def sig(e, t):
    f = lambda x: x if x is not None and x <= t else None
    br = f(e.t_broken)
    return (e.family, e.level, tuple(sorted((k, v[0], round(v[1], 6)) for k, v in e.parts.items())), e.t_forming, br,
            f(e.t_retest), f(e.t_invalid),
            (round(e.stop, 6), round(e.target, 6)) if br is not None else None)


def tsig(e, b):
    return (e.family, e.level, tuple(sorted((k, int(b.t[v[0]])) for k, v in e.parts.items())))


def time_parts(e, b):
    return {k: (int(b.t[v[0]]), v[1]) for k, v in e.parts.items()}


def match_time(e, b0, others, b1, tol_sec, neck_tol=None):
    """Is there an event in others (same family) whose parts fall within tol_sec (and neckline within 0.15 H)?"""
    p0 = time_parts(e, b0)
    keys = [k for k in p0 if k in ("T1", "T2", "LS", "H", "RS")]
    for o, p1 in others.get(e.family, ()):
        if e.upper is None:
            if any(k not in p1 or abs(p0[k][0] - p1[k][0]) > tol_sec for k in keys):
                continue
            if neck_tol is not None:
                i0 = e.t_broken if e.t_broken is not None else e.t_forming
                ts = b0.t[i0]
                i1 = min(int(np.searchsorted(b1.t, ts)), len(b1) - 1)
                if abs(e.neck(i0) - o.neck(i1)) > neck_tol * e.height:
                    continue
        else:
            n = sum(any(m[0] == k[0] and abs(v[0] - w[0]) <= tol_sec for m, w in p1.items()) for k, v in p0.items())
            if n < 4:
                continue
        return True
    return False


def index_by_family(evs, b):
    d = {}
    for e in evs:
        d.setdefault(e.family, []).append((e, time_parts(e, b)))
    return d


def iou(a, b):
    x, y = a.span(), b.span()
    inter = max(0, min(x[1], y[1]) - max(x[0], y[0]))
    union = max(x[1], y[1]) - min(x[0], y[0])
    return inter / union if union else 1.0


def contradictions(evs):
    """Pairs of opposite-side events of one level whose time spans overlap >= 50% (IoU)."""
    n = 0
    for lv in {e.level for e in evs}:
        g = sorted((e for e in evs if e.level == lv and e.side), key=lambda e: e.span())
        for i, a in enumerate(g):
            for c in g[i + 1:]:
                if c.span()[0] > a.span()[1]:
                    break
                n += a.side != c.side and iou(a, c) >= 0.5
    return int(n)


def renamed_share(evs):
    if not evs:
        return np.nan
    g = sorted(evs, key=lambda e: e.span())
    bad = set()
    for i, a in enumerate(g):
        for j in range(i + 1, len(g)):
            c = g[j]
            if c.span()[0] > a.span()[1]:
                break
            if a.family != c.family and iou(a, c) >= 0.5:
                bad |= {i, j}
    return len(bad) / len(g)


def one_pair(pair):
    t0 = time.time()
    m1 = w2data.load_m1(pair)
    m1 = m1[m1.index < "2024-01-01"]
    b = w2data.bars(pair, "H1", m1=m1)
    base = run(b)
    rows = []
    add = lambda test, det, value, n: rows.append(
        {"data": "real", "pair": pair, "test": test, "det": det, "value": value, "n": n})
    rng = np.random.default_rng(w2data.SEED + w2data.PAIRS.index(pair))
    # B1 prefix recomputation
    cuts = rng.choice(np.arange(1000, len(b) - 1), N_CUT_GEO, replace=False)
    ok = {d: [0, 0] for d in base}
    full_sorted = {d: sorted(base[d], key=lambda e: e.t_forming) for d in base}
    forming = {d: np.array([e.t_forming for e in full_sorted[d]]) for d in base}
    for k, t in enumerate(cuts):
        t = int(t)
        p = b.cut(0, t + 1)
        ws = skeleton.compute(p)
        pre = {"B": det_geo.detect(p, ws)}
        if k < N_CUT_PIP:
            pre["C"] = det_pip.detect(p, ws.atr_w)
            pre["E"] = ensemble.combine(pre["B"], pre["C"])
        if k < N_CUT_A:
            pre["A82"] = [old_retest(e, p) for e in old_port.detect(p, thrs=(0.82,))[0.82] if e.family in FAMILIES]
        for d, evs in pre.items():
            a = sorted(map(lambda e: repr(sig(e, t)), evs))
            f = sorted(repr(sig(e, t)) for e in full_sorted[d][:int(np.searchsorted(forming[d], t, "right"))])
            ok[d][0] += a == f
            ok[d][1] += 1
    for d, (x, n) in ok.items():
        add("B1_no_repaint", d, x / n, n)
    # B2 start offsets
    limit = int(b.t[WARM])
    ref = {d: {tsig(e, b) for e in base[d] if b.t[e.t_forming] >= limit} for d in base}
    jac = {d: [] for d in base}
    for k in OFFSETS:
        q = b.cut(k, len(b))
        res = run(q)
        for d in base:
            s = {tsig(e, q) for e in res[d] if q.t[e.t_forming] >= limit}
            u = len(s | ref[d])
            jac[d].append(len(s & ref[d]) / u if u else np.nan)
    for d in base:
        add("B2_start_offset_jaccard", d, float(np.nanmean(jac[d])), len(ref[d]))
    # B3 30-minute offset, B4 M30 / H2
    def later(evs):
        return [e for e in evs if b.t[e.t_forming] >= limit]
    b30 = w2data.bars(pair, "H1", offset="30min", m1=m1)
    r30 = run(b30)
    for d in base:
        idx = index_by_family(r30[d], b30)
        ev = later(base[d])
        add("B3_offset30", d, float(np.mean([match_time(e, b, idx, b30, 7200, 0.15) for e in ev])) if ev else np.nan,
            len(ev))
    alt = {}
    for tf in ("M30", "H2"):
        q = w2data.bars(pair, tf, m1=m1)
        alt[tf] = (q, run(q))
    for d in base:
        ev = [e for e in later(base[d]) if e.width >= 20]
        idx = {tf: index_by_family(r[d], q) for tf, (q, r) in alt.items()}
        hit = [any(match_time(e, b, idx[tf], alt[tf][0], max(7200, 0.05 * e.width * 3600)) for tf in alt)
               for e in ev]
        add("B4_M30_or_H2", d, float(np.mean(hit)) if hit else np.nan, len(ev))
    # B5, B6
    for d in base:
        add("B5_contradictions", d, contradictions(base[d]), len(base[d]))
        add("B6_other_family_same_place", d, renamed_share(base[d]), len(base[d]))
    # B6 old-app way: top family of the skeleton bar by bar
    hist = {}
    old_port.detect(b, thrs=(0.82,), stats=hist)
    for sc, h in hist.items():
        v = [x for x in h if x is not None]
        add(f"B6_A_top_changes_next_bar_w{sc}", "A",
            float(np.mean([a[2] != c[2] for a, c in zip(h, h[1:]) if a and c])), len(v))
        add(f"B6_A_top_changes_6bars_w{sc}", "A",
            float(np.mean([a[2] != c[2] for a, c in zip(h, h[6:]) if a and c])), len(v))
        add(f"A_share_bars_ge0.82_w{sc}", "A", float(np.mean([x[0] >= 0.82 for x in v])), len(v))
        add(f"A_median_score_w{sc}", "A", float(np.median([x[0] for x in v])), len(v))
        add(f"A_median_gap_1st_2nd_w{sc}", "A", float(np.median([x[0] - x[1] for x in v])), len(v))
    print(pair, "stability done", round(time.time() - t0), "s", flush=True)
    return rows


def synthetic():
    """Start offset and x2 aggregation (H2 equivalent) on noise<=1 positives: share of correct detections kept."""
    jobs = [j for j in G.jobs() if j[0] == "pos" and j[2] <= 1][::4]
    rows = []
    cnt = {(t, d): [0, 0] for t in ("B2", "B4") for d in ("B", "C", "E")}
    for job in jobs:
        b, key = G.build(job)
        base = run(b, dets=("B", "C", "E"))
        n = len(b) // 2 * 2
        agg = w2data.Bars(b.o[0:n:2], np.maximum(b.h[0:n:2], b.h[1:n:2]), np.minimum(b.l[0:n:2], b.l[1:n:2]),
                          b.c[1:n:2], b.t[0:n:2], "H2")
        variants = {"B2": (b.cut(7, len(b)), 7, 1), "B4": (agg, 0, 2)}
        res = {k: run(v[0], dets=("B", "C", "E")) for k, v in variants.items()}
        for d in ("B", "C", "E"):
            if not any(e.family == key["family"] and same_place(e.family, e.parts, key["parts"], key["width"])
                       for e in base[d]):
                continue
            for k, (q, off, step) in variants.items():
                parts = {n_: (v[0] / step - off, v[1]) for n_, v in key["parts"].items()}
                hit = any(e.family == key["family"] and same_place(e.family, e.parts, parts, key["width"] / step)
                          for e in res[k][d])
                cnt[k, d][0] += hit
                cnt[k, d][1] += 1
    for (t, d), (x, n) in cnt.items():
        rows.append({"data": "synthetic", "pair": "-", "det": d, "value": x / n if n else np.nan, "n": n,
                     "test": {"B2": "B2_start_offset_kept", "B4": "B4_x2_bars_kept"}[t]})
    return rows


def main():
    t0 = time.time()
    with Pool(4) as p:
        rows = [r for rr in p.map(one_pair, w2data.PAIRS, chunksize=1) for r in rr]
    rows += synthetic()
    df = pd.DataFrame(rows)
    df.round(4).to_csv(w2data.OUT / "stability_by_pair.csv", index=False)
    pooled = []
    for (data_, test, det), g in df.groupby(["data", "test", "det"]):
        w = g.n.clip(lower=0)
        val = g.value.sum() if test.startswith("B5") else float(np.average(g.value.fillna(0), weights=w)) \
            if w.sum() else np.nan
        pooled.append({"data": data_, "test": test, "det": det, "value": round(float(val), 4), "n": int(g.n.sum())})
    pooled = pd.DataFrame(pooled)

    def judge(r):
        th = {"B1_no_repaint": (">=", 1.0), "B2_start_offset_jaccard": (">=", .95), "B3_offset30": (">=", .80),
              "B4_M30_or_H2": (">=", .70), "B5_contradictions": ("<=", 0), "B6_other_family_same_place": ("<=", .05),
              "B4_x2_bars_kept": (">=", .85), "B2_start_offset_kept": (">=", .95)}.get(r.test)
        if th is None:
            return ""
        return "pass" if (r.value >= th[1] - 1e-12 if th[0] == ">=" else r.value <= th[1]) else "FAIL"
    pooled["verdict"] = pooled.apply(judge, axis=1)
    pooled.to_csv(w2data.OUT / "stability.csv", index=False)
    print(pooled.to_string(index=False))
    print(f"stability: {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
