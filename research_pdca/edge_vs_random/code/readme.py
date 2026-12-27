"""writes ../README.md from tables/edge_rows.csv"""
from pathlib import Path
import pandas as pd

H = Path(__file__).resolve().parents[1]
d = pd.read_csv(H / "tables/edge_rows.csv", encoding="utf-8-sig").fillna({"reading": "", "part": "", "verdict": ""})
e = d[(d.eligible == 1) & ~d.measure.str.endswith("nocost")].copy()
e["sig"] = [f"{a}|{b}|{c!r}|{x!r}|{y!r}" for a, b, c, x, y in zip(e.measure, e.n, e.value, e.baseline, e["diff"])]
u = e.drop_duplicates("sig")
nc = d[d.measure.str.endswith("nocost")].assign(measure=lambda x: x.measure.str.replace("_nocost", ""))
K = ["section", "list", "reading", "part", "size", "measure"]
u = u.merge(nc[K + ["diff", "verdict"]].rename(columns={"diff": "diff_nc", "verdict": "verdict_nc"}), on=K, how="left")


def table(x):
    out = ["| row | size | measure | n y1/y2 | per week (day) | list vs random | diff (y1 / y2) | p / p_week | spread added back |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in x.itertuples():
        name = " / ".join(v for v in (r.section + " " + r.list, r.reading, r.part) if v)
        freq = "-" if pd.isna(r.per_week) else f"{r.per_week:.1f} ({r.per_day:.2f})"
        val = "yes minus no" if pd.isna(r.value) else f"{r.value:.3f} vs {r.baseline:.3f}"
        extra = "" if pd.isna(r.diff_nc) else f"{r.diff_nc:+.3f}{'' if r.verdict_nc == r.verdict else ' (flag gone)'}"
        out.append(f"| {name} | {r.size} | {r.measure} | {r.n_y1}/{r.n_y2} | {freq} | {val} | {r.diff:+.3f} ({r.diff_y1:+.3f} / {r.diff_y2:+.3f}) "
                   f"| {r.p:.3f} / {r.p_week:.3f} | {extra} |")
    return "\n".join(out)


f = u[(u.verdict != "") & (u.p_week <= .01)].sort_values(["p_week", "p", "diff"])
counts = u.groupby("section").verdict.value_counts().unstack(fill_value=0)
rows = "\n".join(f"| {s} | {len(x)} | {len(x) * .01:.1f} | {(x.verdict == 'edge').sum()} | {(x.verdict == 'worse').sum()} |"
                 f" {((x.verdict == 'edge') & (x.p_week <= .01)).sum()} | {((x.verdict == 'worse') & (x.p_week <= .01)).sum()} |"
                 for s, x in u.groupby("section"))
text = f"""# Entries against random entries (experiment, not the royal-road result)

USDJPY, entries 2022-02-11..2023-01-31 (y1) and 2023-02-01..2024-01-31 (y2). Rules in `PLAN.md`. `study_gate.py` not passed.

## Answer first
- **{len(d[K[:-1]].drop_duplicates())} rows, {len(u)} distinct eligible tests. Flagged: {(u.verdict == 'edge').sum()} better than random, {(u.verdict == 'worse').sum()} worse. Chance alone: about {len(u) * .01:.0f} in total.** With week clustering (p_week<=0.01): {((u.verdict == 'edge') & (u.p_week <= .01)).sum()} better, {((u.verdict == 'worse') & (u.p_week <= .01)).sum()} worse. The tests overlap heavily, so the chance count is rough.
- **No main big or small list (pooled ladders) shows an edge for the pattern, triangle or slant-line methods.** Original pattern, main line: small sym2 0.448 vs random 0.444; big 0.568 vs 0.507 (n 38+36, p 0.36).
- **The one repeated, two-year edge: the first touch of the 50-61.8% zone with no pattern (C visit only), small waves.** Symmetric win +3 to +7 points (p 0.001-0.008) in push / turn / swing waves (these three are nearly the same scenes, not three proofs). Spread does not explain it. It is still below 50% (43-51%), so it does not pay at a 1:1 exit, and the 12/48/192-bar moves mostly do not pass.
- Adding a pattern, flip line or gates to the zone touch adds no edge; several of those versions are worse on move 48 (small).
- Smaller flags, each one of many: 1h-line break entries (small, sym1 0.518 vs 0.408; about 2 a week); original pattern H1>M5 main line (sym2 0.590 vs 0.484, n 93+63); not stable across k.
- Rules that **subtract**: K42 "big candle in the entry direction" (small: move48 -1.5 ATR, move192 -3 ATR against random; yes minus no flagged; both years). The "next candle, preferred only, wick filter" versions of K42 are also worse on move48. Neck tilt 0.5-1 (big, sym2, only 14+13 entries).
- Rules that **add**: none reliably. The only yes-minus-no passes are K10 "daily/weekly line, 4h ATR" (big, only 11+14 entries on one side) and no flag for K27, K30 (2+/3 grounds), K49, K50, K53 depth, shape size, break vs return as "adds". "k30why same-height width 0.25" passes on sym1 only and loses the flag when p_week and spread are both considered.
- Reference entries (D): no edge. "Trend side only" looks worse on sym, but that disappears when the spread is added back (entries at 4h closes, where spread is wide). Pullback to the 20-bar average, prior-day break and 1h-average bounce: nothing.

## Frequency against the targets (big once a week, small several a day)
- Zone touch, small, push / turn / swing: 18.0 / 18.9 / 23.9 a week (3.6 / 3.8 / 4.8 a day). Meets "several a day".
- Original pattern main line: big 0.72 a week, small 8.2 a week (1.65 a day).

## Counts by section
| section | eligible distinct tests | expected by chance | better | worse | better, p_week<=.01 | worse, p_week<=.01 |
|---|---:|---:|---:|---:|---:|---:|
{rows}

## Ranked: better than random (p<=0.01 both ways, same sign both years)
{table(f[f.verdict == 'edge'])}

## Ranked: worse than random (same thresholds)
{table(f[f.verdict == 'worse'])}

sym{{k}} = share of target-before-stop at +-k ATR14 of the entry frame (bid/ask). move{{N}} = signed move after N entry bars in ATR, no cost.
All rows, including those not flagged: `tables/edge_rows.csv`.

## Limits
- One pair, two years, both already used for experiments. Nothing here is confirmed on unseen data.
- Baseline is not matched on volatility or on what price just did; the "spread added back" column only removes the cost part.
- Unresolved symmetric tests (no hit by 2024-01-31) are dropped.
- Lists come from the saved intermediate output of `deck_wave` (built on data to 2025-05 by code that uses only past bars).
  Zone visits were rebuilt on data ending 2024-01-31 and match exactly (`code/check_visits.py`); the other lists were not re-checked.
- Not tested: the two-sided pending-order scenes (no side), long2 "broken side only", EUR/other pairs.
- Rule columns were computed for the main-line lists only; `mainline2_*` enters as depth, neck tilt and shape size.
- Read: CLAUDE.md, LESSONS.md, owner_decisions M230-M243, experiment_1y and confirm_2023 READMEs and code, deck_wave code. Not read: owner material (CORE.csv, slides); no pictures looked at.

## Run
`python code/run.py <deck_wave intermediate dir> <scratch dir>` then `python code/summary.py`, `python code/readme.py`.
"""
(H / "README.md").write_text(text, encoding="utf-8")
print(len(f))
