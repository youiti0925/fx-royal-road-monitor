# small_wave(小さい波の版)

観測専用。**成績はまだ計算していない。** 本物の値段で `code/report.py` を動かしたことは無い。
PREREG.md と OWNER_APPROVAL.md は作っていないので、門(`scripts/study_gate.py`)は通らない。

## 動かし方(`code/` で)
| 命令 | 出る物 |
|---|---|
| `python run.py --jobs 4` | `data/entries_by_ladder.csv`・`pool.csv`・`counts.csv`・`funnel.csv`(2分くらい)。列 target が near=近い線の版、far=波の端の版 |
| `python repro.py <フォルダ>` | 前の決まりに戻すと前の回の328件と同じかの確かめ(中の説明のとおり) |
| `python vary.py run --jobs 4` の後 `python vary.py table` | AI の仮定を1つずつ変えた回数(約3時間)。**今の `data/vary.csv` は49回目の直しの前の物**(元の数 328)。回していない。ASSUMPTIONS.csv の回数の列は、A73 と A92 だけ今の数(波の端の版のまとめ、元 334) |
| `python truncate.py` | 打ち切り試験7件(足の組ごとに1件、約2分) |
| `python test_arith.py`・`python test_report.py` | 作り物の足での試験 |
| `python noise_test.py run --out <フォルダ>`・`table` | でたらめな値動きで決まり全部を通す試験(80個で1時間くらい) |
| `python freeze.py` | 登録に貼る指紋の行 |
| `python charts.py` | 点検用の見本の絵 `charts/eNN_a.png`(波・入る所・線)と `eNN_b.png`(各足の山谷)。見た記録は `charts/selfcheck.csv` |
| `python selfcheck.py ../charts ../charts/selfcheck.csv` | 全部の絵に見た記録があるか |
| `python report.py` | 成績。門・指紋・主の利確の線・指標の表の期間のどれかがだめなら止まる |

`data/` は git に入らない設定。残すなら `git add -f`。

## 所有者が○×を付けて承認した後にすること
1. 所有者の言葉を `OWNER_APPROVAL.md` に書く。round45 のページは前の並べ方の一覧なので、斜めの支え線を含む絵とあわせて確かめる。
2. **利確の線は近い方か遠い方か**(ASSUMPTIONS の B13)を絵で答えてもらう。ほかの未決の値にも答えをもらい、`ASSUMPTIONS.csv` の basis を owner にする。
3. `triple2_draft/round49/PREREG_draft.md` を直して `PREREG.md` にする。
4. 絵を描き直す(波・帯・線・形・入る所・損切り・利確2つ)。`FIDELITY.csv` の missing を片づける。`LEDGER.md` を読んで `SOURCES.md` に書く。
5. 門が PASS したら `python report.py` を1回。

つまり、承認だけでは足りない。2〜4 が残っている。

前の調査の原因と対策: `../triple2_draft/causes/causes.md`

## 51回目の直し
- 戻りの入りも「次の足が続いた抜け」だけ(K28、`A122`。off で前の作り)。
- 旗・三角の損切りは反対側の線の外にも置く(K53、`A123`。off で前の作り)。
- 前の回の数と比べる: `SW_OVERRIDE` に {"A122":"off","A123":"off"}。
- 線: 作る物 = 斜めの支え・抑え、役目が逆の水平の帯、首、旗・三角の線。作らない物 = チャネル線。
- `triple2_draft/round49/PREREG_draft.md` の指紋は、今のコードと値より前の物。登録する時は作り直す。`data/vary.csv` も前の物。

## 53回目の直し
- 続かなかった抜けは数えず、後の抜けを見る(A128・A129・A133)。逆側・割れたままの線は数えない(A130)。8項目の形は根拠Bに合わせる(A131)。絵の下の段は理由に数えた線だけ。
- 前の回の数と比べる: `SW_OVERRIDE` に {"A128":"off","A129":"close","A130":"off","A131":"off","A133":"off"}。
- 回数: `../triple2_draft/round53/counts.csv`。`charts/` の絵は53回目より前の物(今の絵は `../triple2_draft/round53/charts/`)。抜けを待つ本数の上限は未決(A132)。

## 55回目の直し(54回目の点検)
- **訂正**: 53回目の作りは、すでに線の外にいた足(戻る向きの足も)を抜けと数えていた。「だましの後の本当の抜け」という説明は誤り。
- 抜けは、線を越えた足だけ(`A134`)。厳しい読み(前の終値が線の内側)は回数だけ。この読みだと、所有者が○とした24の形のうち10個の抜けの足が条件を満たさない(今の読みでは16番の1個)。
- `A133` は off、`A129` は close に戻した(どちらも資料に根拠が無い)。二番底の首は2つの底の間の一番端(`A135`)。前の抜けは首ができた所から(`A136`)。右肩を終値で割ったら終わり(`A137`)。戻り待ちで旗の反対側も見る(`A138`)。
- 前の回の数に戻す: `SW_OVERRIDE` に {"A133":"on","A129":"valid","A134":"off","A135":"off","A136":"off","A137":"off","A138":"off"}。
- 回数・点検の表・○×ページ: `../triple2_draft/round55/`、`docs/research/round55/index.html`。`data/` の表は55回目より前の物。
