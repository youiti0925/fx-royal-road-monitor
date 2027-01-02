"""失敗の履歴(所有者 M746「失敗の履歴も残しておいて / 同じミスしないためにね」)。一覧は docs/research/MISTAKES.csv。

find : python3 -B scripts/mistakes.py find 利確 始値     … 言葉で探す
kinds: python3 -B scripts/mistakes.py kinds             … 種類ごとの数と、止める物が無い数
kind : python3 -B scripts/mistakes.py kind 決め打ち      … その種類を全部
add  : python3 -B scripts/mistakes.py add kind=決め打ち route=王道 what=… effect=… found_by=… cause=… fix=… guard=無い ref="FIX 288" quote=…   … 1 行足す(番号は自動。足りない所があれば足さない)
hook : 係に仕事を渡す直前に動く(PreToolUse)。渡す文に近い昔の失敗を 5 つまで出す。止めはしない
code : プログラムを書く・直す直前に動く(PreToolUse)。AI 本人にも係にも、近い昔の失敗と、前に試した似た事を出す(M748「次からは有利な時は見るの？」)。
       見るかどうかを AI の気分に任せないため。同じファイルは 6 時間に 1 度だけ。止めはしない
中身が正しいかは機械では分からない。書き忘れは tests/test_mistakes.py がコミットの前に止める。
"""
import csv
import json
import math
import re
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = "docs/research/MISTAKES.csv"
HISTORY = "docs/research/FIX_HISTORY.md"
COLS = ["id", "date", "route", "kind", "what", "effect", "found_by", "cause", "fix", "guard", "ref", "quote"]
ROUTES = ("王道", "線と箱", "ボリンジャー", "1分スキャル", "進め方", "そのほか")
KINDS = {  # 種類: 仕事の前に確かめる事(1 文)
    "先の足が混じる": "入る時刻より後の足を全部消して、もう 1 度作り、同じ答えになるか見る",
    "決め打ち": "全部 ○・全部 × の列を探す。あれば、本当に調べているかコードの行を開く",
    "古い値・古い表": "どの表のどの列から取ったかを書き、今の表(場面・入る時刻・利確)と id で結んで比べる",
    "決め方が2つ": "同じ言葉(抜け・直近・反対側など)を、ほかの所がどう決めているか先に探し、1 つにそろえる",
    "時刻・値段のずれ": "足の時刻が始まりか終わりか、買値か売値か、入る時刻の値かを、1 行を手でたどって見る",
    "もうけの数え方": "tests/test_known_mistakes.py に手の答えの場面を足し、2 つの道具が同じか見る",
    "計算の間違い": "別の書き方でもう 1 度計算し、違いの数を出す。答えの分かる小さい例でも見る",
    "絵と中身が違う": "絵の印を 1 つ、表と 5 分足の数字で確かめる",
    "絵を見ていない・見落とし": "何枚のうち何枚を開いたか数え、1 枚ずつ理由を書く",
    "資料・所有者の言葉と違う": "資料の文と所有者の原文を開いて、横に並べる",
    "確かめの仕組みが働かない": "わざと間違えた物を入れて、止まるか見る",
    "データの穴": "足の無い時間と、足りない行の数を先に数える",
    "報告の間違い": "何から数えたか・終わっていない事・悪い事を先に書く",
    "係への頼み方・同時作業": "書き込む場所・使う表・名前を 1 つに決めて渡す。上書きさせない",
    "止める条件の足しすぎ": "止めずに ○× の列にする。回数が減ったら止まる",
    "そのほか": "同じ事が前に無かったか、find で探す",
}
NO_GUARD = "無い"
SINCE = 288                          # この番号からの直しは、失敗の一覧とのつながりを必ず書く
WORD = re.compile(r"間違|誤り|見落と|漏れ|決め打ち|食い違|混じって|ずれて")
ROUTE_WORDS = {"線と箱": r"別ルート|線と箱|dride|v8_timing|v9_maride", "ボリンジャー": r"ボリンジャー|bb_|バンド", "1分スキャル": r"スキャル|scalp"}   # 直しの記録にこの言葉が無ければ、手法の名前が違う
LINK = re.compile(r"失敗の一覧[::]\s*((?:F\d+[、,・\s]*)+|なし)")


def rows(root=ROOT):
    p = Path(root) / LIST
    return list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else []


