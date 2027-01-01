# 手順CU(途中で止めた。45項目の確かめを先にするため)
- 出来た:step_cr_record/check/synth を追記9の形に直した(点検は合格)。step_cu_join.py join → tables/step_cu_join.csv.gz(2,483 行、線の値段は表の line_dist_pips と違い 0)。
- 出来ていない:入る前の列 step_cu_pre.csv.gz(1 行 2.4 秒で時間切れ。5 分足のまとめを速い形に直したが、速さと作り物の点検は走らせ直していない)、印 6 つの数、点検、絵。
- 再開:step_cr_check.py → step_cu_join.py pre/merge/cut。作り物の絵(step_cr/)は形を変える前の物のまま。
