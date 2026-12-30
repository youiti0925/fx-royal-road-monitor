"""Looked gate: no trade may be counted unless the AI has written, for THAT trade's picture, whether it would enter and why.

Owner M469-M471 (2026-12-29): the AI said "I look at the pictures" but had opened 4 of 51 before counting, and had
not asked "is this a place to enter at all". A promise does not fix that; this stops the scoring script instead.

Usage in a scoring script, after conditions_gate.require(FOLDER):
    import looked_gate; looked_gate.require(FOLDER, names)      # names = one name per trade that will be counted

FOLDER/LOOKED.csv, one row per trade, written by the AI after opening the picture:
    name,picture,sha256,enter,reason
      picture = path (from the repo root) of that trade's picture, drawn BEFORE the outcome (no after-entry bars needed)
      sha256  = hash of the picture file as it was when looked at (a redrawn picture must be looked at again)
      enter   = yes | no      (looking only at the picture: would I enter here?)
      reason  = what is seen in THIS picture (at least 20 characters; the same sentence may not be reused)
The script stops when: a counted trade has no row, the picture is missing or changed, a reason is short or reused,
or any counted trade has enter=no (fix the rules or drop the trade by a rule, then draw and look again).
Since 2026-12-30 (owner M497): trades with enter=no may be counted BESIDE the enter=yes ones (never mixed into one
figure without saying so) only if FOLDER/OWNER_COUNT_NO.csv has a row  message,quote  whose quote is found verbatim
in that owner message. The banner then says how many were yes and how many no. Every trade still needs its own row.
This cannot prove the picture was looked at; it makes every trade carry a written reason the owner can check against the picture.
"""
import csv, hashlib, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def count_no_allowed(folder):
    p = Path(folder) / "OWNER_COUNT_NO.csv"
    if not p.is_file():
        return False
    import conditions_gate
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m, q = ((r.get(c) or "").strip() for c in ("message", "quote"))
            text = conditions_gate.owner_message(m)
            if len(q) >= 4 and text is not None and q in text:
                return True
    return False


def check(folder, names):
    allow_no, n_no = count_no_allowed(folder), 0
    p = Path(folder) / "LOOKED.csv"
    if not p.is_file():
        return [f"{p} がない(1 枚ずつ見た記録がない)"], ""
    with open(p, encoding="utf-8") as f:
        rows = {r["name"].strip(): r for r in csv.DictReader(f)}
    bad, seen, n = [], {}, 0
    for k in names:
        r = rows.get(str(k))
        if r is None:
            bad.append(f"{k}: 見た記録がない"); continue
        pic = ROOT / (r.get("picture") or "").strip()
        if not pic.is_file():
            bad.append(f"{k}: 絵がない({r.get('picture')})"); continue
        if hashlib.sha256(pic.read_bytes()).hexdigest() != (r.get("sha256") or "").strip():
            bad.append(f"{k}: 絵が、見た時と変わっている(見直しが要る)"); continue
        why = (r.get("reason") or "").strip()
        if len(why) < 20:
            bad.append(f"{k}: 理由が短い"); continue
        if why in seen:
            bad.append(f"{k}: 理由が {seen[why]} と同じ文(1 枚ずつ書く)"); continue
        seen[why] = k
        e = (r.get("enter") or "").strip()
        if e not in ("yes", "no"):
            bad.append(f"{k}: enter が yes/no でない"); continue
        if e == "no":
            if not allow_no:
                bad.append(f"{k}: 絵を見て「入らない」と書いた場面が、数える中に入っている"); continue
            n_no += 1; continue
        n += 1
    if allow_no:
        return bad, (f"【絵の点検】数える {len(list(names))} 回すべて、1 枚ずつ絵を見て理由を書いた。"
                     f"「入る」{n} 枚・「入らない」{n_no} 枚(所有者 M497 により並べて数える。混ぜた数字は全体と明記)。")
    return bad, f"【絵の点検】数える {len(list(names))} 回すべて、1 枚ずつ絵を見て「入る」と理由を書いた({n} 枚)。"


def require(folder, names):
    names = [str(x) for x in names]
    bad, banner = check(folder, names)
    if bad:
        sys.exit("絵の点検で停止(結果は出さない):\n  " + "\n  ".join(bad[:60]) + (f"\n  …ほか {len(bad)-60} 件" if len(bad) > 60 else ""))
    print(banner, flush=True)
    return banner