def problems(root=ROOT):
    """一覧の書き方と、直しの記録からのつながりを見る。-> 直す事の一覧"""
    root = Path(root)
    R, out = rows(root), []
    if not R:
        return [f"{LIST} が無いか空"]
    ids = [r["id"] for r in R]
    out += [f"同じ番号が 2 つ: {i}" for i, n in Counter(ids).items() if n > 1]
    for r in R:
        i = r["id"]
        if not re.fullmatch(r"F\d+", i): out.append(f"番号の形が違う: {i}")
        out += [f"{i}: {c} が空" for c in COLS if c != "date" and not (r.get(c) or "").strip()]
        if r["kind"] not in KINDS: out.append(f"{i}: 種類「{r['kind']}」が決まりに無い")
        if r["route"] not in ROUTES: out.append(f"{i}: 手法「{r['route']}」が決まりに無い")
        if r["guard"] != NO_GUARD:
            out += [f"{i}: 止める物 {g} が無い" for g in r["guard"].split() if not (root / g).exists()]
    h, text = root / HISTORY, {}
    for part in re.split(r"(?m)^(?=## \d+\.)", h.read_text(encoding="utf-8") if h.exists() else "")[1:]:
        n = int(re.match(r"## (\d+)", part)[1]); text[n] = part
        if n < SINCE: continue
        m = LINK.search(part)
        if not m and WORD.search(part):
            out.append(f"直しの記録 {n}: 間違いの話があるのに「失敗の一覧: F番号」か「失敗の一覧: なし」が無い")
        if m and m[1] != "なし":
            out += [f"直しの記録 {n}: {f} が一覧に無い" for f in re.findall(r"F\d+", m[1]) if f not in ids]
    for r in R:
        m = re.match(r"FIX (\d+)", r["ref"])
        if m and r["route"] in ROUTE_WORDS and not re.search(ROUTE_WORDS[r["route"]], text.get(int(m[1]), "")):
            out.append(f"{r['id']}: 手法が「{r['route']}」だが、直しの記録 {m[1]} にその手法の話が無い")
    return out


def grams(s):
    """言葉の切れ目が無い日本語なので、漢字・カタカナ・英字の続きと、その中の 2 文字を見る。"""
    out = set()
    for w in re.findall(r"[一-龥々]{2,}|[ァ-ヴー]{2,}|[A-Za-z]\w+", s):
        out.add(w)
        if re.match(r"[一-龥々]", w): out |= {w[i:i + 2] for i in range(len(w) - 1)}
    return out


def near(text, R, top=5):
    docs = [grams(" ".join((r["kind"], r["what"], r["cause"], r["fix"]))) for r in R]
    df = Counter(g for d in docs for g in d)
    q = grams(text)
    score = [(sum(math.log(len(R) / df[g]) for g in q & d) / (4 + len(d)) ** .5, k) for k, d in enumerate(docs)]
    out, seen = [], Counter()
    for s, k in sorted(score, key=lambda x: (-x[0], -x[1])):
        if s <= 0 or len(out) >= top: break
        if seen[R[k]["kind"]] >= 2: continue                # 同じ種類ばかりにしない
        seen[R[k]["kind"]] += 1
        out.append(R[k])
    return out


def line(r):
    g = "" if r["guard"] == NO_GUARD else f" / 止める物: {r['guard']}"
    return f"{r['id']} {r['date']}【{r['route']}】{r['kind']}: {r['what']} → {r['fix']}{g}({r['ref']})"


def last20(said, root=ROOT):
    """王道の仕事を渡す時、最後に 1 回だけ見る場面の番号を出す(F717 F808)。"""
    p = Path(root) / "research_pdca/v7_scenes/FINAL20B.md"
    if not p.exists() or not ("v7_scenes" in said or "王道" in said or "step_" in said): return ""
    got = [x for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("- 20 場面:")]
    return "最後に 1 回だけ見る場面。絵・例・手の答えに使わせない(渡す文に書く):" + got[0].split(":", 1)[1] if got else ""


def hook():
    try:
        d = json.load(sys.stdin).get("tool_input", {})
    except ValueError:
        return 0
    said = str(d.get("message") or d.get("prompt") or d.get("script") or "")
    got = near(said, rows())
    keep = last20(said)
    if got or keep:
        kinds = list(dict.fromkeys(r["kind"] for r in got))
        text = "前にあった近い失敗(渡す文に、確かめ方が入っているか見る):\n" + "\n".join(line(r) for r in got) + "\n確かめ方: " + " / ".join(KINDS[k] for k in kinds if k in KINDS)
        text += "\n" + keep if keep else ""
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}}, ensure_ascii=False))
    return 0


SEEN = ".claude/state/code_seen.json"        # どのファイルで、いつ出したか
AGAIN = 6 * 3600


