"""Test (a): run A(30/100/300), B, C, E on identical synthetic series and score them."""
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

import bench_gen as G
import detectors
import w2data
from events import FAMILIES, TOP_PARTS, dedupe, same_place

DETS = ("A82", "A70", "B", "C", "E", "A82shape")
BY_LEVEL = ("B0", "B1", "B2")


def score_one(job):
    group, fam, noise, W, seed = job
    bars, key = G.build(job)
    res = detectors.run_all(bars, a_scales=(30, 100, 300), a_start=G.WARM, c_start=G.WARM, a_shape=True)
    for lv in range(3):
        res[f"B{lv}"] = [e for e in res["B"] if e.level == lv]
    rows = []
    for det in DETS + BY_LEVEL:
        evs = [e for e in res[det] if e.t_forming >= G.WARM and e.family in FAMILIES]
        allfam = [e for e in res[det] if e.t_forming >= G.WARM]
        r = {"group": group, "fam": fam, "noise": noise, "W": W, "seed": seed, "det": det,
             "fired": int(bool(allfam)), "fired7": int(bool(evs))}
        if key is not None:
            ded = dedupe(evs)
            nother = len(dedupe([e for e in allfam if e.family not in FAMILIES])) if det.startswith("A") else 0
            hit = [e for e in ded if e.family == key["family"] and same_place(e.family, e.parts, key["parts"],
                                                                              key["width"])]
            r.update(n_ev=len(ded) + nother, n_tp=len(hit), hit=int(bool(hit)),
                     fam_any=int(any(e.family == key["family"] for e in ded)),
                     hit_broken=int(any(e.t_broken is not None for e in hit)))
            if hit and group == "pos":
                e = min(hit, key=lambda e: e.t_forming)
                errs = [abs(e.parts[n][0] - v[0]) for n, v in key["parts"].items() if n in e.parts]
                tops = [n for n in TOP_PARTS[e.family] if n in e.parts and n in key["parts"]]
                last = max((key["parts"][n] for n in tops), key=lambda v: v[0])
                i = key["break"] if key["break"] is not None else last[0]
                neck = e.neck(i) if e.neck_a == e.neck_a else np.nan
                if e.upper is not None:  # unbroken triangle: nearer boundary line
                    vals = [a + b * i for a, b in (e.upper, e.lower)]
                    neck = min(vals, key=lambda v: abs(v - (key["neck"][0] + key["neck"][1] * i)))
                r.update(part_errs=";".join(map(str, errs)),
                         neck_err=abs(neck - (key["neck"][0] + key["neck"][1] * i)) / key["height"],
                         lag_bars=e.t_forming - last[0],
                         lag_h=abs(bars.c[e.t_forming] - last[1]) / key["height"],
                         break_lag=(e.t_broken - key["break"]) if e.t_broken is not None and key["break"] else np.nan)
        rows.append(r)
    return rows


def _rates(g):
    tp, n = g.n_tp.sum(), g.n_ev.sum()
    errs = [int(x) for s in g.part_errs.dropna() for x in str(s).split(";") if x != ""]
    return {"n": len(g), "recall": g.hit.mean(), "precision": tp / n if n else np.nan,
            "recall_broken": g.hit_broken.mean(), "family_anywhere": g.fam_any.mean(),
            "events_per_chart": n / len(g),
            "part_within2": np.mean(np.array(errs) <= 2) if errs else np.nan,
            "part_err_median": np.median(errs) if errs else np.nan,
            "neck_err_median_H": g.neck_err.median(), "lag_bars_median": g.lag_bars.median(),
            "lag_H_median": g.lag_h.median()}


def summarise(df):
    pos = df[df.group == "pos"]
    cells = pd.DataFrame([dict(det=d, noise=n, W=w, **_rates(g)) for (d, n, w), g in pos.groupby(["det", "noise", "W"])])
    byn = pd.DataFrame([dict(det=d, noise=n, **_rates(g)) for (d, n), g in pos.groupby(["det", "noise"])])
    byw = pd.DataFrame([dict(det=d, W=w, **_rates(g)) for (d, w), g in pos[pos.noise <= 1].groupby(["det", "W"])])
    byf = pd.DataFrame([dict(det=d, fam=f, **_rates(g)) for (d, f), g in pos[pos.noise <= 1].groupby(["det", "fam"])])
    neg = df[df.group.isin(G.NEG_TYPES)]
    negt = neg.groupby(["det", "group", "noise"])[["fired", "fired7", "hit"]].mean().reset_index()
    negall = neg.groupby(["det", "group"])[["fired", "fired7", "hit"]].mean().reset_index()
    ctl = df[df.group == "ctl"].groupby(["det", "fam"])[["fired", "fired7"]].mean().reset_index()
    out = w2data.OUT
    for name, t in (("cells", cells), ("by_noise", byn), ("by_width_lownoise", byw), ("by_family_lownoise", byf),
                    ("negatives_by_noise", negt), ("negatives", negall), ("controls", ctl)):
        t.round(4).to_csv(out / f"bench_{name}.csv", index=False)
    # pass / fail
    verdict = []
    for d in DETS + BY_LEVEL:
        p = pos[pos.det == d]
        lo, mid = _rates(p[p.noise <= 1]), _rates(p[p.noise == 1.5])
        lo150 = _rates(p[(p.noise <= 1) & (p.W <= 120)])
        nr = negall[negall.det == d].set_index("group").fired
        cr = ctl[ctl.det == d].set_index("fam").fired
        crit = {"recall_lo>=0.85": (lo["recall"], lo["recall"] >= .85),
                "precision_lo>=0.90": (lo["precision"], lo["precision"] >= .90),
                "recall_1.5>=0.70": (mid["recall"], mid["recall"] >= .70),
                "precision_1.5>=0.85": (mid["precision"], mid["precision"] >= .85),
                **{f"{k}_fire<=0.05": (float(nr[k]), nr[k] <= .05) for k in G.NEG_TYPES},
                "random_walk<=0.05": (float(cr["random_walk"]), cr["random_walk"] <= .05),
                "shuffled<=0.05": (float(cr["shuffled"]), cr["shuffled"] <= .05),
                "tops_within2>=0.90": (lo["part_within2"], lo["part_within2"] >= .90),
                "neck_err<=0.02H": (lo["neck_err_median_H"], lo["neck_err_median_H"] <= .02)}
        for k, (v, ok) in crit.items():
            verdict.append({"det": d, "criterion": k, "value": round(float(v), 4), "pass": bool(ok)})
        verdict.append({"det": d, "criterion": "(info) recall_lo W<=120", "value": round(float(lo150["recall"]), 4),
                        "pass": None})
    pd.DataFrame(verdict).to_csv(out / "bench_verdict.csv", index=False)


def main():
    t0 = time.time()
    jobs = G.jobs()
    if len(sys.argv) > 1 and sys.argv[1] == "--small":
        jobs = jobs[::97]
    G.shuffle_pool()
    rows = []
    with Pool(4) as p:
        for k, rr in enumerate(p.imap_unordered(score_one, jobs, chunksize=8), 1):
            rows += rr
            if k % 500 == 0:
                print(k, "series", round(time.time() - t0), "s", flush=True)
    df = pd.DataFrame(rows).sort_values(["seed", "det"])
    df.to_csv(w2data.OUT / "bench_series.csv.gz", index=False)
    summarise(df)
    print(f"bench: {len(jobs)} series in {time.time() - t0:.0f}s")
    v = pd.read_csv(w2data.OUT / "bench_verdict.csv")
    print(v.pivot(index="criterion", columns="det", values="value").to_string())


if __name__ == "__main__":
    main()
