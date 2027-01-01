# 手順 BF:「入っている」24項目の数と、17項目を確かめ直す絵(実験・観測専用)
項目の決まりは変えていない。勝ち負けは計算していない。期間 2022-02-11〜2024-01-31。表の時刻より後の足は使わない(30行を時刻で切って作り直し、24項目の違い 0/30)。絵を描いた18行は、作り直した答えが表と同じ事を確かめてから描いた。
コード `code/step_bf_check.py`(counts / pics / gaps / k06 / cut)。数の表 `tables/step_bf_counts.csv`、絵の一覧 `tables/step_bf_key.csv`、絵 `docs/research/v7_scenes/step_bf/`(18枚。18枚とも係(BF)が開いた。設計の確認はまだ)。
場面の選び方: 種 20270101 で混ぜた9,585行から、各組の○×(分からない・まだ)がまだ足りない物を多く満たす行を順に取る(24時間以上離す)。K07・K13・K22・K34 の×は表に1行も無い。K05の×は7行が同じ日なので1回だけ。
このコードが足した「AI の仮」は絵の中の表示の本数だけ。答えに使う数字は足していない。

## 全部同じ答え・片方しか無い項目
- K01 半年は全部○:4つの値が全部読めるため(checks.py:93)。×は4つとも無い時だけ。
- K02 追加2年は全部×:発言の記録が 2022-09-01〜2023-02-28 だけ(d05_06.py:11・65)。
- K07 全部○:流れは必ず上/下/様子見のどれかが出る(items.py:135)。×の道が無い。
- K13 全部○(分からない1):×の道が無い(items.py:149)。
- K22 ×が無い:斜めの線がある行にだけ当て、線があれば○(items.py:239)。
- K34 ×が無い:型を作る時と同じ 0.5ATR で点検する(read.py necks と items.py:588)。
- K10・K54・K56 置いただけ「まだ」:入る値段・損切り・利確が無い(items45.py:31-32、FIXED)。K39・K44 置いただけ「付けられない」(items45.py:33-34)。BA・BE の担当。
- K05 追加2年は×が無い:発言の記録の期間外で買いは全部分からない(d05_06.py:135)。

## 数(行は同じ場面の重なりを含む。半年 2,736 / 追加2年 6,849)
| 項目 | 半年 ○/×/まだ/分からない/対象外/付けられない/置いただけ | 追加2年 同じ順 |
|---|---|---|
| K01 | 2736/0/0/0/0/0/0 | 6620/0/0/229/0/0/0 |
| K02 | 2282/7/0/447/0/0/0 | 0/6849/0/0/0/0/0 |
| K03 | 2651/85/0/0/0/0/0 | 6605/244/0/0/0/0/0 |
| K05 | 2698/7/0/31/0/0/0 | 3200/0/0/3649/0/0/0 |
| K06 | 2428/308/0/0/0/0/0 | 5975/874/0/0/0/0/0 |
| K07 | 2736/0/0/0/0/0/0 | 6849/0/0/0/0/0/0 |
| K08 | 1142/1594/0/0/0/0/0 | 3272/3577/0/0/0/0/0 |
| K10 | 0/0/0/0/0/0/2736 | 0/0/0/0/0/0/6849 |
| K13 | 2736/0/0/0/0/0/0 | 6848/0/0/1/0/0/0 |
| K14 | 1938/798/0/0/0/0/0 | 4880/1969/0/0/0/0/0 |
| K15 | 1377/1359/0/0/0/0/0 | 3453/3396/0/0/0/0/0 |
| K17 | 261/124/0/0/2351/0/0 | 677/410/0/0/5762/0/0 |
| K20 | 73/312/0/0/2351/0/0 | 203/884/0/0/5762/0/0 |
| K22 | 385/0/0/0/2351/0/0 | 1087/0/0/0/5762/0/0 |
| K25 | 187/78/0/0/2471/0/0 | 368/182/0/0/6299/0/0 |
| K33 | 483/1971/282/0/0/0/0 | 1353/4829/667/0/0/0/0 |
| K34 | 545/0/0/0/2191/0/0 | 1467/0/0/0/5382/0/0 |
| K38 | 1406/1330/0/0/0/0/0 | 3443/3406/0/0/0/0/0 |
| K39 | 0/0/0/0/0/0/2736 | 0/0/0/0/0/0/6849 |
| K42 | 591/2145/0/0/0/0/0 | 1594/5255/0/0/0/0/0 |
| K44 | 0/0/0/0/0/0/2736 | 0/0/0/0/0/0/6849 |
| K45 | 2632/0/0/104/0/0/0 | 6650/0/0/199/0/0/0 |
| K54 | 0/0/0/0/0/0/2736 | 0/0/0/0/0/0/6849 |
| K56 | 0/0/0/0/0/0/2736 | 0/0/0/0/0/0/6849 |

