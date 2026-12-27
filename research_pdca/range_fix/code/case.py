"""The 2022-08-11 10:15 (JST) buy re-read through royal_sma's own qualify(), with D / H4 direction swapped in memory.
Needs scene4/royal_sma scene pickles rs_{D,H4,H1,M15}.pkl in SCENE_TMP. No outcomes."""
from box import *
sys.path.insert(0, str(ROOT / "research_pdca/royal_sma/code"))
import common as C

B2 = bars(); assert (B2["H4"]["c"] == C.B["H4"]["c"]).all() and (B2["D"]["c"] == C.B["D"]["c"]).all()
tch = {w: ([x["end"] for x in C.touches(w)], C.touches(w)) for w in ("D", "H4", "H1", "M15")}
tch = {w: (np.array(e), l) for w, (e, l) in tch.items()}
orig = {tf: C.ST[tf] for tf in ("D", "H4")}
when = np.datetime64("2022-08-11T01:15")
rows = []
for name in ["old"] + list(VARIANTS):
    for tf in ("D", "H4"):
        if name != "old":
            d = dir_states(B2[tf], recognise(B2[tf], VARIANTS[name]))
            C.ST[tf] = [dict(x, dir=int(k)) for x, k in zip(orig[tf], d)]
        else:
            C.ST[tf] = orig[tf]
    for tf in ("M15", "H1", "M5"):
        for g in [g for g in C.triggers(tf) if g["tau"] == when and g["s"] == 1]:
            for size in C.SIZES:
                q = C.qualify(g, tch, tf, size, False)
                rows.append(dict(recogniser=name, trigger_frame=tf, size=size, D=C.dirs(when)["D"], H4=C.dirs(when)["H4"],
                                 buy_kept=q is not None, cls=q["cls"] if q else "", line_frame=q["wtf"] if q else "",
                                 line=round(q["L"], 3) if q else "", line_broken=q["broken"] if q else ""))
g = pd.DataFrame(rows); g.to_csv(Path(__file__).resolve().parents[1] / "tables/case_20220811_entry.csv", index=False); print(g.to_string(index=False))
