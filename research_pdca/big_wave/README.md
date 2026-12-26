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
- 点検用の絵 `charts/e*.png`(65枚)は今の版で作り直し、作った本人が一覧で見て `charts/selfcheck.csv` に記録した(51回目)。
- 51回目: 戻りの入りにも「次の足が続いた抜け」を当てる(K28)。`python run.py --no-k28` で前の作り。
- `../triple2_draft/big_wave_papers/sensitivity.py` は消した前の版のコードを使うので、今は動かない。
- `charts/` と `data/` は .gitignore の対象(残すなら `git add -f`)。予定表 data/calendar.csv は code/event_calendar_build.py で作る。

## 所有者にしか決められない質問
`../triple2_draft/round37/decisions.md`(10問と、数字ではない4つ)。回数の表は前の版の物。

## 53回目の直し
- 続かなかった抜けは数えない(N50・N53)。逆側・割れたまま・利確の線は支えに数えない(N51)。戻りの深さを旗・三角にも記録(N52)。
- 前の回の数: `BW_OVERRIDE='{"N50":"off","N51":"off","N52":"off","N53":"off"}'`。
- 入りの表: `../triple2_draft/round53/`。`charts/` の絵は53回目より前の物で、線の絵は数えた線だけを描く形にまだ直していない。

## 55回目の直し(54回目の点検)
- **訂正**: 53回目の作りは、すでに線の外にいた足を抜けと数えていた。
- 抜けは線を越えた足だけ(`N60`)。二番底・3回の首は2つの底の間の一番端(`N61`)。前の抜けは首ができた所から(`N62`)。右肩を終値で割ったら終わり(`N63`)。戻りで首の内側・旗の反対側へ出たら終わり(`N64`・`N65`、`N53` は off)。支えの線の決まりは53回目のまま。
- 前の回の数に戻す: `BW_OVERRIDE` に {"N53":"on","N60":"off","N61":"off","N62":"off","N63":"off","N64":"off","N65":"off"}。
- 回数・点検の表: `../triple2_draft/round55/`。`charts/` の絵は53回目より前の物。