## 項目ごと(資料の文・所有者の言葉・コード・ずれ・絵)
### K01
- 資料の要求(CORE K01、must、出どころ owner): Before any chart reading, each candidate records the fundamental big direction (rates, central-bank stance, currency strength, risk-on/off) and uses it as environment, not only as a stop switch; "not collected" must be written as such, never treated as "no problem".
- 引用(所有者・資料の言葉): 1. ファンダメンタルズで大きな方向・危険イベントを見る / 6. ファンダメンタルズは停止条件だけでなく、大方向の環境認識として扱えているか / ファンダメンタルもね
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 11,174; research_pdca/materials/owner_messages.txt line 322 (LEDGER L0905 L0918); LEDGER L0032 L0033 (C21)
- コード: `v7_checks/code/checks.py:69(load_daily)・93(k01)`
- していること: 金利(米10年−日10年の20日変化)・中銀・通貨の強さ・S&P500 の4つが全部読めれば○。向きが味方か逆かは答えに入らない(文に書くだけ)。
- ずれ: ○は「集めた」という意味で「大きい向きに合う」ではない。4つのうち2つ以上が逆なのに○の行 5,452。×は出ない(4つとも無い時だけ×)。追加2年の分からない229は 2022-02-11〜03-03(日本の金利の表が 2022-02-01 始まりで20営業日に足りない)。VIX・財務官の発言などは「集めていない」と文に書いている。
- 絵: C1 2022-03-04 17:55 売り ○ / C2 2022-09-06 09:05 売り ○ / C3 2022-02-24 22:45 買い 分からない / C4 2022-05-05 20:25 買い ○ / C5 2022-03-03 09:40 買い 分からない / C6 2022-10-03 17:40 買い ○
### K03
- 資料の要求(CORE K03、threshold、出どころ doctrine): No new entry when a high-impact release is within 60 minutes before or after.
- 引用(所有者・資料の言葉): 60分以内の高インパクト指標 / 60分以内に高インパクト指標がないか。あれば WAIT_EVENT_CLEAR / 発表直後60分は新規エントリー禁止が原則
- 場所: docs/doctrine_v7.md line 44,356,620; LEDGER L0057 L0059 L0062
- コード: `v7_stops/code/stops.py:209(near_events)・219(k03)`
- していること: 場面の時刻の前後60分に、K02 の名前の指標(FOMC・日銀・ECB・英中銀・米CPI・PCE・雇用統計・GDP)があれば×。
- ずれ: ほかの指標(米小売・日本CPI・短観・ISM)は記録だけ。それが60分以内でも○の行 240。資料の「高インパクト」にどれが入るかは資料に無い。要人発言の時刻は見ていない。
- 絵: C1 2022-03-04 17:55 売り ○ / C2 2022-09-06 09:05 売り ○ / C3 2022-02-24 22:45 買い × / C4 2022-05-05 20:25 買い × / C5 2022-03-03 09:40 買い ○ / C6 2022-10-03 17:40 買い ○
### K05
- 資料の要求(CORE K05、forbid、出どころ doctrine): When officials use escalation wording or price is near the intervention band (USD/JPY 158-162), the yen-selling (long) side is forbidden; if statement data is not collected the study says so and flags yen pairs.
- 引用(所有者・資料の言葉): 検知 = ロング戦略全面禁止(円売り側) / 介入リスク水準への近接度 (USD/JPY 158-162帯等)
- 場所: docs/doctrine_v7.md line 43,48; LEDGER L0081 L0082; SILENT S9 (no levels for other pairs)
- コード: `v7_guard/code/d05_06.py:11・14・104(d06)・135・138`
- していること: 売りは無条件で○。買いは、直近24時間の大臣会見に 断固/スタンバイ/最後の警告/退避勧告、または値段158円以上で×。記録が覆わない日は分からない。
- ずれ: (1)「憂慮」「過度な変動は望ましくない」は×にしない(資料の「escalation wording」より狭い。設計の指定)。(2)発言は大臣会見だけ、期間 2022-09-01〜2023-02-28。追加2年の買い 3,649 行は全部分からない(×が0なのは158円に届かないからではなく、発言の記録が無いから。値段も届いていない)。(3)×は半年の7行だけ。
- 絵: C1 2022-03-04 17:55 売り ○ / C2 2022-09-06 09:05 売り ○ / C3 2022-02-24 22:45 買い 分からない / C4 2022-05-05 20:25 買い 分からない / C5 2022-03-03 09:40 買い 分からない / C6 2022-10-03 17:40 買い ×
### K06
- 資料の要求(CORE K06、forbid、出どころ doctrine): During a sharp fall (crisis), no counter-trend buy on the first rebound ("do not catch the falling knife"); normal technical judgement is switched off. What applies after a sharp spike upward is not written.
- 引用(所有者・資料の言葉): 急落中の自律反発でのカウンタートレード(逆張り買い) = ギャンブル. 絶対禁止。 / クライシスモード時の特別運用。通常のテクニカル判定を無効化
- 場所: docs/doctrine_v7.md line 67,73; LEDGER L0074 L0075 L0085; SILENT S3 S17 S29 (how the ATR x3 move is measured, when a crisis ends, and the rule after a spike are not stated); CONFLICT C23 (3 or 4 triggers)
- コード: `v7_scenes/code/items45.py:174-175・scenes.py(crisis)・upper_fix/code/upper.py:94(sharp_move)`
- していること: 直近24時間の1時間足で一番大きい下げ・上げを4時間足ATRの3倍と比べ、急落の買い・急騰の売りを×。
- ずれ: (1)状態を「抜けた時刻」で取り、場面の時刻(返した足)ではない。返した時刻で計算し直すと 166 行で答えが変わる(表×→○ 126、表○→× 40)。(2)急騰の売りを×にするのは資料に無い(資料は急落中の逆張り買いだけ。急騰の後は未記載)。×のうち急騰の売り 432 行。(3)下げ幅と上げ幅が同じ(1本の長い足が両方になる)時は必ず「急落」になる: 92 行(場面の行で数えた。例 BF-C4)。(4)「通常の判定を無効にする」はしていない(記録だけ)。
- 絵: C1 2022-03-04 17:55 売り ○ / C2 2022-09-06 09:05 売り ○ / C3 2022-02-24 22:45 買い × / C4 2022-05-05 20:25 買い × / C5 2022-03-03 09:40 買い ○ / C6 2022-10-03 17:40 買い ○
### K07
- 資料の要求(CORE K07、must、出どころ owner): Trend direction is judged on weekly, daily, 4-hour and 1-hour charts, top-down, before the entry timeframe is looked at; every layer gets a recorded answer (unknown allowed, skipping not allowed).
- 引用(所有者・資料の言葉): 週足 / 日足 / 4時間足 / 1時間足 / マクロからミクロへ見る / 全層のトレンド方向を必ず判定 (UNKNOWN許容、スキップは禁止)
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 27,31; docs/doctrine_v7.md line 29 (LEDGER L0906); LEDGER L0112 L0113 L0122
- コード: `v7_items/code/items.py:135`
- していること: 週・日・4時間・1時間の流れ(上/下/様子見)が4つとも出れば○。
- ずれ: 資料は「分からないは可、飛ばすのは不可」なので○で合う。ただし×が出る道が無い。様子見を含む○が 4,922 行。場面の足より先に見る順番はコードでは確かめられない。
- 絵: A1 2023-09-11 22:25 買い ○ / A2 2022-10-10 13:30 買い ○ / A3 2023-12-20 23:05 買い ○ / A4 2022-11-15 22:20 買い ○ / A5 2022-02-11 13:55 買い ○ / A6 2023-12-05 20:25 買い ○
### K08
- 資料の要求(CORE K08、forbid、出どころ owner): Never enter against the higher-timeframe direction: higher timeframe up means buys only, down means sells only.
- 引用(所有者・資料の言葉): 上位足に逆らわない / 大体よくトレンドから逆に入るってすごいね / 上位足が上昇トレンド → 下位足では『買い』のみを狙う / 上位足が下降トレンド → 下位足では『売り』のみを狙う
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 30; research_pdca/materials/owner_messages.txt line 600; docs/doctrine_v7.md line 206,207 (LEDGER L0906); owner_messages M128; LEDGER L0109 L0119 L0120 (C14: owner words outrank the old sample)
- コード: `v7_items/code/items.py:141`
- していること: 日足か(日足が様子見・レンジなら4時間の流れだけ)、でなければ日足・4時間の流れと形のどれも逆でなければ○。
- ずれ: 日足が様子見かレンジの時は4時間の「流れ」だけを見る。そのため、日足の流れが逆(形がレンジ)でも○ 134 行、日足か4時間の流れか形に逆があるのに○ 347 行。所有者の選択 M164 Q3「日足がレンジで4時間足だけ一方向の時は4時間の向き」はレンジの時だけの話で、日足の流れが逆の時まで含むかは書いていない。日足も4時間も様子見で○が 239 行(追加2年)。
- 絵: A1 2023-09-11 22:25 買い ○ / A2 2022-10-10 13:30 買い ○ / A3 2023-12-20 23:05 買い × / A4 2022-11-15 22:20 買い × / A5 2022-02-11 13:55 買い ○ / A6 2023-12-05 20:25 買い ×
### K13
- 資料の要求(CORE K13、must、出どころ owner): Market structure is classified by Dow theory from confirmed swing highs and lows (HH, HL, LH, LL) into uptrend, downtrend or range on each timeframe, and the swings used are drawn.
- 引用(所有者・資料の言葉): 3. ダウ理論で相場構造を見る / 上昇トレンド / レンジ / 上昇=HH(高値更新)とHL(押し安値切り上げ)の連続。下降=LH(戻り高値切り下げ)とLL(安値更新)の連続。
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 33,38,40; docs/doctrine_v7.md line 400 (LEDGER L0907); LEDGER L0127 L0128
- コード: `v7_items/code/items.py:149・v7_reading/code/read.py(shape_info)`
- していること: 6つの足それぞれで確定した山2つ・谷2つがあれば○(上・下・レンジのどれでも)。
- ずれ: ×が出る道が無い(分からないは確定した山谷が2つ無い時だけ)。分からない1行は X0001(5分・15分の足の始まりが 2022-02-11)。山谷は左右2本(5分・15分)と5本(1時間以上)= AI の仮。
- 絵: A1 2023-09-11 22:25 買い ○ / A2 2022-10-10 13:30 買い ○ / A3 2023-12-20 23:05 買い ○ / A4 2022-11-15 22:20 買い ○ / A5 2022-02-11 13:55 買い 分からない / A6 2023-12-05 20:25 買い ○
### K14
- 資料の要求(CORE K14、threshold、出どころ doctrine): A trend continues until the last pullback low (or last rally high) is broken by a candle body close; a wick alone is not a break.
- 引用(所有者・資料の言葉): ラスト押し安値 / 構造崩壊 / 押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続 / ヒゲのみの抜けは崩れと見なさない。
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 42,44; docs/doctrine_v7.md line 268,396 (LEDGER L0907); LEDGER L0127 L0129 L0258
- コード: `v7_items/code/items.py:159・read.py:283(pull)`
- していること: 5分足の直近の押し安値(戻り高値)を、その後の5分足の終値が割れば×。
- ずれ: 終値で見る点は資料通り。足は5分だけ(所有者 M430-M431 の決定)。「直近」は500本内で前の山を超えた一番新しい山の前の谷(AI の仮)。とても小さい谷が選ばれる絵がある(A1)。
- 絵: A1 2023-09-11 22:25 買い ○ / A2 2022-10-10 13:30 買い ○ / A3 2023-12-20 23:05 買い × / A4 2022-11-15 22:20 買い × / A5 2022-02-11 13:55 買い ○ / A6 2023-12-05 20:25 買い ×
### K15
- 資料の要求(CORE K15、must、出どころ owner): Dow structure is a reason for the trade direction, not only a label: entry direction must equal the Dow direction of the stated timeframe.
- 引用(所有者・資料の言葉): 4. ダウ理論は分類だけでなく売買根拠として使えているか
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 172 (LEDGER L0918); 10-step text, "特に確認すること" item 4
- コード: `v7_items/code/items.py:175`
- していること: 入る足(15分か5分)の「流れ」(M166の計算)が入る向きと同じなら○。
- ずれ: 資料は「ダウの向き」。コードは流れで、K13 の山谷の形ではない。○なのに同じ足の形が入る向きと逆の行が 296(15分 240・5分 56)。形がレンジ・崩れたの○も 2,506 行。入る足は、水平の線の場面では必ず15分(items45.py の tf の決め方)。
- 絵: A1 2023-09-11 22:25 買い ○ / A2 2022-10-10 13:30 買い ○ / A3 2023-12-20 23:05 買い × / A4 2022-11-15 22:20 買い × / A5 2022-02-11 13:55 買い ○ / A6 2023-12-05 20:25 買い ○
### K17
- 資料の要求(CORE K17、threshold、出どころ owner): A slanted trendline follows the owner rule: it starts at the lowest low (or highest high) of the period, its two end points are at least 20 candles apart, and it has at least 2 touches not counting the two end points.
- 引用(所有者・資料の言葉): 最小値がろうそくの本数20以上離れていてタッチ数が2回(期間の最初と最後は無視それは絶対タッチしてるから)だったらどうだろ / 最小値っていったのは例えで最大値でもいい
- 場所: research_pdca/materials/owner_messages.txt line 242,244; owner_messages M039; LEDGER L0155 L0157 (C6: owner rule outranks the doctrine 3-point line)
- コード: `v7_items/code/items.py:190・104(owner_lines)・v6/code/v6h.py:32(line_of_side)`
- していること: 斜めの場面の線について、(1)始まりが窓の一番外の山谷 (2)両端20本以上 (3)間の触れ2回以上。
- ずれ: (2)(3)は線を作る側で必ず満たすので×にならない。×534行は全部「一番外が線の終わり側」。線を作る側(v6h.py:42)は一番外がどちらの端でもよいとし、判定は始まりだけを認める(作りと判定が合っていない)。資料の「期間」は窓210/120/60本(AI の仮)。触れ=±0.25ATR・4本以上あける(AI の仮)。
- 絵: B1 2023-09-29 09:10 買い ○ / B2 2022-09-26 06:05 買い ○ / B3 2022-06-08 09:40 買い × / B4 2022-05-09 22:05 売り × / B5 2022-04-29 23:35 売り 対象外 / B6 2022-07-01 05:00 買い 対象外
### K20
- 資料の要求(CORE K20、forbid、出どころ owner): Added conditions must not delete the owner line rule or make needed lines disappear.
- 引用(所有者・資料の言葉): というか俺が言ったライン引く条件は追加で他の条件消してないよね / 必要な奴消えて
- 場所: research_pdca/materials/owner_messages.txt line 231,252; owner_messages M041 M038; LEDGER L0160 L0165
- コード: `v7_items/code/items.py:220`
- していること: 同じ窓で所有者の決まりだけなら引ける線のうち、足した条件(触れの間4本・終値で割らない・後で割れた)で消える物が1本でもあれば×。
- ずれ: 場面の線そのものではなく、線の作り方の点検。×は「どこかの線が消えた」だけで、所有者に必要な線かは見ない。「後で割れた線」は抜けた線を消すのが普通なので、それも×に数えている。
- 絵: B1 2023-09-29 09:10 買い × / B2 2022-09-26 06:05 買い × / B3 2022-06-08 09:40 買い ○ / B4 2022-05-09 22:05 売り ○ / B5 2022-04-29 23:35 売り 対象外 / B6 2022-07-01 05:00 買い 対象外
### K22
- 資料の要求(CORE K22、must、出どころ owner): Slanted lines must actually be drawn and used: support, resistance, horizontal lines, trendlines and necklines are all part of the line analysis, not horizontal levels only.
- 引用(所有者・資料の言葉): 4. ライン分析を行う / トレンドライン / ネックライン / 斜めの線引ければどこがレンジでどこがサポートかもわかるのに / **水平線と同等以上に重要**
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 48,52,53; research_pdca/materials/owner_messages_compaction_summaries.txt line 124; docs/doctrine_v7.md line 280 (LEDGER L0908); LEDGER L0167 (second-hand owner quote) L0178
- コード: `v7_items/code/items.py:239`
- していること: 斜めの場面の線があれば○。
- ずれ: 斜めの線がある行にだけ当てるので必ず○(×の道が無い)。水平・首の行は対象外 8,113。資料が言う「斜めの線が実際に使われたか」を行ごとに分けていない。
- 絵: B1 2023-09-29 09:10 買い ○ / B2 2022-09-26 06:05 買い ○ / B3 2022-06-08 09:40 買い ○ / B4 2022-05-09 22:05 売り ○ / B5 2022-04-29 23:35 売り 対象外 / B6 2022-07-01 05:00 買い 対象外
### K25
- 資料の要求(CORE K25、forbid、出どころ owner): Inside a converging formation (between an upper and a lower line) there is no entry; direction is judged only after one of the two lines is broken.
- 引用(所有者・資料の言葉): 最終的に収束して爆発するけど、それがどっちに行くか判断不能 / 負けてたけど、この状態を買うなんてありえないだって売り圧力強くなってきてるから
- 場所: research_pdca/materials/owner_messages.txt line 196,197; owner_messages M030 + image owner_images/line896_2.jpeg; LEDGER L0179 L0180 (C19)
- コード: `v7_items/code/items.py:364`
- していること: 場面の足の読みの型が収束(ウェッジ・三角)の時、型の2本のどちらかが抜け済みなら○、両方抜けていなければ×。
- ずれ: (1)逆の側の線だけ抜けた時も○: ○555行のうち 123 行。(2)今の値段が2本の間にあるかは見ない。2本が交わった後(先端を過ぎた型)でも判定する(B2)。(3)読みの型の名前が付かない収束(2本の斜め線)は対象外。
- 絵: B1 2023-09-29 09:10 買い ○ / B2 2022-09-26 06:05 買い ○ / B3 2022-06-08 09:40 買い 対象外 / B4 2022-05-09 22:05 売り 対象外 / B5 2022-04-29 23:35 売り × / B6 2022-07-01 05:00 買い ×
### K33
- 資料の要求(CORE K33、must、出どころ doctrine): Axis B: a lower-timeframe reversal pattern (double top/bottom, triple top/bottom, head-and-shoulders, inverse head-and-shoulders) counts only when it is completed by a body close through its neckline; a pattern candidate without the neckline break is not an axis and not an entry.
- 引用(所有者・資料の言葉): ネックライン抜け / 下位足の反転パターン(ダブルトップ/ボトム、トリプル、三尊、逆三尊) / 実体クローズでブレイクされて初めて成立とみなす。
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 71; docs/doctrine_v7.md line 104,392 (LEDGER L0909); LEDGER L0249 L0335 L0250; CONFLICT C24 (flag and triangle are called reversal in one place and continuation in another; the axis itself names only these four shapes); old app agrees: test_rr docs/DESIGN.md §9.3 line 854 「三山候補だけでは SELL せず、ネックライン割れ後のみ」 (LEDGER L0336)
- コード: `v7_items/code/items.py:573(_neck_answer)・583・read.py:528(necks)`
- していること: 入る向きの二つの山(底)・三尊の首を終値で抜けていれば○、抜け前はまだ。三角などの抜け(M162)は文だけ。
- ずれ: 首を「一度でも」終値で抜けていれば○で、今の値段が首の内側へ戻っていても○(BD の D52 と同じ話)。型の山谷は数本差・数pipsの物も通る(B1・B2)。場面の足(15分/5分)だけを見る。
- 絵: B1 2023-09-29 09:10 買い ○ / B2 2022-09-26 06:05 買い ○ / B3 2022-06-08 09:40 買い × / B4 2022-05-09 22:05 売り × / B5 2022-04-29 23:35 売り まだ / B6 2022-07-01 05:00 買い まだ
### K34
- 資料の要求(CORE K34、threshold、出どころ doctrine): Double top/bottom: the two peaks (bottoms) are at almost the same level, within about 0.5 ATR, with a clear opposite swing between them.
- 引用(所有者・資料の言葉): 2山の高値差はATRの0.5倍以内が目安。 / 2山の安値差はATRの0.5倍以内が目安。
- 場所: docs/doctrine_v7.md line 364,368; LEDGER L0251 L0252 (C8: old app used 0.6)
- コード: `v7_items/code/items.py:588・read.py:528`
- していること: 二つの山(底)の高さの差 ≤ 0.5×場面の足ATR。
- ずれ: necks が同じ 0.5ATR で作った物だけを点検するので、必ず○(×の道が無い。差/ATRの最大 0.50)。資料の「間に はっきりした反対の振れ」は、間隔4本以上だけで深さは見ない。三尊は対象外。
- 絵: B1 2023-09-29 09:10 買い ○ / B2 2022-09-26 06:05 買い ○ / B3 2022-06-08 09:40 買い 対象外 / B4 2022-05-09 22:05 売り 対象外 / B5 2022-04-29 23:35 売り ○ / B6 2022-07-01 05:00 買い ○
### K38
- 資料の要求(CORE K38、must、出どころ owner): The study states which of the owner setups it recognises and which it does not: double top/bottom, head-and-shoulders and inverse, rising/falling flag, ascending/descending/symmetrical triangle, wedge, break-and-return, second-wave entry; patterns are judged knowing the current trend.
- 引用(所有者・資料の言葉): 5. セットアップを探す / 三尊 / 上昇フラッグ / ウェッジ / 第2波エントリー / 形を暗記でなく『今のトレンドがどちらか』を前提にパターン評価。
- 場所: research_pdca/materials/drive/owner_10steps_テキスト.txt line 60,63,65,70,73; docs/doctrine_v7.md line 284 (LEDGER L0909); LEDGER L0250 L0859 (C24)
- コード: `v7_items/code/items.py:432・read.py:513(pattern)・528`
- していること: 場面の足の読みの線の型の名前か、首の型(成立か候補)があれば○。
- ずれ: 資料の一覧にある break-and-return(戻って返した=全行がこれ)・第2波・今の流れを前提にした評価は答えに入らない。逆向きの型だけでも○になる。どの形が認識できてどれが出来ないかの表(資料の Check)はこの答えには無い。
- 絵: B1 2023-09-29 09:10 買い ○ / B2 2022-09-26 06:05 買い ○ / B3 2022-06-08 09:40 買い × / B4 2022-05-09 22:05 売り × / B5 2022-04-29 23:35 売り ○ / B6 2022-07-01 05:00 買い ○
### K42
- 資料の要求(CORE K42、threshold、出どころ doctrine): The confirmation candle is a body of ATR x1.0 or more in the break direction (ATR x2 or more is a power move); a long wick against the direction does not count as confirmation.
- 引用(所有者・資料の言葉): ブレイク方向への中型実体足(ATR×1.0以上)が出現したか。包み足/ピンバー/パワームーブが出れば優先度上昇。逆方向の長ヒゲは確認足とは扱わない。 / 実体が長い、ATR×2 以上の中型〜大型実体足。
- 場所: docs/doctrine_v7.md line 324,444; LEDGER L0374 L0376 (C11: old app accepted any up-close bar)
- コード: `v7_items/code/items.py:890・missing_items/code/items.py:180(candle)・211(confirm)`
- していること: 今閉じた5分足が入る向きの色・実体≥5分ATR×1.0・逆のひげが実体以下なら○。
- ずれ: 資料の文と合う。「長いひげ」を「実体より長い」とするのは AI の仮。場面の足(15分)ではなく5分足の今の1本だけ。ATR2倍以上の○は 228 行(区別は文だけ)。
- 絵: C1 2022-03-04 17:55 売り × / C2 2022-09-06 09:05 売り ○ / C3 2022-02-24 22:45 買い × / C4 2022-05-05 20:25 買い ○ / C5 2022-03-03 09:40 買い ○ / C6 2022-10-03 17:40 買い ○

