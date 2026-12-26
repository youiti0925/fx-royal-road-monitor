#!/bin/sh
# 全部の通貨と組を4本並列で作る。ログは一時フォルダ
cd "$(dirname "$0")"
L=/tmp/claude-0/s/297670254253/scratchpad/r44/logs; mkdir -p $L
for c in USDJPY EURJPY EURUSD GBPUSD AUDUSD; do echo $c; done | xargs -P 4 -I{} sh -c "CUR={} python3 gen44.py prep > $L/prep_{}.log 2>&1"
{ for n in S1 S6 S4 S2 P15 S3 P05; do echo "USDJPY $n whole"; echo "USDJPY $n leg"; done
  for c in EURJPY EURUSD GBPUSD AUDUSD; do for n in S1 S6 S4 S2 P15 S3 P05; do echo "$c $n whole"; done; done; } |
  xargs -P 4 -n 3 sh -c "CUR=\$0 python3 gen44.py \$1 \$2 > $L/gen_\$0_\$1_\$2.log 2>&1 || echo FAIL \$0 \$1 \$2"
echo ALLDONE
