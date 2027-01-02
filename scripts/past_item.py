"""決まりを替える前に、同じ所を前に試していないかを探す(F791: 304・314 で絵を見てやめた案を、同じ日に 2 つ、もう 1 度決めた)。

使い方: python3 -B scripts/past_item.py K40 幅,近さ,pips      … 項目の番号と、どれか 1 つが入る言葉。言葉なしなら項目だけ
探す所: 直しの記録・絵を見た表(LOOK*.csv)・決めの一覧・失敗の一覧。見つからない時は「なし」と出る。
決めの一覧(TWO_RULES_DECISIONS_BY_DESIGNER.csv)の 83 番からは、理由の所に「前の記録:番号」か「前の記録:なし」が要る。tests/test_past_item.py が止める。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = "research_pdca/v7_scenes/TWO_RULES_DECISIONS_BY_DESIGNER.csv"
SINCE = 83
NEED = re.compile(r"前の記録[::]\s*(なし|[0-9F]+)")


def sources(root=ROOT):
    root = Path(root)
    return [root / "docs/research/FIX_HISTORY.md", *sorted((root / "research_pdca").rglob("LOOK*.csv")), root / DECISIONS, root / "docs/research/MISTAKES.csv"]


def find(item, words=(), root=ROOT, width=260):
    out, pat = [], re.compile(re.escape(item) + r"(?![0-9])")
    for p in sources(root):
        if not p.exists(): continue
        sec = ""
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.startswith("## "): sec = line[3:].split(" ")[0]
            if not pat.search(line) or (words and not any(w in line for w in words)): continue
            k = pat.search(line).start() if not words else min(line.find(w) for w in words if w in line)
            a = max(0, k - width // 2); out.append(f"{p.name}:{n} {sec} …{line[a:a + width]}…")
    return out


def undecided(text):
    """-> 前の記録を書いていない決めの番号(83 から)"""
    import csv
    import io
    return [r[0] for r in csv.reader(io.StringIO(text)) if r and r[0].isdigit() and int(r[0]) >= SINCE and not NEED.search(r[4] if len(r) > 4 else "")]


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    got = find(sys.argv[1], [w for w in ",".join(sys.argv[2:]).split(",") if w])
    try: print("\n".join(got) if got else "なし"); print(f"--- {len(got)} 件")
    except BrokenPipeError: pass