## 絵 1 枚ずつ(係の目)
- A1 `A1_X5101.png`: 疑い: K14○の押し安値146.423が直前のごく小さい谷。5分・1時間は下向きで、目では支えに見えない。K08○は決まり通り(日足レンジ→4時間の流れ上。4時間の形は崩れた)。
- A2 `A2_R0603.png`: 合う。K15○(流れ上)だが15分の形はレンジ。
- A3 `A3_X6309.png`: 合う(日足・4時間の流れ下で K08×、K14×、K15×)。
- A4 `A4_R1102.png`: 合う(K08×・K14×・K15×)。
- A5 `A5_X0001.png`: 判断できない: データの始まり(2022-02-11)で15分の足が半日分しか無い。K13分からない、K15○はあてにならない。
- A6 `A6_X6095.png`: 疑い: K15○だが、15分は形が崩れた(谷147.006を割った)直後で、5分は下げ。目では「同じ向き」に見えない。K08×・K14×は合う。
- B1 `B1_X5314.png`: 疑い: K33○・K34○。約13pipsのもみ合いの中に「二つの山(候補)」と「二つの底(成立)」が同時に出る。反転の型に見えない。K17○・K25○は合う。
- B2 `B2_R0385.png`: 合わない: 今の足が週明けの窓(143.30→143.63)で、戻って返したのは窓そのもの。型の2本は今より前に交わっている(K25○)。二つの底は5本差の小さな物(K33・K34○)。
- B3 `B3_X1362.png`: 合う(K17×=一番外が線の終わり側、型なし)。線は短い。
- B4 `B4_X0978.png`: 疑い: 線(131.03→130.74)の間で値段が大きく上へ離れ、人が下の線として引く形に見えない。K22○・K20○。K17×は合う。
- B5 `B5_X0873.png`: 合う(K25× 型の中、K33まだ)。K34○の二つの山は数本差で小さい。
- B6 `B6_X1745.png`: 合う(K25×・K33まだ)。
- C1 `C1_X0242.png`: 合う(K42× 実体0.93倍)。K01○は「集めた」の意味(金利・通貨は逆)。
- C2 `C2_R0059.png`: 合う(K42○ 2.17倍)。K01○だが金利・中銀・通貨が全部逆。
- C3 `C3_X0139.png`: 合う(K03× 米GDPの15分後、K06× 急落の買い)。
- C4 `C4_X0937.png`: 注意: K06の下げ176.8pipsと上げ176.8pipsが同じ1本の足。急落扱いは同点の決め方による(その足は陰線なので目とは合う)。K03× 合う。
- C5 `C5_X0227.png`: 合う(急騰で買いは○)。
- C6 `C6_R0506.png`: 合う(K05× 大臣会見の「断固」)。

