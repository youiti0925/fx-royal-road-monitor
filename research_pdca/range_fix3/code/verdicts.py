"""python -B verdicts.py : eye verdicts (typed after opening every sheet), coverage of the designer's 11 RANGE boxes,
and the sideways stretches seen by eye on the two strips. No trade outcomes."""
import e2
from e2 import *
TB = Path(__file__).resolve().parents[1] / "tables"
H4 = {1: ("range", "low long"), 2: ("range", "flat"), 3: ("range", "flat"), 4: ("range", "low long"), 5: ("unclear", "wide then tight"),
      6: ("unclear", "two levels"), 7: ("unclear", "spikes then shelf"), 8: ("unclear", "sagging"), 9: ("range", "low long"),
      10: ("not", "pullback"), 11: ("unclear", "two big swings"), 12: ("range", "flat"), 13: ("range", "low long")}
D = {1: ("unclear", "one dip in a pause")}
B = bars(); C = {tf: clock(B[tf]) for tf in ("H4", "D")}; rows = []
E2 = {tf: recognise(B[tf]) for tf in ("H4", "D")}
for tf, V in (("H4", H4), ("D", D)):
    assert len(E2[tf]) == len(V)
    for j, x in enumerate(E2[tf], 1):
        rows.append(dict(frame=tf, box=j, verdict=V[j][0], why=V[j][1], start=C[tf][span(x, len(B[tf]["c"]))[0]], known=C[tf][x["start"]]))
g = pd.DataFrame(rows); g.to_csv(TB / "verdicts.csv", index=False); print(g.groupby(["frame", "verdict"]).size())

b, t = B["H4"], C["H4"]; n = len(t)
def mask(bx, known=False):
    m = np.zeros(n, bool)
    for x in bx:
        a, z = span(x, n); m[x["start"] if known else a:z+1] = True
    return m
real = e2.leg_ended
e2.leg_ended = lambda *a: True; noleg = recognise(b); e2.leg_ended = real       # same recogniser without the start rule
E = recognise_E(b, 24); rows = []
for j in (1, 3, 5, 6, 7, 13, 18, 24, 26, 29, 36):
    a, z = span(E[j-1], n)
    rows.append(dict(my_range_E_box=j, start=t[a], bars=z-a+1, E2_covered_pct=round(100 * mask(E2["H4"])[a:z+1].mean()),
                     E2_known_pct=round(100 * mask(E2["H4"], True)[a:z+1].mean()),
                     without_start_rule_covered_pct=round(100 * mask(noleg)[a:z+1].mean())))
g = pd.DataFrame(rows); g.to_csv(TB / "my_ranges_coverage.csv", index=False); print(g.to_string(index=False)); print("boxes without start rule", len(noleg))

# read by eye from c_h4_1/2.png; dates are approximate
EYE = [("2022-04-29", "2022-05-05"), ("2022-06-09", "2022-06-16"), ("2022-07-14", "2022-07-21"), ("2022-08-24", "2022-08-31"),
       ("2022-09-26", "2022-10-07"), ("2022-11-24", "2022-12-01"), ("2023-01-05", "2023-01-12"), ("2023-02-27", "2023-03-08"),
       ("2023-05-03", "2023-05-11"), ("2023-10-13", "2023-10-25"), ("2023-11-27", "2023-12-05"), ("2023-12-18", "2023-12-27")]
X = immediate(b, 40); rows = []
for d0, d1 in EYE:
    a = int(t.searchsorted(pd.Timestamp(d0))); z = int(t.searchsorted(pd.Timestamp(d1) + pd.Timedelta("1D"))) - 1
    m = measure(b, a, z)
    rows.append(dict(stretch=f"{d0}..{d1}", bars=m["n"], E2_covered_pct=round(100 * mask(E2["H4"])[a:z+1].mean()),
                     whole_stretch_fails=" ".join(fails(m)) or "none", height_atr=round(m["atr"], 1), cross=m["cross"],
                     drift=round(m["drift"], 2), ratio40_at_end=round(float(X["ratio"][z]), 2), height40_at_end=round(float(X["height"][z]), 1)))
g = pd.DataFrame(rows); g.to_csv(TB / "missed_stretches.csv", index=False); print(g.to_string(index=False))

# ---- variant without the start rule: lateness and box count (not pictured, not judged by eye)
done = [x for x in noleg if x["end"] is not None]
v = dict(boxes=len(noleg), median_late_pct=round(100 * float(np.median([late(x, n) for x in done]))),
         median_bars_after_known=float(np.median([span(x, n)[1] - x["start"] for x in done])),
         pct_bars_inside=round(100 * float(mask(noleg).mean()), 1), pct_bars_inside_after_known=round(100 * float(mask(noleg, True).mean()), 1))
pd.DataFrame([v]).to_csv(TB / "without_start_rule.csv", index=False); print(v)
