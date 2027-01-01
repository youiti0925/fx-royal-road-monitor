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
**所有者 M739「45項目を再開」で再開した。** 係は下の「残り」を並列でしている。新しい直しは足さず、1 つの表にまとめるのが先。
数える表は `research_pdca/v7_scenes/tables/step_cy_trades.csv.gz`(2,799 行。残る 2,660 = 主 1,729・重ね 931、落ちた 139)。形は「戻って触れた後、1 分足の前の山を越えたら入る(e2)× 損切りは 5 分足の直近の山谷の外 1 pip(s6)× 利確は一番近い壁、損切りの 2 倍以上」。

| 係(Sonnet) | した事 | 残り |
|---|---|---|
| BQ a2dcf1cf54b5a9cea | 入る時刻で 45 項目を付け直し、1 つの表にまとめた(1 回目。`tables/step_ck_items.csv.gz` 2,799 行) | 動いている:2 回目(K57_fix・K48_fix・K24_sign2・三角の K24)、主の列の一覧と比べる点検。絵 6 枚の印のずれは直り、AI が見て合う(FIX_HISTORY 248・251) |
| BI aa52207ea3626fa59 | K25 を「抜けた時刻」で見る 2 回目の直し(表は完成)、K02_fix・K03_fix | 絵 02 05 07 12 13 14 の描き直し、BQ・BM へ列を渡す |
| BP a90f433ba9cb4f086 | K36_kept(絵 6 枚が合い、主に採った)、三角の絵 CX2_T_01〜05 | 三角の K33 の直しは完成(○ 20・まだ 85・× 1)。三角の主は「抜けを確かめてから入る」形に決めた(FIX_HISTORY 242。2 倍以上は 89 行)。動いている:その 89 行に 45 項目を付ける(`step_cx2_trirows`)。三角の点が抜けた時に決まっていたかの確かめ |
| BN a97dc9adf7caf9d72 | K23_entry、K24_sign2、十字の足の列、K13 の「レンジを抜けた」(絵 6 枚とも良い) | 動いている:三角の K24 の主を「今の抜けが始まった足」から見る形に直す(AI の計算で ○ 56・× 2・まだ 31)、反転の足の大きさの列(FIX_HISTORY 251) |
| BM a9c32a2cc233f4ef1 | `step_db_join`、三角の「線に触れて入る」利確 446 行(2 倍以上 137)、両側の記録(`step_db_tri_both`。反対側は `_after` でわざと開いていない) | まとめが出来たらつなぎ直し、線に置いて触れた瞬間に反対側で入る形 |
| BB a359b59f6e0e86037 | 入った後の動きの記録、先を隠した 48 枚と 96 場面の確かめ(どちらも不合格。FIX_HISTORY 246・247・250)、つなぐ表 `step_di_join_after` 2,888 行 | 手すき。まとめの 2 回目が出来たら `step_di_join.py` をもう 1 度 |
| BD aefba7212e596130d | `step_dc_cols`(K57_fix を主・K52_fix・K17_start)、`step_dc2_cols`(K48_fix・K30_fix) | 足した 55 行の K48 の内訳(`step_dc3_cols`)、絵の横の文 |
| BC a26c4262641788e8f | 似た波形の 24 場面(まだ使えない。FIX_HISTORY 249)、同じ線で何度も入る場面の列 `step_dh_sameline`(AI の確かめで違い 0。252) | 動いている:45 項目それぞれの残りを 1 枚の表にする(`step_dk_cover`) |
| BA ae02d203cc1ed091d | 1 枚に 6 場面の絵の型。最初の 24 枚(144 場面)は AI が全部見た(入る 61・入らない 83。結果は見ていない) | 残り 391 枚は、45 項目の表が決まってから描く |

その後:まとめの表を `step_cy_trades` の上に作る → 項目を 1 つずつ「入っている」へ上げる → 不具合 0 → Fable の点検 → 数えるプログラム → Fable の点検 → 所有者に見本の絵で OK をもらう → 全部の絵を AI が見る → 1 回だけ数える。
主に使う列の決め方は FIX_HISTORY 185〜231。最後に見る 20 場面(`research_pdca/v7_scenes/FINAL32.md`)は、それまで描かない・開かない。

## 5. 守る事
- 所有者への結果・長い報告は、`docs/READER_CHECK.md` のとおり、中身を知らない係に読ませてから出す(M731)。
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