## 残り・確かめていないこと
- K02・K10・K39・K44・K45・K54・K56 は数だけ(BA・BE の担当)。
- 絵の時刻はどれも「戻って返した」の足まで。指標の予定だけは時刻の後の分も縦線で出す(値段は描かない)。
- 流れ(M166の計算)の崩れの線そのものは絵に描けていない(向きが変わった足と山谷だけ)。K01 の金利・通貨・株の元の系列は絵にせず数字の文。K05 の発言の原文は絵に無い。
- 18枚は少ない。「ずれ」の行数は9,585行で数えたが、目で合わない場面の割合は分からない。

## BF 2 回目(D53・D54・D55・D56・D58 と gap_return・k08_detail)

実験・観測専用。勝ち負けは計算していない。行は消していない(9,585)。止める条件は足していない。元の K の列は変えていない。

- 作り: code/step_bf2_table.py(run / cut)、code/step_bf2_pics.py
- 表: tables/step_bf2_table.csv.gz、step_bf2_counts.csv、step_bf2_key.csv(13〜24 の乱数の種 20270102、互いに 24 時間以上あける、前に見た行は除く)
- 絵: docs/research/v7_scenes/step_bf/BF2_01〜24(24 枚中 24 枚を開いた。各 70KB 以下。損切りの線は描いていない)
- 確かめ: 後の 1 分足を消した 30 行の作り直しで違い 0。tests/test_picture_gate.py は 3 件中 1 件が落ちる。落ちる理由は別の作業役の code/step_ba2_pics.py(BF の物ではない)。

