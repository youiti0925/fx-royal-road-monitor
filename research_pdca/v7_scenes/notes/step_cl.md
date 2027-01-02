# 手順CL(実験・観測専用・勝ち負けは数えていない)

## 決め方
- 線の型の K38: 名前が三角・ウェッジ・フラッグで、2本の線の最初の点のうち遅い方から後(その点を含む)に、上の線も下の線も使った点が2つ以上なら○。列 K38_both2、both_up_n、both_dn_n。旗の柱は値だけ。前の答えは K38_name_any(CGより前)、K38_cg。
- K23: 役割が変わった線は、入る値段(step_cd_trades にある行はその値段、無い行は場面の時刻の5分足の終値)との差が1時間足ATR1本より小さい時だけ数える。列 K23_role_dist_atr、K23_cg。
- 首の型(二つ・三尊・三つ): pattern_height_atr、prior_move_atr、prior_move_dir。式は step_bu_neck の前の動きと同じ。値だけで○×には使わない。線の型の行は空。
- 表: tables/step_cl_items.csv.gz、step_cl_items_tri.csv.gz、step_cl_changes.csv。行の数と順は CG と同じ。

## 点検
- 別の書き方(step_cl_check.py formula): both2・K38・K23・距離 違い0。高さと前の動きは BU の列と3,356行で違い0(三つは後の足を切る確かめだけ)。
- 後の足を切る確かめ: both2(線)30、三角30、高さと前の動き30、距離30 行。違い0。
- tables/step_cg_* は md5 が変わっていない。

## 絵(docs/research/v7_scenes/step_cl/、18枚36場面。18枚を開いた)
- 新しいくじ20場面(種20270123)と、CE・CGで答えが変わった16場面。
- 合わない: 6(下の線の「2点」が隣り合う1つの底)。
- 迷う: 4、8、11、17、18、19、CE12、CG21。
