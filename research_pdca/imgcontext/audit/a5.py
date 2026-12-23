"""Auditor step 5 (no outcome): time overlap with the previous 120 and among the new items; PNG metadata; name vs outcome-free fields."""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; H = HERE.parent
sys.path.append(str(H.parent/"wave2"/"code"))
import numpy as np, pandas as pd
from PIL import Image
import w2data
key = pd.read_csv(H/"key/key.csv"); o = key[key.is_dup == 0].copy()
old = pd.read_csv(H.parent/"imgfilter/key/key_p2.csv"); old = old[old.part == 2] if "part" in old and (old.part == 2).any() else old.dropna(subset=["pair"])
print("old rows", len(old))
T = {}
def span(r):
    k = (r.pair, r.tf)
    if k not in T:
        T[k] = pickle.loads((H.parent/"wave2/out/cache"/f"ev_{r.pair}_{r.tf}_TEST.pkl").read_bytes())[0].t
    return int(T[k][int(r.first_part_i)]), int(pd.Timestamp(r.t_decision_utc).timestamp())
o[["s", "z"]] = [span(r) for r in o.itertuples()]; old[["s", "z"]] = [span(r) for r in old.itertuples()]
n_old = sum(any(q.s <= r.z and r.s <= q.z for q in old[old.pair == r.pair].itertuples()) for r in o.itertuples())
print("new items whose pattern span overlaps one of the old 120 (same pair):", n_old)
n_self = sum(any(q.image != r.image and q.s <= r.z and r.s <= q.z for q in o[o.pair == r.pair].itertuples()) for r in o.itertuples())
print("new items overlapping another new item (same pair):", n_self)
bad = 0
for p in sorted((H/"img").glob("c*.png")):
    im = Image.open(p); bad += bool(im.info) or im.size != (1800, 800)
print("png with metadata or wrong size:", bad)
num = o.image.str[1:].astype(int)
from scipy.stats import spearmanr
for c in ("time_block", "side", "quality", "twin_a", "width"):
    print("name order vs", c, round(spearmanr(num, o[c])[0], 3))
print("pair x reader_block spread\n", pd.crosstab(o.pair, num // 80).to_string())
