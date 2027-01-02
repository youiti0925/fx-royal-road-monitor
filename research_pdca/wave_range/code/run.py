"""python -B run.py : counts, comparison with current entry times/sides, truncation test. No outcomes."""
from core import *

B = load_bars()
R = {(tf, c): analyse(B[tf], c) for tf in TFS for c in CANDS}
K = {(tf, c): analyse(B[tf], c, keep=True) for tf in TFS for c in CANDS}

# look-ahead test: cut the bars, states / swings / boxes must be identical up to the cut
bad = 0
for tf in TFS:
    for c in CANDS:
        for frac in (0.45, 0.8):
            n = int(len(B[tf]["c"]) * frac)
            r = analyse({k: v[:n] for k, v in B[tf].items()}, c)
            bad += int((r["st"] != R[tf, c]["st"][:n]).sum())
            bad += sum(a["known"] != b["known"] or a["top"] != b["top"] for a, b in zip(r["boxes"], R[tf, c]["boxes"]))
print("truncation differences:", bad)

NAMES = {1: "up", -1: "down", 0: "range", 9: "unknown"}
share, boxes, delay, waves, swings = [], [], [], [], []
for (tf, c), r in R.items():
    b = B[tf]; start = pd.DatetimeIndex(b["start"])
    yr = np.where(start < own.YEARS[2][0], 1, 2)
    for y in (1, 2):
        m = yr == y
        row = dict(tf=tf, cand=c, year=y, bars=int(m.sum()))
        for v, nm in NAMES.items(): row[nm + "_pct"] = round(100 * (r["st"][m] == v).mean(), 1)
        for v, nm in NAMES.items(): row["keep_" + nm + "_pct"] = round(100 * (K[tf, c]["st"][m] == v).mean(), 1)
        in_box = np.zeros(len(yr), bool)
        for x in r["boxes"]: in_box[x["known"]:x["end"]] = True
        row["inside_box_pct"] = round(100 * in_box[m].mean(), 1)
        row["swing_points"] = sum(yr[p[1]] == y for p in r["piv"])
        share.append(row)
    for x in r["boxes"]:
        boxes.append(dict(tf=tf, cand=c, year=int(yr[x["known"]]), began_first_swing=start[x["first"]], known=start[x["known"]],
                          end=start[x["end"]], why=x["why"], bars=x["end"] - x["known"], delay_from_first_swing=x["known"] - x["first"],
                          height_pips=round((x["top"] - x["bot"]) / own.PIP, 1), top=round(x["top"], 3), bottom=round(x["bot"], 3)))
    for x in r["changes"]:
        delay.append(dict(tf=tf, cand=c, state=NAMES[x["state"]], began=start[x["began"]], known=start[x["known"]],
                          delay_bars=x["known"] - x["began"]))
    seen = set()
    for i, w in enumerate(r["wave"]):
        if w and w[:3] not in seen:
            seen.add(w[:3])
            waves.append(dict(tf=tf, cand=c, side=w[0], start=start[w[1]], end=start[w[2]], known=start[i], bars=w[2] - w[1],
                              height_pips=round(abs(w[4] - w[3]) / own.PIP, 1), known_delay_bars=i - w[2]))
    for p in r["piv"]:
        prev = [q for q in r["piv"] if q[0] == p[0] and q[1] < p[1]]
        d = None if not prev else ("higher" if p[2] > prev[-1][2] else "lower" if p[2] < prev[-1][2] else "same")
        swings.append(dict(tf=tf, cand=c, type=p[0], time=start[p[1]], known=start[p[3]], price=p[2], vs_previous=d))
T = HERE / "tables"
for nm, d in (("state_share", share), ("range_boxes", boxes), ("state_changes", delay), ("waves", waves), ("swings", swings)):
    pd.DataFrame(d).to_csv(T / f"{nm}.csv", index=False)

bx = pd.DataFrame(boxes)
s = bx.groupby(["tf", "cand", "year"]).agg(n=("bars", "size"), med_bars=("bars", "median"), med_pips=("height_pips", "median"))
print(s.to_string())
print(pd.DataFrame(share)[["tf", "cand", "year", "bars", "up_pct", "down_pct", "range_pct", "unknown_pct", "inside_box_pct", "keep_range_pct", "swing_points"]].to_string())
d = pd.DataFrame(delay); print(d[d.state != "unknown"].groupby(["tf", "cand", "state"]).delay_bars.agg(["size", "median"]).to_string())
w = pd.DataFrame(waves); print(w.groupby(["tf", "cand"])[["bars", "height_pips", "known_delay_bars"]].median().join(w.groupby(["tf", "cand"]).size().rename("n")).to_string())