def target(name, d):
    """書く・直す相手の .py と、中身。読むだけの命令なら ("", "")"""
    if name in ("Write", "Edit"):
        p = str(d.get("file_path") or "")
        return (p, str(d.get("content") or d.get("new_string") or "")) if p.endswith(".py") else ("", "")
    c = str(d.get("command") or "")
    m = re.search(r">>?\s*[\"']?([\w./~-]+\.py)\b", c) or re.search(r"\bsed\s+-i\b.*?([\w./~-]+\.py)\b", c)
    if not m and re.search(r"write_text\(|open\([^)]*,\s*[\"'][wa]", c): m = re.search(r"=\s*[\"']([\w./~-]+\.py)[\"']", c)
    return (m[1], c) if m else ("", "")


def words(path, body):
    """説明の文と注だけを見る(変数の名前で似ているとしない)。"""
    return Path(path).stem.replace("_", " ") + " " + " ".join(re.findall(r"[^\x00-\x7f][^\n\"']*", body))


def code(root=ROOT, now=None):
    try:
        x = json.load(sys.stdin); path, body = target(x.get("tool_name", ""), x.get("tool_input", {}))
    except (ValueError, AttributeError):
        return 0
    if not path or "scratchpad" in path or path.startswith("/tmp"): return 0
    now, f, name = now or time.time(), Path(root) / SEEN, Path(path).name
    try: seen = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError): seen = {}
    if now - seen.get(name, 0) < AGAIN: return 0
    got = near(words(path, body), rows(root), 3)
    if not got: return 0
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({k: v for k, v in seen.items() if now - v < AGAIN} | {name: now}), encoding="utf-8")
    text = f"{name} を書く前に見る。前にあった近い失敗:\n" + "\n".join(line(r)[:220] for r in got) + "\n確かめ方: " + " / ".join(dict.fromkeys(KINDS[r["kind"]] for r in got if r["kind"] in KINDS))
    past = tried(words(path, body), root) if "research_pdca" in path else []      # 道具や試験には、試した事は関係ない
    if past: text += "\n前に試した似た事(開く: python3 -B scripts/exp.py show 番号):\n" + "\n".join(f"{r['id']} {r['title'][:110]}" for r in past)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}}, ensure_ascii=False))
    return 0


def tried(text, root=ROOT, top=2):
    """結果の一覧の題で近い物。題に 2 つ以上の同じ言葉がある物だけ。"""
    p = Path(root) / "docs/research/EXPERIMENTS.csv"
    R = list(csv.DictReader(p.open(encoding="utf-8", newline=""))) if p.exists() else []
    docs = [grams(r["title"]) for r in R]; df = Counter(g for d in docs for g in d); q = grams(text)
    score = sorted(((sum(math.log(len(R) / df[g]) for g in q & d) / (4 + len(d)) ** .5, k) for k, d in enumerate(docs) if len(q & d) >= 2), reverse=True)
    return [R[k] for s, k in score[:top] if s > 0]


def add(pairs, root=ROOT):
    R = rows(root)
    r = dict.fromkeys(COLS, "") | dict(x.split("=", 1) for x in pairs)
    r["id"], r["date"] = f"F{max([int(x['id'][1:]) for x in R] or [0]) + 1:03d}", r["date"] or date.today().isoformat()
    miss = [c for c in COLS if not r[c].strip()] + [c for c in r if c not in COLS]
    if miss or r["kind"] not in KINDS or r["route"] not in ROUTES:
        print("足していない。空か決まりに無い:", miss, r["kind"], r["route"]); return 1
    with (Path(root) / LIST).open("a", encoding="utf-8", newline="") as h:
        csv.DictWriter(h, COLS, lineterminator="\n").writerow(r)
    print(line(r)); return 0


def main(a):
    R = rows()
    if a[:1] == ["add"]: return add(a[1:])
    if a[:1] == ["hook"]: return hook()
    if a[:1] == ["code"]: return code()
    if a[:1] == ["check"]:
        p = problems(); print("\n".join(p) if p else f"よい({len(R)} 件)"); return 1 if p else 0
    if a[:1] == ["find"]:
        hit = [r for r in R if all(w in " ".join(r.values()) for w in a[1:])]
        print(f"{len(hit)} 件"); print("\n".join(map(line, hit))); return 0
    if a[:1] == ["kind"]:
        print("\n".join(line(r) for r in R if r["kind"] == a[1])); return 0
    n, z = Counter(r["kind"] for r in R), Counter(r["kind"] for r in R if r["guard"] == NO_GUARD)
    for k, v in n.most_common(): print(f"{k}: {v} 件(機械で止める物が無い {z[k]})… {KINDS.get(k, '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
