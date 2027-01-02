"""python -B run.py : counts, old-box verdicts, direction changes, cut test. NO trade outcomes."""
from box import *

TB = Path(__file__).resolve().parents[1] / "tables"
B = bars()
assert max(B[t]["end"].max() for t in B) <= np.datetime64("2024-02-01")


def row(tf, name, boxes):
    n = len(B[tf]["c"]); act = np.zeros(n, bool); drawn = np.zeros(n, bool); ld, la = [], []
    for x in boxes:
        z = x["end"] if x["end"] is not None else n
        act[x["start"]:z] = True; drawn[x["left"]:z] = True; la.append(z - x["start"]); ld.append(z - x["left"])
    return dict(frame=tf, recogniser=name, boxes=len(boxes), bars=n, pct_known_in_box=round(100 * act.mean(), 1),
                pct_drawn_in_box=round(100 * drawn.mean(), 1), median_known_bars=float(np.median(la)) if la else 0,
                median_drawn_bars=float(np.median(ld)) if ld else 0)


counts, old_rows, ST, BX = [], [], {}, {}
for tf in ("D", "H4"):
    b = B[tf]; st, old = wave_states(b, "V2"); old_dir = np.array([x["dir"] for x in st])
    assert (dir_states(b, old) == old_dir).all(), "copy does not reproduce scene4"
    ST["old", tf] = old_dir; BX["old", tf] = old
    counts.append(row(tf, "old scene4 V2", old))
    for name, P in VARIANTS.items():
        bx = recognise(b, P); BX[name, tf] = bx; ST[name, tf] = dir_states(b, bx)
        counts.append(row(tf, name, bx))
    # cut test: boxes known with data up to k must equal the full run
    for k in (len(b["c"]) // 3, len(b["c"]) // 2, len(b["c"]) * 4 // 5):
        cut = {key: v[:k] for key, v in b.items()}
        a = [(x["left"], x["start"], x["top"], x["bot"]) for x in recognise(cut, MAIN)]
        assert a == [(x["left"], x["start"], x["top"], x["bot"]) for x in BX["new 2+2 (main)", tf] if x["start"] < k]
    for x in old:
        for name, need in (("2+2", (2, 2)), ("2+1", (2, 1))):
            q = judge_old(b, x, dict(MAIN, need=need)); t = clock(b)
            old_rows.append(dict(frame=tf, test=name, drawn_from=t[x["left"]], known_at=t[x["start"]], end=None if x["end"] is None else t[x["end"]],
                                 bot=round(x["bot"], 3), top=round(x["top"], 3), verdict=q["why"], ceiling_turns=q["C"], floor_turns=q["F"], legs=q["legs"]))
g = pd.DataFrame(counts); g.to_csv(TB / "counts.csv", index=False); print(g.to_string(index=False))
o = pd.DataFrame(old_rows); o.to_csv(TB / "old_boxes.csv", index=False)
print(o.groupby(["test", "frame", "verdict"]).size().to_string())
nb = []
for (name, tf), bx in BX.items():
    if name == "old": continue
    t = clock(B[tf])
    nb += [dict(frame=tf, recogniser=name, drawn_from=t[x["left"]], known_at=t[x["start"]], end=None if x["end"] is None else t[x["end"]],
                bot=round(x["bot"], 3), top=round(x["top"], 3), turns="".join(v[0] for v in x["visits"])) for x in bx]
pd.DataFrame(nb).to_csv(TB / "new_boxes.csv", index=False)

# ---- downstream: direction and class per bar (nothing implemented in scene4)
idx = lambda tf, w: int(np.searchsorted(B[tf]["end"], w, side="right") - 1)
h4 = B["H4"]; di = np.array([idx("D", w) for w in h4["end"]])


def cls(name):
    D = np.where(di >= 0, ST[name, "D"][np.maximum(di, 0)], 9); H = ST[name, "H4"]
    u = np.isin(H, (1, -1))
    return np.select([u & (D == H), u & (D == 0)], [np.where(H == 1, "a_buy", "a_sell"), np.where(H == 1, "b_buy", "b_sell")], "none"), D


oc, oD = cls("old"); out = []
for name in VARIANTS:
    nc, nD = cls(name)
    r = dict(recogniser=name, D_bars=len(B["D"]["c"]), D_dir_changed=int((ST[name, "D"] != ST["old", "D"]).sum()),
             H4_bars=len(oc), H4_dir_changed=int((ST[name, "H4"] != ST["old", "H4"]).sum()), H4_class_changed=int((oc != nc).sum()))
    for k in ("a_buy", "a_sell", "b_buy", "b_sell", "none"):
        r["old_" + k], r["new_" + k] = int((oc == k).sum()), int((nc == k).sum())
    for tf in ("D", "H4"):
        for d, w in ((1, "up"), (-1, "down"), (0, "flat")):
            r[f"{tf}_{w}_old"], r[f"{tf}_{w}_new"] = int((ST["old", tf] == d).sum()), int((ST[name, tf] == d).sum())
    out.append(r)
g = pd.DataFrame(out); g.to_csv(TB / "direction_changes.csv", index=False); print(g.T.to_string())
# how much of "daily flat" comes from the box, and how much from mixed highs/lows (V1)
v1 = np.array([x["dir"] for x in states(B["D"])[0]])
for name in ("old", "new 2+2 (main)"):
    z = ST[name, "D"] == 0
    print("daily flat", name, int(z.sum()), "of which highs/lows already mixed:", int((z & (v1 == 0)).sum()))

# ---- the 2022-08-11 10:15 (JST) buy
sys.path.insert(0, str(ROOT / "research_pdca/scene4/code"))


def turns(b):
    c = b["c"]; W = Waves(b); key = {1: None, -1: None}; used = set(); turn, tb, out = 0, -1, []
    for i in range(len(c)):
        W.step(i)
        H = [x for x in W.big if x[0] == "H"][-2:]; L = [x for x in W.big if x[0] == "L"][-2:]
        if len(H) == 2 and len(L) == 2:
            if H[1][2] > H[0][2] and L[1][2] > L[0][2]:
                if L[1][1] not in used: key[-1] = (L[1][1], L[1][2])
                if turn == -1 and L[1][1] > tb: turn = 0
            elif H[1][2] < H[0][2] and L[1][2] < L[0][2]:
                if H[1][1] not in used: key[1] = (H[1][1], H[1][2])
                if turn == 1 and H[1][1] > tb: turn = 0
        for s in (-1, 1):
            if key[s] and (c[i] - key[s][1]) * s > 0:
                turn, tb = s, i; used.add(key[s][0]); key[s] = None
        out.append((turn, tb))
    return out


when = np.datetime64("2022-08-11T01:15")
case = []
for name in ["old"] + list(VARIANTS):
    D, H = int(ST[name, "D"][idx("D", when)]), int(ST[name, "H4"][idx("H4", when)])
    inbox = any(x["start"] <= idx("H4", when) and (x["end"] is None or x["end"] > idx("H4", when)) for x in BX[name, "H4"])
    case.append(dict(recogniser=name, D=D, H4=H, H4_in_box=inbox, class_a_or_b_buy=H == 1 and D in (0, 1)))
g = pd.DataFrame(case); g.to_csv(TB / "case_20220811.csv", index=False); print(g.to_string(index=False))
for tf in ("H4", "H1"):
    t = idx(tf, when); turn, tb = turns(B[tf])[t]
    print("class c route (needs fresh up turn and a broken line):", tf, "turn", turn, "age", t - tb, "limit", AGE)
