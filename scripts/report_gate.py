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
    bad = problems(last_message(data), owner, n)
    if bad:
        print("\n".join(bad), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
