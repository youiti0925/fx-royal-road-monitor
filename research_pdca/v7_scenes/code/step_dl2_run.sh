#!/bin/bash
# 実験。観測専用 / 売買未使用。DL → DL2 を続けて作り直す(DL2 は約90分)。まとめ(step_ck_merge.py)を作り直した後に使う。
# /tmp の手順CK・trirows の途中の保存が残っていることが要る。勝ち負けは読まない。
set -e
cd "$(dirname "$0")/.."
python3 -B code/step_dl_detail.py
rm -f /tmp/claude-0/s/297670254253/scratchpad/dl2/c_*.pkl
rc=3; while [ $rc = 3 ]; do set +e; nice -n 5 python3 -B code/step_dl2_build.py; rc=$?; set -e; done; [ $rc = 0 ]
python3 -B code/step_dl2_write.py
