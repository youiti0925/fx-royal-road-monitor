import sys, pickle
sys.dont_write_bytecode = True
from pathlib import Path
from own import *
S = Path(sys.argv[1]); part = int(sys.argv[2])
D, vis = pickle.load(open(S / "vis.pkl", "rb"))
d = rows_for(vis, "E2", "s786").sort_values("time").reset_index(drop=True)
bad = []; n = 0
for r in d.iloc[part::2].itertuples():
    cut = int(np.searchsorted(D.t, np.datetime64(r.time, "ns")))
    C = Data(D.m.iloc[:cut])
    got = [v for v in detect(C, r.htf, r.s)]
    rows = [entry_row(v, x) for v in got if (x := pick(v, "E2"))]
    hit = [q for q in rows if q and q["time"] == r.time]
    n += 1
    if not hit or abs(hit[0]["stop"] - r.stop) > 1e-9 or abs(hit[0]["target"] - r.target) > 1e-9 or hit[0]["start"] != r.start:
        bad.append((str(r.time), r.htf, r.s))
    # once(): was any earlier same-side visit still blocking, using only truncated visit ends
    allr = pd.DataFrame([q for h in ("H4", "H1") for v in (got if h == r.htf else detect(C, h, r.s)) if (x := pick(v, "E2")) and (q := entry_row(v, x))])
    lo, hi = YEARS[int(r.year)]
    k = once(allr[(allr.time >= lo) & (allr.time < hi)].to_dict("records"))
    if not ((k.time == r.time) & (k.s == r.s)).any():
        bad.append(("dedup", str(r.time), r.htf, r.s))
print("part", part, "checked", n, "mismatch", len(bad), bad[:10], flush=True)
