#!/bin/sh
# 20-entry cut-off check, 10 chunks, 2 processes
cd "$(dirname "$0")" && seq 0 9 | xargs -P2 -I{} sh -c 'python -B check.py {} > ../tables/check_{}.txt 2>&1 || echo FAIL {}'
cat ../tables/check_[0-9].txt > ../tables/check.txt && rm ../tables/check_[0-9].txt
