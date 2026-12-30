"""Conditions gate: a result may not be printed without saying which required items were used.

Usage, first lines of any script that scores or counts results:
    import conditions_gate; conditions_gate.require(FOLDER)

FOLDER/CONDITIONS_USED.csv must have one row for EVERY entry/exit item of
research_pdca/materials/CORE.csv (all rows except step=process and kind=show_owner):
    id,in_reading,note,requirement      in_reading = in | part | no ; note required for part/no
Missing file, missing id, unknown status or empty note -> the script stops.
Otherwise the banner (how many of the items are in) is printed before any result and returned,
so the count always travels with the numbers. This does not replace study_gate.py.

Since 2026-12-29 (owner M452-M454): an item that is "part" or "no" also stops the script, unless
FOLDER/OWNER_EXEMPT.csv has a row  id,message,quote  where `message` is an owner message id (e.g. M460)
and `quote` is text found verbatim inside that message in research_pdca/materials/owner_messages.txt.
Only the owner's own words can let a result be counted with an item missing.

Since 2026-12-30 (owner M502, M507): a route built from a DIFFERENT material of the owner (not the royal road)
uses that material's own item list instead of CORE.csv, but only if FOLDER/OWNER_ROUTE.csv has one row
items_file,message,quote  where items_file is a csv inside FOLDER with an `id` column and `quote` is found
verbatim in that owner message. Without that row the 45 CORE items apply as before. The banner names the list used.
"""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "research_pdca/materials/CORE.csv"


def required_ids():
    with open(CORE, encoding="utf-8") as f:
        return [r["id"] for r in csv.DictReader(f) if r["step"] != "process" and r["kind"] != "show_owner"]


OWNER = ROOT / "research_pdca/materials/owner_messages.txt"


def owner_message(mid):
    """text of one owner message (between its ===== header and the next), or None."""
    out, on = [], False
    for line in OWNER.read_text(encoding="utf-8").splitlines():
        if line.startswith("===== "):
            if on: break
            on = line.split("|")[0].replace("=", "").strip() == mid
            continue
        if on: out.append(line)
    return "\n".join(out) if on or out else None


def exemptions(folder):
    """-> ({id: message id}, problems). A row counts only if its quote is really in that owner message."""
    p = Path(folder) / "OWNER_EXEMPT.csv"
    ok, bad = {}, []
    if not p.is_file():
        return ok, bad
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            k, m, q = ((r.get(c) or "").strip() for c in ("id", "message", "quote"))
            text = owner_message(m)
            if not k or len(q) < 4 or text is None or q not in text:
                bad.append(f"{k or '?'}: OWNER_EXEMPT の引用が所有者の言葉({m})の中にない"); continue
            ok[k] = m
    return ok, bad


def route_items(folder):
    """-> (ids or None, label, problems). Own item list of a non-royal-road route, allowed only by the owner's words."""
    p = Path(folder) / "OWNER_ROUTE.csv"
    if not p.is_file():
        return None, "", []
    with open(p, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 1:
        return None, "", ["OWNER_ROUTE.csv は 1 行だけ"]
    name, m, q = ((rows[0].get(c) or "").strip() for c in ("items_file", "message", "quote"))
    text = owner_message(m)
    items = (Path(folder) / name).resolve()
    if len(q) < 4 or text is None or q not in text:
        return None, "", [f"OWNER_ROUTE の引用が所有者の言葉({m})の中にない"]
    if not name or Path(folder).resolve() not in items.parents or not items.is_file():
        return None, "", ["OWNER_ROUTE の items_file が調査フォルダの中にない"]
    with open(items, encoding="utf-8") as f:
        ids = [(r.get("id") or "").strip() for r in csv.DictReader(f)]
    ids = [k for k in ids if k]
    if len(ids) < 5 or len(set(ids)) != len(ids):
        return None, "", ["OWNER_ROUTE の項目の一覧が短い、または id が重なっている"]
    return ids, f"(王道ではない別ルート。項目は {name}、所有者 {m})", []


def check(folder):
    """-> (problems, banner)."""
    p = Path(folder) / "CONDITIONS_USED.csv"
    if not p.is_file():
        return [f"{p} がない"], ""
    with open(p, encoding="utf-8") as f:
        # 1 行目の注意書き(# の行)は読み飛ばす。前は KeyError で落ちて、理由を言わずに止まっていた。
        rows = {(r.get("id") or "").strip(): r for r in csv.DictReader(x for x in f if not x.startswith("#"))}
    bad, n = [], {"in": 0, "part": 0, "no": 0}
    ids, label, rbad = route_items(folder)
    if rbad:
        return rbad, ""
    if ids is None:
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
    ex, exbad = exemptions(folder)
    bad += exbad
    for k in ids:
        st = (rows.get(k) or {}).get("in_reading", "").strip()
        if st in ("part", "no") and k not in ex:
            bad.append(f"{k}: {st}。全部入るか、所有者の言葉での免除(OWNER_EXEMPT.csv)がないと数えない")
    out = [k for k in ids if k in rows and rows[k].get("in_reading", "").strip() == "no"]
    banner = (f"【条件の点検】資料の必須 {len(ids)} 項目のうち、入っている {n['in']}・半分 {n['part']}・入っていない {n['no']}。"
              + ("" if n["no"] == 0 and n["part"] == 0 else " ※全部の条件での評価ではない。")
              + (f" 入っていない: {' '.join(out)}" if out else "")
              + (f" 所有者の免除: {' '.join(f'{k}({m})' for k, m in sorted(ex.items()))}" if ex else "")
              + label)
    return bad, banner


def require(folder):
    bad, banner = check(folder)
    if bad:
        sys.exit("条件の点検で停止(結果は出さない):\n  " + "\n  ".join(bad))
    print(banner, flush=True)
    return banner


if __name__ == "__main__":
    require(sys.argv[1])
