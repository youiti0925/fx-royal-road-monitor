# 別の AI に見てもらうための紙(2026-12-30)
この紙だけで話が分かるように書いた。くわしくは一緒に渡すファイルを見てほしい。前の AI の結論を正しいと思わず、疑って見てほしい。

## git の場所
- リポジトリ(公開): https://github.com/youiti0925/fx-royal-road-monitor
- **見る枝(ブランチ): `claude/initial-scaffold-setup-naMYM`**。最初に開く枝には、今の作業は入っていない。
- 今の状態: https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/docs/HANDOFF.md
- 読みのプログラム: https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/research_pdca/v7_reading/code/read.py
- 線と型を選ぶ部品: https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/research_pdca/v6/code/v6h.py
- 読みの絵 12 枚: https://github.com/youiti0925/fx-royal-road-monitor/tree/claude/initial-scaffold-setup-naMYM/docs/research/v7_reading

## 頼みたい事
ドル円のチャートから、人が目で見る「流れ・山谷・水平の線・斜めの線・三角やくさび・二つの底や三尊」をプログラムで読む所が、何度直しても直り切らない。原因と、もっと良い作り方を教えてほしい。

## 目的
- 所有者が使う「王道」の売買(日足・4 時間足で流れを見て、15 分足・5 分足で入る)を、プログラムで正しく再現する。
- 儲かるか(目標は 1 年で元手 2 倍、勝率 70%)を、過去のデータで確かめる。
- 観測専用。本物の注文は出さない。費用 0 円(有料の API は使わない)。

## 変えてはいけない事(所有者の決まり)
- 必須の 45 項目を勝手に外さない。でも「全部 ○ でないと入れない」にもしない。○× を記録して、どれが効くか比べる。
- 損切りは近く、根拠が崩れる所。利確は次の主要な線で、損切りの幅の 2 倍以上ある時だけ入る。
- 抜けてすぐ入らず、切り替わったのを確かめてから入る。
- 斜めの線は、山谷が 20 本以上離れ、間に 2 回触れる物。ひげは線からはみ出してもよい。
- 1 枚の絵だけに合わせた直しはしない。

## 今の本当の状態
- **一番新しい状態は [HANDOFF.md](https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/docs/HANDOFF.md) を見てほしい**(作業が進むたびに書き直す。この紙には数字を写さない)。直した履歴は [FIX_HISTORY.md](https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/docs/research/FIX_HISTORY.md)、不具合は [DEFECTS.csv](https://github.com/youiti0925/fx-royal-road-monitor/blob/claude/initial-scaffold-setup-naMYM/docs/research/DEFECTS.csv)。
- 儲かる方法は見つかっていない。成績と呼べる正しい数字は 1 つも無い。
- 絵が「合う」と決めているのは前の AI の目で、所有者が 1 枚ずつ確かめた物ではない。

## うまくいかなかった事
1. 三角などの抜けを、水平の線用の判定に流していた。いくつかの項目は、調べずに ○ を返していた。
2. 悪い所を見つけるたびに「入らない条件」を足し、回数が減って、戻す、を 3 回くり返した。
3. 正しいと確かめる前に、何度も成績を数えた。
4. 直した所の確かめが足りず、「合う」と言った絵を後で「合わない」に変えた。
5. 三角・くさびの決め方。上の線と下の線を別々に選び、長さが 3 時間と 17 時間の 2 本を「三角」と呼んだ。割合(重なり 3 分の 1 以上)で決めたら、別の正しい型が消えた。

## 答えてほしい質問
1. 山谷・線・型を読む作り(read.py)に、根本の間違いはあるか。直すか、作り直すか。
2. 三角・くさびの 2 本の線を組にして選ぶ、良い決め方は何か。
3. 「今の波」の始点と端を、どの足で、どう決めるのが良いか。
4. AI の目だけに頼らず、読みが正しいと確かめる方法は何か。必要な枚数は。
5. 45 項目のうち、機械で判定できる物と、できない物はどれか。
6. この手法に有利さがあるかを、後付けにならずに確かめる一番短い手順は何か。
7. このまま続ける価値があるか。無いなら、その理由。

答える時は、分かった事・推測・分からない事を分けてほしい。儲かると保証する言い方はしないでほしい。

## 一緒に渡すファイル
- `HANDOFF.md` 今の状態と順番
- `DEFECTS.csv` 直っていない不具合
- `READING_SPEC.md` 読みの決まり
- `read.py` 読みのプログラム(作業中の途中の版)、`v6h.py` 線と型を選ぶ部品
- `CORE.csv` 必須の 45 項目
- `R_B008.png`(合わない例)、`R_B010.png`(合う例)
