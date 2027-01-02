"""試した事をいつでも引き出す道具(所有者 M727「いつでも引き出せるのがすべて」)。

元は docs/research/RESULTS_LEDGER.md(結果の一覧)。1 件ずつに分け、
結果・原因・条件・プログラム・1 回ずつの表が今も git にあるかを付ける。写し間違いを作らないよう、文は書き直さない。
  python3 -B scripts/exp.py make          一覧 docs/research/EXPERIMENTS.csv を作り直す
  python3 -B scripts/exp.py find 言葉…     全部の言葉を含む回を出す
  python3 -B scripts/exp.py show 番号      その回の全文・使ったプログラム・表
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs/research/RESULTS_LEDGER.md"
OUT = ROOT / "docs/research/EXPERIMENTS.csv"
FILL = ROOT / "docs/research/EXPERIMENTS_FILL.csv"    # 一覧の文に無い原因・結果・プログラム・表。文書の行とその引用つき。無い物は「書いていない」
COLS = ["id", "title", "line", "code", "tables", "result", "cause", "can_rerun"]
SKIP = re.compile(r"流れ（|まとめ|読んだ|注意")


def blocks():
    """見出し(##・###)と「- 追記(…)」「- drideNNN(…)」「- r80(…)」を 1 件とする。"""
    out, cur = [], None
    for i, ln in enumerate(LEDGER.read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r"#{2,4} (.*)", ln) or re.match(r"- ((?:追記[(（]|dride\d+[a-z]?[(（]|r\d\d[(（]|\(悪かった方).*)", ln)
        if m:
            cur = None if SKIP.match(m.group(1)) else [i, m.group(1), [ln]]
            if cur:
                out.append(cur)
        elif cur:
            cur[2].append(ln)
    return out


def files():
    return set(subprocess.run(["git", "ls-files", "research_pdca"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n"))


def row(n, i, title, text, have):
    dirs = {d for d in re.findall(r"[a-z][a-z0-9_]+", title) if (ROOT / "research_pdca" / d).is_dir()} if i < 1400 else set()
    code, tabs = set(), set()
    for f in re.findall(r"([\w/]+\.(?:py|csv(?:\.gz)?|md))", text):
        hit = [h for h in have if h == f or h.endswith("/" + f)]
        (code if f.endswith(".py") else tabs if "csv" in f else set()).update(hit[:3])
    keys = set(re.findall(r"(?:dride\d+b?|\br\d\d\b)", title)) | {f"r{k}" for k in re.findall(r"第 ?(\d+)", title) if "ボリンジャー" in title}
    for h in have:
        b = h.split("/")[-1]
        if any(h.startswith(f"research_pdca/{d}/") for d in dirs) or any(re.match(k + r"(?!\d)", b) for k in keys):
            (code if h.endswith(".py") else tabs if re.search(r"\.csv(\.gz)?$", h) else set()).add(h)
    res = bool(re.search(r"(勝率|\d+ ?勝|pips|平均R)", text))
    cause = bool(re.search(r"(原因|負けた理由|教訓|悪かった|結論：(?!.*書いていない))", text))
    return {"id": f"E{n:03d}", "title": title[:110], "line": i, "code": ";".join(sorted(code)[:12]), "tables": ";".join(sorted(tabs)[:12]),
            "result": "ある" if res else "無い", "cause": "ある" if cause else "無い",
            "can_rerun": "プログラムと表" if code and tabs else "プログラムだけ" if code else "表だけ" if tabs else "見つからない"}


def fills(r):
    """その回の足し。見出しの文が違えば(番号がずれた時)使わない。"""
    if not FILL.exists():
        return []
    return [x for x in csv.DictReader(FILL.open(encoding="utf-8", newline="")) if x["id"] == r["id"] and x["title"] == r["title"]]


def pictures(title):
    """回の番号が名前に入っている絵(git にある物だけ)。古い調査は番号が無く、つながらない。"""
    keys = re.findall(r"dride\d+|\br\d\d\b", title) + ["r" + k for k in re.findall(r"第 ?(\d+) ?回", title) if "ボリンジャー" in title]
    have = subprocess.run(["git", "ls-files", "*.png"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    return [h for h in have if any(re.search(r"(?<![a-z0-9])" + k + r"(?!\d)", h) for k in keys)]


def make():
    have = files()
    rows = [row(n, i, t, "\n".join(b), have) for n, (i, t, b) in enumerate(blocks(), 1)]
    for r in rows:
        for x in fills(r):
            if x["埋める列"] in ("result", "cause") and r[x["埋める列"]] == "無い":
                r[x["埋める列"]] = "ある" if x["確かさ"] == "文書に書いてある" else "調べていない"
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows


def main(a):
    if a[:1] == ["make"]:
        from collections import Counter
        r = make()
        print(len(r), "件", *[Counter(x[k] for x in r) for k in ("result", "cause", "can_rerun")])
    elif a[:1] in (["find"], ["show"]) and len(a) > 1:
        rows = list(csv.DictReader(OUT.open(encoding="utf-8", newline="")))
        for r, (_, _, b) in zip(rows, blocks()):
            t = "\n".join(b)
            if a[0] == "show" and r["id"] == a[1]:
                print(t, "\n\nプログラム:", r["code"] or "見つからない", "\n表:", r["tables"] or "見つからない")
                for x in fills(r):
                    print(f"足し({x['埋める列']}・{x['確かさ']}):", x["書く文"], f"[{x['根拠の文書']} {x['行']} 行]" if x["行"] else "")
                pics = pictures(r["title"])
                print("絵:", len(pics), "枚", *pics[:5])
            if a[0] == "find" and all(w in t for w in a[1:]):
                print(r["id"], f"[結果{r['result']}・原因{r['cause']}・{r['can_rerun']}]", r["title"])
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
