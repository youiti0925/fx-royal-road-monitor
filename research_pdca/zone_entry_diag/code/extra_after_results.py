"""python -B extra_after_results.py : ADDED AFTER the results (not in PREREG), description only. EXPERIMENT."""
from zd import *
lab = Lab(); m = lab.m; d, h = [], []
for u in lab.group("E2a zone"):
    s = u["sig"]; sg = s["side"]; w = u["wave"]
    a0 = int(np.searchsorted(m["start"], w["s_time"])); e = a0 + int(np.argmax(m["h" if sg > 0 else "l"][a0:s["i2"]] * sg))
    low = m["l" if sg > 0 else "h"][e + 1:s["i"] + 1]
    d.append(float(((w["E"] - low) * sg).max()) / w["size"] * 100); h.append((m["start"][s["i"]] - m["start"][e]) / np.timedelta64(1, "h"))
d, h = np.array(d), np.array(h)
print("deepest since wave end %: median", round(float(np.median(d)), 1), "max", round(float(d.max()), 1), "> 61.8:", int((d > 61.8 + 1e-9).sum()), "> 78.6:", int((d > 78.6).sum()), "of", len(d))
print("hours since wave end: median", round(float(np.median(h))), "quartiles", np.percentile(h, [25, 75]).round())
