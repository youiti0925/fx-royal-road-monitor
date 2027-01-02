"""Shared constants and paths. wave2 code is imported, never edited, and nothing is written outside imgfilter/."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.pop("PDCA_OPEN_CONFIRM", None)  # lock stays closed
HERE = Path(__file__).resolve().parent
os.environ["W2_CACHE"] = str(HERE / "cache")
W2 = HERE.parent / "wave2"
sys.path.insert(0, str(W2 / "code"))
IMG, KEY, ANS, OUT = (HERE / n for n in ("img", "key", "answers", "out"))
SEED_P1, SEED_P2, SEED_NAMES, SEED_BOOT = 2026122301, 2026122302, 2026122303, 2026122304
COLUMNS = ["image", "part", "cls", "origin", "family", "side", "gen_seed", "noise", "W", "at_planted_place", "pair",
           "tf", "level", "eid", "block", "first_part_i", "i_decision", "t_decision_utc", "stop", "target", "atr",
           "width", "quality", "parts", "k_agg", "n_bars_shown"]


def write_part(part, items):
    """items: list of (row, bars, event). Names are a seeded permutation within the part, written in name order."""
    import json

    import numpy as np
    import pandas as pd

    import render

    order = np.random.default_rng([SEED_NAMES, part]).permutation(len(items))
    IMG.mkdir(exist_ok=True)
    KEY.mkdir(exist_ok=True)
    for f in IMG.glob(f"p{part}_*.png"):
        f.unlink()
    rows = []
    for n, j in enumerate(order):
        row, b, e = items[j]
        name = f"p{part}_{n:03d}"
        first, dec = e.span()[0], row["i_decision"]
        left = max(0, first - int(np.clip(round(1.5 * e.width), 30, 300)))
        points = [(i - left, p) for i, p in sorted(e.parts.values())]
        # only the cut series reaches the drawing function: nothing after the decision bar
        k, shown = render.draw(b.cut(left, dec + 1), points, (e.neck_a + e.neck_b * left, e.neck_b), e.side,
                               IMG / f"{name}.png")
        row.update(image=name, part=part, family=e.family, side=e.side, level=e.level, first_part_i=first,
                   stop=e.stop, target=e.target, atr=e.atr, width=e.width, quality=e.quality, k_agg=k,
                   n_bars_shown=shown,
                   parts=json.dumps({kk: [int(v[0]), float(v[1])] for kk, v in e.parts.items()}))
        rows.append(row)
    pd.DataFrame(rows).reindex(columns=COLUMNS).to_csv(KEY / f"key_p{part}.csv", index=False)
    parts = [KEY / f"key_p{p}.csv" for p in (1, 2)]
    pd.concat([pd.read_csv(f) for f in parts if f.exists()]).to_csv(KEY / "key.csv", index=False)
    return pd.DataFrame(rows)
