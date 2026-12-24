# triple2 — 資料どおりのトリプル根拠(ドル円・5分足)

今の状態(2026-12-24): **場面の数と簡単な絵まで(`../triple2_draft/round3/`)。所有者の承認はまだない。成績は計算していない。門は不合格(それが正しい)。**

| ファイル | 中身 |
|---|---|
| DESIGN.md | 手順(所有者の10段階の順)。決まりごとに資料の文と CORE の番号 |
| ASSUMPTIONS.csv | 数字・定義の全部(205行)。資料 37、所有者 18、**未決 150**(AI の仮 143、先生の図からの候補 7)。点検役(設計役とは別)が 16行を足し、3行の根拠を直した。2回目の点検役がコードの中だけにあった 32行(X01〜X32)を足した。3回目の点検役(2026-12-24)が 4行(P24、B04b、X33、M06)を足し、P09・P11・P23 を「見せた24枚」の話だけに直した |
| OPEN.md | 未決の質問 O01〜O26 と、絵の案 |
| CHART_SPEC.md | 見本の絵に描く物 |
| FIDELITY.csv | CORE 70行への答え。全部「missing」(コードがないため) |
| SOURCES.md | 読んだ物と読んでいない物 |
| PREREG_draft.md | 決まりの下書き。所有者が絵を承認した後に PREREG.md にする |

注意: OPEN.md・CHART_SPEC.md・PREREG_draft.md は、門(scripts/study_gate.py)から見ると「結果のファイル」になる。PREREG.md を登録する前に、フォルダの外へ移すか DESIGN.md にまとめること。一度コミットすると、消しても門は不合格のままになる。くわしくは OPEN.md の最後。

## 置き場所(2026-12-24)
OPEN.md、CHART_SPEC.md、PREREG_draft.md、scenes.csv、funnel.txt、charts/ は `research_pdca/triple2_draft/` に移した。
門(study_gate.py)が「PREREG.md より古い結果ファイル」と見るため。所有者の承認と PREREG.md の登録の後に、場面とチャートを作り直す。
コードの出力先は triple2_draft/round4/(round3 は前の利確=波の端の結果)。順に find_scenes.py、rules_off.py、sensitivity.py、pictures.py(draw.py は古い絵用で、今の表では走らせていない)。
