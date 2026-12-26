"""Part 1: 100 synthetic B candidates with known answers (50 planted, 50 false). One process."""
import json

import common as C

import numpy as np

import bench_gen as G
import det_geo
from events import REVERSAL, same_place

NOISES = (0.5, 1.0, 1.5)
WS = (30, 60, 120)
CAP = 20000


def cells():
    out = []
    for fam in REVERSAL:
        for noise in NOISES:
            extra = noise == 1.0 and fam in ("double_top", "head_and_shoulders")
            out.append({"cls": "true", "origin": "pos", "family": fam, "noise": noise, "quota": 4 + extra})
    for kind in ("random_walk", "shuffled"):
        out.append({"cls": "false", "origin": kind, "family": None, "noise": None, "quota": 13})
    for n in range(24):
        out.append({"cls": "false", "origin": G.NEG_TYPES[n // 4], "family": REVERSAL[n % 4],
                    "noise": NOISES[n % 3], "quota": 1})
    return out


def attempt(cell, seed):
    W = None
    if cell["origin"] in ("random_walk", "shuffled"):
        b, key = G.make_control(seed, cell["origin"])
    else:
        W = int(np.random.default_rng([seed, 1]).choice(WS))
        neg = None if cell["origin"] == "pos" else cell["origin"]
        b, key = G.make(seed, cell["family"], W, cell["noise"], neg)
    evs = [e for e in det_geo.detect(b) if e.t_forming >= G.WARM and e.family in REVERSAL and e.t_broken is not None]

    def placed(e):
        return key is not None and e.family == key["family"] and same_place(e.family, e.parts, key["parts"],
                                                                            key["width"])
    if cell["origin"] == "pos":
        evs = [e for e in evs if placed(e)]
        if not evs:
            return None
        e = min(evs, key=lambda e: (e.t_forming, e.level))
    else:
        if not evs:
            return None
        e = evs[int(np.random.default_rng([seed, 2]).integers(len(evs)))]
    row = {"cls": cell["cls"], "origin": cell["origin"], "gen_seed": seed, "noise": cell["noise"], "W": W,
           "at_planted_place": int(placed(e)) if key is not None else None, "i_decision": int(e.t_broken)}
    return row, b, e


def main():
    cs = cells()
    have = [0] * len(cs)
    tried = [0] * len(cs)
    items = []
    k = 0
    turn = 0
    while len(items) < sum(c["quota"] for c in cs) and k < CAP:
        open_ = [i for i, c in enumerate(cs) if have[i] < c["quota"]]
        i = next((j for j in open_ if j >= turn), open_[0])  # round robin over unfilled cells
        turn = i + 1
        tried[i] += 1
        r = attempt(cs[i], C.SEED_P1 * 1000 + k)
        k += 1
        if r is not None:
            have[i] += 1
            items.append(r)
    log = {"series_tried": k, "cells": [dict(c, have=have[i], tried=tried[i]) for i, c in enumerate(cs)]}
    C.OUT.mkdir(exist_ok=True)
    (C.KEY).mkdir(exist_ok=True)
    (C.KEY / "part1_log.json").write_text(json.dumps(log, indent=1))
    d = C.write_part(1, items)
    print(len(d), "images;", k, "series tried")
    print(d.groupby(["cls", "origin"]).size().to_string())


if __name__ == "__main__":
    main()