# ---- current system: entry time / side / wave geometry only (own.detect; no outcome walk) ----
full = own.load(); D = own.Data(full)
vis = own.all_visits(D)
ent = own.rows_for(vis, "E2")
ref = pd.read_csv(HERE.parent / "clean_v2/tables/trades_old.csv", usecols=["exit", "time", "s", "htf"], parse_dates=["time"])
ref = ref[ref.exit == "X0"]
key = lambda d: set(zip(d.time, d.s, d.htf))
print("entries", len(ent), "reference", len(ref), "matched", len(key(ent) & key(ref)))
assert len(ent) == 134 and key(ent) == key(ref)
byid = {id(v): v for v in vis}
rows = []
for q in ent.itertuples():
    v = byid[q.visit]; s, htf = v["s"], v["htf"]
    H = own.mirror(D.B[htf], s); M = own.mirror(D.B["M15"], s); u = q.u
    bar = next(x for x in v["bars"] if x["u"] == u)
    j = int(np.searchsorted(H["end"], M["end"][u], side="right")) - 1
    h, l, t = list(H["h"][:j+1]), list(H["l"][:j+1]), list(H["start"][:j+1])
    x0 = int(np.searchsorted(M["start"], H["end"][j]))
    if x0 <= u:
        h.append(M["h"][x0:u+1].max()); l.append(M["l"][x0:u+1].min()); t.append(M["start"][x0])
    iz = int(np.flatnonzero(np.isclose(h, bar["z"], atol=1e-7, rtol=0))[-1])
    ia = int(np.flatnonzero(np.isclose(np.array(l)[:iz+1], bar["a"], atol=1e-7, rtol=0))[-1])
    row = dict(time=q.time, side=s, wave_tf=htf, cur_start=pd.Timestamp(t[ia]), cur_end=pd.Timestamp(t[iz]))
    for c in CANDS:
        for tf in TFS:
            b = B[tf]; k = int(np.searchsorted(b["end"], np.datetime64(q.time, "ns"), side="right")) - 1
            st = int(R[tf, c]["st"][k]) if k >= 0 else 9
            row[f"{c}_{tf}"] = NAMES[st]
            row[f"{c}_{tf}_box"] = int(any(x["known"] <= k < x["end"] or (x["why"] == "data_end" and x["known"] <= k) for x in R[tf, c]["boxes"]))
        b = B[htf]; r = R[htf, c]
        k = int(np.searchsorted(b["end"], np.datetime64(q.time, "ns"), side="right")) - 1
        st = int(r["st"][k]) if k >= 0 else 9
        if st == 0: cat = "a_range"
        elif st == 9: cat = "c_unknown"
        elif st != s: cat = "c_opposite_trend"
        else:
            w = r["wave"][k]; cat = "c_other_wave"
            if w:
                pos = lambda ts: int(np.searchsorted(b["start"], np.datetime64(ts, "ns"), side="right")) - 1
                p0, p1 = pos(row["cur_start"]), pos(row["cur_end"])
                inter = max(0, min(p1, w[2]) - max(p0, w[1]) + 1); uni = max(p1, w[2]) - min(p0, w[1]) + 1
                if inter / uni >= 0.5: cat = "b_same_wave"
        row[f"{c}_class"] = cat
    rows.append(row)
E = pd.DataFrame(rows); E.to_csv(T / "entries_vs_candidates.csv", index=False)
for c in CANDS:
    print(c, E[f"{c}_class"].value_counts().to_dict())
    print("   range D", int((E[f"{c}_D"] == "range").sum()), "H4", int((E[f"{c}_H4"] == "range").sum()), "H1", int((E[f"{c}_H1"] == "range").sum()),
          "D or H4", int(((E[f"{c}_D"] == "range") | (E[f"{c}_H4"] == "range")).sum()),
          "D range & H4 same side", int(((E[f"{c}_D"] == "range") & (E[f"{c}_H4"] == np.where(E.side > 0, "up", "down"))).sum()),
          "box wave tf", int(sum(r[f"{c}_{r.wave_tf}_box"] for _, r in E.iterrows())))
print("wave tf", E.wave_tf.value_counts().to_dict())
