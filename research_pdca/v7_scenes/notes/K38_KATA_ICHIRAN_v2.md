# K38:見分ける型・見分けない型 v2(実験・観測専用。勝ち負けは読んでいない。所有者の OK は無い。前の紙 K38_KATA_ICHIRAN.md は残す)
元: tables/step_ck_items3.csv.gz(指紋 285ed9efeb4e7bee)の K38・K38_*・K33 と、tables/step_dw7_main.csv.gz(指紋 d386a49c96dc9fea)の 組_合わせ=主。作った時の HEAD 12c21f2。主 1,693 行、K38 ○ 348・× 1345。
数は 2 通り(pandas の行の数え上げ / csv で id の集合の引き算)で数えて全部一致。コードの場所は research_pdca/ の下。

| 型 | 見分ける | 型の向き | 名前を付けるコード | 今の○×を作るコード | 名前が付いた行 / ○ | × の内訳(逆向き・崩れた・はっきりしない) | 根拠 K33 に数える(主の K33 ○ / まだ / ×) |
|---|---|---|---|---|---|---|---|
| 二つの山 | 見分ける | 売り | v7_reading/code/read.py:529 necks(544) | step_fs4.py:81 k38 → step_fs2.py:88(首の線の場面は step_fs4.py:82) | 305 / 111 | 88・1・105 | 数える(60 / 50 / 195) |
| 二つの底 | 見分ける | 買い | v7_reading/code/read.py:529 necks(544) | step_fs4.py:81 k38 → step_fs2.py:88(首の線の場面は step_fs4.py:82) | 272 / 64 | 95・0・113 | 数える(28 / 36 / 208) |
| 三尊 | 見分ける | 売り | v7_reading/code/read.py:529 necks(540) | step_fs4.py:81 k38 → step_fs2.py:88(首の線の場面は step_fs4.py:82) | 106 / 27 | 30・0・49 | 数える(11 / 16 / 79) |
| 逆三尊 | 見分ける | 買い | v7_reading/code/read.py:529 necks(540) | step_fs4.py:81 k38 → step_fs2.py:88(首の線の場面は step_fs4.py:82) | 64 / 19 | 12・0・33 | 数える(7 / 12 / 45) |
| 三つの山 | 見分ける | 売り | v7_scenes/code/step_cg_facts.py:19 triple | step_fs4.py:81 → step_fs2.py:94 | 14 / 0 | 5・0・9 | 数える(0 / 0 / 14) |
| 三つの底 | 見分ける | 買い | step_cg_facts.py:19 triple | step_fs4.py:81 → step_fs2.py:94 | 11 / 1 | 4・1・5 | 数える(0 / 1 / 10) |
| 上昇三角 | 見分ける | 買い | v6/code/v6h.py:63 classify(名前は 80 行)・v7_scenes/code/step_fs2.py:67 line_type | step_fs4.py:81 → step_fs2.py:98 → step_ds_cols.py:119 loose | 25 / 17 | 0・0・8 | 数える(10 / 7 / 8) |
| 下降三角 | 見分ける | 売り | v6/code/v6h.py:63 classify(名前は 81 行)・v7_scenes/code/step_fs2.py:67 line_type | step_fs4.py:81 → step_fs2.py:98 → step_ds_cols.py:119 loose | 7 / 6 | 0・0・1 | 数える(4 / 2 / 1) |
| 対称三角 | 見分ける | なし | v6/code/v6h.py:63 classify(名前は 79 行)・v7_scenes/code/step_fs2.py:67 line_type | step_fs4.py:81 → step_fs2.py:98 → step_ds_cols.py:119 loose | 61 / 43 | 0・0・18 | 数える(26 / 17 / 18) |
| 上昇ウェッジ | 見分ける | 売り | v6/code/v6h.py:63 classify(名前は 78 行)・v7_scenes/code/step_fs2.py:67 line_type | step_fs4.py:81 → step_fs2.py:98 → step_ds_cols.py:119 loose | 64 / 43 | 0・0・21 | 数える(23 / 20 / 21) |
| 下降ウェッジ | 見分ける | 買い | v6/code/v6h.py:63 classify(名前は 78 行)・v7_scenes/code/step_fs2.py:67 line_type | step_fs4.py:81 → step_fs2.py:98 → step_ds_cols.py:119 loose | 22 / 17 | 0・0・5 | 数える(8 / 9 / 5) |
| 上昇フラッグ | 見分ける | 買い | v6/code/v6h.py:63 classify(名前は 82 行)・v7_scenes/code/step_fs2.py:67 line_type | step_fs4.py:81 → step_fs2.py:98 → step_ds_cols.py:119 loose | 1 / 0 | 0・0・1 | 数える(0 / 0 / 1) |
| 下降フラッグ | 見分ける | 売り | v6/code/v6h.py:63 classify(名前は 82 行)・v7_scenes/code/step_fs2.py:67 line_type | step_fs4.py:81 → step_fs2.py:98 → step_ds_cols.py:119 loose | 0 / 0 | 0・0・0 | 数える(0 / 0 / 0) |
| 型なし | — | — | — | step_fs4.py(見る型が無い→×) | 741 / 0 | — | 数えない(K33 ×) |
| 戻って返し(抜けて戻る) | 型の名前にしない。線の状態と K42 で見る | 抜けた向き | — | v7_scenes/code/step_fr5_brk.py:83 k42 | — | — | 数えない(K33 の状態の言葉としては出る) |
| 第2波エントリー | 型の名前にしない。K43(戻りの回数・深さ)が同じ物という読み | 抜けた向き | — | v7_scenes/code/step_fr7_cols.py | — | — | 数えない |
| 広がる形・両方平ら・名前の付かない 2 本 | 見分けない(型なし) | — | v6h.py:83 | — | — | — | 数えない |
| カップ・丸い底・ペナント・レンジの箱など | 見分けない(作っていない) | — | 無し | — | — | — | 数えない |

