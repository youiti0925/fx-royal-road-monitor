"""Cut test: rebuild with bars only up to a cut; earlier values must be identical. No outcomes."""
from features import *

for wtf, rtf, frac in (("H4", "M15", .6), ("H1", "M5", .5)):
    wb, rb = B[wtf], B[rtf]
    full = detect(wb, rb, ST[wtf][0])
    n = int(len(rb["c"]) * frac); cut = rb["end"][n-1]
    wc = {k: v[wb["end"] <= cut] for k, v in wb.items()}; rc = {k: v[:n] for k, v in rb.items()}
    key = lambda p: (p["r"], p["d"], p["mirror"], p["out"], p["entry"])
    a = {key(p) for p in full if p.get("end", 10**9) < n}
    z = {key(p) for p in detect(wc, rc, wave_states(wc, "V2")[0]) if p.get("end", 10**9) < n}
    v3 = lambda b: [x["dir"] for x in wave_states(b, "V3")[0]]
    print(wtf, frac, "scene differences:", len(a ^ z), "of", len(a), "| turn differences:", sum(x != y for x, y in zip(TURN[wtf], turns(wc))),
          "| V3 differences:", sum(x != y for x, y in zip(v3(wb), v3(wc))))
