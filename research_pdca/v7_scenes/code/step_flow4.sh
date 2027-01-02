#!/bin/bash
# 実験。観測専用。決め 92〜97 のつなぎ直しの順番(1 本)。今いる v7_scenes(本物か稽古の写し)で流す。勝ち負けは読まない。
#   bash code/step_flow4.sh make   新しい表から、要る物を作る(K36 が替わらなければ K23 は飛ばす)→ 言葉の表 v10。終わったら止まる(指紋の登録は照らした人がする)
#   bash code/step_flow4.sh words  言葉の表 v10(つなぎの点検を通してから作るので、make の表の登録が先)
#   bash code/step_flow4.sh check  つなぎの点検(何も書かない)
#   bash code/step_flow4.sh after  本番のつなぎと items3 の登録の後:印の表 ee_marks2 → cu_join2 → fx_d15 → 紙の下書き・証拠の表・出どころの一覧
#   bash code/step_flow4.sh join   つないで、別の書き方で照らし、替わった行を出す。本番は「本番のつなぎ」と言われた時だけ
set -euo pipefail
cd "$(dirname "$0")/.."
L=${LOG:-/tmp/claude-0/s/297670254253/scratchpad/flow4}; mkdir -p "$L"
run() { echo "== $*"; nice timeout 590 python3 -B "$@"; }
have() { [ -f "tables/$1.csv.gz" ]; }
loop() { for _ in $(seq 1 60); do out=$(nice timeout 100 python3 -B "$@"); echo "$out" | tail -1; echo "$out" | grep -q '2892 */ *2892' && return 0; done; return 1; }
GB=$(python3 -B -c 'import sys; sys.path.insert(0,"code"); import step_ck_gbname as g; print(g.GB)')
echo "戻りの帯の表: $GB"
for t in $GB step_bi57_cols step_bi27_cols step_bi25_cols step_bi39_cols; do have $t || { echo "まだ無い: $t"; [ -f ../../REHEARSAL_COPY ] || exit 1; }; done
case "${1:-}" in
make)
  if have $GB; then
    if python3 -B code/step_k23_gb6.py need; then echo "K36 は同じ: K23 は作り直さない"
    else
      loop code/step_k23_gb6.py bands 60; loop code/step_k23_gb6.py four 60; run code/step_k23_gb6.py write1
      for _ in $(seq 1 60); do out=$(nice timeout 100 python3 -B code/step_k23_gb6.py part 0 1 60); echo "$out" | tail -1
        n=$(echo "$out" | tail -1 | sed -n 's/.*済 \([0-9]*\) \/ \([0-9]*\).*/\1 \2/p'); set -- $n; [ "${1:-0}" = "${2:-1}" ] && break; done
      run code/step_k23_gb6.py write2
    fi
    run code/step_ck_extra4.py
  fi
  echo "ここで止まる: できた表(step_tr6_k23・step_sl_k23b・step_ck_extra4)を照らして登録してから words";;
words)
  run code/step_wd19_v10.py
  echo "ここで止まる: step_wd_words_v10 を照らして登録してから check / join";;
check) run code/step_ck_join4.py;;
join)
  cp tables/step_ck_items3.csv.gz "$L/prev.csv.gz"
  run code/step_ck_join4.py --join > "$L/join.log"; tr -d '\000' < "$L/join.log" | grep -a -m3 '^問題\|前の表(' || true
  run code/step_bb_join3.py tables/step_ck_items3.csv.gz > "$L/bb3.log"; grep -a '45項目 違いのある列' "$L/bb3.log"
  run code/step_ck_diff4.py "$L/prev.csv.gz" tables/step_ck_items3.csv.gz "$L/rows.csv";;
after)   # 本番のつなぎをして、step_ck_items3 を照らして登録した後。items3 を読んで作る表を、この順で作り直す
  (cd ../.. && python3 -B scripts/verified_tables.py check) | tee "$L/verified.log" | tail -1
  grep -q "step_ck_items3.csv.gz,$(zcat tables/step_ck_items3.csv.gz | sha256sum | cut -c1-12)" ../../docs/research/VERIFIED_TABLES.csv || { echo "step_ck_items3 の今の中身が登録されていない"; exit 1; }
  run code/step_ee2_marks.py > "$L/ee2.log"; echo "step_ee_marks2 作り直し(数える前に登録が要る)"
  for _ in $(seq 1 30); do nice python3 -B code/step_cu_join2.py all > "$L/cu_join2.log" 2>&1 || true; grep -q '全部済み' "$L/cu_join2.log" && break; done
  grep -q '全部済み' "$L/cu_join2.log"
  run code/step_fx_d15.py --check > "$L/fx_d15.log"
  bad=0
  for s in step_fn_docs step_fp_defects step_fj_cover step_sd_sources; do run code/$s.py > "$L/$s.log" 2>&1 && echo "$s 済み" || { echo "$s 失敗(記録 $L/$s.log)"; bad=1; }; done
  exit $bad;;
*) echo "make | words | check | join | after"; exit 2;;
esac