### D53 K17_both
- 資料: K17「A slanted trendline follows the owner rule: it starts at the lowest low (or highest high) of the period…」。所有者 M039「最小値がろうそくの本数20以上離れていてタッチ数が2回」「最小値っていったのは例えで最大値でもいい」。
- 前: items.py:190 は一番外が線の始まり側の時だけ ○(作る側 v6h.line_of_side は両端どちらでも可)。例 R0003 2022-09-01 07:15 買い、両端108本・触れ2回は○、一番外が終わり側で×。X0631 2022-04-13 10:30 買い、両端104本・触れ3回、同じ理由で×。
- 後: (一番外が端1か端2)かつ(両端20本以上=所有者)かつ(間の触れ2回以上=所有者)。
- 数: 前 ○938 ×534 対象外8,113 → 後 ○1,472 ×0 対象外8,113。変わった行 534(例 R0003, X0631, X4063 2023-06-15 10:55)。
- 注意: この行の集まりでは × が 1 つも出ない(線を作る側が同じ決まりで作るので)。この列は行を分けない。

### D54 K25_side・k25_crossed
- 資料: K25「Inside a converging formation … there is no entry」。所有者「最終的に収束して爆発するけど、それがどっちに行くか判断不能」(M030)。
- 前: items.py:364 はどちらか 1 本が抜ければ ○。例 R0012 2022-09-01 22:55 売り(上の線だけ抜けた・下は抜け失敗)で ○。R2271 2023-01-26 21:50 売り(上だけ戻って返した・下は抜けていない)で ○。
- 後: 入る向きの側の線(買い=上、売り=下)が「抜けていない」「抜け失敗」以外なら ○。それ以外の状態を「抜けた」に入れるのは AI の仮。k25_crossed は今の足で上の線≦下の線なら「交わった後」。
- 数: 前 ○555 ×260 対象外8,770 → 後 ○432 ×383。変わった行 123(○→×。例 R0012, R2271, X1957 2022-07-15 18:05)。K25_side ○ 432 のうち交わった後 66。

