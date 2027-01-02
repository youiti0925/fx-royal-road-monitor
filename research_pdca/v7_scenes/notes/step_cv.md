# 手順CV(実験。観測専用)。途中: 表と点検まで。利確の点検(2)と絵(6)はまだ。勝ち負けは計算していない。
- 決まり: PREREG_ROYAL1.md 追記10。損切り s6 = 入る時刻までに右2本が閉じた5分足の山谷(同じ値も含む)のうち、線より損切り側で一番新しい物の1pip外。
- 表: tables/step_cv_trades.csv.gz(step_cd_trades の列 + CV・損切り_old・倍率_old・held_main_old・stop_at_open・stop_none)。全行の新旧の損切り: tables/step_cv_stops.csv.gz(e2で入る7,252行)。
- 作り方: code/step_cv_build.py stops / cut / table。bm3・bm2 の作業用の pickle(scratchpad/be)を使う(K47〜K50 の作り直し)。点検: code/step_cv_check.py。
- 2倍以上は前と同じ式(0.1pips に丸めた損切り幅と利確幅)。前の損切りを入れると前の表の値と全部合う(違う列なし、K47〜K50 も 0)。
- 落ちた行は表に残し 数える組=「落ちた(数えない)」。held_main は残る行だけで作り直し。
- 置けない(入る値段の反対側)5行。どれも前の表に無い。三角は候補397の損切りが前と同じ(0件違う)。
- K56 の列は前の決まりのまま(場面の時刻の値段で測る)。倍率の列(入る値段)とは別。
- 増えた行の勢いの列は step_ca_build と同じ式で作った。前の行の8行に1行で作り直すと j5b_fix が1件だけ違う(X1623: 作り直し× / 表は未確認)。
- 「まだ」は元の45項目の答え(K24・K28・K33・K36・K45・K59)。空の欄は0。
- 点検: 後の足を切って200行 違い0。別の書き方で全行(損切り7,252・2倍の行2,628・三角106・held_main 2,734・stop_at_open)違い0。線の値段の式(fn)だけは同じ物。
## 続き(利確の点検・絵・作り直し)
- (a) 増えた261行の元の値: tables/step_cv_added_materials.csv.gz(code/step_cv_materials.py)。他の行ごとの表(bm3・bb〜by・bk4/bk5・step_ct_mat_*)は261行を含む。含まないのは主の表だけで作った表(bw_fix・bw_rebuild・bz_k56・bp_main*・bv_main・ca_entry・cq_ways・cs_words・cu_join・ct_reasons)。
- (b) 絵12枚: docs/research/v7_scenes/step_cv/(code/step_cv_pics.py。種20270101)。12枚中12枚見た。
- (c) 利確の点検(直していない): tables/step_cv_target.csv.gz(code/step_cv_target.py)。後の足を切って200行 違い0。
  - 手前に壁がある行: 線394(主は全部で243)・三角3。待つ間に新しく決まった壁33行(全部1時間足の小さい山谷)。利確に届いた・越えた行0。
  - 367行は、K10の壁の一番近い物がキリ番だと日足・週足の壁を全部見ない作り(check_step_ba4_by_designer.py)が原因。
  - X0010: CPで見えた手前の壁(1時間足 2022-02-07 23:00 の115.049)は、1時間足の山谷を2022-02-11(step_av_table.H1_FROM)より後だけ拾うので入っていない。
- (d) 材料は tables/step_ct_mat_* から読むように直した。code/step_cv_repro.py: scratchpad を開けないようにして作り直し、違う欄0。足の控え c.pkl は data/ から作り直せる(空から作って同じ)。落ちた10行の並びは id 順に固定した(中身は同じ)。
