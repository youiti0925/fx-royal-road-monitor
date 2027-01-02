#!/bin/bash
# 試験が通った時だけコミットして push する。使い方: 先に git add、次に scripts/commit_checked.sh "題"
# 終了コードで見る(字の "failed" を探す形は、この pytest の設定では働かなかった。2027-01-01)
cd "$(dirname "$0")/.." || exit 1
t() { python3 -B -m pytest -q "$@" || { echo "止めた: 試験が落ちた($*)"; return 1; }; }
pids=()
t tests/test_handoff_gate.py tests/test_defects_match_conditions.py tests/test_picture_gate.py tests/test_memory.py tests/test_unopened_pics.py tests/test_mistakes.py tests/test_known_mistakes.py tests/test_table_gate.py tests/test_past_item.py tests/test_ideas.py tests/test_last20.py tests/test_k14_wick.py & pids+=($!)
t tests/test_report_gate.py & pids+=($!)
t tests/test_alt_pic_first.py tests/test_route_gates.py tests/test_conditions_gate_comment.py tests/test_review_gate.py & pids+=($!)
t tests/test_verified_tables.py & pids+=($!)
bad=0; for p in "${pids[@]}"; do wait "$p" || bad=1; done
python3 -B scripts/verified_tables.py check --staged || bad=1   # 照らした表が、別の中身のままコミットされない(F706)
if [ $bad = 1 ]; then echo "コミットしていない"; exit 1; fi
git commit -qm "$1

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01HqyVYAXxHHpAVULNkMVVYN" && git push -q
