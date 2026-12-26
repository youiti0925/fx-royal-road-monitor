# 大きい波の版の書類(big_wave)

観測専用。成績は計算していない。門は **FAIL**(PREREG.md と OWNER_APPROVAL.md を置いていない。ほかに未実装と未決)。

## 作り直し(リポジトリの中で)
    cd research_pdca/big_wave/code
    python repro.py                      # 切り替え(15分足・前の作り)で 14/22, 10/15 が33回目と同じかを比べる
    python truncate.py                   # 8回分。判断の時で1分足を切って作り直す
    python run.py --out <フォルダ>         # 入りと記録の表(今の出力は ../../triple2_draft/round38/)
    python report.py header              # 何を見たか。成績は使わない
    python charts.py                     # 絵 160枚(44回から種を固定して40回。1回に4枚: 波・形・入る所・線)
    python selfcheck.py ../charts ../charts/selfcheck.csv   # 全部の絵に、見た記録があるか
    python check_rules.py                # 決まりの確かめ(作り物の足など)。K25 は足りないと出る
    python calendar_check.py             # 予定表の抜けの確かめ
    python run.py --switches             # 切ってある決まりを入れた時の回数
`report.py results` は門を通るまで動かない。下書き: `../../triple2_draft/round35/PREREG_draft.md`。

## 注意
- `scripts/study_gate.py --audit` は rules.py・run.py・charts.py・check_rules.py を「成績のスクリプトかもしれない」と出す(損切りの幅の列名 pips や、報告の言葉に反応する)。成績は計算していない。
- 絵は `charts/`(判断の時までの足だけ。字の重なり無し。`charts/check_pictures.csv`)。見えたおかしい所は `charts/selfcheck.csv`。所有者にはまだ見せていない。
- `charts/` も .gitignore の対象(残すなら `git add -f`)。
- `../triple2_draft/big_wave_papers/sensitivity.py` は消した前の版のコードを使うので、今は動かない。
- `data/` は .gitignore の対象。予定表 data/calendar.csv は code/event_calendar_build.py で作る。

## 所有者にしか決められない質問
`../triple2_draft/round37/decisions.md`(10問と、数字ではない4つ)。1つずつ変えた時の回数は `../triple2_draft/round37/vary.csv`、分類は `undecided.csv`。
