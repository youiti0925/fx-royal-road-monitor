# small_wave(小さい波の版)

観測専用。**成績はまだ計算していない。** 本物の値段で `code/report.py` を動かしたことは無い。
PREREG.md と OWNER_APPROVAL.md は作っていないので、門(`scripts/study_gate.py`)は通らない。

## 動かし方(`code/` で)
| 命令 | 出る物 |
|---|---|
| `python run.py --jobs 4` | `data/entries_by_ladder.csv`・`pool.csv`・`funnel.csv`(約1分) |
| `python repro.py` | 前の回の328件と同じかの確かめ |
| `python vary.py run --jobs 4` の後 `python vary.py table` | AI の仮定を1つずつ変えた回数(約3時間) |
| `python truncate.py` | 打ち切り試験8件(約1〜2分) |
| `python test_arith.py`・`python test_report.py` | 作り物の足での試験 |
| `python report.py` | 成績。門を通るまで何もしない |

`data/` は git に入らない設定。残すなら `git add -f`。

## 所有者が○×を付けて承認した後にすること
1. 所有者の言葉を `OWNER_APPROVAL.md` に書く。round45 のページは前の並べ方の一覧なので、斜めの支え線を含む絵とあわせて確かめる。
2. 未決の値に答えをもらい、`ASSUMPTIONS.csv` の basis を owner にする。
3. `triple2_draft/round47/PREREG_draft.md` を直して `PREREG.md` にする。
4. `FIDELITY.csv` の missing を片づける。`LEDGER.md` を読んで `SOURCES.md` に書く。
5. 門が PASS したら `python report.py` を1回。

つまり、承認だけでは足りない。2〜4 が残っている。

前の調査の原因と対策: `../triple2_draft/causes/causes.md`
