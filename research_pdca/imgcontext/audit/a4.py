"""Auditor step 4 (no outcome): (i) pickle bars vs own M1 bars on what was drawn; (ii) re-detect on bars cut at the decision."""
import sys, time, pickle, io, subprocess
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; H = HERE.parent; ROOT = H.parents[1]
sys.path.append(str(H.parent/"wave2"/"code"))
import numpy as np, pandas as pd
import w2data, skeleton, det_geo
from events import REVERSAL, dedupe
pair, tf, mode = sys.argv[1], sys.argv[2], sys.argv[3]
sec = w2data.TF_SEC[tf]; K = {"M15": 16, "H1": 24, "H4": 6}[tf]
b, _, ev = pickle.loads((H.parent/"wave2/out/cache"/f"ev_{pair}_{tf}_TEST.pkl").read_bytes())
assert b.t[-1] + sec <= pd.Timestamp("2025-07-01").timestamp()
key = pd.read_csv(H/"key/key.csv"); g = key[(key.is_dup == 0) & (key.pair == pair) & (key.tf == tf)]
rev = dedupe([e for e in ev["B"] if e.family in REVERSAL])
if mode == "bars":
    fr = []
    for y in (2022, 2023, 2024, 2025):
        f = ROOT/"data/ohlc/fxcm_m1"/f"{pair}_m1_{y}.csv.gz"
        cmd = f"zcat {f}" + (" | awk -F, 'NR>1 && substr($1,1,2)>=\"07\"{exit} {print}'" if y == 2025 else "")
        x = pd.read_csv(io.BytesIO(subprocess.run(cmd, shell=True, capture_output=True).stdout), usecols=range(5))
        x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); fr.append(x)
    m = pd.concat(fr).drop_duplicates("t").sort_values("t")
    tt = m.t.values.astype("datetime64[s]").astype(np.int64); grp = tt // sec * sec
    d = pd.DataFrame({"g": grp, "o": m.BidOpen.values, "h": m.BidHigh.values, "l": m.BidLow.values, "c": m.BidClose.values, "t": tt})
    a = d.groupby("g").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), tmax=("t", "max"))
    ok = bad = extra = 0
    for r in g.itertuples():
        dec = r.i_decision; tdec = int(pd.Timestamp(r.t_decision_utc).timestamp())
        assert b.t[dec] + sec == tdec
        n = r.n_big * r.K_big; sl = slice(dec + 1 - n, dec + 1)
        bt = b.t[sl]; mine = a.reindex(bt)
        same = (not mine.o.isna().any() and all(np.array_equal(mine[k].values, getattr(b, k)[sl]) for k in "ohlc") and mine.tmax.max() < tdec and bt[-1] + sec == tdec)
        extra += len(a[(a.index >= bt[0]) & (a.index < tdec)]) - n
        e = rev[r.eid]
        inside = max(v[0] for v in e.parts.values()) < e.t_broken < e.t_retest == dec and e.t_forming <= e.t_broken
        ok += same and inside; bad += not (same and inside)
        if not (same and inside):
            df = [str(pd.Timestamp(int(t), unit="s")) + pd.Timestamp(int(t), unit="s").strftime(" %a") for j, t in enumerate(bt) if any(mine[k].values[j] != getattr(b, k)[sl][j] for k in "ohlc")]
            print("  ", r.image, r.t_decision_utc, "inside", inside, "bars that differ:", df)
    print(pair, tf, "drawn bars = own M1 bars, all before decision, parts<break<retest:", ok, "bad", bad, "| raw bars the loader dropped (weekend rows):", extra)
else:
    n_do = int(sys.argv[4]); rng = np.random.default_rng(5); rows = g.iloc[rng.permutation(len(g))[:n_do]]
    okc = 0; t0 = time.time()
    for r in rows.itertuples():
        e = rev[r.eid]; dec = r.i_decision
        cutb = b.cut(0, dec + 1)
        geo = det_geo.detect(cutb, skeleton.compute(cutb), extras=True)[0]
        hit = [x for x in geo if x.family == e.family and x.parts == e.parts and x.t_retest == dec]
        good = bool(hit) and abs(hit[0].stop - e.stop) < 1e-12 and abs(hit[0].neck_a - e.neck_a) < 1e-12 and abs(hit[0].neck_b - e.neck_b) < 1e-15 and abs(hit[0].quality - e.quality) < 1e-12 and abs(hit[0].atr - e.atr) < 1e-15
        okc += good
        if not good: print("MISMATCH", r.image, len(hit))
    print(pair, tf, "re-detected on bars cut at the decision:", okc, "/", len(rows), "sec", round(time.time() - t0, 1))
if mode == "bars" and len(sys.argv) > 4:
    r = g[g.image == sys.argv[4]].iloc[0]; dec = r.i_decision; tdec = int(pd.Timestamp(r.t_decision_utc).timestamp())
    lo = b.t[dec + 1 - r.n_big * r.K_big]
    mine = set(a[(a.index >= lo) & (a.index < tdec)].index); theirs = set(b.t[(b.t >= lo) & (b.t < tdec)])
    print("only mine", [str(pd.Timestamp(x, unit="s")) for x in sorted(mine - theirs)][:20], len(mine - theirs))
    print("only theirs", [str(pd.Timestamp(x, unit="s")) for x in sorted(theirs - mine)][:20])
    common = sorted(mine & theirs); ix = np.searchsorted(b.t, common)
    print("on common bars max diff", max(float(np.abs(a.loc[common, k].values - getattr(b, k)[ix]).max()) for k in "ohlc"))
