# 手順CY(実験。観測専用)。利確 = 入る値段より先の一番近い壁。勝ち負けは計算していない。入る所・損切りは手順CVのまま。
- 壁: 日足・週足の山谷(stops.dw_swings)、越えられていない1・4時間足と日足の山谷と1時間足の小さい山谷(1時間足は 2022-02-11 より前も)、1円のキリ番(24時間の越えが2回未満の一番近い物)。日足・週足の山谷はまたいだ回数で外さない(列 利確_またぎ回数24h に残すだけ)。
- 表 tables/step_cy_trades.csv.gz、変わった id tables/step_cy_changed.csv、全候補の利確 tables/step_cy_walls.csv.gz、増えた55行の元の値 tables/step_cy_added_materials.csv.gz。
- 作り方 code/step_cy_build.py walls / cut / table(step_cv_build.table を使う)、点検 code/step_cy_check.py、絵 code/step_cy_pics.py(種20270101)。
- K47・K50・K56・K57 の列は作り直していない(CK の担当)。増えた55行の値は前の作り方の仮の値。
- 点検: 後の足を切って200行 違い0。別の書き方で全行(利確7,642・2倍の行2,664・held_main)違い0。
- 絵 docs/research/v7_scenes/step_cy/ CY_01〜12。12枚中12枚見た。下の足の灰色の線は近い6つの値段。
