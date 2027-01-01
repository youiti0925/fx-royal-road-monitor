#!/bin/bash
# 試験が通った時だけコミットして push する。使い方: 先に git add、次に scripts/commit_checked.sh "題"
# 終了コードで見る(字の "failed" を探す形は、この pytest の設定では働かなかった。2027-01-01)
cd "$(dirname "$0")/.." || exit 1
if ! python3 -B -m pytest -q tests/test_handoff_gate.py tests/test_defects_match_conditions.py tests/test_picture_gate.py tests/test_memory.py tests/test_unopened_pics.py; then
  echo "止めた: 試験が落ちた。コミットしていない"; exit 1
fi
git commit -qm "$1

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01HqyVYAXxHHpAVULNkMVVYN" && git push -q
