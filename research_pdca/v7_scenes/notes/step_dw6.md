# 手順DW6(K10 の古い壁・dw6 を土台にする準備。勝ち負けは読んでいない)
- `tables/step_dw6_k10.csv.gz` 2,888 行(`code/step_dw6_k10.py`)。日足 800 本・週足 200 本より昔の越えていない山谷も壁。K10 ○1,788・×1,100。○→× は X0349・X0350・X0565・X0566・X0606・X0609 の 6 行(日足だけの答えは K10_日足だけ)。足さない作り直しは違い 0。後の足を消した 30 行 違い 0。昔の週足の壁 9 値は 1 分足の高値・安値と違い 0(`code/step_dw6_k10_week_check.py`)。
- dw6 が出たら:`step_dw5.py dc 60 step_dw6_main.csv.gz`(終わるまで繰り返す)→ `step_dw5.py cols step_dw6_main.csv.gz step_dw6_cols.csv.gz` → `step_dw5b.py step_dw6_main.csv.gz step_dw6b_tri.csv.gz step_dw6_cols.csv.gz`。
- 損切りが変わる行は K53・K54・K47 の位置・K56・K52_fix を作り直し、K10 は上の表。dw5 を土台にした試しは両方の表とも違い 0。
- 確かめ後の三角の損切りが変わった時は止まる(作り方が無い)。行が増減した時も止まる。