K33 の ○ / まだ / × は、その型の名前の行の K33 の答え(K38 ×でも数に入る)。型を選ぶ所は step_fs12.py:58 choose と step_fs13.py:20 chosen_now。型の向きの表は step_fb_b.py:9〜10、列は step_fs11.py:341・347。名前の列は K38_name(「(山を超えた)」などは型の名前にまとめた)。理由の文は言葉の表 step_wd_words_v7。

## 線の型:○ のうち入る向きと型の向きが逆(向きは比べない決め M162 M213 M216)

上昇ウェッジ 12/43、下降ウェッジ 8/17、上昇三角 10/17、下降三角 5/6、上昇フラッグ 0/0、下降フラッグ 0/0、対称三角 0/43(対称三角は向き無し)。
逆のくさびは主で 20(線の型 19・三角の行 1。K33 は ○ 3・まだ 17)、逆の三角は 15。別の人の数え「逆のくさび 16」とは 4 違う(向きの列と名前の組でも 20。相手の数え方は分からない)。

## CORE K38 の確かめ方(1 行ずつ)

確かめ方の原文は 1 文: "A coverage table lists each named setup as recognised / not built, with code location, and says whether it is counted as axis B."
要求の原文: "... states which of the owner setups it recognises and which it does not: ... ; patterns are judged knowing the current trend."

| 引いた言葉 | 満たす | 中身 |
|---|---|---|
| lists each named setup as recognised / not built | 満たす | 上の表。double top/bottom・head-and-shoulders(と逆)・triangle 3 種・wedge・flag は見分ける。break-and-return と second-wave は型の名前にせず K42・K43 で見る(名前の型としては not built) |
| with code location | 満たす | 上の表の 2 列 |
| says whether it is counted as axis B | 満たす | 上の表の右の列。名前のある型は K33 の答えを出すので数える(三つの山・底と旗は主に K33 ○ が 0) |
| patterns are judged knowing the current trend(要求の文) | 満たさない(一部だけ) | 首の型は「左 20 本にもっと外が無いか」(step_cc_neck.py:29 neck_cols)と入る向きとの一致だけ。旗は前の流れ(柱。v6h.py:73〜76)で名前を決める。三角・ウェッジは流れも向きも見ない(向きを比べないのは決め)。三つの山・底は流れを見ない。前の流れの列 neck_trend_before は今の K38 に使っていない |