### D55 K06_now・spike_sell・tie
- 資料: K06「急落中の自律反発でのカウンタートレード(逆張り買い) = ギャンブル. 絶対禁止。」。
- 前: items45.py:174 は線が抜けた時刻の状態。急騰の売りも × にしていた。例 R0007 2022-09-01 17:20 売り(急騰で×)、R0543 2022-10-05 10:35 買い(抜けた時は「なし」で ○、返した時は急落)。
- 後: 返した時刻までに閉じた足で付け直し(upper.sharp_move と同じ: H4 ATR の 3 倍=前からの数字。根拠は資料に無い)。急落の買いだけ ×。急騰の売りは spike_sell(390 行)。上げと下げが同じ 1 本なら足の陰陽(指示の決まり)。tie 94 行。
- 数: 前 ×1,182 → 後 ×706。×→○ 502(うち急騰の売り 376)、○→× 26(全部買い)。
- 注意: 24 時間は「最後に閉じた 1 時間足」から数える。週明け直後は金曜の足を見る(BF2_22 の「返した時刻までの24時間」という字は正確でない)。

### D56 K15_shape
- 資料: K15「ダウ理論は分類だけでなく売買根拠として使えているか」。
- 前: items.py:175 は流れ(view)が向きと同じかだけ。例 R0129 2022-09-10 04:55 買い、X0586 2022-04-07 11:15 買い(流れ上で○、形は逆)。
- 後: 場面の足の形。同じ○、逆×、「レンジ」「崩れた」「足が足りない」(確定した山谷が 2 つ無い)。
- 数: 前 ○4,830 ×4,755 → 後 ○2,872 ×1,470 レンジ4,644 崩れた598 足が足りない1。○→×296、○→レンジ2,198、○→崩れた308、○→足が足りない1、×→○845、×→レンジ2,446、×→崩れた290。例 R0032 2022-09-02 23:40 買い(×→○)。

