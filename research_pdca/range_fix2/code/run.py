"""python -B run.py : E and E-early on H4 and daily; counts, reference boxes, missed stretches, cut test."""
from e import *
TB = Path(__file__).resolve().parents[1] / "tables"
B = bars()
assert max(B[t]["end"].max() for t in B) <= np.datetime64("2024-02-01")
BX = {(v, tf): recognise(B[tf], MINLEN[v]) for v in MINLEN for tf in ("H4", "D")}
T_ = {tf: clock(B[tf]) for tf in ("H4", "D")}


def mask(tf, boxes, known=False):
    n = len(B[tf]["c"]); m = np.zeros(n, bool)
    for x in boxes:
        a, z = span(x, n); m[x["start"] if known else a:z+1] = True
    return m


counts, lst = [], []
for (v, tf), bx in BX.items():
    b = B[tf]; n = len(b["c"])
    # cut test: what was known with data up to k equals the full run
    for k in (n // 3, n // 2, n * 4 // 5):
        cut = {key: val[:k] for key, val in b.items()}
        assert [(x["left"], x["start"], x["top"]) for x in recognise(cut, MINLEN[v])] == \
               [(x["left"], x["start"], x["top"]) for x in bx if x["start"] < k]
    lens = [span(x, n)[1] - x["left"] + 1 for x in bx]; lt = [late(x, n) for x in bx if x["end"] is not None]
    counts.append(dict(recogniser=v, frame=tf, min_bars=MINLEN[v], boxes=len(bx), open_at_data_end=sum(x["end"] is None for x in bx),
                       pct_time_in_box=round(100 * mask(tf, bx).mean(), 1), pct_time_known_in_box=round(100 * mask(tf, bx, True).mean(), 1),
                       median_bars=float(np.median(lens)) if lens else 0,
                       median_late_pct=round(100 * float(np.median(lt))) if lt else None,
                       mean_late_pct=round(100 * float(np.mean(lt))) if lt else None))
    for j, x in enumerate(bx, 1):
        a, z = span(x, n); m = measure(b, a, z)
        lst.append(dict(recogniser=v, frame=tf, no=j, start=T_[tf][a], known=T_[tf][x["start"]],
                        end="open" if x["end"] is None else T_[tf][x["end"]], side=x["side"], top=round(x["top"], 3), bot=round(x["bot"], 3),
                        bars=m["n"], bars_to_known=x["start"] - a, late_pct=round(100 * late(x, n)),
                        **{f"{k}_at_known": round(float(x["at_known"][k]), 2) for k in ("cross", "upper", "drift", "top_bars", "bot_bars", "leg", "atr")}))
g = pd.DataFrame(counts); g.to_csv(TB / "counts.csv", index=False); print(g.to_string(index=False))
pd.DataFrame(lst).to_csv(TB / "boxes.csv", index=False)

# ---- reference boxes
rr = []
for no, tf, a, z in refs(B):
    f = fails(measure(B[tf], a, z), 0)
    r = dict(box=f"新{no}", frame=tf, designer=REF_V[no], whole_block_passes=not f, whole_block_fails=" ".join(f))
    ref = set(range(a, z + 1))
    for v in MINLEN:
        n = len(B[tf]["c"]); best = (0.0, None, None)
        cov = mask(tf, BX[v, tf])[a:z+1].mean()
        for j, x in enumerate(BX[v, tf], 1):
            s, e = span(x, n); q = set(range(s, e + 1)); iou = len(ref & q) / len(ref | q)
            if iou > best[0]: best = (iou, j, x)
        r[f"{v}_covered_pct"] = round(100 * cov); r[f"{v}_best_box"] = best[1]; r[f"{v}_best_iou"] = round(best[0], 2)
        r[f"{v}_reproduced"] = best[0] >= 0.5
    rr.append(r)
g = pd.DataFrame(rr); g.to_csv(TB / "reference_match.csv", index=False); print(g.to_string(index=False))

# ---- stretches named as missed (H4). Dates of the last two are my reading of "2022-05 127-131" / "2022-12..2023-01 130-134".
MISS = [("2022-04-29", "2022-05-11"), ("2022-07-15", "2022-07-21"), ("2023-04-17", "2023-04-27"),
        ("2023-10-16", "2023-10-26"), ("2022-05-10", "2022-05-31"), ("2022-12-20", "2023-01-17")]
b, t, n = B["H4"], T_["H4"], len(B["H4"]["c"]); ms = []
for d0, d1 in MISS:
    a = int(t.searchsorted(pd.Timestamp(d0))); z = int(t.searchsorted(pd.Timestamp(d1) + pd.Timedelta("1D"))) - 1
    m = measure(b, a, z)
    r = dict(stretch=f"{d0}..{d1}", bars=m["n"], lo=round(m["bot"], 2), hi=round(m["top"], 2),
             fails_as_one_block=" ".join(fails(m, 0)) or "none",
             cross=m["cross"], upper=round(m["upper"], 2), drift=round(m["drift"], 2), top_bars=m["top_bars"], bot_bars=m["bot_bars"],
             leg=round(m["leg"], 2), height_atr=round(m["atr"], 1))
    for v in MINLEN:
        r[f"{v}_covered_pct"] = round(100 * mask("H4", BX[v, "H4"])[a:z+1].mean())
        r[f"{v}_known_pct"] = round(100 * mask("H4", BX[v, "H4"], True)[a:z+1].mean())
        r[f"{v}_boxes"] = " ".join(str(j) for j, x in enumerate(BX[v, "H4"], 1) if span(x, n)[0] <= z and span(x, n)[1] >= a)
    # longest window inside the stretch (+/- 6 bars) that passes, ignoring turns and earlier boxes
    best = None
    for s in range(max(0, a - 6), z):
        for e_ in range(s + 11, min(n, z + 7)):
            if (best is None or e_ - s > best[1] - best[0]) and min(e_, z) - max(s, a) >= (e_ - s) * .7 and not fails(measure(b, s, e_), 12):
                best = (s, e_)
    r["longest_passing_window_inside"] = "none" if best is None else f"{t[best[0]]:%m/%d}-{t[best[1]]:%m/%d} ({best[1]-best[0]+1} bars)"
    ms.append(r)
g = pd.DataFrame(ms); g.to_csv(TB / "missed_stretches.csv", index=False); print(g.T.to_string())
