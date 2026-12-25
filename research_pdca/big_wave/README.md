# 大きい波の版の書類(big_wave)

観測専用。成績は計算していない。門は **FAIL**(下の出力)。

## 中身
- `DESIGN.md` 作り / `ASSUMPTIONS.csv` 決めた値と根拠 / `FIDELITY.csv` 資料の70項目との照らし合わせ / `SOURCES.md` 読んだ物
- `code/` 場面を作るコード(16回目のコードの写し。変えたのは出力先、値の読み先、一時フォルダ、行の後ろの番号コメントだけ)
- 下書きと質問: `../triple2_draft/big_wave_papers/`(PREREG_draft.md、questions.md、questions_tail.md、sensitivity.py・.csv、question_pictures.py、review.md)
- 所有者向けの絵: `../../docs/research/big_wave/questions.html`

## 場面の作り直し
リポジトリの一番上で:

    python research_pdca/big_wave/code/repro.py

元の1分足から作り直し、`triple2_draft/round16/scenes_L0.csv` と同じ(11場面・14回)かを比べる。出力は `triple2_draft/big_wave_papers/repro/`。
値はこのフォルダの `ASSUMPTIONS.csv` だけから読む(2026-12-25 に直した。期間・ATR・4時間足と日足の山谷・250本・78.6% の6つ。`find_scenes.py` の単体実行は使えなくなった)。`plain16.py` は16回目の絵の描き手の写しで、repro.py は呼ばない(先に run16.py report が要る)。
一時フォルダは `TRIPLE2_CACHE`、無ければ OS の一時フォルダ(2026-12-25 に直した。直した後も 11場面・14回は1バイトまで同じ)。

## 点検(2026-12-25、作った本人とは別の点検役)
結果は `../triple2_draft/big_wave_papers/review.md`。値の一覧は 61 → 72 行、資料の項目の「実装」は 14 → 13、質問は 11 → 12 問。下の門の出力は点検の後の物。

## 2026-12-25 追加: 資料の未実装 57 項目(26回目)
- 記録: `code/record.py`(向き・線・形・8項目など)、切り替え: `code/switches.py`(全部「切」)、絵: `code/charts.py`、報告: `code/report.py`、切って作り直し: `code/truncate.py`。
- 表と絵は `../triple2_draft/round26/`。
- 数字は `ASSUMPTIONS.csv` から読む(`code/values.py`)。全部「切」で 11 場面・14 回は前と 1 バイトまで同じ。
- 門の理由は 118 → 131 行。未実装は 57 → 44。AI の仮定の行が 26 増えた。下の出力は追加の前の物。

## 2026-12-25 追加: 予定表と残り10項目(29回目)
- `code/event_calendar_build.py` → `data/calendar.csv`(入りの前後24時間を記録)、`code/selfcheck.py`(絵を見た記録)、`code/oldapp_check.py`。表と絵は `../triple2_draft/round29/`。
- 実装になったのは K61・K68 の2つ。未実装は 44 → 42。下の出力は前の物。

## 門の出力
`python scripts/study_gate.py research_pdca/big_wave`

