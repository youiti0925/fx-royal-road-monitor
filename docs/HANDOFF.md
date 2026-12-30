# 引き継ぎ(最初にこれを読む)
更新:2026-12-30。段階が進むたび、この紙を書き直す(追記で伸ばさない。昔の事は最後の一覧の先にある)。

## git の場所
- リポジトリ(公開): https://github.com/youiti0925/fx-royal-road-monitor
- **見る枝(ブランチ): `claude/initial-scaffold-setup-naMYM`**。最初に開く枝には、今の作業は入っていない。
- 今の状態: https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/docs/HANDOFF.md
- 読みのプログラム: https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/research_pdca/v7_reading/code/read.py
- 線と型を選ぶ部品: https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/research_pdca/v6/code/v6h.py
- 読みの絵 12 枚: https://github.com/youiti0925/fx-royal-road-monitor/tree/claude/initial-scaffold-setup-naMYM/docs/research/v7_reading

## 1. 何のためか
- 所有者の「王道」の売買を、プログラムがチャートから正しく読めるようにする。
- 目標は、儲かる事(1 年で元手 2 倍)と、勝率 70%。
- 観測専用 / READY通知不可 / 売買未使用。本物のお金の注文は出さない。費用 0 円。まずドル円だけ。

## 2. 今の本当の状態
- **儲かる方法は、まだ見つかっていない。** 今までの成績は全部「実験」で、王道の検証と呼べる物は 1 つも無い。
- **プログラムはまだ直っていない。** 直っていない不具合は 25 個、直ったと確かめ終わった物は 0 個。
- 資料の必須 45 項目:入っている 17・半分 28(前の作りでの数。新しい読みにつないだら、全部「未確認」に戻して点検し直す)。
- 直す前のプログラムが見つけた場面(131 回)は、正しくない土台。勝ち負けや割合を語る数字に使わない。読みの試運転にだけ使い、直ったら捨てる。

## 3. 今している事
チャートを読む所を 1 つにまとめて作り直している(所有者 M541「読む所を作り直す」)。場所は `research_pdca/v7_reading/`。
- 決まり:`READING_SPEC.md` / プログラム:`code/read.py` / 絵:`docs/research/v7_reading/`
- 直し 1 回目:12 枚中 3 枚が目と合った。2 回目:12 枚中 8 枚。3 回目:直した 4 枚だけ見て 3 枚(残り 8 枚は未確認)。
- 4 回目:12 枚を全部見て 9 枚が合った。長さが違う 2 本の「三角」は直ったが、直し方が悪く、別の 3 枚が壊れた。
- 5 回目:2 本の線が同じ時間に両方とも値段に触れている時だけ「型」と呼ぶ。固定の 12 枚のうち 6 枚を開いて、6 枚とも合った(残り 6 枚は 5 回目では開いていない)。
- 初めて見る 6 枚は、線と型は 6 枚とも合ったが、流れまで合ったのは 1 枚だけ。不合格。原因は、大きく動いた後にほとんど戻しても、流れが元の向きのままだった事。
- 6 回目(作業中):波の 61.8% より深く戻したら、流れを「様子見」にする(全部の足。61.8% は AI の仮定)。その後、別の初めての 6 枚で確かめる。

## 4. この後の順番(飛ばさない)
1. 固定の 12 枚が全部、目と合う。
2. まだ見ていない 6 枚も全部合う。1 枚でも違えば直して、別の 6 枚。
3. 45 項目を新しい読みにつなぎ、1 つずつ点検する。データ:公式の発言 136 件(うち財務大臣の会見 54 件)を集めた。財務大臣の分は元のページと照らして全部合った。26 件は時刻不明。まだプログラムにつないでいない。財務官の発言やニュースだけの発言は集めていない。
4. 不具合が 0 個になる。
5. 場面を最初から探し直す(三角などの抜けだけでなく、二つの底、三尊、水平の線も)。
6. 全部の絵を 1 枚ずつ見てから、3 つの入り方(すぐ・確かめてから・戻りを待つ)を並べて 1 回だけ数える。
7. 負けた回を 4 つに分け(`LOSS_REVIEW.md`)、入る時の 1 分足の反応と勢いを勝ち負けで比べる(`M1_PLAN.md`)。

## 5. 守る事
- 45 項目は外さない。全部 ○ でないと入れない、にもしない。○× を記録して比べる。
- 形を探してよい期間は、今は 2022-09〜2023-02。最後の確かめ用の期間は、先に見ない。
- 知っている不利な事は、聞かれる前に書く。終わっていない時は「まだ終わっていません」と先に書く。
- `study_gate` を呼ばない古いスクリプトが 641 本ある。今の作業で使う 19 本のほかは動かさない。見張りの試験は落ちたまま(ゆるめない)。

## 6. この紙の更新
直しの履歴・不具合・結果のどれかを変えたら、この紙も書き直して push する(所有者 M578)。忘れると `scripts/handoff_gate.py` が返事の終わりで止める。

## 7. くわしく見る所
- 決まり:`CLAUDE.md`、失敗と対策:`docs/LESSONS.md`
- 不具合の一覧:`docs/research/DEFECTS.csv`、直し方:`docs/research/FIX_PLAN.md`、直した履歴:`docs/research/FIX_HISTORY.md`
- 今までの結果:`docs/research/RESULTS_LEDGER.md`
- 所有者の言葉(原文):`research_pdca/materials/owner_messages.txt`、売買の決まり:`research_pdca/materials/OWNER_TRADE_RULES.md`
- 45 項目:`research_pdca/materials/CORE.csv`
- 休んでいる別の手法:スキャルピング `research_pdca/scalp_bb1m/`、`research_pdca/bb_playbook/`(王道と混ぜない)
