"""Round 2: M-O3 (signal bar body fraction >= 0.6) on top of the current ORB rules.  `python round2.py` (needs out/build_<PAIR>.pkl).
The loader, statistics and bootstrap are round1.py's own code (executed up to its test list, not edited).
Writes out/round2.md only."""
from pathlib import Path

src = (Path(__file__).resolve().parent / "round1.py").read_text()
exec(src[:src.index("# id, method, before label")])


def o3(cut):
    return lambda t: A((t.sig_body_frac >= cut - 1e-9) | t.sig_body_frac.isna())


BASE = both(CUR_O, o1(80))

# checks: body fraction recomputed from its definition; subset equals a fresh methods.py + sim.py run
for p in PAIRS:
    xlib.use_pair(p)
    mkt = sim.Market()
    ctx = methods.Context(mkt)
    h1 = ctx.h1
    body = (h1.bc - h1.bo).abs() / (h1.bh - h1.bl).where((h1.bh - h1.bl) > 1e-12)
    rng = (h1.bh - h1.bl) / sim.PIP
    tr = DATA[p]["ORB"][0]
    assert np.allclose(body.loc[tr.signal_bar].values, tr.sig_body_frac.values, equal_nan=True), (p, "body")
    sig = []
    for s in methods.orb_signals(ctx, skip_monday=True, last_signal_hour=10):
        t = s["signal_close"] - H
        pc = features.pct(rng[(rng.index >= t - 60 * D) & (rng.index < t)].values, rng.at[t])
        b = body.at[t]
        if (np.isnan(pc) or pc >= 80) and (np.isnan(b) or b >= 0.6 - 1e-9):
            sig.append(s)
    fresh = pd.concat([sim.simulate(mkt, [s for s in sig if a <= s["signal_close"] < z])[0]
                       for a, z in SPANS.values()], ignore_index=True)
    sub = tr[both(BASE, o3(0.6))(tr)]
    assert len(fresh) == len(sub) and (fresh.entry_time.values == sub.entry_time.values).all() \
        and np.allclose(fresh.R.values, sub.post_R.values), (p, len(fresh), len(sub))
    u = tr[BASE(tr)].sig_body_frac
    print(p, "checks ok; undefined body", int(u.isna().sum()), "; within 1e-9 of 0.6:", int((abs(u - 0.6) < 1e-9).sum()), flush=True)


def cells(s):
    return [s["n"], f"{s['win']:.1f} / {s['be']:.1f} ({s['win'] - s['be']:+.1f})", f"{s['R']:+.3f}",
            f"[{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}]", f"{s['R8']:+.3f}", f"{s['rand']:+.3f}", f"{s['pct']:.0f}",
            f"{s['tot']:+.1f}", f"{s['dd']:.1f}", s["wm"]]


HEAD = ["span", "rule", "n", "win % / BE % (win-BE)", "mean R", "month boot 95", "R @0.8", "random R", "rand pctile",
        "total R", "maxDD R", "worst month R"]
summary, pooled, per = [], [], []
RAW = lambda t: A((t.sig_body_frac >= 0.6) | t.sig_body_frac.isna())  # float compare of the column, no tolerance
for name, cut in (("M-O3 (body >= 0.6)", 0.6), ("info: cut 0.5", 0.5), ("info: cut 0.7", 0.7),
                  ("info: 0.6 as raw float compare", None)):
    after = both(BASE, RAW if cut is None else o3(cut))
    cnt, st = {}, {}
    for span in SPANS:
        b, a = stat("ORB", PAIRS, span, BASE), stat("ORB", PAIRS, span, after)
        st[span] = (b, a, diff_ci("ORB", span, BASE, after))
        if cut == 0.6:
            pooled += [[span, "BEFORE current"] + cells(b), [span, "AFTER"] + cells(a)]
        cnt[span] = 0
        for p in PAIRS:
            b, a = stat("ORB", [p], span, BASE), stat("ORB", [p], span, after)
            cnt[span] += a["R"] > b["R"]
            if cut == 0.6:
                per.append([p, span, f"{b['n']} -> {a['n']}",
                            f"{b['win']:.1f}/{b['be']:.1f} -> {a['win']:.1f}/{a['be']:.1f}",
                            f"{b['R']:+.3f} -> {a['R']:+.3f}", f"[{a['ci'][0]:+.3f}, {a['ci'][1]:+.3f}]",
                            f"{b['R8']:+.3f} -> {a['R8']:+.3f}",
                            f"{b['pct']:.0f} -> {a['pct']:.0f}", f"{b['tot']:+.1f} -> {a['tot']:+.1f}",
                            f"{b['dd']:.1f} -> {a['dd']:.1f}", f"{b['wm']} -> {a['wm']}",
                            "yes" if a["R"] > b["R"] else "no"])
    bt, at, _ = st["TRAIN"]
    be, ae, _ = st["TEST"]
    train_ok = cnt["TRAIN"] >= 4 and at["R"] > bt["R"]
    test_ok = ae["R"] >= be["R"] and ae["win"] - ae["be"] >= be["win"] - be["be"] and cnt["TEST"] >= 3
    summary.append([name, *[f"{st[s][0]['n']} -> {st[s][1]['n']}" for s in SPANS],
                    *[f"{st[s][0]['R']:+.3f} -> {st[s][1]['R']:+.3f}" for s in SPANS],
                    *[f"{st[s][0]['win'] - st[s][0]['be']:+.1f} -> {st[s][1]['win'] - st[s][1]['be']:+.1f}" for s in SPANS],
                    *[f"{cnt[s]}/5" for s in SPANS],
                    *["[{:+.3f}, {:+.3f}]".format(*st[s][2]) for s in SPANS],
                    "yes" if train_ok else "no", "yes" if test_ok else "no",
                    "info only" if name.startswith("info") else ("PASS" if train_ok and test_ok else "FAIL")])

rem = []
for span in SPANS:
    row = [span]
    for pairs in [PAIRS] + [[p] for p in PAIRS]:
        tr, _ = get("ORB", pairs, span, lambda t: BASE(t) & ~o3(0.6)(t))
        row.append(f"{tr.post_R.mean():+.3f} ({len(tr)})")
    rem.append(row)

SHEAD = ["variant", "TRAIN n", "TEST n", "LATE n", "TRAIN mean R", "TEST mean R", "LATE mean R", "TRAIN win-BE",
         "TEST win-BE", "LATE win-BE", "pairs TRAIN", "pairs TEST", "pairs LATE", "TRAIN diff boot 95",
         "TEST diff boot 95", "LATE diff boot 95", "TRAIN cond", "TEST cond", "KEEP"]
text = ("### Summary (BEFORE = current ORB rules -> AFTER; cost 0.3; diff = after - before, pooled)\n\n" + md(SHEAD, summary)
        + "\n\n### M-O3 pooled\n\n" + md(HEAD, pooled)
        + "\n\n### M-O3 per pair (BEFORE -> AFTER)\n\n"
        + md(["pair", "span", "n", "win/BE %", "mean R", "after month boot 95", "R @0.8", "rand pctile", "total R",
              "maxDD R", "worst month R", "improved"], per)
        + "\n\n### Trades removed by M-O3: mean R (n)\n\n" + md(["span", "POOLED", *PAIRS], rem))
(OUT / "round2.md").write_text(text + "\n")
print(text)
