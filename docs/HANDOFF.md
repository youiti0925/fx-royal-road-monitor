# 引き継ぎ(最初にこれだけ読めば続けられる)
更新:2027-01-02。**足さずに書き直す。9,000 字を超えると止まる。** 古い中身は `docs/HANDOFF_OLD.md`、直しの履歴は `docs/research/FIX_HISTORY.md`。

## 1. 何のためか
- 所有者の「王道」の売買を、プログラムがチャートから正しく読めるようにし、儲かる形を見つける。
- 目標:1 年で元手 2 倍と、勝率 70%。まずドル円だけ。
- 観測専用 / READY通知不可 / 売買未使用。本物の注文は出さない。費用 0 円。
- リポジトリ(公開)の枝:`claude/initial-scaffold-setup-naMYM`

## 2. 今の本当の状態
- **儲かる方法はまだ見つかっていない。王道の勝ち負けはまだ 1 回も数えていない。** 今までの数字は全部「実験」。
- 段階(`docs/STAGE.txt`):**45項目を直す**。この後:見て数える → 負けを調べる → 勢いの降り方 → 王道の後 → 取引の準備。
- 45 項目の紙(`CONDITIONS_USED_v2.csv`)の数は、最後の絵の後に作り直す(今は 入っている 26・半分 18・入っていない 1)。K59(振り返り)は数えた後に書く(M703)。
- 直っていない不具合 5:D35・D45(例が足りない。最後の絵で見る)・D15・D64(最後の絵の後)・D65(数えた後)(`docs/research/DEFECTS.csv`。369 で 9 個を閉じた)。0 になるまで新しい入り方・損切り・利確を作らない。
- 手法の名前(M730。返事では必ず【名前】を付ける):**王道**=資料の 45 項目/**線と箱**=線・箱・帯の所で入る形(前の名前は「別ルート」。古い記録の `v8_timing116`・`v9_maride`・dride)/**ボリンジャー**=ボリンジャーバンドで入る形(`bb_playbook`・r 番号)/**1分スキャル**=1 分足で短く取る形(`scalp_*`)。
- 線と箱・1分スキャル・ボリンジャーの売買の形は止めている(M697)。ボリンジャーは、勢いを見るヒントの表(固定済み)だけ(M764 M775 M776)。ブログなどの 2 回目の調べは済み(`web_methods/BB2_REPORT.md`。新しい見方 10 個 = 案 I323〜I332。王道を数えた後に作る)。

## 3. 所有者の言葉の扱い(忘れない仕組み。M725)
1. 所有者の言葉が届くと `scripts/memory.py` が、控えに残し、昔の同じ話と、終わっていない事の一覧を出す。
2. AI は、原文を `research_pdca/materials/owner_messages.txt` に足し、扱いを `docs/OWNER_CHECK.csv` に書き、頼み・後での話は `docs/PROMISES.csv` に足す。しないと返事を終われない。
   扱いには、前の同じ話の番号(before)も書く。
   売買の決まり 39 個が今の作りに入っているかは `docs/RULE_STATUS.csv`。入っていない物は、終わっていない事の一覧に必ず出る。
3. 「後で」には必ず「どの段階でやるか」を書く。段階が来たら、始めるまで止まる。
   昔の同じ話は、別の係の問題 115 のうち 79 で出た。約 3 割は見逃すので、出なくても `find` で探す(P25 の残り)。
4. 探す時:`python3 -B scripts/memory.py find 言葉`。終わっていない事:`python3 -B scripts/memory.py open`。

5. 試した事を引き出す:`python3 -B scripts/exp.py find 言葉` → `show 番号`。その回の絵も出る。無作為 12 件の試しで、記録 12・プログラム 12・表 11・結果 10・原因 8・絵 7 が出た(古い回に穴。P26)。一覧は `docs/research/EXPERIMENTS.csv`(結果の一覧を足したら `make` で作り直す)。新しく試す前に必ず引く。

## 4. 今している事(2027-01-02 の朝の時点)
**使用量の週の上限で 1/2 の朝 2 時間半止まった。この会話は予約では起こせない。** 止まったら所有者の一言で再開し、係は SendMessage で続きから。所有者 M757「並列でやってね」で、待ち時間は並列で出す(上限に当たると止まる事は伝えた。M147 M753 M756)。
**所有者 M739「45項目を再開」で再開した。** 係は下の「残り」を並列でしている。新しい直しは足さず、1 つの表にまとめるのが先。残りの一覧は `step_dk3_cover.csv`(297)と、資料の文の照らしの決め `clause_audit_by_designer.csv`(300)。
**数える表は `research_pdca/v7_scenes/tables/step_dw7_main.csv.gz`(2,892 行。主 1,693=線 1,658・確かめ後の三角 35、重ね 882、落ちた 211、比べる 106。304)。** 形は「戻って触れた後、1 分足の前の山を越えたら入る(e2)× 損切りは 5 分足の直近の山谷の外 1 pip(s6)× 利確は一番近い壁、損切りの 2 倍以上」。三角だけを別に数える時の主は 65。

**2027-01-02:本物で 1 つにつないだ(3 回目。368)。表 = `tables/step_ck_items3.csv.gz`、出どころ = `v7_scenes/TABLE_SOURCES.csv`。AI の照らしは違い 0、直した不具合の戻り 0、表の門は K59 のほか通る。もうつなぎ直さない(元の表を替えたら門が止まる)。** 理由の文は全部 `step_wd_words_v7` にそろえた(370。AI の照らし済み)。最後の絵は L01〜L50 を開いた(223 マス、答えの間違い 0、描き方の直し 12 マス。BP が直して残り 27 枚と置く)。短い確認の紙は、初めて読む係が 2 回「いいよと言えない」と答え、HA が 3 回目を書いている。見本の絵 6 枚は BN。費用(注文のずれ・日をまたぐ金利)を引いた成績を横に出す道具は BC(追記 30)。次:残りの絵を開く → 不具合 D35 D45 D15 D64 を閉じる → 項目を「入っている」へ → 紙をもう一度読ませる → 所有者に見本の絵と紙で OK をもらう → 1 回だけ数える。**早く入る形(e0・e1・E の案)は先の足を知った選びになるので判定しない(PREREG 追記 29。369)。**

**つなぐ前の最後の直し(320):** 同じ言葉(抜けた・戻りの帯・近い・型 など)が項目ごとに別の決まりだった。決めは `research_pdca/v7_scenes/TWO_RULES_DECISIONS_BY_DESIGNER.csv`(86 件。全部済み。75・82 は前に絵でやめた案だったので取り消し。決める前に `python3 -B scripts/past_item.py 項目 言葉` で前の記録を探す。364)。全部そろえてから 1 回だけつなぐ。

| 係(Sonnet) | 今の仕事(出す表) | つなぐ時に使う列 |
|---|---|---|
| BD aefba7212e596130d | 済み:決め 83(一度だけ越えて初めて戻った線を K09・K40 で数える。365) | `step_gb5_cols`:K09 K31 K40 K36 K29 K30 と軸 |
| BI aa52207ea3626fa59 | 済み:決め 76・85(線の向こう側で閉じた足は返した足に数えない。366) | `step_wk2_cols`:K24 K41 逆向きの足。K27 K42 = `step_fr5_brk`、K28 K43 = `step_fr7_cols`、K14 = `step_fa4_k14`、K45 = `step_it4_k45` |
| BB a359b59f6e0e86037 | 済み:D70 の 8 行は決め 53 どおり(366)。つないだ後に `step_bb_join2.py` をもう 1 度流す | `step_fs13_cols`:K25 K33 K34 K38 K39・逆の型 |
| BQ a2dcf1cf54b5a9cea | 済み:本物のつなぎ(368) | `code/step_ck_swap.py` の表の名前を gb5・fs13・wk2 に替えた |
| HN a494ca654f33793aa | 済み:決め 77 は答えが替わらないので K23 は tr5 のまま。K57・K20 は `step_tr3_cols` | `step_tr5_k23`・`step_tr3_cols` |
| HA a9896050afb68029e | 済み:所有者に見せる紙 v6(11 個。1 番 = 資料の「入るな」を止めていない事)。つないだ後に `step_os8_update.py --write` で数を入れ直し、中身を知らない係に読ませる | `draft_count/OWNER_SHEET_v6_plain.md` |
| BA ae02d203cc1ed091d | 稽古で不具合 14 の条件を通した(機械で ○ は 8)。読む表を今の物に替えている。つないだ後に `step_fx_defects.py --check` | `code/step_fx_defects.py` |
| BM a9c32a2cc233f4ef1 | 済み:理由の文 v7(13 万行。AI が 7 場面と K09 の 88 行を照らした。367) | `step_wd_words_v7` |
| BC a26c4262641788e8f | 済み:比べる形の確率は主とそろった(追記 27)。19 の形は差だけ並べる | `step_tw4_plans`・`step_ej_j5c`・`code/step_pm_all.py` |
| 済み:仕掛け wf_0f37219a-d19 | 変わらない条件 17 個を文だけで作り直した。14 個は違い 0、K44 は確かめにならず、K14・K15 は足の決め方の文が足りない(337) | `draft_count/items_text_*.csv` |
| BN a97dc9adf7caf9d72 | 済み:全部の場面を見る紙 FH2(471 枚)は scratchpad の `fh2_out` に全部ある。**AI が 471 枚・2,682 場面を全部開いて `LOOKED.csv` に書き終えた(入る 572・入らない 2,110。357)。決めは `LOOK_GUIDE_FH2.md`**。済み:数えるプログラムの通しの稽古(作り物。360)と、見せる絵の色・時刻・「AI の目」 | `step_fh2_plan.csv`・`code/step_fh2_sheets.py` |
| FZ3 a06d8ca571626965f | 済み:K29・K30 も文だけで違い 0(359) | `step_tr4_k06k01` |
| 済み:ワークフロー wf_fe01adde-b29 | 45 項目の別の目の点検(Fable。60 場面)。指摘 39:直す 1(決め 69)・直さない 5・数えた結果に弱い所として付ける 10(360) | `docs/research/fable_review2/JUDGED.md` |
| BP a90f433ba9cb4f086 | 最後の絵と、答えが変わった 140 場面の見直しの絵を 1 つの一覧にまとめている。「つないだ」で本番(48 枚ずつ) | `step_fy_list_v2.csv` |
| 済み:ワークフロー wf_b24394b4-884・wf_1fc426a6-3aa | 文だけから作り直して裁いた。表の間違いは決め 51〜58(350) | `draft_count/items_text_{pattern,line,big}.csv` |
| 済み:ワークフロー wf_30c12675-b62・wf_c8bf1d49-c73 | 数えるプログラムの、数える前の点検(Fable 2 人)と直し 13 個、別の係の作り物での確かめ(353・355)。残る弱い所は PREREG 追記 26 | 45 項目をつないだ後に封をする |
| ワークフロー wf_9eef9f4b-d98 | 値動きから確率で降りる形・両側・入る前の勢いの道具(作り物の足だけ。文は `MOMENTUM_EXIT_PLAN.md`) | 数えた後に比べる形 |
| ワークフロー wf_dd68ac5f-3a5(済み)→ 直し wf_e1b1ef4a-689(動いている) | 良くなるかもしれない案(M774)の列 49・形 49・賭け方 9 の道具。別の人の点検で違った 13 個と、買い売りを逆にした試し。決めは IDEA_PLAN の直し 1。勝ち負けは開かない | `IDEA_PLAN.md`・`docs/research/IDEAS.csv`(332 個)・PREREG 追記 28 |
K53・逆向きの足・K50 問 4 は `step_fc2_cols`。

**目標との距離(GO。勝ち負けは使っていない計算):** 今の形は 1 年に約 859 回入り、利確が損切りの約 3.3 倍。1 回 1% の賭けで 2 倍にするには、1 回の平均が損切り幅の +0.10 倍(勝率 約 25%)要る。勝率 70% とは両立しない形。所有者に言った(M755 の後)。

数えるプログラム:道具 2 つ(`royal_engine_by_designer`・`step_ed_engine`)と入口 `code/royal_count.py` は出来ている(作り物で合う。本物では動かしていない)。**数える前に `royal_freeze_by_designer.py` で損切り・利確に封をし、コミットする**(303)。

その後:まとめの表を `step_cy_trades` の上に作る → 項目を 1 つずつ「入っている」へ上げる → 不具合 0 → Fable の点検 → 数えるプログラム → Fable の点検 → 所有者に見本の絵で OK をもらう → 全部の絵を AI が見る → 1 回だけ数える。
主に使う列の決め方は FIX_HISTORY 185〜231。最後に見る 20 場面(`research_pdca/v7_scenes/FINAL32.md`)は、それまで描かない・開かない。

## 5. 守る事
- 所有者への結果・長い報告は、`docs/READER_CHECK.md` のとおり、中身を知らない係に読ませてから出す(M731)。
- **失敗の一覧 `docs/research/MISTAKES.csv`(M746。806 件)。** 作る前に `python3 -B scripts/mistakes.py find 言葉`、見つけたら `add` で 1 行。プログラムを書く直前と、係に渡す直前に、近い失敗が自動で出る(290)。数える表は `scripts/table_gate.py`(列ごとの出どころ `TABLE_SOURCES.csv` が要る。BQ が作る)を通す。
- 45 項目は外さない。全部 ○ でないと入れない、にもしない。○× を記録して比べる。止める条件を足す時は所有者に聞く。
- 絵は AI 本人が全部開く。係の「合っています」で済ませない。開いた絵の指紋は `docs/research/PIC_SEEN.csv` に自動で残り、描き替わると「開いていない」に戻る(`scripts/pic_seen.py`)。係は絵を同じ名前で上書きしない。係には勝ち負けの合計を出させない。
- 形を探してよいのは 2022-02-11〜2024-01-31 のドル円だけ。それより後は、決まりを先に書いてから 1 回だけ。
- 表を照らしたら、すぐ `python3 -B scripts/verified_tables.py add 表 確かめた事` で指紋を控える。替わるとコミットが止まる(F706)。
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
