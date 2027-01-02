# 手順DB(実験・観測専用。勝ち負けは計算していない。絵は描いていない)

## 表
- step_db_join.csv.gz(code/step_db_join.py)、step_db_k38_list.csv、step_db_assumptions.csv(AI の仮の数字)。
- step_db_test.py:K14「ひげだけの抜けは崩れでない」4 件。
- step_db_tri_k.csv.gz:線に触れて入る形(446)。利確は CY の一番近い壁。K56=2 倍。target_old は前の式。
- step_db_tri_both.csv.gz:見つけた時の上下の線、先に終値で抜けた側の注文(up_ / down_)。
- step_db_tri_both_after.csv.gz:反対側へ抜けた時の注文。★後から分かる物。入る判断を書き終えるまで開かない。
- 両側の「抜けた」は終値で抜けた形。線の値段に置く注文(触れた瞬間)の反対側は作っていない。

## K33 が三角 106 行で全部 ○ になる理由(step_cy_trades。直していない)
同じ条件を 2 回使っている(循環)。
1. 三角の行を入る形にする条件 = 三角の線の外で終値(step_bl_table.py の c の形)。
2. code/step_bn3_own.py:80 outside = 終値が上の線より上か下の線より下。:87 K33_own_broke = outside。:89 K33_own = broke か首の答えが○なら○。
   → 106 行は broke が 106 ○(首の答えだけなら ○14・×58・まだ34)。
3. code/step_bm2_build.py:176→154 が K33=K33_own。code/step_bm3_build.py:164 はそのまま残す(K33_name_only に写すだけ)。→ cd → cv → cy。
- step_cm_trades は code/step_cl_build.py:190 の値を使うので ○68・×38。ただしこの○×は「2 本がそろった後の点が各 2 以上(K38_both2)」と完全に同じで、首の抜けではない。
- CORE K33 の型の一覧は二つの山(底)・三つ・三尊(逆)で、三角は入っていない。
