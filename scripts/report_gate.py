"""所有者への返事を、出し終える時に点検する(Stop hook。所有者 M562-M569、LESSONS 27)。
1. 「約束どおり」「頼まれたとおり」等と書くなら、所有者の言葉の原文が「」で同じ返事に要る。
2. 不具合が残る間に 131 回の数字を書くなら、直す前のプログラムの場面だと同じ返事に要る。
引っかかれば、返事を終わらせず訂正させる。言葉の点検だけで、うその全部は見つけられない。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIM = re.compile(r"約束(した)?(の)?(どおり|とおり|通り)|約束を(守|果た)|(頼まれた|言われた|指示の?)(どおり|とおり|通り)")
OLD = re.compile(r"131\s*回")
OLD_NOTE = re.compile(r"直す前の(古い)?プログラム|古いプログラム")


def flat(s):
    return re.sub(r"\s+", "", s)


def owner_words(text):
    """記録の見出し行(AI が書いた説明)を除いた、所有者の言葉だけ。"""
    return flat("\n".join(x for x in text.splitlines() if not x.startswith("=====")))


def problems(message, owner, open_defects):
    quotes = re.findall(r"「([^」]+)」", message) + re.findall(r"^>\s*(.+)$", message, re.M)
    body = re.sub(r"「[^」]*」|^>.*$|`[^`]*`", "", message, flags=re.M)
    out = []
    if CLAIM.search(body) and not any(len(flat(q)) >= 6 and flat(q) in owner_words(owner) for q in quotes):
        out.append("「約束・頼まれた」と書いたが、所有者の言葉の原文がない。owner_messages.txt を開いて引用するか、「私が自分で決めた」と訂正する。")
    if open_defects and OLD.search(body) and not OLD_NOTE.search(body):
        out.append("131 回の数字を書いたが、直す前のプログラムが見つけた正しくない土台だと書いていない。それを書いて訂正する。")
    return out


def picture_problems(message):
    """所有者 M676 M677「絵全部見るんだよ どのルートも」「頼むから絵見るように対策して」。
    開いていない絵が残る間は、返事にその枚数をそのまま書かせる。絵を見ていない「表だけ」の勝ち負けの数字は出させない。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import unopened_pics
    n = sum(x[1] for x in unopened_pics.main())
    body = re.sub(r"「[^」]*」|^>.*$|`[^`]*`", "", message, flags=re.M)
    out = []
    if n and not re.search(r"開いていない絵[^0-9]{0,6}%d\s*枚" % n, flat(body)):
        out.append(f"開いていない絵が {n} 枚ある。返事に「開いていない絵:{n} 枚」とそのまま書く(python3 -B scripts/unopened_pics.py)。")
    if re.search(r"表だけ", body) and re.search(r"\d+\s*(勝|敗|pips|%)", body):
        out.append("「表だけ」の数字を書いている。絵を全部開いていない回の勝ち負け・pips は報告しない。消すか、絵を全部開いてから出す。")
    return out


NAMES = ("王道", "線と箱", "ボリンジャー", "1分スキャル", "そのほか")
RESULT = re.compile(r"[+\-−]?[\d,.]+\s*pips|勝率|\d+\s*勝|\d+\s*敗")


def name_problems(message):
    """所有者 M730「見せる時もボリンジャーですよーとかいうべき」。
    結果の数字がある段落・表には、【ボリンジャー】のように手法の名前を付けさせる。表は、すぐ上の段落に付けてもよい。"""
    body = re.sub(r"「[^」]*」|^>.*$|`[^`]*`", "", message, flags=re.M)
    out, before = [], ""
    for part in re.split(r"\n\s*\n", body):
        tag = any(f"【{n}】" in part for n in NAMES)
        table = part.lstrip().startswith(("|", "-", "1."))
        if re.search(r"\d", part) and RESULT.search(part) and not tag and not (table and any(f"【{n}】" in before for n in NAMES)):
            out.append(f"どの手法の結果か書いていない:「{part.strip()[:40]}」。【ボリンジャー】のように、同じ段落か表のすぐ上に名前を付ける({'・'.join(NAMES)})。")
        before = part
    if "別ルート" in body:
        out.append("「別ルート」は紛らわしい。「線と箱」と書く(所有者 M730)。")
    return out


INSIDE = re.compile(r"(?<![A-Za-z])(?:[KDP]\d{2}|dride\d+|r\d{2}|e2|s6|xA)(?![A-Za-z0-9])|手順 ?[A-Z]{2}|FIX_HISTORY|HANDOFF|RESULTS_LEDGER")


def care_problems(message, root=ROOT):
    """所有者 M731「配慮がない」。作業の番号を出さない。結果は、中身を知らない係に読ませてから出す。"""
    body = re.sub(r"「[^」]*」|^>.*$|`[^`]*`", "", message, flags=re.M)
    out = []
    got = sorted(set(INSIDE.findall(body)))
    if got:
        out.append(f"所有者に分からない作業の番号・名前がある:{'、'.join(got)}。普通の言葉に直す。")
    ok, last = root / ".claude/state/reader_ok", root / ".claude/state/inbox.jsonl"
    if RESULT.search(body) and re.search(r"\d", body) and last.exists() and (not ok.exists() or ok.stat().st_mtime < last.stat().st_mtime):
        out.append("結果の数字があるのに、中身を知らない係に読ませていない(docs/READER_CHECK.md)。読ませて直してから出す。")
    return out


def last_message(data):
    if data.get("last_assistant_message"):
        return data["last_assistant_message"]
    text = ""
    for row in Path(data["transcript_path"]).read_text(encoding="utf-8").splitlines():
        e = json.loads(row)
        if e.get("type") == "assistant" and not e.get("isSidechain"):
            t = "\n".join(b.get("text", "") for b in e["message"]["content"] if b.get("type") == "text")
            text = t or text
    return text


def main():
    data = json.load(sys.stdin)
    if data.get("stop_hook_active"):
        return 0                                    # 訂正は 1 回だけ求める(止まらなくなるのを防ぐ)
    owner = (ROOT / "research_pdca/materials/owner_messages.txt").read_text(encoding="utf-8")
    n = (ROOT / "docs/research/DEFECTS.csv").read_text(encoding="utf-8").count(",open")
    msg = last_message(data)
    bad = problems(msg, owner, n) + picture_problems(msg) + name_problems(msg) + care_problems(msg)
    if bad:
        print("\n".join(bad), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