```
FAIL
- PREREG.md is missing or empty: rules are not registered
- OWNER_APPROVAL.md is missing: the owner has not approved sample charts
- FIDELITY.csv K01: status is missing (not implemented)
- FIDELITY.csv K02: status is missing (not implemented)
- FIDELITY.csv K03: status is missing (not implemented)
- FIDELITY.csv K04: status is missing (not implemented)
- FIDELITY.csv K05: status is missing (not implemented)
- FIDELITY.csv K06: status is missing (not implemented)
- FIDELITY.csv K07: status is missing (not implemented)
- FIDELITY.csv K08: status is missing (not implemented)
- FIDELITY.csv K09: status is missing (not implemented)
- FIDELITY.csv K10: status is missing (not implemented)
- FIDELITY.csv K11: owner has not decided this point: the owner's message that holds the quote does not name K11, so it is not shown to be about this item: Q3 日足がレンジで4時間足だけ一方向の時: 4時間足の向きに進める
- FIDELITY.csv K12: status is missing (not implemented)
- FIDELITY.csv K13: status is missing (not implemented)
- FIDELITY.csv K15: status is missing (not implemented)
- FIDELITY.csv K16: status is missing (not implemented)
- FIDELITY.csv K17: status is missing (not implemented)
- FIDELITY.csv K18: status is missing (not implemented)
- FIDELITY.csv K19: status is missing (not implemented)
- FIDELITY.csv K20: status is missing (not implemented)
- FIDELITY.csv K21: status is missing (not implemented)
- FIDELITY.csv K22: status is missing (not implemented)
- FIDELITY.csv K23: status is missing (not implemented)
- FIDELITY.csv K25: status is missing (not implemented)
- FIDELITY.csv K26: status is missing (not implemented)
- FIDELITY.csv K27: status is missing (not implemented)
- FIDELITY.csv K28: status is missing (not implemented)
- FIDELITY.csv K29: status is missing (not implemented)
- FIDELITY.csv K30: status is missing (not implemented)
- FIDELITY.csv K31: status is missing (not implemented)
- FIDELITY.csv K32: owner has not decided this point: the owner's message that holds the quote does not name K32, so it is not shown to be about this item: うん
- FIDELITY.csv K35: status is missing (not implemented)
- FIDELITY.csv K36: status is missing (not implemented)
- FIDELITY.csv K37: status is missing (not implemented)
- FIDELITY.csv K39: status is missing (not implemented)
- FIDELITY.csv K40: status is missing (not implemented)
- FIDELITY.csv K41: status is missing (not implemented)
- FIDELITY.csv K42: status is missing (not implemented)
- FIDELITY.csv K43: status is missing (not implemented)
- FIDELITY.csv K45: status is missing (not implemented)
- FIDELITY.csv K46: status is missing (not implemented)
- FIDELITY.csv K47: status is missing (not implemented)
- FIDELITY.csv K48: status is missing (not implemented)
- FIDELITY.csv K49: status is missing (not implemented)
- FIDELITY.csv K50: status is missing (not implemented)
- FIDELITY.csv K51: status is missing (not implemented)
- FIDELITY.csv K55: owner has not decided this point: needs the owner's words inside 「」 in 'note'
- FIDELITY.csv K57: status is missing (not implemented)
- FIDELITY.csv K58: status is missing (not implemented)
- FIDELITY.csv K59: status is missing (not implemented)
- FIDELITY.csv K60: status is missing (not implemented)
- FIDELITY.csv K61: status is missing (not implemented)
- FIDELITY.csv K62: status is missing (not implemented)
- FIDELITY.csv K63: status is missing (not implemented)
- FIDELITY.csv K64: status is missing (not implemented)
- FIDELITY.csv K65: status is missing (not implemented)
- FIDELITY.csv K66: status is missing (not implemented)
- FIDELITY.csv K67: status is missing (not implemented)
- FIDELITY.csv K68: status is missing (not implemented)
- FIDELITY.csv K69: status is missing (not implemented)
- FIDELITY.csv K70: status is missing (not implemented)
- undecided value: D02 期間
- undecided value: D03 値段のデータ
- undecided value: D04 日足・4時間足の区切り
- undecided value: D05 5分・15分・1時間足の区切り
- undecided value: D06 判断の時
- undecided value: D07 足の組
- undecided value: D09 ATR のならし方
- undecided value: D10 ATR を測る足
- undecided value: D11 データの時計
- undecided value: W03 日足の山と谷(向きの決め方)
- undecided value: W05 日足の向きが不明の時
- undecided value: W07 波を持ち続ける(売り)
- undecided value: W09 始まりの探し方
- undecided value: W10 窓を広げる
- undecided value: W11b 78.6% の使い方
- undecided value: W12 1本だけの波は使わない
- undecided value: W13 始まりと端が同じ4時間足の波
- undecided value: W14 波の始め方
- undecided value: W15 売りは買いの鏡
- undecided value: Z01 戻りの帯
- undecided value: Z02 帯の測り方
- undecided value: P01 認める形
- undecided value: P02 15分足の谷(山)
- undecided value: P03 2回の試しの間
- undecided value: P04 型の長さ(最短)
- undecided value: P05 型の長さ(最長)
- undecided value: P07 ネック
- undecided value: P08 左の試しの場所
- undecided value: P09 中くらいの足の山谷(P08 の下げの始まり)
- undecided value: P10 右肩の離れ
- undecided value: P11 形の中心
- undecided value: P12 三尊の肩
- undecided value: P13 15分足の山谷(名前を付けるだけ)
- undecided value: E02 最初の抜けだけ
- undecided value: E03 待つ長さ
- undecided value: E04 抜けた足が大きすぎる
- undecided value: E05 抜けた終値が遠すぎる
- undecided value: E06 週の始まりの抜け
- undecided value: E07 戻りを待つ本数
- undecided value: E08 戻りの入りの近さ
- undecided value: E09 一度離れる
- undecided value: E10 戻ったとする近さ
- undecided value: E12 戻りの入りの確認の足
- undecided value: E14 入る値段
- undecided value: S02 損切りの ATR の足
- undecided value: X01 利確の線
- undecided value: C01 1つの押しに1回
- undecided value: C02 同じ足で2つ
- undecided value: C03 値段の穴
- undecided value: C04 山でも谷でもある足の順
- undecided value: C05 山谷の同じ高さと並び
- undecided value: C06 帯の端の印
- undecided value: R01 勝ち負けの決め方
- undecided value: R02 持つ期限
- undecided value: R03 費用
- undecided value: R05 1回目だけの表
```
