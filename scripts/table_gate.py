"""数える表の門。古い値が残る・調べていない列がある、を数える前に止める(所有者 M746「同じミスしないためにね」)。

失敗の一覧で「決め打ち」と「古い値・古い表」が合わせて 78 件あり、止める物がほとんど無かった。
使い方(数えるスクリプトの最初): import table_gate; table_gate.require(調査フォルダ, 表)
調査フォルダの TABLE_SOURCES.csv に、表の列 1 つずつの出どころを書く:
    column,where,source,source_column,key,sha256,one_answer_reason
      where  = この出どころを使う行(例 形=e2)。全部なら空。1 つの列に何行書いてもよいが、表の全行をどれか 1 つが受け持つ
      sha256 = つないだ時の出どころの指紋。後で出どころが変わったら止まる(つなぎ直しが要る)
      one_answer_reason = その行で答えが 1 種類しか無い時の理由。20 字以上。書けるのは「場面を選んだ条件だから」など、調べた結果だけ
止まる時: 出どころが書いていない / 無い / つないだ後に変わった / 値が違う / 空の値がある / 1 種類しか無いのに理由が無い
分からない事: 出どころの値そのものが正しいか、理由が本当か。それは絵と別の計算で見る。
"""
import csv
import gzip
import hashlib
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = "TABLE_SOURCES.csv"
COLS = ["column", "where", "source", "source_column", "key", "sha256", "one_answer_reason"]


def read(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8", newline="") as h:
        return list(csv.DictReader(x for x in h if not x.startswith("#")))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(folder, table, must=()):
    """-> (直す事の一覧, 1 行の説明)。must = 出どころが必ず要る列の名前。空なら K で始まる 3 字の列ぜんぶ"""
    folder, T = Path(folder), read(table)
    if not (folder / LIST).is_file(): return [f"{folder / LIST} が無い(どの列をどの表から取ったかの記録が無い)"], ""
    if not T: return [f"{table} が空"], ""
    S, bad, cache = read(folder / LIST), [], {}
    names = list(must) or [c for c in T[0] if len(c) == 3 and c[0] == "K" and c[1:].isdigit()]
    for c in names:
        if c not in T[0]: bad.append(f"{c}: 表に無い"); continue
        mine, hold = [s for s in S if s["column"] == c], Counter()
        for s in mine:
            w = s["where"].strip().split("=", 1)
            part = [(n, r) for n, r in enumerate(T) if w == [""] or r.get(w[0]) == w[1]]
            hold.update(n for n, _ in part)
            p = ROOT / s["source"]
            if not p.is_file(): bad.append(f"{c}: 出どころが無い({s['source']})"); continue
            if p not in cache: cache[p] = (sha(p), read(p))
            if cache[p][0] != s["sha256"].strip(): bad.append(f"{c}: {p.name} が、つないだ後に変わっている(つなぎ直す)"); continue
            if cache[p][1] and not {s["key"], s["source_column"]} <= set(cache[p][1][0]): bad.append(f"{c}: {p.name} に列が無い"); continue
            V = {r[s["key"]]: r[s["source_column"]] for r in cache[p][1]}
            ng = [r[s["key"]] for _, r in part if V.get(r[s["key"]]) != r[c]]
            if ng: bad.append(f"{c}: {p.name} と値が違う {len(ng)} 行(例 {ng[0]})")
            kinds = Counter(r[c] for _, r in part)
            if "" in kinds: bad.append(f"{c}: 空の値 {kinds['']} 行")
            if len(kinds) == 1 and len(s["one_answer_reason"].strip()) < 20:
                bad.append(f"{c}: {s['where'] or '全部の行'} の {len(part)} 行が全部「{next(iter(kinds))}」。調べているか見て、理由を書く")
        if any(hold[n] != 1 for n in range(len(T))): bad.append(f"{c}: 出どころが 1 つに決まらない行が {sum(hold[n] != 1 for n in range(len(T)))} 行")
    return bad, f"数える表 {Path(table).name}: {len(T)} 行・{len(names)} 列。出どころと値が同じ、つないだ後の変わりなし"


def require(folder, table, must=()):
    bad, text = check(folder, table, must)
    if bad:
        print("数えない(表の門):\n" + "\n".join("- " + b for b in bad), file=sys.stderr); raise SystemExit(1)
    print(text); return text


if __name__ == "__main__":
    require(sys.argv[1], sys.argv[2], sys.argv[3:])
