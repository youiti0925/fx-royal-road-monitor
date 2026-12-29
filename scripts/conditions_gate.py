"""Conditions gate: a result may not be printed without saying which required items were used.

Usage, first lines of any script that scores or counts results:
    import conditions_gate; conditions_gate.require(FOLDER)

FOLDER/CONDITIONS_USED.csv must have one row for EVERY entry/exit item of
research_pdca/materials/CORE.csv (all rows except step=process and kind=show_owner):
    id,in_reading,note,requirement      in_reading = in | part | no ; note required for part/no
Missing file, missing id, unknown status or empty note -> the script stops.
Otherwise the banner (how many of the items are in) is printed before any result and returned,
so the count always travels with the numbers. This does not replace study_gate.py.
"""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "research_pdca/materials/CORE.csv"


def required_ids():
    with open(CORE, encoding="utf-8") as f:
        return [r["id"] for r in csv.DictReader(f) if r["step"] != "process" and r["kind"] != "show_owner"]


def check(folder):
    """-> (problems, banner)."""
    p = Path(folder) / "CONDITIONS_USED.csv"
    if not p.is_file():
        return [f"{p} がない"], ""
    with open(p, encoding="utf-8") as f:
        rows = {r["id"].strip(): r for r in csv.DictReader(f)}
    bad, n = [], {"in": 0, "part": 0, "no": 0}
    ids = required_ids()
    for k in ids:
        r = rows.get(k)
        if r is None:
            bad.append(f"{k}: 行がない"); continue
        st = (r.get("in_reading") or "").strip()
        if st not in n:
            bad.append(f"{k}: in_reading が in/part/no でない"); continue
        if st != "in" and not (r.get("note") or "").strip():
            bad.append(f"{k}: {st} なのに理由がない"); continue
        n[st] += 1
    out = [k for k in ids if k in rows and rows[k].get("in_reading", "").strip() == "no"]
    banner = (f"【条件の点検】資料の必須 {len(ids)} 項目のうち、入っている {n['in']}・半分 {n['part']}・入っていない {n['no']}。"
              + ("" if n["no"] == 0 and n["part"] == 0 else " ※全部の条件での評価ではない。")
              + (f" 入っていない: {' '.join(out)}" if out else ""))
    return bad, banner


def require(folder):
    bad, banner = check(folder)
    if bad:
        sys.exit("条件の点検で停止(結果は出さない):\n  " + "\n  ".join(bad))
    print(banner, flush=True)
    return banner


if __name__ == "__main__":
    require(sys.argv[1])
