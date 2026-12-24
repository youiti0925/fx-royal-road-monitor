# pullback_turn(大きい波の押し・戻りで入る)

書類だけ。**成績は計算していない。成績のコードはない。** 門は FAIL。

- DESIGN.md: 作り
- ASSUMPTIONS.csv: 数字と定義 64 件(資料 11、所有者の決定 9、調べて決めた 3、AI の仮定 41)。code/ の行番号付き。`code/`・`../` で始まる道はこのフォルダから。
- FIDELITY.csv: 資料の決まり 70 件(実装 14、未実装 56、対象外 0)
- SOURCES.md: 読んだ物・読んでいない物
- code/: round10 の finder.py・run.py・plain.py の写し。書類作りでは走らせていない(読み込めることだけ確かめた)。
- 決まりの下書き: `../triple2_draft/round10/PREREG_draft.md`

写しで変えた所: 道の 3 行(finder.py 12・21 行、run.py 74 行。写した先でも読み込め、結果をこのフォルダに書かないため)と、門が見る番号のコメント。計算は変えていない。

## PASS までに足りない物
1. **PREREG.md**(決まりの登録)。今は下書きだけ。
2. **OWNER_APPROVAL.md**(所有者の絵の承認)。この作りの絵に OK はない。round10 の絵は細かい版(L1・L3)だけで、大きい版(L0)の絵は code/ では描かない。大きい版の絵は round9 にある(この書類作りでは開いていない)。
3. **未決の値 44 件**(AI の仮定 41、調べて決めた 3)。所有者が答えるまで未決。
4. **資料の決まり 56 件が未実装。** 作るか、所有者が番号を挙げて外すと言うか。
5. 実装した中で K11・K32・K55 は、所有者の答えはあるが、番号を挙げた言葉がないので門は「未決」と出す。
6. **LEDGER.md を読んでいない。**
7. 中で使う common.py・find_scenes.py がこのフォルダの外にあり、値を triple2/ASSUMPTIONS.csv から読んでいる(PREREG.md に名前を書くか、写す)。

## 所有者の決定・資料と食い違う所
- 大きい版は 15 分足で入る。決定は「ドル円、5分足」。
- 抜けてすぐは、抜けた足の終値。選択肢の説明は「ネックを抜けた次の足」。
- 型ができていなくても入る。資料 K33 は型の完成が要る。
- 帯は 38.2〜78.6%。資料 K31 は 50〜61.8%。
- 3 つの根拠のうち、レジサポ転換の線がない(K29)。

## 別に気づいたこと
`python scripts/study_gate.py --audit` の試験(tests/test_study_gate.py の「新しいスクリプトは一覧に足せない」)は、この書類作りの前から一覧に無いファイルがあり、今回の写し 3 つも一覧に無いファイルとして加わる(成績のコードではないが、pips などの言葉で引っかかる)。試験そのものは走らせていない。

## 点検がまだの物
作った本人とは別の点検役は、この書類をまだ読んでいない。CLAUDE.md の点検 1〜7 は未実施。

## 門の出力(全文)
`python scripts/study_gate.py research_pdca/pullback_turn`(終了コード 1)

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
- FIDELITY.csv K10: status is missing (not implemented)
- FIDELITY.csv K11: owner has not decided this point: the owner's message that holds the quote does not name K11, so it is not shown to be about this item: Q3 日足がレンジで4時間足だけ一方向の時: 4時間足の向きに進める
- FIDELITY.csv K12: status is missing (not implemented)
- FIDELITY.csv K13: status is missing (not implemented)
- FIDELITY.csv K14: status is missing (not implemented)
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
- FIDELITY.csv K32: owner has not decided this point: waiver quote is not in the owner's messages: Q1 フィボは「流れの始点から、直近の端(最高値・最安値)まで
- FIDELITY.csv K33: status is missing (not implemented)
- FIDELITY.csv K35: status is missing (not implemented)
- FIDELITY.csv K36: status is missing (not implemented)
- FIDELITY.csv K37: status is missing (not implemented)
- FIDELITY.csv K38: status is missing (not implemented)
- FIDELITY.csv K39: status is missing (not implemented)
- FIDELITY.csv K40: status is missing (not implemented)
- FIDELITY.csv K41: status is missing (not implemented)
- FIDELITY.csv K42: status is missing (not implemented)
- FIDELITY.csv K43: status is missing (not implemented)
- FIDELITY.csv K46: status is missing (not implemented)
- FIDELITY.csv K47: status is missing (not implemented)
- FIDELITY.csv K48: status is missing (not implemented)
- FIDELITY.csv K49: status is missing (not implemented)
- FIDELITY.csv K50: status is missing (not implemented)
- FIDELITY.csv K51: status is missing (not implemented)
- FIDELITY.csv K55: owner has not decided this point: needs the owner's words inside 「」 in 'note'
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
- FIDELITY.csv K69: status is missing (not implemented)
- FIDELITY.csv K70: status is missing (not implemented)
- SOURCES.md does not name research_pdca/materials/LEDGER.md
- undecided value: A02 期間
- undecided value: A03 値段のデータ
- undecided value: A04 日足・4時間足の区切り
- undecided value: A05 5分・15分・30分・1時間・1分足の区切り
- undecided value: A06 値段がない時間
- undecided value: A07 判断の時
- undecided value: A08 1pip
- undecided value: B01 大きい版の足(波を見る足・入る足)
- undecided value: B02 大きい版の上の足
- undecided value: B03 細かい版の足の組 L1〜L4
- undecided value: B04 絵の中くらいの足
- undecided value: C02 ATRの平均のしかた
- undecided value: C03 どの足のATRか
- undecided value: D02 上の足の山と谷
- undecided value: D03 入る足の山と谷(ネック・二番底)
- undecided value: D04 同じ高さ・ひげ・山谷の並べ方
- undecided value: D07 何個の山谷で決めるか・調べる範囲
- undecided value: D09 4時間足の向きの最初と割る幅
- undecided value: E03 始点を探す本数
- undecided value: E05 直前の高値を割った後(売り)
- undecided value: E07 端の更新
- undecided value: E08 押しの底(戻りの上)
- undecided value: F01 帯の浅い側
- undecided value: F02 帯の深い側
- undecided value: F04 帯で見る値
- undecided value: G03 上の足が不明の時
- undecided value: H01 ネック(1回で返した時)
- undecided value: H02 ネック(底を2回試した時)
- undecided value: H04 試しが何回もある時
- undecided value: H05 山になるかもしれない足がある時
- undecided value: H06 前のネック(比べる用。今は使わない)
- undecided value: H07 型の名前を付ける幅
- undecided value: I02 抜けてすぐで入る値段
- undecided value: I03 ネックが分かる前に抜けていた時
- undecided value: I05 戻ったとする近さ
- undecided value: I07 戻りを待つ本数
- undecided value: I08 戻ってからの入る条件
- undecided value: J02 損切りを置く端
- undecided value: J04 主要な線の決め方
- undecided value: K01x 週末・休みのすきま
- undecided value: K02x 重なりの数え方
- undecided value: K03x 波の端の長いひげの印
- undecided value: K04x 手数料の参考
- undecided value: K05x 絵の選び方
```
