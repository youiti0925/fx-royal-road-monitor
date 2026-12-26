# 大きい波の版の書類(big_wave)

観測専用。成績は計算していない。門は **FAIL**(PREREG.md と OWNER_APPROVAL.md を置いていない。ほかに未実装と未決)。

## 作り直し(リポジトリの中で)
    cd research_pdca/big_wave/code
    python repro.py                      # 切り替え(15分足・前の作り)で 14/22, 10/15 が33回目と同じかを比べる
    python truncate.py                   # 8回分。判断の時で1分足を切って作り直す
    python run.py --out ../../triple2_draft/round43        # 入りと記録の表
    python lastleg.py --out ../../triple2_draft/round43 --cut 4   # 別の手法(最後の波)の表。切って作り直す確かめ付き
    python owner_page.py                 # 所有者向けのページ docs/research/round43/ と絵 charts/owner/
    python report.py header              # 何を見たか。成績は使わない
    python charts.py                     # 点検用の絵(今の入り17回 × 4枚)
    python selfcheck.py ../charts ../charts/selfcheck.csv   # 全部の絵に、見た記録があるか
    python check_rules.py                # 決まりの確かめ(作り物の足など)。K25 は足りないと出る
    python calendar_check.py             # 予定表の抜けの確かめ
    python run.py --switches             # 切ってある決まりを入れた時の回数
    NODE_PATH=$(npm root -g) node ../../triple2_draft/round43/check_page.js   # ページを幅360・390で確かめる
前の作り: `finder.load(fix=())`、回数の上限を外す: `choose(limits=())`。
`report.py results` は門を通るまで動かない。下書き: `../../triple2_draft/round35/PREREG_draft.md`。

## 注意
- `scripts/study_gate.py --audit` は一部のコードを「成績のスクリプトかもしれない」と出す(損切りの幅の列名 pips や、報告の言葉に反応する)。成績は計算していない。
- 点検用の絵 `charts/e*.png` は今の版で作り直した(判断の時までの足だけ。字の重なり無し)。**目の確かめはしていない**ので、`charts/selfcheck.csv`(前の版の記録)とは合わず、selfcheck.py は通らない。
- 目で見たのは所有者向けの絵 `charts/owner/`(16枚)だけ。
- `../triple2_draft/big_wave_papers/sensitivity.py` は消した前の版のコードを使うので、今は動かない。
- `charts/` と `data/` は .gitignore の対象(残すなら `git add -f`)。予定表 data/calendar.csv は code/event_calendar_build.py で作る。

## 所有者にしか決められない質問
`../triple2_draft/round37/decisions.md`(10問と、数字ではない4つ)。回数の表は前の版の物。
