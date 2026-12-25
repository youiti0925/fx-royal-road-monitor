"""AI が自分の絵を見たことの確かめ(CORE K61)。絵ごとに「何が見えるか・何がおかしいか」の記録が要る。
記録は絵の中身の指紋(sha256)に結び付くので、絵を作り直したら見直すまで通らない。
使い方: python selfcheck.py <絵のフォルダ> <記録.csv>   全部そろえば終了 0"""
import csv
import hashlib
import sys
from pathlib import Path

COLUMNS = ("chart", "sha256", "lines", "entry", "stop", "target", "wrong")


def unchecked(charts, notes):  # CORE K61
    """CORE K61: 見ていない絵(記録が無い・指紋が違う・欄が空)の一覧。空でなければ「確かめた」と言えない。"""
    path = Path(notes)
    rows = {}
    if path.exists():
        with open(path, encoding="utf-8-sig") as f:
            rows = {r["chart"]: r for r in csv.DictReader(f)}
    out = []
    for p in sorted(Path(charts).glob("*.png")):
        r = rows.get(p.name)
        if r is None:
            out.append(f"{p.name}: 見た記録が無い")
        elif r.get("sha256") != hashlib.sha256(p.read_bytes()).hexdigest():
            out.append(f"{p.name}: 記録の後で絵が変わった")
        elif not all((r.get(c) or "").strip() for c in COLUMNS):
            out.append(f"{p.name}: 空の欄がある")
    if not list(Path(charts).glob("*.png")):
        out.append("絵が無い")
    return out


if __name__ == "__main__":
    bad = unchecked(sys.argv[1], sys.argv[2])
    print("\n".join(bad) if bad else "全部の絵に、見た記録がある")
    sys.exit(1 if bad else 0)
