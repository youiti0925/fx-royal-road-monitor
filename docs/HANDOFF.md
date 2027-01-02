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
- 45 項目の紙(`CONDITIONS_USED_v2.csv`):**入っている 44・半分 0・入っていない 1**(K59 振り返り。数えた後に書く。M703)。
- **先に開いた結果(F826):** 前の版の 2,749 場面は、降り方の試しと似た場面の道具のために、1 回ずつの結果の表がもうある(`step_de_result_after`。合計は出していない)。48 枚・96 場面・854 回・24 場面の答え合わせは結果の一覧にある。「まだ数えていない」とだけ言わない。
- 直っていない不具合 1:D65(数えた後の道具)(`docs/research/DEFECTS.csv`)。0 になるまで新しい入り方・損切り・利確を作らない。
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
- 45 項目の ○× `tables/step_ck_items3.csv.gz`(指紋 3d07bcb64f55199d。382。水平線の 4 条件は入る根拠の線で数えた物)。列ごとの出どころは `v7_scenes/TABLE_SOURCES.csv`。理由の文は `step_wd_words_v9`。
- 同じ言葉の決めは `v7_scenes/TWO_RULES_DECISIONS_BY_DESIGNER.csv`(97 件)。決める前に `python3 -B scripts/past_item.py 項目 言葉` で前の記録を探す。
- 全部の場面の絵 471 枚・2,682 場面は AI が開いて `LOOKED.csv` に書いた(入る 572・入らない 2,110。357)。

**数えるまでの残り(この順。379):**
1. **最後の 20 場面の 2 組目は見終わり(900 のうち違い 2、数え方の違い 1。385)。** 決め 92(同じ値段の山谷)・93(4 時間足の向きは保つ向き)・94(首の線を作った山谷は数えない)・95〜97(片側だけに当たっていた決まり 3 つ。386)で表を直している。
2. 係の結果を AI が別計算で照らす → BQ がつなぐ(先に写しで稽古)→ 新しい指紋を `verified_tables.py add`・PREREG 追記 36・紙の数・理由の文 v10。
3. 書類の置き場 `research_pdca/oudo1/` を作る(`code/step_ok_pack.py`。通し稽古は済み。380)。
4. **3 組目の 20 場面(`v7_scenes/FINAL20B.md`)を、直した表で見る(紙を見せる前)。** 違いが出たら直し、また別の 20。道具は `step_f20_pics.py`。
5. 確認の紙 `draft_count/OWNER_SHEET_v6_plain.md` を初めて読む係に読ませる(3 回目)。見せる絵:`step_bn_owner/OWN_01〜06_v3`・幅 `HABA_01_v2`・型 `step_sp/SHAPE_01_v3 SHAPE_02_v4`・山と谷 `step_sp/SWING_01_v5 SWING_02_v5`。目と合いにくい所は絵に書いてある。
6. 封をする(`royal_freeze_by_designer.py`)→ コミット → 所有者の OK(時刻付きの見出しで記録)→ `OWNER_COUNT_NO.csv`(M497)・`OWNER_EXEMPT.csv`(K59。M703)→ `code/royal_count.py` で 1 回だけ数える → `step_ft_judge`・`step_go_money`・`step_cost_side.py`(追記 30)・比べる形 19・案の比べ(追記 28)。
7. 弱い所 10 個(`docs/research/fable_review2/JUDGED.md`)と PREREG 追記 26・29 を、結果の横に必ず書く。早く入る形(e0・e1・E の案)は先の足を知った選びになるので判定しない(369)。

| 動いている係(Sonnet) | 仕事 |
|---|---|
| BD aefba7212e596130d | 決め 98(帯のまとめ)・99(同じ足の山谷)→ `step_gb7_cols` `step_gb7_k31d` |
| BI aa52207ea3626fa59 | 決め 100(骨組み)→ `step_bi39_cols`、残りの項目の上下の鏡 |
| BP a90f433ba9cb4f086 | 絵の道具の読み先を新しい表へ |
| BQ a2dcf1cf54b5a9cea | 待ち。gb7・bi39 が来たら稽古 → 本番(`code/step_flow4.sh`。gb6 での稽古は問題 0) |
| 調べの組 wf_e8226752-728 | 鏡で見つけた 3 つの裏取り中(389) |
終わりの線(M782 M783):損益が変わる違いは 1 場面でも直す。○× だけで主の 1%(17)以下なら弱点に書いて数える(`owner_decisions.md` の最後)。
次は gb7・bi39 を照らす → 稽古 → 本番のつなぎ → 新しい 20 場面。
K57 K27 K25 の新しい表(`step_bi57/27/25_cols`)は照らし済み(387)。見せる絵の描き直しは `step_bn_redraw.py check → draw`。
**案の比べに足した 659 場面**(`docs/research/v7_scenes/step_fh3/` 110 枚)は AI 本人が全部見て `LOOKED_FH3.csv` に書いた(入る 192・入らない 467。384)。
案の一覧 `docs/research/IDEAS.csv`:332 個のうち、表か道具が出来た物 236。直し 3 の点検は違い 0。
手の空いた係:HA a9896050afb68029e(確認の紙)・BQ a2dcf1cf54b5a9cea(表のつなぎ)・HN a494ca654f33793aa(案の絵)・門の係 ab9aa39d786475765(つないだ後に通し稽古)、不具合の点検 BA ae02d203cc1ed091d、見本の絵 BN a97dc9adf7caf9d72、費用と比べる形 BC a26c4262641788e8f、理由の文 BM a9c32a2cc233f4ef1、文だけの作り直し FZ3 a06d8ca571626965f。

**目標との距離(勝ち負けは使っていない計算):** 今の形は 1 年に約 859 回入り、利確が損切りの約 3.3 倍。1 回 1% の賭けで 2 倍にするには、1 回の平均が損切り幅の +0.10 倍(勝率 約 25%)要る。勝率 70% とは両立しない形。所有者に言った(M755 の後)。

## 5. 守る事
- 所有者への結果・長い報告は、`docs/READER_CHECK.md` のとおり、中身を知らない係に読ませてから出す(M731)。
- **失敗の一覧 `docs/research/MISTAKES.csv`(M746。848 件)。** 作る前に `python3 -B scripts/mistakes.py find 言葉`、見つけたら `add` で 1 行。プログラムを書く直前と、係に渡す直前に、近い失敗が自動で出る(290)。数える表は `scripts/table_gate.py`(列ごとの出どころ `TABLE_SOURCES.csv` が要る。BQ が作る)を通す。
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
