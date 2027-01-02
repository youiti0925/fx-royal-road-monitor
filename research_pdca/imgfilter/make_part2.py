"""Part 2: 120 real B retest candidates. No simulation; nothing after the decision bar is used. One process.

Events come from the TEST-period pickles of wave2 (read only). The TEST run starts in 2022 and detection is causal,
so it also holds the 2022-23 events."""
import json
import pickle

import common as C

import numpy as np
import pandas as pd

import w2data
from events import REVERSAL, dedupe

TFS = ("H1", "M15", "H4")
EDGES = [pd.Timestamp(x) for x in ("2022-01-01", "2022-08-01", "2023-03-01", "2023-10-01", "2024-05-01",
                                   "2024-12-01", "2025-07-01")]
PER_CELL = 4


def population():
    bars, pop, info = {}, [], {}
    end = int(EDGES[-1].timestamp())
    edges = [int(x.timestamp()) for x in EDGES]
    for pair in w2data.PAIRS:
        for tf in TFS:
            b, _, ev = pickle.loads((C.W2 / "out" / "cache" / f"ev_{pair}_{tf}_TEST.pkl").read_bytes())
            sec = w2data.TF_SEC[tf]
            assert b.t[0] < int(pd.Timestamp("2022-02-01").timestamp()) and b.t[-1] < end
            bars[pair, tf] = b
            rev = [e for e in ev["B"] if e.family in REVERSAL]

            def ok(e):
                return (e.t_retest is not None and np.isfinite(e.stop) and np.isfinite(e.target)
                        and edges[0] <= int(b.t[e.t_retest]) + sec < end)
            kept = [(k, e) for k, e in enumerate(dedupe(rev)) if ok(e)]
            info[f"{pair}_{tf}"] = {"before_dedupe": sum(map(ok, rev)), "after_dedupe": len(kept)}
            for eid, e in kept:
                close = int(b.t[e.t_retest]) + sec
                pop.append({"pair": pair, "tf": tf, "eid": eid, "e": e, "close": close,
                            "start": int(b.t[e.span()[0]]), "block": int(np.searchsorted(edges, close, "right")) - 1})
    return bars, pop, info


def sample(pop):
    chosen, spans, log = [], {p: [] for p in w2data.PAIRS}, []

    def take(c):
        if any(c["start"] <= z and a <= c["close"] for a, z in spans[c["pair"]]):
            return False
        spans[c["pair"]].append((c["start"], c["close"]))
        chosen.append(c)
        return True

    for block in range(6):
        queues, short = [], 0
        for pi, pair in enumerate(w2data.PAIRS):
            cand = sorted((c for c in pop if c["block"] == block and c["pair"] == pair),
                          key=lambda c: (c["close"], TFS.index(c["tf"]), c["eid"]))
            order = np.random.default_rng([C.SEED_P2, block, pi]).permutation(len(cand))
            q = iter([cand[j] for j in order])
            got = 0
            for c in q:
                got += take(c)
                if got == PER_CELL:
                    break
            queues.append(q)
            short += PER_CELL - got
            if got < PER_CELL:
                log.append({"block": block, "pair": pair, "got": got})
        while short and queues:  # fill from the block's other pairs, one each in turn
            for q in list(queues):
                if not short:
                    break
                c = next(q, None)
                while c is not None and not take(c):
                    c = next(q, None)
                if c is None:
                    queues.remove(q)
                else:
                    short -= 1
    return chosen, log


def main():
    bars, pop, info = population()
    chosen, short = sample(pop)
    items = []
    for c in chosen:
        e = c["e"]
        row = {"origin": "real", "pair": c["pair"], "tf": c["tf"], "eid": c["eid"], "block": c["block"],
               "i_decision": int(e.t_retest),
               "t_decision_utc": str(pd.Timestamp(c["close"], unit="s"))}
        items.append((row, bars[c["pair"], c["tf"]], e))
    C.KEY.mkdir(exist_ok=True)
    (C.KEY / "part2_log.json").write_text(json.dumps({"population": info, "short_cells": short}, indent=1))
    d = C.write_part(2, items)
    print(len(d), "images; population", sum(v["before_dedupe"] for v in info.values()), "->", len(pop),
          "; short cells", short)
    for col in ("block", "pair", "tf"):
        print(d[col].value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
