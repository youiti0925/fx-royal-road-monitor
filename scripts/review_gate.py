"""Review gate: the next round may not be counted until EVERY trade of the previous counted round has been reviewed (CORE K59).

Owner M703 (2027-01-01) allowed the review to be written after counting. M704 asked for the risk of that. Risk: the
review is skipped and the next form is tried. This stops the next scoring script instead.

Usage in a scoring script:   import review_gate; review_gate.require(FOLDER, prev_round)     # None only for the first round
FOLDER/TRADES_<round>.csv : one row per counted trade, column  name
FOLDER/REVIEW_<round>.csv : one row per trade with the K59 questions, all filled:
    name,aligned,missing,should_not_enter,stop_bad,entry_bad,against_higher_tf,against_fundamentals,no_line_or_reason,pre_match
      pre_match = what LOOKED.csv said BEFORE the result, and whether it still holds (guards against after-the-fact reasons)
It cannot prove a review is thoughtful; it only makes skipping impossible.
"""
import csv
import sys
from pathlib import Path

COLS = ("aligned missing should_not_enter stop_bad entry_bad against_higher_tf against_fundamentals "
        "no_line_or_reason pre_match").split()


def _rows(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(folder, prev_round):
    folder = Path(folder)
    if prev_round is None:
        old = sorted(p.name for p in folder.glob("TRADES_*.csv"))
        return [f"前に数えた回がある({', '.join(old)})のに、最初の回と書いてある"] if old else []
    t, r = folder / f"TRADES_{prev_round}.csv", folder / f"REVIEW_{prev_round}.csv"
    if not t.is_file():
        return [f"{t.name} がない"]
    names = [(x.get("name") or "").strip() for x in _rows(t)]
    if not names or "" in names:
        return [f"{t.name} に名前のない行があるか、空"]
    if not r.is_file():
        return [f"{r.name} がない(振り返り 0 / {len(names)})"]
    done = {(x.get("name") or "").strip(): x for x in _rows(r)}
    bad = []
    for n in names:
        x = done.get(n)
        if x is None:
            bad.append(f"{n}: 振り返りがない")
        else:
            bad += [f"{n}: {c} が空" for c in COLS if not (x.get(c) or "").strip()]
    return bad


def require(folder, prev_round):
    bad = check(folder, prev_round)
    if bad:
        print(f"REVIEW GATE: 止めた。前の回の振り返りが終わっていない({len(bad)} 件)")
        for b in bad[:20]:
            print(" -", b)
        sys.exit(1)
