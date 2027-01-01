# 数える前に門が止める物(手順 CI、2027-01-01)

確かめ方:下書きを作業用の場所に写して study_gate.check と conditions_gate.check を動かした。勝ち負け・合計は計算していない。
今の数:study_gate 150 件(前 125)、conditions_gate 44 件(前 44)。SOURCES.md に CORE.csv を書くと引用の 13 件は消えて 137 件。増えたのは、仮の数字を前より多く書き出したから(未決 40 → 63)。
- study_gate の内訳:FIDELITY の missing 69、ASSUMPTIONS の未決 63、引用 13、ほかに PREREG.md・SOURCES.md・OWNER_APPROVAL.md が無い、git の中でない、where が調査の外。
- conditions_gate:in 1(K07)・part 42・no 2(K39・K59)。

## A. プログラムで直せる
1. part の 42 項目と K39:CONDITIONS_USED_draft.csv の need_for_in の列。直し中は K23 K33 K38(手順CG)と K24(手順CC)。
2. **K56 の列が、主の入り方(e2)の値段で付けられていない。** 主 1,564 のうち 12 行は倍率 2 以上なのに K56=×(例 R2234:表の倍率 2.4、K56 を付けた step_ba5_t10 の倍率は 1.69)。K56 を e2 の値段で付け直す。
3. `# Kxx` のコメントが無い関数(FIDELITY の where の中)。下の一覧。
4. 封:step_cb_seal は試しだけ。表が決まってから本番を 1 回(K52)。
5. 数えるプログラムが 4 つの門を呼ぶ(study・conditions・looked・review)。

### コメントが無い関数(足していない)
- research_pdca/v7_stops/code/stops.py k03(K03)
- research_pdca/v7_items/code/items.py k07(K07)、k18(K18)
- research_pdca/v7_reading/code/read.py levels(K28)
- research_pdca/v7_scenes/code/step_bc5_table.py one(K23。CG が直し中)
- research_pdca/v7_scenes/code/step_bm3_build.py lines の K33・K38(CG が直し中)
- research_pdca/v7_scenes/code/step_bb6_table.py columns(K24。CC が照らし中)
- research_pdca/v7_scenes/code/items45.py one(K39・K59。固定の値を入れるだけ)
- research_pdca/v7_scenes/code/check_step_ba4_by_designer.py 34 行(K56)
- step_* のうち動いていない物には、今回コメントを足した(コメントの行だけ。bh・bs_k06・by・bx・bf3・bf2・bf5・bi3・bm3・bd・be_k44・bm2・bm)。
- コメントは「どこか」を示すだけで、正しい事の証拠ではない。

## B. 設計の AI が書く・見る
1. 調査フォルダ(仮の名前 royal1)を git の中に作り、FIDELITY.csv・PREREG.md・SOURCES.md・ASSUMPTIONS.csv を置く。コードがフォルダの外なら、PREREG.md にそのパスを書く。
2. PREREG.md:門は文の中の全部の数を ASSUMPTIONS の value に求める。今の PREREG_ROYAL1 には、決まりでない実測の数(2,377、1,564、103 行など)が多い。正式版は決まりの数だけを書き、実測の数は別の紙にする(別の紙は調査フォルダの外か DESIGN.md)。
3. ASSUMPTIONS:82 行(material 13・owner 6・AI の仮 63)。AI の仮 63 のうち、比べる列がある(M626)44、無い 19。**M626 の印があっても、今の門は通さない。** material の引用が値を本当に支えるかは人が読む。
4. 全部の回の絵を開いて LOOKED.csv(主 1,564 と重ね 919 のどこまでを数えるかを先に書く)。
5. 45 項目の絵の記録が項目別でない。in にするには、項目ごとに ○ と × の絵を開いた記録が要る。
6. FIDELITY の K56・K06・K13 の where は行番号(関数でない)。門の形には合う。
7. 別の目の点検(M601)。
8. 確かめの足りない所:K40・K39 の別計算、首の型の列(FIX_HISTORY 183)。

## C. 所有者の言葉が要る(まとめて聞く紙:OWNER_SHEET_draft.md)
1. 見本チャートの承認(調査の名前を含む発言)。見本を先に選んで描く。
2. 「見せる」17 項目と K59(study_gate は番号を名指しした発言を求める)。
3. 損切りの幅(1 pips か、値幅の半分か)。
4. AI の仮の数字。1 つの返事で足りるのは、返事がその一覧を指している時だけ。指していない返事を根拠に書かない。
5. 「入らない」の回も数えるか(looked_gate の OWNER_COUNT_NO)。
- 聞かない物:part の項目を外す話(直せる見込みがある間は聞かない)。
