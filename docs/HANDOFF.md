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
- 直っていない不具合 14:D15・D61・D64・D65(降り方の部品を作っている)・D70(首の型)と、作り直しで元に戻っていた 9(D03 D14 D21 D35 D36 D39 D45 D48 D50。303)(`docs/research/DEFECTS.csv`)。0 になるまで新しい入り方・損切り・利確を作らない。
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
**所有者 M739「45項目を再開」で再開した。** 係は下の「残り」を並列でしている。新しい直しは足さず、1 つの表にまとめるのが先。残りの一覧は `step_dk3_cover.csv`(297)と、資料の文の照らしの決め `clause_audit_by_designer.csv`(300)。
**数える表は `research_pdca/v7_scenes/tables/step_dw7_main.csv.gz`(2,892 行。主 1,693=線 1,658・確かめ後の三角 35、重ね 882、落ちた 211、比べる 106。304)。** 形は「戻って触れた後、1 分足の前の山を越えたら入る(e2)× 損切りは 5 分足の直近の山谷の外 1 pip(s6)× 利確は一番近い壁、損切りの 2 倍以上」。三角だけを別に数える時の主は 65。

**列がそろったら BQ に「全部そろった」と言い、1 回だけつなぐ(3 回目)。** 言うまでつながない。その後 `table_gate`・`step_eg_check.py`(違いは `KNOWN_ACCEPT_BY_DESIGNER.csv` の 11 件だけ)・**直した不具合が戻っていないかの確かめ `code/check_fixed_defects_by_designer.py`(書いた。つなぐ前は `--plan` で試す。0 になるまで数えない。305)**。係の古い仕事は FIX_HISTORY 242〜318 にある。

| 係(Sonnet) | 今の仕事(表) | つなぐ時に使う列 |
|---|---|---|
| BQ a2dcf1cf54b5a9cea | 受け口は出来た(写しでつながる)。「全部そろった」を待つ | 土台は dw7。つないだ後は `step_fn5_all.py` 1 本で全部確かめる |
| BI aa52207ea3626fa59 | 動いている:FR5(抜けた足の直し。`step_fr5_brk`)。来たら `check_step_fr5_by_designer.py` と照らす | 線と三角の K27・K42(と、変わる時は K24・K41)。K57_main(`step_fr_cols`) |
| BB a359b59f6e0e86037 | FS6 済み(照らして違い 0)・FL 済み。FS7 済み(名前は新しい方)。動いている:FS8(名前を読む所をそろえる) | K33 K34 K38 K39・軸_型の近さ(`step_fs6_cols`) |
| BN a97dc9adf7caf9d72 | FZ4 済み(入り方の弱い所の印。`step_fz_marks`)。文だけで線の場面 2,487 の入る時刻・値段・損切りが全部作れた(FZ3。315)。動いている:FZ5(三角の文と控え)・FS10(値の欄が古いままの物探し)・WD2(理由の文の照らし)・FY(入る前の絵)・PM TW EJ(値動きから確率で降りる形・両側・入る前の勢いの道具。作り物の足だけ。文は MOMENTUM_EXIT_PLAN)。FH = 数える前に全部の場面を見る紙 約 436 枚。つないだ後に描く | K36 の理由 |
| HN a494ca654f33793aa | RH3 済み(`step_rh3_tri4`)。動いている:RH4(にせの値で本番の通し) | K22 の c・c_cf、K52・K54 の c |
| BA ae02d203cc1ed091d | 動いている:FX2(不具合 14 を閉じる残りの絵と D65 の表) | 三角の K24・K41(`step_fp3_tri`。照らして違い 0)・61.8%(`step_fp3_k31`) |
| BM a9c32a2cc233f4ef1 | PC2 済み。動いている:WD(全部の場面 × 45 項目の理由を人の言葉にする。`step_wd_words`) | 25 EMA・VIX の比べる列(`step_as2_*`) |
| BC a26c4262641788e8f | 動いている:FU(新しい列が、入った後の足を読んでいないか) | `step_dw6_add4` |
| BD aefba7212e596130d | 動いている:`step_gb_dep` の作り直し(K09 と、失効した帯を外した K40_side2。313) | K31(`step_gb_k31`。照らして違い 0)・K09・K40(`step_gb_dep.K40_side2`)。K50 問 4・K53・逆向きの足は fc2 |
| BP a90f433ba9cb4f086 | 動いている:FY(項目ごとの ○ と × の絵の道具。本番はつないだ後) | 線の K24_main・K41_main(`step_fd_cols`) |

**読むだけの照らし(動いている):** 同じ言葉を項目ごとに別の決まりで計算していないか(7 つの言葉。313)。終わったら直しを決めてからつなぐ。

**目標との距離(GO。勝ち負けは使っていない計算):** 今の形は 1 年に約 859 回入り、利確が損切りの約 3.3 倍。1 回 1% の賭けで 2 倍にするには、1 回の平均が損切り幅の +0.10 倍(勝率 約 25%)要る。勝率 70% とは両立しない形。所有者に言った(M755 の後)。

数えるプログラム:道具 2 つ(`royal_engine_by_designer`・`step_ed_engine`)と入口 `code/royal_count.py` は出来ている(作り物で合う。本物では動かしていない)。**数える前に `royal_freeze_by_designer.py` で損切り・利確に封をし、コミットする**(303)。

その後:まとめの表を `step_cy_trades` の上に作る → 項目を 1 つずつ「入っている」へ上げる → 不具合 0 → Fable の点検 → 数えるプログラム → Fable の点検 → 所有者に見本の絵で OK をもらう → 全部の絵を AI が見る → 1 回だけ数える。
主に使う列の決め方は FIX_HISTORY 185〜231。最後に見る 20 場面(`research_pdca/v7_scenes/FINAL32.md`)は、それまで描かない・開かない。

## 5. 守る事
- 所有者への結果・長い報告は、`docs/READER_CHECK.md` のとおり、中身を知らない係に読ませてから出す(M731)。
- **失敗の一覧 `docs/research/MISTAKES.csv`(M746。712 件)。** 作る前に `python3 -B scripts/mistakes.py find 言葉`、見つけたら `add` で 1 行。プログラムを書く直前と、係に渡す直前に、近い失敗が自動で出る(290)。数える表は `scripts/table_gate.py`(列ごとの出どころ `TABLE_SOURCES.csv` が要る。BQ が作る)を通す。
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
