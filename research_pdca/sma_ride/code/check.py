"""python -B check.py : plain-loop recount of every unfiltered and +box row (own.load, own.bars, own loop) against tables/rows.csv; month summary."""
from ride import *
W = World(); R = pd.read_csv(HERE / "tables/rows.csv"); bad = 0
h4 = W.B["H4"]; spans = [(h4["end"][x["start"]], np.datetime64("2100-01-01") if x["end"] is None else h4["end"][x["end"]]) for x in W.boxes]
for tf in FRAMES:
    b = W.B[tf]; c = list(b["c"]); end = b["end"]
    at = np.searchsorted(W.t, end)
    for name in ("A", "B", "C", "A+box", "B+box", "C+box"):
        want, st, prev75 = [], 0, None
        for k in range(len(c)):
            s20 = sum(c[k-19:k+1]) / 20 if k >= 19 else None
            s75 = sum(c[k-74:k+1]) / 75 if k >= 74 else None
            d = 0 if s20 is None else (s20 - s75 if name[0] == "B" and s75 else 0) if name[0] == "B" else c[k] - s20
            if d > 1e-9: st = 1
            elif d < -1e-9: st = -1
            w = st
            if name[0] == "C" and not (s75 and prev75 and (s75 - prev75) * st > 1e-12): w = 0
            if "box" in name and any(p <= end[k] < q for p, q in spans): w = 0
            prev75 = s75; want.append(w)
        for y, (a, z) in YEARS.items():
            lo, hi = np.searchsorted(W.t, a), np.searchsorted(W.t, z)
            pos, px, pnl, n = 0, 0.0, 0.0, 0
            events = {}
            for k in range(75, len(c)):
                i = at[k]
                if i < lo: events[lo] = want[k]
                elif i < hi: events[i] = want[k]
            for i, w in sorted(events.items()):
                if w == pos: continue
                if pos: pnl += pos * ((W.bo[i] if pos > 0 else W.ao[i]) - px) / PIP - EXTRA; n += 1
                pos = w
                if pos: px = W.ao[i] if pos > 0 else W.bo[i]
            if pos: pnl += pos * ((W.bc[hi-1] if pos > 0 else W.ac[hi-1]) - px) / PIP - EXTRA; n += 1
            r = R[(R.rule == name) & (R.frame == tf) & (R.year == y)].iloc[0]
            ok = n == r.rides and abs(pnl - r.pips) <= 1.0
            bad += not ok
            if not ok: print("DIFF", name, tf, y, n, r.rides, round(pnl), r.pips)
print("mismatch cells:", bad, "of", len(R))
m = pd.read_csv(HERE / "tables/months.csv")
g = m.groupby(["rule", "frame"]).pips.agg(plus=lambda x: (x > 0).sum(), months="size", best="max", worst="min")
print(g.to_string())
