"""python -B tally2.py : passes, chance, positive-in-all-four, picture. Rules: ../PREREG.md"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
EN = ["E1-MM", "E1-N", "E2a-MM", "E2-MM", "E3-MM"]
SIZES = ("small", "tiny")
CELLS = [(z, y) for z in SIZES for y in (1, 2)]
CMP = []                                                    # (key, column, side a, side b or None = rest)
for H in (3, 6, 24):
    CMP += [(f"A{H}dir", f"A{H}dir", "with", "against"), (f"A{H}size", f"A{H}size", "large", "small"), (f"A{H}hard", f"A{H}hard", "hard-against", "other")]
CMP += [("Bday", "Bday", "lower", "upper"), ("Bweek", "Bweek", "lower", "upper")]
CMP += [(f"C1:{x}", "C1", x, None) for x in ("early", "Tokyo", "London", "NewYork", "late")]
CMP += [(f"C2:{x}", "C2", x, None) for x in ("Mon", "Tue", "Wed", "Thu", "Fri")]
CMP += [("D", "D", "<30", ">180")]

D, LAB, KEY = {}, {}, {}
for z in SIZES:
    d = pd.read_csv(HERE / f"tables/readings_{z}.csv", dtype={c: str for _, c, _, _ in CMP})
    d["ent"] = d.entry + "-" + d.tgt; D[z] = d
    cols = []
    for _, c, a, b in CMP:
        v = d[c].values
        other = (v != a) & (v != "unknown") if b is None else v == b
        cols.append(np.where(v == a, 1, np.where(other, 2, 0)))
    LAB[z] = np.stack(cols, axis=1)
    code = pd.factorize(d.side.astype(str) + "|" + d.first_low_bar.astype(str) + "|" + d.signal_bar.astype(str) + "|" + d.entry)[0]
    KEY[z] = (code, code.max() + 1)
IX = {(z, y, e): np.flatnonzero((D[z].year.values == y) & (D[z].ent.values == e)) for z, y in CELLS for e in EN}


def diffs(lab):
    out = np.full((4, 5, len(CMP)), np.nan)
    for ci, (z, y) in enumerate(CELLS):
        P = D[z].pips.values
        for ei, e in enumerate(EN):
            ix = IX[z, y, e]; L = lab[z][ix]; p = P[ix][:, None]
            a, b = L == 1, L == 2
            with np.errstate(invalid="ignore", divide="ignore"):
                out[ci, ei] = (p * a).sum(0) / a.sum(0) - (p * b).sum(0) / b.sum(0)
    return out


def passing(x):
    return np.all(x > 0, axis=0) | np.all(x < 0, axis=0)


diff = diffs(LAB); ok = passing(diff)
rng = np.random.default_rng(123); sims = []
for it in range(1000):
    sh = {}
    for z in SIZES:
        code, n = KEY[z]; key = rng.random(n)[code]
        new = LAB[z].copy()
        for y in (1, 2):
            for e in EN:
                ix = IX[z, y, e]; new[ix] = LAB[z][ix[np.argsort(key[ix], kind="stable")]]
        sh[z] = new
    sims.append(passing(diffs(sh)))
sims = np.array(sims)

fam = np.array([k[0] for k, *_ in CMP])
lines = []
for name, m in [("all", np.ones(len(CMP), bool))] + [(f, fam == f) for f in "ABCD"]:
    s = sims[:, :, m].sum(axis=(1, 2)); o = int(ok[:, m].sum())
    lines.append(f"{name}: combinations {5 * m.sum()}, passes {o}, shuffled mean {s.mean():.2f}, 95th pct {np.percentile(s, 95):.0f}, share >= observed {(s >= o).mean():.3f}")
lines.append(f"combinations with an empty side in some cell: {int(np.isnan(diff).any(axis=0).sum())}")

rows = []
for ei, e in enumerate(EN):
    for ri, (k, c, a, b) in enumerate(CMP):
        v = diff[:, ei, ri]; awins = (v > 0).sum() >= (v < 0).sum()
        r = dict(comparison=k, entry=e, better=a if awins else (b or "rest"), other=(b or "rest") if awins else a, passes=bool(ok[ei, ri]))
        for side, code in (("better", 1 if awins else 2), ("other", 2 if awins else 1)):
            for ci, (z, y) in enumerate(CELLS):
                ix = IX[z, y, e]; p = D[z].pips.values[ix][LAB[z][ix, ri] == code]
                tag = f"{side}_{z}_y{y}"
                r[tag + "_n"] = len(p); r[tag + "_w"] = int((p > 0).sum()); r[tag + "_net"] = round(p.sum(), 1)
                r[tag + "_per"] = round(p.mean(), 2) if len(p) else np.nan
        r["positive_all4"] = bool(r["passes"] and all(r[f"better_{z}_y{y}_net"] > 0 for z, y in CELLS))
        rows.append(r)
C = pd.DataFrame(rows); C.to_csv(HERE / "tables/passfail.csv", index=False)
for r in C[C.passes].to_dict("records"):
    s = f"PASS {r['comparison']} | {r['entry']} | {r['better']} better than {r['other']}" + (" | POSITIVE IN ALL 4" if r["positive_all4"] else "")
    for side in ("better", "other"):
        s += f"\n  {r[side]}: " + " ; ".join(f"{z} y{y} {r[f'{side}_{z}_y{y}_n']} trades {r[f'{side}_{z}_y{y}_w']}W {r[f'{side}_{z}_y{y}_net']:+.0f}p ({r[f'{side}_{z}_y{y}_per']:+.2f}/trade)" for z, y in CELLS)
    lines.append(s)
lines.append("positive in all four: " + (", ".join(f"{r.comparison} {r.entry} {r.better}" for r in C[C.positive_all4].itertuples()) or "none"))
(HERE / "tables/report_lines.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
