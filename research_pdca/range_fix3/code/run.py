"""python -B run.py : E2 counts, lateness, margins, immediate measures. No trade outcomes."""
from e2 import *
TB = Path(__file__).resolve().parents[1] / "tables"
B = bars(); TF = ("H4", "D")
assert max(B[t]["end"].max() for t in TF) <= np.datetime64("2024-02-01")
E = {tf: recognise_E(B[tf], 24) for tf in TF}
E2 = {tf: recognise(B[tf]) for tf in TF}
C = {tf: clock(B[tf]) for tf in TF}
V = {("H4", j): "range" for j in (1, 3, 5, 6, 7, 13, 18, 24, 26, 29, 36)}
V.update({("H4", j): "not" for j in (2, 4, 8, 9, 11, 12, 17, 19, 21, 25, 28, 31, 34, 35)})
V.update({("D", 1): "range", ("D", 3): "not"})

# ---- 1. designer's claim on the whole E boxes + margins
rows = []
for tf in TF:
    for j, x in enumerate(E[tf], 1):
        a, z = span(x, len(B[tf]["c"])); m = measure(B[tf], a, z)
        three = m["atr"] <= 6 and m["cross"] >= 6 and abs(m["drift"]) <= .25
        rows.append(dict(frame=tf, E_box=j, designer=V.get((tf, j), "unclear"), height_atr=round(m["atr"], 3), cross=m["cross"],
                         abs_drift=round(abs(m["drift"]), 4), three_tests_pass=three, all_E2_tests_fail=" ".join(fails(m))))
g = pd.DataFrame(rows); g.to_csv(TB / "claim_check.csv", index=False)
print(pd.crosstab([g.frame, g.designer], g.three_tests_pass))
print(g[(g.designer == "range") & ((~g.three_tests_pass) | (g.all_E2_tests_fail != ""))].to_string(index=False))

# ---- 2. E2 boxes, cut test, lateness
lst, lat, counts = [], [], []
for tf in TF:
    b = B[tf]; n = len(b["c"])
    for k in (n // 3, n // 2, n * 4 // 5):
        cut = {key: val[:k] for key, val in b.items()}
        assert [(x["left"], x["start"], x["end"]) for x in recognise(cut)] == \
               [(x["left"], x["start"], x["end"] if x["end"] is not None and x["end"] < k else None) for x in E2[tf] if x["start"] < k]
    inside, known = np.zeros(n, bool), np.zeros(n, bool)
    for j, x in enumerate(E2[tf], 1):
        a, z = span(x, n); inside[a:z+1] = True; known[x["start"]:z+1] = True
        lst.append(dict(frame=tf, box=j, start=C[tf][a], known=C[tf][x["start"]], end="open" if x["end"] is None else C[tf][x["end"]],
                        ended_by=x["why"], bars=z - a + 1, bars_to_known=x["start"] - a, bars_after_known=z - x["start"],
                        late_pct=round(100 * late(x, n)), top=round(x["top"], 3), bot=round(x["bot"], 3)))
    for name, bx in (("E", E[tf]), ("E2", E2[tf])):
        done = [x for x in bx if x["end"] is not None]
        after = np.array([span(x, n)[1] - x["start"] for x in done]); lt = np.array([late(x, n) for x in done])
        r = dict(recogniser=name, frame=tf, boxes=len(bx), finished=len(done))
        if len(done):
            r.update(median_late_pct=round(100 * np.median(lt)), median_bars_after_known=float(np.median(after)),
                     q25=float(np.percentile(after, 25)), q75=float(np.percentile(after, 75)), max=int(after.max()),
                     after_0=int((after == 0).sum()), after_1_5=int(((after >= 1) & (after <= 5)).sum()),
                     after_6_10=int(((after >= 6) & (after <= 10)).sum()), after_11_20=int(((after >= 11) & (after <= 20)).sum()),
                     after_21plus=int((after >= 21).sum()))
        lat.append(r)
    counts.append(dict(frame=tf, boxes=len(E2[tf]), pct_bars_inside=round(100 * inside.mean(), 1),
                       pct_bars_inside_after_known=round(100 * known.mean(), 1),
                       median_bars=float(np.median([x["bars"] for x in lst if x["frame"] == tf])) if E2[tf] else 0))
for name, d in (("boxes", lst), ("lateness", lat), ("counts", counts)):
    g = pd.DataFrame(d); g.to_csv(TB / f"{name}.csv", index=False); print(g.to_string(index=False))

# ---- 3. immediate measures: inside the designer's RANGE / NOT E boxes (H4) and clear trends
n = len(B["H4"]["c"])
# clear trend (hindsight, AI assumption): straight line between big turns (3 ATR reversal), >= 8 ATR tall and >= 30 bars
W = Waves(B["H4"])
for i in range(n): W.step(i)
spans = {("range" if V[k] == "range" else "not", k[1]): span(E["H4"][k[1]-1], n) for k in V if k[0] == "H4"}
inR = set(i for (v, _), (a, z) in spans.items() if v == "range" for i in range(a, z + 1))
for p, q in zip(W.big, W.big[1:]):
    a, z = p[1], q[1]
    if z - a + 1 >= 30 and abs(q[2] - p[2]) >= 8 * np.median(B["H4"]["a"][a:z+1]) and len(inR & set(range(a, z+1))) == 0:
        spans["trend", a] = (a, z)
out, per = [], []
for N in (20, 40):
    X = immediate(B["H4"], N)
    for key, x in X.items():
        box = {v: [] for v in ("range", "not", "trend")}; allbars = {v: [] for v in box}
        for (v, j), (a, z) in spans.items():
            s = x[a:z+1]; s = s[np.isfinite(s)]
            if not len(s): continue
            val = float(np.mean(s) if key == "sma20_75_cross" else np.median(s))
            box[v].append(val); allbars[v] += list(s)
            per.append(dict(N=N, measure=key, group=v, box=j if v != "trend" else str(C["H4"][a]), value=round(val, 3)))
        r = dict(N=N, measure=key)
        for v in box:
            y = np.array(box[v])
            r.update({f"{v}_n": len(y), f"{v}_median_all_bars": round(float(np.mean(allbars[v]) if key == "sma20_75_cross" else np.median(allbars[v])), 3),
                      f"{v}_box_min": round(float(y.min()), 3), f"{v}_box_median": round(float(np.median(y)), 3), f"{v}_box_max": round(float(y.max()), 3)})
        R = np.array(box["range"])
        for v in ("not", "trend"):
            y = np.array(box[v])
            r[f"{v}_inside_range_minmax"] = f"{int(((y >= R.min()) & (y <= R.max())).sum())}/{len(y)}"
            # chance that a RANGE box reads lower than a box of the other group (0.5 = no separation)
            r[f"p_range_lower_than_{v}"] = round(float(np.mean([(p < q) + .5 * (p == q) for p in R for q in y])), 2)
        out.append(r)
pd.DataFrame(per).to_csv(TB / "immediate_per_box.csv", index=False)
g = pd.DataFrame(out); g.to_csv(TB / "immediate_summary.csv", index=False); print(g.T.to_string())
