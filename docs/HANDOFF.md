# 引き継ぎ(最初にこれだけ読めば続けられる)
更新:2027-01-02。**足さずに書き直す。9,000 字を超えると止まる。** 古い中身は `docs/HANDOFF_OLD.md`、直しの履歴は `docs/research/FIX_HISTORY.md`。

## 1. 何のためか
- 所有者の「王道」の売買を、プログラムがチャートから正しく読めるようにし、儲かる形を見つける。
- 目標:1 年で元手 2 倍と、勝率 70%。まずドル円だけ。
- 観測専用 / READY通知不可 / 売買未使用。本物の注文は出さない。費用 0 円。
- リポジトリ(公開)の枝:`claude/initial-scaffold-setup-naMYM`

## 2. 今の本当の状態
- **儲かる方法はまだ見つかっていない。今の作り(45 項目をそろえた王道)の勝ち負けは、まだ 1 回も数えていない。** 前の作りの王道は、同じ期間で何度も数えている(12/23 royal・12/27 royal_repair・royal_sma・12/29 v3 など。どれも勝てると言えない)。今までの数字は全部「実験」。
- 段階(`docs/STAGE.txt`):**45項目を直す**。この後:見て数える → 負けを調べる → 勢いの降り方 → 王道の後 → 取引の準備。
- 45 項目の紙(`CONDITIONS_USED_v2.csv`)の数は、最後の絵の後に作り直す(今は 入っている 26・半分 18・入っていない 1)。K59(振り返り)は数えた後に書く(M703)。
- **先に開いた結果(F826):** 前の版の 2,749 場面は、降り方の試しと似た場面の道具のために、1 回ずつの結果の表がもうある(`step_de_result_after`。合計は出していない)。48 枚・96 場面・854 回・24 場面の答え合わせは結果の一覧にある。「まだ数えていない」とだけ言わない。
- 直っていない不具合 2:D72(水平線の 4 条件。作り直しと別の人の確かめは済み。表へのつなぎだけ残る。380)・D65(数えた後)(`docs/research/DEFECTS.csv`)。0 になるまで新しい入り方・損切り・利確を作らない。
- 手法の名前(M730。返事では必ず【名前】を付ける):**王道**=資料の 45 項目/**線と箱**=線・箱・帯の所で入る形(前の名前は「別ルート」。古い記録の `v8_timing116`・`v9_maride`・dride)/**ボリンジャー**=ボリンジャーバンドで入る形(`bb_playbook`・r 番号)/**1分スキャル**=1 分足で短く取る形(`scalp_*`)。
- 線と箱・1分スキャル・ボリンジャーの売買の形は止めている(M697)。ボリンジャーは、勢いを見るヒントの表(固定済み)だけ(M764 M775 M776)。ブログなどの 2 回目の調べは済み(`web_methods/BB2_REPORT.md`。新しい見方 10 個 = 案 I323〜I332。王道を数えた後に作る)。

## 3. 所有者の言葉の扱い(忘れない仕組み。M725)
1. 所有者の言葉が届くと `scripts/memory.py` が、控えに残し、昔の同じ話と、終わっていない事の一覧を出す。
2. AI は、原文を `research_pdca/materials/owner_messages.txt` に足し、扱いを `docs/OWNER_CHECK.csv` に書き、頼み・後での話は `docs/PROMISES.csv` に足す。しないと返事を終われない。
   扱いには、前の同じ話の番号(before)も書く。
   売買の決まり 48 個が今の作りに入っているかは `docs/RULE_STATUS.csv`。入っていない物は、終わっていない事の一覧に必ず出る。
3. 「後で」には必ず「どの段階でやるか」を書く。段階が来たら、始めるまで止まる。
   昔の同じ話は、別の係の問題 115 のうち 79 で出た。約 3 割は見逃すので、出なくても `find` で探す(P25 の残り)。
4. 探す時:`python3 -B scripts/memory.py find 言葉`。終わっていない事:`python3 -B scripts/memory.py open`。

5. 試した事を引き出す:`python3 -B scripts/exp.py find 言葉` → `show 番号`。その回の絵も出る。無作為 12 件の試しで、記録 12・プログラム 12・表 11・結果 10・原因 8・絵 7 が出た(古い回に穴。P26)。一覧は `docs/research/EXPERIMENTS.csv`(結果の一覧を足したら `make` で作り直す)。新しく試す前に必ず引く。

## 4. 今している事(2027-01-02)
**所有者 M763 M771 M773「止まらず並列で王道を終わらせて」・M774「良くなる可能性は全部試して記録残して」。** 使用量の上限に当たると全部止まり、この会話は予約では起こせない。止まったら所有者の一言で再開し、係は SendMessage で続きから(M147 M753 M756)。

**数える表:**
- 場面 `research_pdca/v7_scenes/tables/step_dw7_main.csv.gz`(2,892 行。主 1,693 = 線 1,658・確かめ後の三角 35、重ね 882、落ちた 211、比べる 106)。形は「線を抜けて戻って触れた後、1 分足の前の山を越えたら入る(e2)× 損切りは 5 分足の直近の山谷の外 1 pip(s6)× 利確は一番近い壁、損切りの 2 倍以上」。
- 45 項目の ○× `tables/step_ck_items3.csv.gz`(指紋 fa6a453accba855c。378)。**K23 だけ、もう 1 回つなぎ直す(決め 91。波及は 0 行)。一緒に K17・問 2 の文と、戻りの深さの比べる列 K32_A も入れる。順番は scratchpad/join91/ORDER.md(係 BQ)。** 列ごとの出どころは `v7_scenes/TABLE_SOURCES.csv`。理由の文は `step_wd_words_v8`。
- 同じ言葉の決めは `v7_scenes/TWO_RULES_DECISIONS_BY_DESIGNER.csv`(91 件)。決める前に `python3 -B scripts/past_item.py 項目 言葉` で前の記録を探す。
- 全部の場面の絵 471 枚・2,682 場面は AI が開いて `LOOKED.csv` に書いた(入る 572・入らない 2,110。357)。

**数えるまでの残り(この順。379):**
1. K23(`step_sl_k23`)・言葉の表 v9 を表につなぐ(写しの稽古は問題 0)→ AI が全列を前の表と比べる → 照らした記録を足す → D72 を閉じる → 見本の絵 OWN_01〜06 の答えが替わらないか見る。
2. 項目を「入っている」へ上げる → `step_fx_d15.py --check` → `step_fn_docs.py` → `step_as_numbers.py` → `step_os8_check.py`(プログラムが全部止まってから指紋を付け直す)。
3. 書類の置き場 `research_pdca/oudo1/` を作る(`code/step_ok_pack.py`。にせの返事の通し稽古は済み。69 か所の「どこで作っているか」を直している。380)。
4. **最後に見る 20 場面(`v7_scenes/FINAL20B.md`)を 1 回だけ見る(紙を見せる前。AI が順番を替えた)。** 道具は `step_f20_pics.py`(違う 20 を読んでいたのを直した。F832。4 枚目を足している)。
5. 確認の紙 `draft_count/OWNER_SHEET_v6_plain.md` を初めて読む係に読ませる(3 回目)。見せる絵:`step_bn_owner/OWN_01〜06_v3`・幅 `HABA_01_v2`・型 `step_sp/SHAPE_01_v3 SHAPE_02_v4`・山と谷 `step_sp/SWING_01_v5 SWING_02_v5`。目と合いにくい所は絵に書いてある。
6. 封をする(`royal_freeze_by_designer.py`)→ コミット → 所有者の OK(時刻付きの見出しで記録)→ `OWNER_COUNT_NO.csv`(M497)・`OWNER_EXEMPT.csv`(K59。M703)→ `code/royal_count.py` で 1 回だけ数える → `step_ft_judge`・`step_go_money`・`step_cost_side.py`(追記 30)・比べる形 19・案の比べ(追記 28)。
7. 弱い所 10 個(`docs/research/fable_review2/JUDGED.md`)と PREREG 追記 26・29 を、結果の横に必ず書く。早く入る形(e0・e1・E の案)は先の足を知った選びになるので判定しない(369)。

| 動いている係(Sonnet) | 仕事 |
|---|---|
| BQ a2dcf1cf54b5a9cea | K23 のちょうど 3.0 pips・言葉の表 v9・写しの稽古。AI が「本番」と言うまで本物の表は替えない |
| BP a90f433ba9cb4f086 | 最後の 20 場面の絵の道具に、線と点を足す |
| ワークフロー wf_2c66ea91-2fc | 良くなるかもしれない案の道具の 3 回目の直し(形の方)。終わったら IDEAS.csv の状態を替え、表を登録する |
| BQ の後に続く係 | 下の「手の空いた係」から選ぶ |
手の空いた係:BI aa52207ea3626fa59(つないだ後に、紙の数と指紋)・門の係 ab9aa39d786475765(つないだ後に通し稽古)、不具合の点検 BA ae02d203cc1ed091d、見本の絵 BN a97dc9adf7caf9d72、費用と比べる形 BC a26c4262641788e8f、帯 BD aefba7212e596130d、理由の文 BM a9c32a2cc233f4ef1、文だけの作り直し HN a494ca654f33793aa・FZ3 a06d8ca571626965f。

**目標との距離(勝ち負けは使っていない計算):** 今の形は 1 年に約 859 回入り、利確が損切りの約 3.3 倍。1 回 1% の賭けで 2 倍にするには、1 回の平均が損切り幅の +0.10 倍(勝率 約 25%)要る。勝率 70% とは両立しない形。所有者に言った(M755 の後)。

## 5. 守る事
- 所有者への結果・長い報告は、`docs/READER_CHECK.md` のとおり、中身を知らない係に読ませてから出す(M731)。
- **失敗の一覧 `docs/research/MISTAKES.csv`(M746。832 件)。** 作る前に `python3 -B scripts/mistakes.py find 言葉`、見つけたら `add` で 1 行。プログラムを書く直前と、係に渡す直前に、近い失敗が自動で出る(290)。数える表は `scripts/table_gate.py`(列ごとの出どころ `TABLE_SOURCES.csv` が要る。BQ が作る)を通す。
- 45 項目は外さない。全部 ○ でないと入れない、にもしない。○× を記録して比べる。止める条件を足す時は所有者に聞く。
- 絵は AI 本人が全部開く。係の「合っています」で済ませない。開いた絵の指紋は `docs/research/PIC_SEEN.csv` に自動で残り、描き替わると「開いていない」に戻る(`scripts/pic_seen.py`)。係は絵を同じ名前で上書きしない。係には勝ち負けの合計を出させない。
- 形を探してよいのは 2022-02-11〜2024-01-31 のドル円だけ。それより後は、決まりを先に書いてから 1 回だけ。
- 表を照らしたら、すぐ `python3 -B scripts/verified_tables.py add 表 確かめた事` で指紋を控える。替わるとコミットが止まる(F706)。
- コミットは `scripts/commit_checked.sh "題"`(試験が落ちたら止まる)。`git add research_pdca` のようにまとめて足さない(git に入れない 60 MB の表がある)。
- 所有者の教材 `research_pdca/materials/drive/` は公開しない。
- 前から落ちている試験が 1 つある:`tests/test_study_gate.py::test_no_new_outcome_script_without_require`(門を呼ばない 1,640 本の見張り。ゆるめない)。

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