### D58 k34_mid_atr(○×は付けない)
- 資料: K34「2山の高値差はATRの0.5倍以内が目安。」+間にはっきりした反対の振れ(数字なし)。
- 前: items.py:588 は高さの差だけ。例 R0001 2022-09-01 00:45 売り 138.795/138.853 差 0.40 倍、X0542 2022-04-04 16:10 売り 122.775/122.802 差 0.30 倍(間の深さは見ていない)。
- 後(AI の仮): 二つの山は min(山1,山2)−首、二つの底は 首−max(底1,底2) を場面の足の ATR で割る。
- 数: 2,012 行。真ん中は 2,736 行側 1.68 倍・6,849 行側 1.61 倍。1 倍未満 59+186 行。

### 追加 gap_return・k08_detail
- gap_return: 抜けた足から返した足の間に 30 分以上(指示の仮の数字)足が無い所。37 行。gap_pips は一番大きい窓。例 R0385 2022-09-26 06:05 買い +29.8、R0749 −15.9、R0037 2022-09-05 07:10 売り −3.3。
- k08_detail: 日足・4時間の流れと形が向きに逆かの 4 列(表のみ。K08 は変えていない)。

### 絵 1 枚ごと(目で見た結果)
- 合う: 01 02 04 05 09 10 11(K15) 13 14 17 19 20 21 23 24
- 疑い: 12(K15_shape ○買いだが 15分は下げ続き。小さい山谷 2 つで「上」)
- 疑い(K17 の線): 07 08 11 16(間の触れ 2 回が端のすぐ隣に固まる)、15(触れ 1 つが端2の隣)
- 列 1 つでは合わない: 06(K25_side ○ だが 2 本は交わった後+週明けの窓 +29.8。k25_crossed と gap_return を並べれば分かる)
- 18: 同じ 1 本の足を陰陽で決めたが実体がごく小さい
- 22: K06 の窓の字が不正確(上の注意)
- 03: データの始めで山谷が足りない

### 残る事・確かめていない事
- AI の仮: 「抜けた」に入れる線の状態、急落の 3 倍、同じ 1 本の陰陽、k34 の深さの式、空き 30 分。
- K17 の「触れ」が端の隣に固まる問題は数えていない。
- 新しい列は 30 行の切り直し以外、行ごとの別の作り方では確かめていない。
