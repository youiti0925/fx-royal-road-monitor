#!/bin/bash
# Runs when a session starts and after the conversation is shortened to a summary.
# Puts the owner's own latest words back in front of the AI, so it does not work from a summary alone.
cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../..}" || exit 0
F=research_pdca/materials/owner_messages.txt
[ -f "$F" ] || exit 0
echo "== 所有者の最新の言葉(原文。要約ではない。作業の前に読む) =="
python3 - "$F" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
parts = re.split(r"(?m)^(?====== M\d+)", t)
print("".join(parts[-40:])[-9000:])
PY
echo "== 終わっていない事(docs/PROMISES.csv) =="
python3 -B scripts/memory.py open
echo "== 決まり: 忘れた・分からない時は、推測せず、$F 全文と docs/LESSONS.md、会話の記録(~/.claude/projects/ の .jsonl)を開いて確かめる =="
exit 0
