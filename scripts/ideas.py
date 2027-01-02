"""良くなるかもしれない案の一覧(所有者 M774「良くなる可能性は全部試して記録残して」)。一覧は docs/research/IDEAS.csv。

list  : python3 -B scripts/ideas.py list [状態か言葉]   … 一覧を出す
count : python3 -B scripts/ideas.py count               … 状態ごとの数
add   : python3 -B scripts/ideas.py add title=… kind=… plain=… source=… state=… where=… result=… next=…
状態:
  まだ       … 作っていない
  作成中     … 係が作っている
  表あり     … 答えの列か場面の表は出来た。勝ち負けはまだ数えていない
  数えた     … 勝ち負けを数えた。result に「良い・悪い・分からない」と、結果の一覧のどこか
  やめた     … 数える前にやめた。result に理由(絵で目と合わない など)
  止めている … 所有者が止めた・順番が後
消さない。やめた案も残す。状態が変わったら行を書き直す。tests/test_ideas.py が空の欄と知らない状態を止める。
"""
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = "docs/research/IDEAS.csv"
COLS = ["id", "route", "kind", "title", "plain", "source", "state", "where", "result", "next"]
STATES = ("まだ", "作成中", "表あり", "数えた", "やめた", "止めている")
KINDS = ("入る所", "場面の選び方", "条件の見方", "損切り", "利確", "降り方", "賭け方", "ほかの通貨", "時間", "見方(別の表し方)", "そのほか")
ROUTES = ("王道", "線と箱", "ボリンジャー", "1分スキャル", "どれでも")


def rows(root=ROOT):
    p = Path(root) / LIST
    return list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else []


def problems(R):
    out, seen = [], set()
    for r in R:
        i = r.get("id") or "?"
        if i in seen: out.append(f"{i}: 番号が重なる")
        seen.add(i)
        for c in COLS:
            if not (r.get(c) or "").strip(): out.append(f"{i}: {c} が空")
        for c, ok in (("state", STATES), ("kind", KINDS), ("route", ROUTES)):
            if r.get(c) not in ok: out.append(f"{i}: {c} = {r.get(c)} は知らない言葉")
        if r.get("state") in ("数えた", "やめた") and (r.get("result") or "") in ("", "無し", "なし"): out.append(f"{i}: {r['state']} なのに結果・理由が無い")
    return out


def save(R, root=ROOT):
    with (Path(root) / LIST).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n"); w.writeheader(); w.writerows(R)


def main(a):
    R = rows()
    if not a or a[0] not in ("list", "count", "add"): sys.exit(__doc__)
    if a[0] == "count":
        for k, n in Counter(r["state"] for r in R).most_common(): print(k, n)
        print("全部", len(R)); return
    if a[0] == "list":
        for r in R:
            if len(a) < 2 or any(a[1] in r[c] for c in COLS): print(f"{r['id']}【{r['route']}】[{r['state']}|{r['kind']}] {r['title']}: {r['plain']} / 結果: {r['result']} / 次: {r['next']}")
        return
    n = dict(x.split("=", 1) for x in a[1:]); n["id"] = f"I{max([int(r['id'][1:]) for r in R] or [0]) + 1:03d}"
    bad = problems([*R, n])
    if bad: sys.exit("足していない: " + " / ".join(bad))
    save([*R, n]); print("足した", n["id"])


if __name__ == "__main__":
    main(sys.argv[1:])
