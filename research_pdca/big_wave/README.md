# 大きい波の版の書類(big_wave)

観測専用。成績は計算していない。門は **FAIL**(PREREG.md と OWNER_APPROVAL.md を置いていない。ほかに未実装と未決)。

## 作り直し(リポジトリの中で)
    cd research_pdca/big_wave/code
    python repro.py                      # 版1 14場面22回、版2 10場面15回。33回目の表と同じかを比べる
    python truncate.py                   # 6回分。判断の時で1分足を切って作り直す
    python run.py --out <フォルダ>         # 入りと記録の表(今の出力は ../../triple2_draft/round35/)
    python report.py header              # 何を見たか。成績は使わない
`report.py results` は門を通るまで動かない。下書き: `../../triple2_draft/round35/PREREG_draft.md`。

## 注意
- `scripts/study_gate.py --audit` は rules.py と run.py を「成績のスクリプトかもしれない」と出す(損切りの幅の列名 pips に反応する)。成績は計算していない。
- 絵はこの版ではまだ無い。33回目の絵は `../../triple2_draft/code_round33/draw33.py`。
- `../triple2_draft/big_wave_papers/sensitivity.py` は消した前の版のコードを使うので、今は動かない。
- `data/` は .gitignore の対象。予定表 data/calendar.csv は code/event_calendar_build.py で作る。

## 所有者にしか決められない質問(先に聞く順)
1. 【K08・K15】大きく下げた後の戻りで4時間足が上に向いても、売りを探す? (探す=版1 / 探さない=版2)
2. 【K44・K49】指標(移動平均・MACD・RSI)の賛成が無いと残らない入りがある。指標を数えてよい?
3. 【K31・M162】戻りが帯(50〜61.8%)のどこまで外でも根拠に数える?
4. 【M169の6番】1本の急な足でできた波は使わない?
