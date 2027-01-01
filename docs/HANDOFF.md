# 引き継ぎ(最初にこれだけ読めば続けられる)
更新:2027-01-01。**足さずに書き直す。9,000 字を超えると止まる。** 古い中身は `docs/HANDOFF_OLD.md`、直しの履歴は `docs/research/FIX_HISTORY.md`。

## 1. 何のためか
- 所有者の「王道」の売買を、プログラムがチャートから正しく読めるようにし、儲かる形を見つける。
- 目標:1 年で元手 2 倍と、勝率 70%。まずドル円だけ。
- 観測専用 / READY通知不可 / 売買未使用。本物の注文は出さない。費用 0 円。
- リポジトリ(公開)の枝:`claude/initial-scaffold-setup-naMYM`

## 2. 今の本当の状態
- **儲かる方法はまだ見つかっていない。王道の勝ち負けはまだ 1 回も数えていない。** 今までの数字は全部「実験」。
- 段階(`docs/STAGE.txt`):**45項目を直す**。この後:見て数える → 負けを調べる → 勢いの降り方 → 王道の後 → 取引の準備。
- 45 項目:入っている 1(K07)・半分 42・入っていない 2(K39・K59)。K59(振り返り)は数えた後に書く(M703)。
- 直っていない不具合 4:D15・D61・D64・D65(`docs/research/DEFECTS.csv`)。0 になるまで新しい入り方・損切り・利確を作らない。
- 手法の名前(M730。返事では必ず【名前】を付ける):**王道**=資料の 45 項目/**線と箱**=線・箱・帯の所で入る形(前の名前は「別ルート」。古い記録の `v8_timing116`・`v9_maride`・dride)/**ボリンジャー**=ボリンジャーバンドで入る形(`bb_playbook`・r 番号)/**1分スキャル**=1 分足で短く取る形(`scalp_*`)。
- 線と箱・ボリンジャー・1分スキャルは止めている(M697)。所有者が言うまで始めない。

## 3. 所有者の言葉の扱い(忘れない仕組み。M725)
1. 所有者の言葉が届くと `scripts/memory.py` が、控えに残し、昔の同じ話と、終わっていない事の一覧を出す。
2. AI は、原文を `research_pdca/materials/owner_messages.txt` に足し、扱いを `docs/OWNER_CHECK.csv` に書き、頼み・後での話は `docs/PROMISES.csv` に足す。しないと返事を終われない。
   扱いには、前の同じ話の番号(before)も書く。
   売買の決まり 39 個が今の作りに入っているかは `docs/RULE_STATUS.csv`。入っていない物は、終わっていない事の一覧に必ず出る。
3. 「後で」には必ず「どの段階でやるか」を書く。段階が来たら、始めるまで止まる。
   昔の同じ話は、別の係の問題 115 のうち 79 で出た。約 3 割は見逃すので、出なくても `find` で探す(P25 の残り)。
4. 探す時:`python3 -B scripts/memory.py find 言葉`。終わっていない事:`python3 -B scripts/memory.py open`。

5. 試した事を引き出す:`python3 -B scripts/exp.py find 言葉` → `show 番号`。その回の絵も出る。無作為 12 件の試しで、記録 12・プログラム 12・表 11・結果 10・原因 8・絵 7 が出た(古い回に穴。P26)。一覧は `docs/research/EXPERIMENTS.csv`(結果の一覧を足したら `make` で作り直す)。新しく試す前に必ず引く。

## 4. 今している事(2027-01-01 の時点)
**所有者 M739「45項目を再開」で再開した。** 係は下の「残り」を並列でしている。新しい直しは足さず、1 つの表にまとめるのが先。残り(FIX_HISTORY 254):判定を直す 8(K09 K20 K25 K29 K30 K38 K48 K49)、内訳の列だけ 21、絵で見るだけ 12、K44 は終わり(263)、前のアプリの見方 K39(聞かなくてよい。257)、数えた後 K59。K02 は残り無し。直しが全部出てから、まとめの 3 回目を BQ が 1 回だけ走らせる。
**数える表は `research_pdca/v7_scenes/tables/step_dw6_main.csv.gz`(2,892 行。主 1,693=線 1,658・確かめ後の三角 35、重ね 883、落ちた 210、比べる 106。298)。** 形は「戻って触れた後、1 分足の前の山を越えたら入る(e2)× 損切りは 5 分足の直近の山谷の外 1 pip(s6)× 利確は一番近い壁、損切りの 2 倍以上」。三角だけを別に数える時の主は 65。

| 係(Sonnet) | した事 | 残り |
|---|---|---|
| BQ a2dcf1cf54b5a9cea | 2 回目のつなぎ(2,799 行。`step_ck_items`)は済み。最後の 3 回目は、設定の表 `step_ck_plan3.csv` だけを見て `step_ck_join3.py --join` でつなぐ | 動いている:3 回目の準備。ほかの項目から作る K47〜K50 を、つないだ後に作り直す 2 段目(279)。**AI が「全部そろった」と言うまでつながない。そろう物:dw6_cols(BD)・増えた 4 行の全項目 `step_dw6_add4`(BC)・K27 と K40 の直し(BN。絵で主を決める)・**資料の文を 1 句ずつ照らして見つかった 16 個の直し(300。決めは `tables/clause_audit_by_designer.csv`):`step_fa_cols`(BI:K31 K06 K25 K17 K18 K01・K14 の 28 行)・`step_fb_cols`(BB:K33 K29 K30 K34 K39 K23 K38)・`step_fc_cols`(BD:K48 の足・K50 問 4・K20_k28)。K47・K49・K50 の式は BQ**。「直った」不具合 60 件が戻っていないかの点検も走らせた(300)。出来ている:dw6・dw6_k10・`step_dw6_k03`(K03 は入る時刻で付け直した。298)・`step_dn3_*`(K33_all・K34_mid15・軸)・trirows5・trireasons。つないだ後は `table_gate` と `step_eg_check.py`(違いは `KNOWN_ACCEPT_BY_DESIGNER.csv` の 11 件だけ)** |
| BI aa52207ea3626fa59(今は手順 FA。300) | K25 を「抜けた時刻」で見る 2 回目の直し(表は完成)、K02_fix・K03_fix | 絵 02 05 07 12 13 14 の描き直し、BQ・BM へ列を渡す |
| BP a90f433ba9cb4f086 | 三角の主は「抜けを確かめてから入る」形(242。89 行)。その 89 行の 45 項目(`step_cx2_trirows`。絵 6 枚は AI が見た) | `step_cx2_trirows4` は K40・K59 が間違い(291)。`step_cx2_trirows5` を作り直し中。比べる列 K40_s2(線は `step_cx3_k40s2`)も作る。三角の K24 の絵 8 枚は見た |
| BN a97dc9adf7caf9d72 | K23_entry、K24_sign2、K13 の「レンジを抜けた」、三角の K24 の主(○ 56・× 2・まだ 31。AI の計算と一致)、反転の足の大きさの列(FIX_HISTORY 251・253) | K20_need は線(`step_dq2_k20`)も三角(`step_dq2_k20_tri`)も出来た(287・288)。捨てていた線の場面は取り直した(`step_du2_*`。**別の組**。294)。K25・K31・K42 の確かめは閉じた。今は K27(切り上げ・切り下げも見る)と K40(近さを K09 にそろえる)の直し(299) |
| BM a9c32a2cc233f4ef1 | `step_db_join`、三角の両側の記録(`step_db_tri_both`。反対側は `_after` でわざと開いていない)、K44(263)。**K36 は K36_turn(`step_ea_k36`)、3 つの根拠は `step_ea_axes`(281)** | 比べる形の組 EF は出来た。主の表 dw6 は出来た(298)。比べる形 `step_ef2_*` も出来た(299)。**数える道具 2 つ(`royal_engine_by_designer`・`step_ed_engine`)は作り物で違い 0、数える側 `step_ed_report` も出来た(284。本物では動かしていない)。** **本物の入口 `code/royal_count.py` も書いた(289。門で止まる。作り物の試験は合った)。** 似た場面の一覧は `step_eb2_similar`(302。AI の別計算で違い 0)。残り:まとめが出来たら `step_db_join` をつなぎ直す |
| BB a359b59f6e0e86037 | 入った後の動きの記録、先を隠した確かめ(どちらも不合格。246・247・250)、K39(DR)、K38_main(267)、所有者の決まり 6 つの列の一覧(277)、新しい利確での作り直し(DZ2。絵 8 枚は AI が見た) | 今は手順 FB(300)。降りる印の直しは `step_dz2b_cols`(282)。まとめの 3 回目が出来たら `step_di_join.py` をもう 1 度 |
| BD aefba7212e596130d | K57_fix・K52_fix・K48_fix、K33_main(DT。266)、AI が決めた事の一覧 72 件(聞く物は 0。PREREG 追記 12〜14)。**場面・組・利確は `step_dw5_main` だけを見る(280)。** 三角の K52・K54・K57 は `step_dw5b_tri`(281) | 似ている波形の一覧 `step_eb_similar` は出来た(286。勝ち負けなし)。数える側に渡す印の表 `step_ee_marks` と線の値段 `step_ee_line` も出来た(288。AI の別計算で違い 0)。**絵で分かっている答え 155 件と照らす `step_eg_check.py`(289)**。今は手順 FC(300) |
| HN a494ca654f33793aa | (新しい係。所有者 M751。301)絵に出ない表し方 9 個の表 `step_hn_ways` と絵 12 枚。設計は `HINT_PLAN.md` | 絵 12 枚を AI が見る。勝ち負けを付けるのは王道を 1 回数えた後 |
| BC a26c4262641788e8f | 似た波形の 24 場面(まだ使えない。FIX_HISTORY 249)、同じ線で何度も入る場面の列 `step_dh_sameline`(AI の確かめで違い 0。252) | 残りの表 `step_dk_cover` は出来た(254)。内訳の表 `step_dl_detail` も出来た(255)。内訳の表 `step_dl2_detail` は AI の照らしで合格(K38 の列だけ古い土台。291)。K38・K39 の主の答えは `step_dl2d_k38`(型の向きが逆なら ×。292)。絵 30 場面は見た。K33・K34 の直しは済み(298)。今は増えた 4 行。**45 項目の残りの一覧は `step_dk3_cover.csv`(297)** |
| BA ae02d203cc1ed091d | 1 枚に 6 場面の絵の型。最初の 24 枚(144 場面)は AI が全部見た(入る 61・入らない 83。結果は見ていない) | 残り 391 枚は、45 項目の表が決まってから描く |

その後:まとめの表を `step_cy_trades` の上に作る → 項目を 1 つずつ「入っている」へ上げる → 不具合 0 → Fable の点検 → 数えるプログラム → Fable の点検 → 所有者に見本の絵で OK をもらう → 全部の絵を AI が見る → 1 回だけ数える。
主に使う列の決め方は FIX_HISTORY 185〜231。最後に見る 20 場面(`research_pdca/v7_scenes/FINAL32.md`)は、それまで描かない・開かない。

## 5. 守る事
- 所有者への結果・長い報告は、`docs/READER_CHECK.md` のとおり、中身を知らない係に読ませてから出す(M731)。
- **失敗の一覧 `docs/research/MISTAKES.csv`(M746。667 件)。** 作る前に `python3 -B scripts/mistakes.py find 言葉`、見つけたら `add` で 1 行。プログラムを書く直前と、係に渡す直前に、近い失敗が自動で出る(290)。数える表は `scripts/table_gate.py`(列ごとの出どころ `TABLE_SOURCES.csv` が要る。BQ が作る)を通す。
- 45 項目は外さない。全部 ○ でないと入れない、にもしない。○× を記録して比べる。止める条件を足す時は所有者に聞く。
- 絵は AI 本人が全部開く。係の「合っています」で済ませない。開いた絵の指紋は `docs/research/PIC_SEEN.csv` に自動で残り、描き替わると「開いていない」に戻る(`scripts/pic_seen.py`)。係は絵を同じ名前で上書きしない。係には勝ち負けの合計を出させない。
- 形を探してよいのは 2022-02-11〜2024-01-31 のドル円だけ。それより後は、決まりを先に書いてから 1 回だけ。
- コミットは `scripts/commit_checked.sh "題"`(試験が落ちたら止まる)。`git add research_pdca` のようにまとめて足さない(git に入れない 60 MB の表がある)。
- 所有者の教材 `research_pdca/materials/drive/` は公開しない。
- 前から落ちている試験が 1 つある:`tests/test_study_gate.py::test_no_new_outcome_script_without_require`(古い 641 本の見張り。ゆるめない)。

## 6. 別の場所で始める時
1. `git clone` して上の枝を開く(約 3.5 GB)。Python 3.13、pandas 3.0・numpy 2.5・matplotlib 3.11。
2. `python -B research_pdca/missing_items/code/get_data.py` で、git に無い 4 つの公開データを取る。
3. 係の会話は引き継げない。係の名前ではなく、上の表の「残り」を新しい係に渡す。
4. 教材は所有者からもう一度もらう。

## 7. くわしく見る所
- 決まり `CLAUDE.md` / 失敗と対策 `docs/LESSONS.md` / 売買の決まり `research_pdca/materials/OWNER_TRADE_RULES.md`
- 頼まれた事・後でやる事 `docs/PROMISES.csv` / 所有者の決定 `research_pdca/materials/owner_decisions.md`
- 結果の一覧 `docs/research/RESULTS_LEDGER.md` / ルートごとの履歴 `docs/research/HISTORY_BY_ROUTE.md`
- 王道の作り `research_pdca/v7_scenes/`(絵は `docs/research/v7_scenes/`)/ 45 項目 `research_pdca/materials/CORE.csv`
