# 数える日の命令(上から順に 1 行ずつ)

場所: `cd research_pdca/v7_scenes/code`。重い物は 1 つずつ。時間は作り物での稽古の実測(本物は未実測。読む物が増える分、長くなる)。
段ごとの読む表・出す表・止まる条件は `tables/step_rh2_list.csv`。図(流れの分かれ道)はプログラムが無いので、この中に無い。

## 数える前
| 順 | 命令 | 時間 |
|---|---|---|
| a | `python3 -B step_ok_pack.py build ../../oudo1` | 未実測 |
| b | `python3 -B royal_freeze_by_designer.py 2575`(封。数が違えば止まる)。a と b をコミット | 数秒 |
| c | 所有者に確認の紙と絵を見せ、返事を原文のまま秒までの時刻付きで `owner_messages.txt` に書く | - |
| d | `python3 -B step_ok_pack.py ok M番号 ../../oudo1`(M番号=所有者の返事。この後コミット) | 未実測 |
| e | `python3 -B ../../../scripts/study_gate.py ../../oudo1`(PASS でなければ数えない) | 未実測 |

## 数える(1 回だけ)
| 順 | 命令 | 時間(稽古) |
|---|---|---|
| 1 | `python3 -B royal_count.py` | 10〜60 秒 |
| - | ここで `tables/ROYAL1_*` をコミット | |

## 数えた後
| 順 | 命令 | 時間(稽古) |
|---|---|---|
| 2 | `python3 -B step_ft_judge.py --許し 王道を1回数えた後` | 4 秒 |
| 3 | `python3 -B step_go_money.py --許し 王道を1回数えた後` | 1 秒 |
| 4 | `python3 -B step_cost_side.py --許し 王道を1回数えた後` | 1 秒+1 分足の読み込み |
| 5 | `python3 -B step_rc_run_r29.py` | 2 秒+1 分足の読み込み |
| 6 | `python3 -B step_pm_all.py run` | 約 40 秒+1 分足の読み込み |
| 7-1 | `python3 -B step_cu_post.py --照らし`(違えば `python3 -B step_cu_join2.py all` を「全部済み」まで) | 1 秒 |
| 7-2 | `python3 -B step_cu_post.py --許し 王道を1回数えた後 --分け i 8`(i=0〜7 を 1 つずつ) | 未実測 |
| 7-3 | `python3 -B step_cu_post.py --許し 王道を1回数えた後 --まとめ 8` | 未実測 |
| 8 | `python3 -B step_sd_similar.py run` | 5 秒+ |
| 9 | `python3 -B step_fq_first.py --許し 王道を1回数えた後` | 4 秒+1 分足の読み込み |
| 10 | `python3 -B step_fq2.py --result ../tables/step_fq_first_real.csv --real` | 1 秒+ |
| 11-1 | `python3 -B step_rv_tables.py --許し 王道を1回数えた後` | 10〜100 秒 |
| 11-2 | `python3 -B step_rv_m1.py --許し 王道を1回数えた後` | 30 秒〜4 分 |
| 11-3 | `python3 -B step_rv_pics.py --許し 王道を1回数えた後 --ページ 1-100`(101-200、…と続ける) | 12 枚で 34 秒。全部(約 430 枚・約 110MB)で 20 分〜1.5 時間 |
| 12-1 | `python3 -B step_iz_compare.py outcomes 秒 --作業 DIR`(案の比べ。済むまで同じ命令を繰り返す。DIR は repo の外) | 1 分ずつ |
| 12-2 | `python3 -B step_iz_compare.py compare --作業 DIR`(1 回だけ。`tables/IZ_COMPARE*` をコミット) | 未実測 |

報告は 1 の中で作られる(`ROYAL1_RESULT.json`)。別の命令は無い。

## 止まった時
- 「数えた時と指紋が違う」: 数えた後に表が替わった。数え直さず、どの表がなぜ替わったかを先に調べる。
- 「もうある」: 同じ物は上書きしない。消す前に中身を見る。
- 8 の「終わっているはずの相手に結果が無い」: 似た相手の一覧と、数えた表の終わった時刻が合っていない。一覧の作り直しが要る。
