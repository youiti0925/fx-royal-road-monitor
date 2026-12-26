# PRIOR_APPS_REVIEW — 過去に作ったアプリの棚卸しと、今回の設計への取り込み計画

- 作成日: 2026-12-22
- 対象: `T` = `/home/user/youiti0925/test`（FX Auto-Trading Analysis Toolkit。HEAD `a2a4417`、2026-05-01、PR #21 のマージ。浅いクローンで 1 コミットだけ）、`K` = `/home/user/youiti0925/kabu`（株の研究・バックテスト基盤。HEAD `fc8429c`）、`M` = このリポジトリ（`/home/user/fx-royal-road-monitor`）
- 方針: ownerさんの指示「なぜ参考にしない？使える情報は使え」「取り込まないものは取り込めよ、元々つくったんだろ？」に従い、**過去のアプリにあったものは全部が取り込み対象**です。発注（模擬・デモ口座）、通知、ニュース／センチメント収集、LLM API の分析も含みます。「不採用」と書くのは、壊れている・今のものが明らかに上、という技術的な理由がある時だけです。
- 根拠の強さ: この文書は 4 人の読み手（FX 分析側・FX バックテスト／執行側・FX の文書とテスト・株基盤）が読んだ結果をまとめたものです。**読み手が実際にやったこと以上のことは書いていません**。実行したテストは §1.4 と §2.4 に件数つきで書きました。ブローカーやネットワークのコードは 1 回も動かしていません。
- 改訂（同日）: 独立した検証役の指摘 17 件を反映しました。主な直し: 見落としていた T の 5 つのモジュールと M 自身の検出器を表に追加、波形の類似検索の評価を下げた、関門の件数の単位（足の本数であり独立した取引ではない）を明記、枚数計算・カレンダーの鮮度・スプレッド上限の危険な穴を「修理してから移植」に変更、方針変更で直す文書の一覧を追加。この改訂で新しく挙げたテスト本数は `def test_` を数えただけで、実行はしていません。
- 成熟度の表記: 「テストあり」= コードがあり、テストがある／「テストなし」= コードはあるがテストがない／「文書だけ」= 文書に書いてあるだけ。
- ライセンスと秘密情報: `T` にも `K` にも LICENSE ファイルはありません（`K/pyproject.toml:12` は "Proprietary"、同じ持ち主）。本物の鍵やトークンは見つかっていません（`T/.env.example` は書き方の見本だけ）。

---

## 0. 1ページ要約（ownerさん向け）

### 過去のアプリに何があったか

- **FX アプリ（T）**は、1 時間足・USDJPY 既定の「指標 4 つの多数決 ＋ 止める関門の連鎖」です。中身は、指標、高値安値の波（HH/HL/LH/LL）、ダブルトップ／ボトム、トリプルトップ、**ネックラインを終値で抜くまで待つ規則**、上位足の方向、イベント前後は休む関門、ATR の損切り／利確、1% リスクの枚数計算、模擬ブローカー、OANDA のデモ口座ブローカー（三重の安全錠つき）、LINE 通知、SNS／RSS の収集、Claude API の分析、予想と結果の答え合わせ、「どの関門が損を防ぎ、どの関門が勝ちを逃したか」を数える仕組みとその集計の道具、そして後の検証から書き残された **11 個の仮説の一覧（R1〜R11）**です。
- **株の基盤（K）**は、売買の規則も結果もまだ無い「骨組み」です。価値があるのは研究の作法です。先読みを防ぐテスト、記録の版管理、**成績が 1 つの期間に偏っていないかの警告**、AI に分析させる時の決まり。
- **このリポジトリの消した v1**（2026-05-04 のコミット `2c8f4b0` で削除）には、王道 17 段階の手順書、READY の決定規則、通知（Discord と LINE、15 分の抑制つき）、チャートカード、二重 AI レビューがありました。git の履歴から取り出せます。

### 今回の設計が見落としていたもの

1. **ownerさんの以前の手法（4 票の多数決、ネックライン抜け待ち、トリプルトップ）を、今のコスト込みの測り方で測っていない。** 過去の数字は全部コスト抜きなので、比べる材料がありません。
2. **「この条件で見送ったら、損を防げたのか、勝ちを逃したのか」の表**が無い。T の一番良い発明です。
3. **枚数計算、1 日の損失上限、連敗で休む規則**が無い（今は説明文だけ）。
4. **成績の偏りの検査**が無い。発見期間は 8 週しかなく、1 週だけで良く見える結果を見抜けません。
5. **他の市場（ドル指数、VIX、金利、関連通貨）と、長い期間の流れ（200 日線など）**を因子にしていない。
6. **似た形の過去チャートを探す仕組み**（T にあり、テストもある）を測っていない。ただし T 自身の後の検証は「似ているほど・自信が高いほど弱い」という向きの手がかりを残しています（数字は残っていません）。期待して入れるのではなく、確かめるために入れます。
7. **模擬取引・デモ口座・通知・API 分析**を「禁止」として捨てていた。今日の方針変更で取り込みます。
8. 実行の記録に **コードの版（git SHA）と実行 ID** が入っていない（設計書は要求しているのに、実装に無い）。
9. **T が後の検証から書き残した 11 個の仮説（R1〜R11）**を事前登録していない。時間帯、200 日線との位置 × 売買の向き、VIX の帯、ドル指数 × ドルの持ち高、などです。
10. **このリポジトリ自身が既に持っている検出器**（ダブルトップ／ボトム、三尊、三角、チャネル、トレンドライン。テスト 20 本）を、研究の表につないでいない。
11. **ownerさん自身の売買記録とシグナルを突き合わせる道具**（T にあり、テストもある）を使っていない。

### すぐ使えるもの（第 2 周で入れる）

- ネックライン終値抜けの因子。形の検出は **このリポジトリに既にあるテスト済みの検出器**を使い、T からは「終値で抜けるまで待つ」規則だけを取ります。三尊、三角、チャネル、トレンドラインも同じ検出器から因子にします。トリプルトップと両方向の RSI ダイバージェンスは新しく書きます。
- 以前の 4 票多数決を「比較用のトリガ」として追加し、今のコストで測る。
- R1〜R11 を、**結果を見る前に**、T が書いた向きのまま仮説として登録する。
- 「防いだ／逃した」の表（足の本数ではなく、独立した機会の数で数える）、期間の偏りの警告、実行記録への版情報。
- 枚数計算とリスク関門、**模擬ブローカー（既定）とデモ口座ブローカー（三重錠のまま）**を、隔離した新しいフォルダ `src/fx_monitor/execution/` に入れる。**枚数計算は、円口座の換算と上限枚数を足してから**使います（T のままだと、円口座で EUR/USD の枚数が 1 ドル 150 円なら約 150 倍になります）。スプレッドの上限も pips 基準に直します（T の値は EUR/USD で約 5.8 pips で、何も止めません）。
- 予想の答え合わせ（API なしでも記録できる形に直す）、通知（既定は画面に出すだけ）。
- イベントの時間窓の表と、イベント名の読み替え表、カレンダーの鮮度検査（T は「ファイルの更新時刻が新しいか」しか見ていないので、「先の予定まで入っているか」で判定するよう直す）。
- ownerさんの売買記録と、研究のトリガの一致を調べる道具。

### 使わないものとその理由（技術的な理由があるものだけ）

- **T のバックテストの約定の計算**を主役にはしません。シグナルの足の終値で約定し、スプレッドも滑りもゼロ、窓を飛び越えても損切り価格で約定する作りだからです。今のシミュレータの方が正確です。ただし捨てずに、**今のシミュレータの独立した照合役**として使います。
- **T の波の検出（`detect_swings`）と T の形の検出（ダブルトップ等）**。波は「目立ち具合」の条件がほとんど何も弾かない作りで、形はテストがありません。今の ATR ジグザグと、このリポジトリのテスト済みの検出器を使います。T の形の検出は照合にだけ使います。
- **T の `calendar-seed`**。偽の見本イベントを書き込みます。
- **消した v1 の LINE Notify**。サービス自体が終了しています。T の LINE Messaging API と Discord を使います。
- **K のバックテスト本体**。株の買いだけ・日足・損切りなしで、FX の 5 分足に合いません。
- **本物のお金の発注**。過去のアプリにもコードは存在しませんでした（OANDA は practice 固定。T の計画表に「Phase 5 リアルマネー（未）」という 1 行が文書だけあります）。**新しく作りません。**

### 過去に試してダメだったこと（繰り返さない）

- 4 票の多数決 ＋ 関門の連鎖を通った取引は、180 日で 1 通貨 11〜23 回しかなく、結果は通貨で逆（USDJPY は負け、GBPUSD は勝ち）。作った本人たちが「GBPUSD に合わせ過ぎの疑い」と書いています。多数決そのものが何回出たかは記録されていません。
- 「上位足に逆らうな」の関門は、止めた足 16 本のうち 15 本が勝ちでした。ただし数えているのは足の本数で、連続する足を含むので独立した機会はもっと少なく、各足に重なり合う仮想の取引を当てた結果です（結論は保留）。
- 波形の類似検索は、T 自身の後の検証で「類似度が高い取引は弱い」「自信が高い取引は弱い」「向きが一致しても有利にならない」という仮説が残りました（数字は残っていません）。しかもバックテストでは、波形の値は判断に一度も使われていません。
- カレンダーやセンチメントを **AI への文章に貼っただけ**で、判断に効いていなかった（T 自身の監査の指摘）。
- 1 日の損失上限と連敗の関門は、**関数はあるのに誰も数字を渡しておらず**、模擬の建玉は一度も閉じられません。「1 か月の模擬取引」は T のままでは実行できませんでした。
- このリポジトリの「AI が線を引き、コードは事実だけ」の方式は、11 回・16 回触れた線を見落とし、6 件中 5 件が検査に落ちました。

### ownerさんに用意していただくもの（使う部分だけ）

| 使いたい機能 | 必要なもの | お金 |
|---|---|---|
| 模擬ブローカー、画面への通知、RSS 等の収集 | 口座の通貨（円か）と想定残高だけ | 無料 |
| デモ口座での発注 | OANDA の practice 口座の口座番号と API トークン（日本の OANDA でデモ口座の API が使えるかは ownerさんの確認が必要）。1 回の注文の上限枚数。以前ご自分で決めた開始条件（PF > 1.3、最大 DD < 20%、1 か月の模擬取引）を守るか外すかの判断 | 無料 |
| LINE 通知 | LINE Messaging API のチャネル（トークンとシークレット） | 無料枠 |
| Discord 通知 | Webhook の URL | 無料 |
| Claude API の分析・反省・センチメント採点 | Anthropic の API キーと、月の上限額 | **有料**（T の見積り: 1 回 約 0.05 ドル、月 5〜30 ドル。実際の請求額ではありません） |
| X（旧 Twitter）公式 API | ベアラートークン | **有料** |
| 王道ペイロードの生成コード | T の PR #22・#23 のブランチ（今のクローンに入っていません） | 無料 |
| R1〜R11 の元になった検証の数字 | T の「PR #19 の検証」の出力ファイルがお手元にあれば（リポジトリにはありません） | 無料 |

---

## 1. 以前の FX アプリ（T）

### 1.1 何をするものか

- 目的は「FX／暗号資産の研究プロトタイプ」。用途は 3 つ: バックテスト、反証できる予想とリスク計画つきのリアルタイム分析、予想と現実の学習ループ（`T/docs/DESIGN.md:28-37`）。
- 最上位の決まり（ownerさんの指示書 §1-§19 が出典。指示書そのものはリポジトリに無く、参照だけ: `T/docs/DESIGN.md:1166-1168`）: (1) 最終の BUY/SELL/HOLD は固定規則の `decision_engine` が決める。AI ではない。(2) Risk Gate は AI が覆せない。(3) AI は解釈・理由・失敗分析。(4) 「ファイルがあること」と「最終判断に効くこと」は別で、つながりを毎回テストする。(5) 実発注は OFF、OANDA デモは三重錠の後ろ（`T/docs/DESIGN.md:39-48`）。
- ownerさんが決めた開始条件: 6 か月以上のバックテストで PF > 1.3、最大ドローダウン < 20%、別期間での頑健性、1 か月以上のリアルタイム模擬取引（`T/docs/ARCHITECTURE.md:250-254`、`T/README.md:174`、`T/docs/USER_GUIDE.md:340-361`）。**満たしたという記録はありません。** この条件は「Phase 4（デモ口座発注）に進む前」の条件として書かれています。今回の計画では B8 に引き継ぎます（§4.2）。
- 「王道」「royal-road」という語は T のコードにも文書にも出てきません（grep 0 件）。T の王道は暗黙で、ダウの HH/HL、ネックライン終値抜けつきのダブル／トリプルトップ、上位足に沿う、の 3 つです。

### 1.2 構成（分析側）

流れ: `build_snapshot` → `technical_signal`（4 票） → `patterns.analyse` → 上位足の方向 → `risk_gate.evaluate` → `decision_engine.decide` → `BarDecisionTrace`。規模は `src/` 19,934 行、`tests/` 11,859 行（43 ファイル）。

| 部品 | 中身 | 場所 | 成熟度 |
|---|---|---|---|
| 指標 | SMA、EMA、Wilder RSI(14)、MACD(12,26,9)、ボリンジャー(20, 2σ)、%b | `T/src/fx/indicators.py:10-138` | テストあり（8 本） |
| 4 票の多数決 | RSI<30 買い／>70 売り、MACD ヒストの符号、SMA20 対 SMA50、%b<0.2／>0.8。3 票以上で発火 | `T/src/fx/indicators.py:141-231` | テストあり |
| 波 | 左右 3 本のフラクタル、3 本後に確定 | `T/src/fx/patterns.py:95-159` | 先読みなしだけテストあり |
| 構造と方向 | HH/LH/HL/LL、直近 4 個で UPTREND／DOWNTREND／VOLATILE／RANGE | `T/src/fx/patterns.py:171-211` | 同上 |
| ダブルトップ／ボトム | 直近 2 つの同種の波が 0.6×ATR 以内、間の逆の波がネックライン。信頼度は固定 0.6 | `T/src/fx/patterns.py:223-241, 272-284` | **形の検出はテストなし**（M には別の、テスト済みの検出器がある: A2） |
| トリプルトップ | 高値 3 つの差が 0.8×ATR 以内、谷 2 つ以上、低い方の谷がネックライン | `T/src/fx/patterns.py:244-269` | **テストなし** |
| ネックライン終値抜け | 最後の波の後に、終値がネックラインの外にある足が 1 本でもあれば真 | `T/src/fx/patterns.py:287-305` | 決定側の挙動はテストあり（`T/tests/test_decision_engine.py:75`） |
| RSI ダイバージェンス | 売り側だけ | `T/src/fx/patterns.py:308-316` | テストなし |
| 上位足 | 1m→15m、5m→1h、15m→4h、1h→1d、4h→1wk など固定の対応 | `T/src/fx/higher_timeframe.py:18-50`、`T/src/fx/backtest_engine.py:233-268` | テストあり（読み手は未実行） |
| 長期の流れ | 日／週／月の方向、30/50/90/200 日 SMA、SMA50/200 の状態（0.5% の不感帯）、7/30/90 日の騰落 | `T/src/fx/decision_trace_build.py:296-447` | テストあり（25 本、読み手は未実行） |
| 決定の連鎖 | 関門 → 指標の方向 → パターン（ネックライン抜けが必要） → 上位足 → RR 下限 1.5 → LLM（信頼度 0.6 未満か不一致なら HOLD） → 波形の偏り | `T/src/fx/decision_engine.py:87-251` | テストあり（18 + 6 本、実行して通過） |
| リスク計画 | Wilder ATR(14)、損切り 2×ATR、利確 3×ATR、ケリーと 1/4 ケリー（上限 0.2）、1% 定率の枚数 | `T/src/fx/risk.py:22-150` | テストあり（15 本、実行して通過）。**ただし枚数計算（`:86-103`）は口座の通貨と価格の通貨を同じものとして割るだけで、通貨の換算も証拠金の検査も無い**（`pip_value`／`quote_currency`／`account_currency`／`leverage`／`margin` は `T/src` に grep 0 件） |
| リスク関門 | データ品質、イベント窓（FOMC/BOJ/BOE ±6h、ECB ±4h、CPI/PCE/NFP/GDP ±2h、介入 ±12h）、スプレッド上限 0.05%、1 日の損失上限、3 連敗、規則変更から 24h、センチメント急変、カレンダーの鮮度 | `T/src/fx/risk_gate.py:65-435` | テストあり。**スプレッド上限 0.05% は価格に対する割合で、EUR/USD 1.16 なら約 5.8 pips。5 分足では何も止めない**（`:217-225`）。yfinance では `spread_pct` が常に None で、この関門は飛ばされる（`T/docs/DESIGN.md:840`） |
| 波形の類似検索 | z-score 正規化、コサイン／ピアソン／DTW（帯 0.1）、構造の重なり、合成点 = 形 0.75 + 構造 0.25、60 本窓のライブラリ、上位 30 件の偏り | `T/src/fx/waveform_matcher.py:50-315`、`waveform_library.py:134-242`、`waveform_backtest.py:141-291` | テストあり（照合 11、ライブラリ 6、バックテスト 6、パイプライン 26。実行したのは照合と一部）。**バックテストでは波形の値は `decide_action` に渡されない**（`T/src/fx/backtest_engine.py:516-519`）ので、判断の入力として測った結果は存在しない |
| 他市場 | 関連通貨の相関（60 日）、米 10 年／5 年金利、DXY、日経、S&P、ナスダック、VIX を `asof` で時点合わせ | `T/src/fx/correlation.py:18-100`、`T/src/fx/macro.py:34-141` | テストあり（5 + 6 本、読み手は未実行） |
| 判断の記録 | `decision_trace_v1`。実行の出どころ（設定・データ・コミットのハッシュ）、19 個の規則 ID、規則ごとの PASS/BLOCK/WARN/SKIPPED/NOT_REACHED/INFO | `T/src/fx/decision_trace.py:49-76, 217-263, 687-697` | テストあり（読み手は未実行） |
| 防いだ／逃した | 全部の足に 1h/4h/24h 後の値動きと、指標だけの方向で仮に入った時の結果を後付けし、止めた足に PROTECTED／COST_OPPORTUNITY を付ける | `T/src/fx/decision_trace_build.py:1886-2106` | テストあり（一部だけ実行） |
| 記録の集計 | 流し読みの集計。HOLD の理由別・止めた関門別の結果、終値と SMA200 の位置・DXY の 5 日騰落・金利・VIX・波形の自信の固定の区切り（`:102-328`）、ドルの持ち高の向き `usd_exposure_for`（`:160`） | `T/src/fx/decision_trace_stats.py:400`（`aggregate_stats`）、`:1259`（`aggregate_many`）。全 1,699 行 | テストあり（`T/tests/test_decision_trace_stats.py` 70 本、読み手は未実行） |
| 仮説の一覧 R1〜R11 | 「PR #19 の検証」から出た 11 個の仮説を固定した集計。形は `r_candidates_v1`、十分な件数は n ≥ 30（`:29`）、時間帯の区切り（`:131-147`） | `T/src/fx/decision_trace_r_candidates.py:168-355`。全 415 行 | テストあり（`T/tests/test_pr20_observation_expansion.py` 16 本、読み手は未実行）。**元の検証の数字はリポジトリに無い** |
| 足ごとの時系列表 | その時点でエンジンが見ていたものを 1 足 1 行にした表。M の研究の表の先祖 | `T/src/fx/market_timeline.py:221`（`build_timeline`）。全 387 行 | テストあり（6 本、読み手は未実行） |
| 外部シグナルとの比較 | 外の CSV（通貨、時刻、売買、entry、stop、target）とエンジンのシグナルを組にして一致を数える | `T/src/fx/external/comparison.py:117, 193, 237`、`csv_reader.py` | テストあり（`T/tests/test_external_comparison.py` 9 本、読み手は未実行） |
| 記録の書き出し | 全部書けるか何も書かないかの上書き防止、gzip | `T/src/fx/decision_trace_io.py:129`（`export_run`） | テストあり（`T/tests/test_decision_trace_export.py` 16 本、読み手は未実行） |
| LLM 分析 | 助言だけの system prompt、反証できる予想（方向・幅 %・期限の足数・無効化価格）を必須にした JSON、過去の失敗の注入 | `T/src/fx/analyst.py:23-157, 186-314` | 偽のクライアントでだけテスト。API 呼び出し自体は未テスト |
| 予想の採点 | CORRECT／PARTIAL／WRONG／INCONCLUSIVE、MFE/MAE | `T/src/fx/prediction.py:51-205` | テストあり（10 本、実行して通過） |
| 反省 | 11 個の原因ラベル、損失区分 A〜F、「同じ負けが 5 回以上で初めて規則を変える」 | `T/src/fx/postmortem.py:21-131`、`T/src/fx/storage.py:123-143` | テストあり |
| パラメータ台帳 | 根拠の強さ（文献標準／実務慣行／このプロジェクトの初期値／実験仮説／非推奨）、試す候補、ハッシュ | `T/src/fx/parameter_defaults.py:54-281`、`T/src/fx/runtime_parameters.py:135-191` | テストあり（12 + 16 本） |
| 安定度の点数 | 最高の成績ではなく安定で順位を付ける | `T/src/fx/calibration.py:73-197` | テストあり（10 本、読み手は未実行） |
| イベント前後の値動き | 30 分／2 時間前、30 分／1／4／24 時間後、MFE/MAE、ATR 倍率 | `T/src/fx/event_overlay.py:41-356` | テストあり（7 本） |

### 1.3 構成（バックテスト・発注・通知・収集）

**バックテストは 2 本あります。**

- 旧 `run_backtest`（`T/src/fx/backtest.py:76-140`）: 4 票だけ、逆シグナルで反転、終値約定、損切りなし、コストなし。比較用。
- `run_engine_backtest`（`T/src/fx/backtest_engine.py:498-1123`）: 文書が「信用するのはこちら」と書いている方。
  - 足 `i` では `df.iloc[:i+1]` だけを使う（`:764`）。判断の経路に先読みは見つかっていません。
  - **約定はシグナルの足そのものの終値**（`:766, :939-962`）。スプレッド・滑り・次の足までの遅れは無し。
  - 損切り／利確は ATR の 2.0／3.0 倍（`:505-506, :940-947`）。同じ足で両方に触れたら **損切り優先**だが、あいまいだった印は付かない（`:786-795`）。足が損切りの向こうで始まっても損切り価格で約定（`:788, :793`）。
  - 最長 48 本で終値手仕舞い（`:797-798`）。建玉は 1 つ。
  - **コストは無し**。エンジン自身が `spread_mode: not_modelled`、`slippage_mode: not_modelled`、`fill_model: close_price` と申告（`:201-215`。テスト `T/tests/test_backtest_engine.py:39` で固定）。
  - 枚数は **現金全部 ÷ 価格**（`:948-951`）。1% リスクの枚数計算は使っていない。
  - 指標: 件数、勝率、PF、総収益 %、最大 DD、連敗、保有本数、HOLD の理由。信頼区間・ランダム基準・R 倍数・学習／検証の分割は無し（`:146-198`）。
  - イベントは通貨で絞っていない（`:270-280`、`T/src/fx/risk_gate.py:186-214`）。EUR/USD が BOJ や BoE でも止まる。関門そのものは前後対称（`T/src/fx/risk_gate.py:201` が `abs(ev.when - now)`）。ライブは通貨で絞るが、渡す側の `upcoming_for_symbol` が未来のイベントしか返さない（`T/src/fx/calendar.py:254`: `now <= e.when <= horizon`）ので、発表後の半分の窓が関門に届かない。**バックテストとライブで食い違う。**

**発注の経路（正確に）。**

| 経路 | 何があるか | 安全の仕組み | 成熟度 |
|---|---|---|---|
| `PaperBroker`（模擬） | メモリ上だけ。スプレッド・滑り・遅延ゼロ。`mark_to_market` が呼ばれた時だけ損切り／利確で閉じる（`T/src/fx/broker.py:186-305`） | 既定のブローカー（`T/src/fx/cli.py:2061`）。`--dry-run` は計画を表示して何も出さない（`:770-790`） | テストあり（10 本: `T/tests/test_broker.py:23-84`） |
| `OANDABroker`（デモ口座） | 成行注文に損切り／利確を付ける（`T/src/fx/oanda.py:166-178`）。Bid/Ask を見られない時は注文を断る（`:159-164`） | **三重錠**: (1) 環境変数 `OANDA_ENV` が `practice` でなければ例外（`:46-50, :75-76`）、(2) 環境変数 `OANDA_ALLOW_LIVE_ORDERS=yes`（`:70-74`）、(3) CLI の `--confirm-demo`（`confirm_demo=True`、`:64-69`、`T/src/fx/cli.py:2073`）。加えて API クライアントは `environment="practice"` の直書き（`:89`）。さらに OANDA の時は新しいカレンダーと実測スプレッドが必須（`T/src/fx/cli.py:685-688`。スプレッド必須の錠は `T/tests/test_spread_enforcement.py` の 8 本、読み手は未実行） | **錠だけテストあり**（`T/tests/test_broker.py:94-125`、実行して通過）。残高・気配・発注・決済は `# pragma: no cover`（`:99, :109, :146, :239`）で **一度も動かされていない**。ファイル自身が「足場。practice 口座で見直してテストせよ」と書く（`:57-61`）。`oandapyV20` は `T/requirements.txt:24-25` でコメントアウト |
| **本物のお金** | **存在しません。** `OANDA_ENV=live` は `LiveTradingBlocked`（`T/tests/test_broker.py:102`）。クライアントは practice 固定。T の計画表は「Phase 5 リアルマネー(小額から) 未(自己責任)」を **文書だけ**で挙げている（`T/docs/ARCHITECTURE.md:248`）。コードは無く、今回も足さない | — | — |

- 名前の注意: 環境変数 `OANDA_ALLOW_LIVE_ORDERS` と、模擬でも表示される `"mode": "live"`（`T/src/fx/cli.py:838-839`）は、本物のお金の意味ではありません。デモ／模擬の意味です。
- 約定の監査記録 `ExecutionFill`: 期待価格と実際の価格、滑り、Bid/Ask、注文 ID、遅延（`T/src/fx/broker.py:61-123`、`T/src/fx/storage.py:24-56`、テスト `T/tests/test_execution_fill.py:20-114`）。
- **穴**: 建玉を閉じるコードがどこからも呼ばれていません。`cli.py` は `mark_to_market`／`close_position` を呼ばず、`Storage.close_trade`（`T/src/fx/storage.py:325`）にも呼び出し元が無い。`PaperBroker` は実行のたびに作り直され（`T/src/fx/cli.py:998-1001`）、建玉はコマンドが終わると消えます。OANDA 側の決済記録は呼び出し側の価格で、ブローカーの約定価格ではありません（`T/src/fx/oanda.py:254-256`）。
- 1 日の損失上限・連敗・規則変更からの時間は、**関門の関数はあるが、値を渡す呼び出し元が無い**（`pnl_today`／`consecutive_losses`／`rule_version_age_hours` を設定する箇所は grep 0 件。`T/docs/DESIGN.md:878` も残作業と書く）。
- **枚数の穴**: 取引コマンドは枚数を、ブローカーの残高ではなく CLI の `--capital`（既定 10,000。`T/src/fx/cli.py:765, :2062`）と、ブローカーの気配ではなく yfinance の最後の終値（`:763`）から計算し、OANDA 側は `int(size)` で切り捨てる（`T/src/fx/oanda.py:166`）。通貨の換算は無い（§1.2 のリスク計画の行）。円口座 100 万円・リスク 1%・損切り幅 0.0020 ドルなら、10,000 ÷ 0.0020 = 500 万通貨になり、実際の危険は約 1 万ドル（1 ドル 150 円なら約 150 万円、口座の約 150%）で、1% ではありません。

**通知。** `T/src/notify/`: LINE Messaging API の push／reply（`line.py:30-31, 54-100`）、Webhook の署名検査（HMAC-SHA256、`line.py:103-114`）、Log／Null の通知先、`NOTIFY_BACKEND` で選ぶ（`factory.py:20-30`）。テスト 26 本（`T/tests/test_notify.py:34-251`。**読み手は未実行**、Flask が無かったため）。失敗は握りつぶす（`T/src/fx/cli.py:344-368`）。Webhook は `LINE_CHANNEL_SECRET` が無いと署名検査を飛ばす（`T/src/fx/web/routes.py:168-170`）。

**ニュース／センチメント。** `T/src/fx/news.py:82-110` は yfinance の見出しだけで、ファイル自身が「FX では空のことが多い」と書く。`T/src/sentiment/` は Reddit、Stocktwits、TradingView（HTML の読み取り）、Twitter（snscrape → nitter → 公式 API）、RSS（CNBC、Investing.com、暗号資産）を集め、Claude Haiku で採点（`scoring.py:70-147`、**有料**）、24 時間の件数・加重点・速度を出す（`aggregator.py:16-61`）。テスト 19 本は全部、偽の HTTP。**過去の蓄積が無いのでバックテストできない**（`T/src/fx/backtest_engine.py:214`）。エンジンではセンチメントは HOLD にするだけで、取引を始めることはできない。

**カレンダー。** `T/data/events.json` に重要イベント 40 件（NFP 8、CPI 8、FOMC 6、ECB 6、BoE 6、BOJ 6）、2025-09-05〜2026-05-12。**今日（2026-12-22）には古い**。自動取得は無し。読み込み・ハッシュ・鮮度の 5 状態（`T/src/fx/calendar.py:135-409`）。**鮮度はファイルの更新時刻で判定している**（`:335` が `st_mtime`、`:387` は更新からの時間だけで stale、`:400-408` は今後 24 時間・7 日のイベントが 0 件でも fresh を返す）。git の checkout やコピーで更新時刻は新しくなるので、最後のイベントが 2026-05-12 のこのファイルが今日「fresh」と判定され、デモ発注の錠が空の予定表で開きます。`calendar-seed` は偽の見本を 3 件書く（`:412-444`）。

**画面。** Flask のダッシュボードと、分析を 1 段ずつ見せる画面（`T/src/fx/web/routes.py:44-220`）。ダブルクリックの起動（`T/launch.py:64-137`）。

**環境変数（名前だけ。値は見ていません）。** `ANTHROPIC_API_KEY`、`FX_MODEL`、`FX_EFFORT`、`FX_DB_PATH`、`FX_SYMBOL`、`FX_INTERVAL`、`LINE_CHANNEL_ACCESS_TOKEN`、`LINE_CHANNEL_SECRET`、`NOTIFY_BACKEND`、`OANDA_API_KEY`、`OANDA_ACCOUNT_ID`、`OANDA_ENV`、`OANDA_ALLOW_LIVE_ORDERS`、`TWITTER_BEARER_TOKEN`（`T/src/fx/config.py:20-26`、`T/docs/DESIGN.md:657-672`）。

### 1.4 テストの状態（読み手が実際にやったこと）

- 読み手 A: 8 ファイル 91 本が通過（偽の `anthropic` モジュールを使用）。15 ファイルのまとめ実行は 500 秒で終わらず。
- 読み手 B: 16 ファイル 196 本が通過。全体は 25 分で終わらず中断。`test_web.py` と `test_notify.py` は未実行。
- 読み手 C: 14 ファイル 170 本が通過。残りを順に 557 本通過・失敗 0 のところで、遅い DTW のテスト（`T/tests/test_waveform_trace_pipeline.py::test_decisions_unchanged_with_or_without_waveform_library`）で中断。波形パイプラインの最後の約 3 本と `test_web.py` の 13 本は未完了。
- `anthropic` が入っていないと、`decision_engine.py:46` → `analyst.py:17` の import で、純粋な規則エンジンまで読み込めない（読み手が失敗を観察）。
- 文書は PR #10/#11 で止まっていて 412 本と書き、HEAD のコミット文は 580 本通過と書く。**文書よりコードとテストを信用する**のが正しい。

---

## 2. 株の基盤（K）の研究の作法

### 2.1 何であるか

- 約 13.8k 行、純 Python、実行時の依存ゼロ（`K/pyproject.toml:17`）。
- **売買の規則は無い**。出る判断は仮置きの `observe_only`／`not_evaluated` だけ（`K/src/kabu/decision_trace_build.py:177-194`）。**結果も無い**（`runs/` もデータも無い。`K/docs/RISKS.md:149-159`）。
- ブローカー、通知、ニュース、LLM のコードは無い。環境変数も鍵も使わない。お金はかからない。
- K は T を手本にしたと書き（`K/README.md:24-27`）、T の部品を「汎用／FX 固有」に分けた表を持つ（`K/docs/ANTI_FX_LEAK.md:143-172`）。これは T の棚卸しの検算に使えます。

### 2.2 実装されている作法（テストあり）

| 作法 | 中身 | 場所 |
|---|---|---|
| 実行ごとのフォルダ | `runs/<run_id>/{run_metadata.json, trace_raw.jsonl, outcome_backfill.jsonl, trace_joined.jsonl, trades.jsonl, skipped_fills.jsonl, backtest_result.json, stats/}` | `K/src/kabu/run_paths.py:28-97` |
| 記録の形 | 規則 ID・版・パラメータのハッシュが必須。`blocked_by`／`hold_reason`、`technical_only_action` と `final_action` の両方。空の欄には理由が必須 | `K/src/kabu/decision_trace.py:154-321`、`K/docs/SCHEMA.md:33-41, 211-312` |
| 先読みの防止 1 | 未来の値を足して計算し直しても、過去の出力が変わらないことのテスト | `K/tests/invariants/test_no_lookahead_indicators.py:39-104` |
| 先読みの防止 2 | 判断を作る関数は結果を受け取れない形。ソースを読んで import を検査するテスト | `K/tests/invariants/test_decision_does_not_depend_on_outcome.py:21-56`、`test_future_outcome_backfill_separate.py:31-43` |
| 先読みの防止 3 | データ取得には `as_of` が必須 | `K/src/kabu/data/source.py:65-91` |
| 約定の約束 | T の終値で判断、T+1 の始値で約定。同じ足の約定は例外 | `K/src/kabu/backtest/engine.py:177-186` |
| 区切りの固定 | 区切りは文書と結び付け、変えたら `analytics_version` を上げる。不明は `unknown` の区切りへ | `K/src/kabu/stats/buckets.py:29-82`、`K/docs/STATS.md:18-67` |
| 件数不足の扱い | n < 30 は隠さず印を付ける。掛け合わせは 2 軸まで | `K/src/kabu/stats/aggregate.py:16-162`、`K/docs/STATS.md:22-27, 96` |
| **偏りの警告** | 軸ごとの寄与率。1 つの区切りが損益の絶対値か件数の 50% を超えたら警告 | `K/src/kabu/attribution/aggregate.py:38-361`、`concentration.py:39-110` |
| 出どころの強制 | 実行 ID・版・データのハッシュが無い／合わないと、統計を作らない | `K/src/kabu/stats/loaders.py:42-126`、`K/src/kabu/run_metadata_io.py:24-83` |
| 業者コードの隔離 | 業者の名前は 1 つのフォルダの中だけ、しかも遅延 import だけ、というテスト | `K/tests/invariants/test_vendor_layer_isolation.py:19-80` |
| 見張りのスクリプト | 禁止語の走査（フォルダ別の例外つき）、秘密情報の走査、1 MB 超のファイル | `K/scripts/check_no_fx_leak.py:26-88`、`K/scripts/check_secrets.py:55-75`、`K/.github/workflows/guardrails.yml:33-60` |
| 約定できなかった記録 | 理由コードつきの `SkippedFill`。取引は元の記録へのリンクを持つ | `K/src/kabu/backtest/engine.py:80-114`、`K/src/kabu/backtest/trade.py:50-109` |

### 2.3 文書だけのもの

- ブロック・ブートストラップ、BH の q 値、ウォークフォワード、多軸は n ≥ 50（`K/docs/TRACE_ANALYSIS_WORKFLOW.md:117-139`）。**コードはありません。** この部分は M の第 1 周の方が先に実装しています（`M/src/fx_monitor/research/stats.py:11-208`、`splits.py:11-25`）。
- AI レビューの決まり（`K/docs/AI_REVIEW_SAFETY.md`）: 入力は集計済みの統計だけ（`:94-103`）、分類 A〜E（`:17-30`）、根拠を引用できなければ言わない（`:86-90`）、人の承認が必須（`:80`）、件数不足や偏り警告の下では規則変更を提案しない（`:124-138`）、トークンと時間の上限（`:142-147`）。**T の LLM 経路を入れる時の契約として使えます。**
- 順番の教訓: イベントを先、波形ライブラリを後（`K/docs/ROADMAP.md:58`）。

### 2.4 テストの状態と、真似してはいけない所

- 読み手が写しの上で実行: **265 本が 1.02 秒で通過**。
- 真似しない: MFE/MAE が終値だけ（`K/src/kabu/outcome.py:113-122`）、追記専用と書いて `"w"` で開く（`:174, :183`）、偏りの件数に記録・取引・見送りを混ぜる（`K/src/kabu/attribution/aggregate.py:127`）、メタデータは契約の約 25 項目のうち 11 項目（`K/src/kabu/run_metadata_io.py:24-36`）。

---

## 3. このリポジトリ（M）の系譜

| 日付・コミット | 起きたこと |
|---|---|
| 2026-05-01 | T の最後のコミット（PR #21）。 |
| 2026-05-03 `f7ad96b` | M が「5 分監視 ＋ 規則判定 ＋ OpenAI／Claude の二重 AI レビュー ＋ 比較 ＋ 通知」として始まる。README は T = 研究、M = 監視と分け、M は OANDA・模擬・本番を扱わないと書く。 |
| `c6512ad` | 「既存の王道ペイロード」用のアダプタ。テスト用の見本から、T の **未マージの PR #22／#23** が出していた形が分かる: `entry_plan`（entry／stop／target／rr、breakout_confirmed、retest_confirmed、confirmation_candle）、`royal_road_procedure_checklist_v1`（P0 の 10 手順）、`structural_lines_v1`、`pattern_levels`（P1、NL、P2、BR）、`wave_derived_lines`、`support_resistance_v2`、`fundamental_sidebar`。**生成コードは T のクローンに無い**（main だけ。grep 0 件）。 |
| 削除前の v1 | READY の決定規則: 候補が READY、P0 全部 PASS、entry／stop／target が読める、RR ≥ 2.0、イベントが BLOCK でない（`git show 2c8f4b0^:src/fx_monitor/core/rule_engine.py:101-224`）。王道の知識パック v1 は 17 段階、PASS／WAIT／WARN／BLOCK／UNKNOWN、確認足は P0、損切りは構造（ATR だけは WARN）、抜けは終値（ヒゲだけは WARN）（`git show 2c8f4b0^:docs/ROYAL_ROAD_KNOWLEDGE_PACK_v1.md`）。通知は Discord（PNG 添付）と LINE Notify、READY／WATCH／INFO／SUPPRESSED、900 秒の抑制、重要イベント ±15 分の見張り、DRY_RUN 既定（`git show 2c8f4b0^:src/fx_monitor/notify/notifier.py:30-152`）。この 3 つのファイルが `2c8f4b0^` に存在することは、この文書の作成時に `git cat-file -e` で見ました。 |
| 2026-05-04 `0314913`〜`2c8f4b0` | 「v2 観測専用・0 円・API キー不要」へ転換。安全の囲い（`M/.github/workflows/safety_lint.yml`、`M/src/fx_monitor/live/safety_guard.py`）を足し、コードが出した判断を AI への「汚染」と宣言（`6212dd1`）、`2c8f4b0` でアダプタ・analysis・app（5 分 cron）・データ取得・v1 規則エンジン・二重レビュー・通知・チャートカード・テスト 40 ファイルを削除。 |
| 2026-05-05 `e14c4f3`／`022cce0` | 失敗の一覧 F1〜F16。AI の線引きが 11 回・16 回触れた線を見落とし、チャネルの中で方向取引。コーパス 6 件中 5 件が新しい検査に落ちる。網羅的な探索を決定的なコードに戻す（`M/src/fx_monitor/live/structure_detector.py`）。 |
| 2026-12-22 | RESEARCH_v1 → DESIGN_v2（トリガ ＋ 因子表 ＋ コスト込みの重なり測定） → 第 1 周。**T も K も見ずに設計した。** |

第 1 周で作ったもの（`M/docs/CYCLE1_PLAN.md:67-78`）:

- `market/`: `symbol.py`、`clock.py`、`bars.py`、`events.py`
- `structure/`: `waves.py`（階層 ATR ジグザグ）、`asof.py`、`indicators_series.py`、`candles.py`、`floor_pivots.py`、`level_sets.py`（10 系統の水準とプラセボ）
- `research/`: `costs.py`、`context.py`、`factor_registry.py`、`owner_line.py`、`bar_factors.py`、`level_factors.py`、`factor_groups.py`、`factors.py`、`params.py`、`level_objects.py`、`triggers.py`、`exits.py`、`sim.py`、`baseline.py`、`splits.py`、`stats.py`、`table.py`、`analysis.py`、`report.py`
- トリガは `B1_TOUCH`、`T3_REJECTION`、`B2_BREAK`、`T2_BREAK_CONFIRM` ほか（`M/docs/DESIGN_v2.md:175-186`）。
- 第 1 周の結果（`M/docs/research/report_c1.md` §0）: H1〜H6 は不支持、H7 は測定不能（使えるカレンダーが無い）、候補なし。データは yfinance の 5 分足 約 12 週、スプレッドは仮定。

---

## 4. 取り込み表（全項目）

- 決定の種類: **そのまま移植**／**考え方を採用**／**因子として追加**／**比較検証に使う**／**不採用**（技術的な理由つき）。
- 工数: S = 半日以内、M = 1〜2 日、L = 3 日以上（見積りであり、実測ではありません）。
- 周: 2 = 第 2 周、3 = 第 3 周、4+ = それ以降。順番の理由は §8。
- 価値: 高／中／低。

### 4.1 研究側（因子・トリガ・統計。lint の変更は不要）

| # | 項目 | 出典 | 成熟度 | 価値 | 決定 | 入れる場所（M） | 工数 | 周 |
|---|---|---|---|---|---|---|---|---|
| A1 | 以前の 4 票多数決（理由コードつき） | `T/src/fx/indicators.py:141-231` | テストあり | 高 | 比較検証に使う（基準トリガ `LEGACY_VOTE`） | `research/triggers.py` に種類を追加、`research/params.py` に閾値 | M | 2 |
| A2 | ダブルトップ／ボトム ＋ ネックライン終値抜け ＋ ネックラインまでの距離（ATR 単位） | 形: **M の** `M/src/fx_monitor/live/structure_detector.py:283`（`detect_double_top`）、`:330`（`detect_double_bottom`）。規則だけ T から: 終値抜け `T/src/fx/patterns.py:287-305`、関門の意味 `T/src/fx/decision_engine.py:127-148`、距離 `T/src/fx/decision_trace_build.py:226-228` | 形は M 側でテストあり（`M/tests/live/test_structure_detector.py` 20 本）。T の形の検出はテストなし。T の決定側はテストあり | 高 | 因子として追加（`pat_dtop_neck_break`／`pat_dbot_neck_break`／`pat_neck_dist_atr`） | 新規 `research/pattern_factors.py` が M の検出器を呼ぶ（`research/owner_line.py:15` が同じモジュールを既に import している前例あり）。入力は `structure/waves.py` の確定ピボット。新しく書くのは `neckline_break_state()` だけ。「1 本でもあれば真」をやめ、「N 本以内の最初の終値抜け」にする。M の検出器の閾値は pips の固定値なので、値を `research/params.py` に登録する。**照合テスト**: 同じ合成ピボットに T の `detect_double_top`（`T/src/fx/patterns.py:223`）と M の検出器をかけ、食い違いを一覧にする（`scripts/crosscheck_legacy.py`） | M | 2 |
| A3 | トリプルトップ | `T/src/fx/patterns.py:244-269`（M の検出器には無い） | テストなし | 中 | 因子として追加（`pat_triple_top`。ボトム側も鏡写しで作る）。T のコードは写さず、条件（高値 3 つが 0.8×ATR 以内、谷 2 つ以上、低い方の谷がネックライン）だけを取って、テストつきで書き直す | 新規 `structure/patterns.py`。`:258-265` の死んだ分岐は写さない | M | 2 |
| A4 | RSI ダイバージェンス（T は売り側だけ） | `T/src/fx/patterns.py:308-316` | テストなし | 中 | 因子として追加（**両方向**の `rsi_div`） | `research/bar_factors.py` | S | 2 |
| A5 | MACD ヒストの弱まり（絶対値が 3 本続けて縮む。符号は問わない） | `T/src/fx/patterns.py:319-327` | テストなし | 低 | 因子として追加（`macd_fade`）。M の `macd_hist3`（`M/src/fx_monitor/research/factor_registry.py:75`）は「ヒストが 3 本続けて増える／減る」という向きつきの定義で、近いが同じものではない | `research/bar_factors.py` | S | 2 |
| A6 | 波の検出 `detect_swings` | `T/src/fx/patterns.py:95-159` | 先読みなしだけテストあり | — | 不採用（「目立ち具合」が窓の高低差と 0.3 ATR の比較で、ほぼ素通し: `:140, :150`。M の ATR ジグザグ `structure/waves.py` が上位互換） | — | — | — |
| A7 | 長期の流れ（SMA50/200 の状態、200 日線からの距離 %、7／30 日の騰落） | `T/src/fx/decision_trace_build.py:296-447` | テストあり | 中 | 因子として追加（`sma50_200_state`、`close_vs_sma200d_pct`、`ret_7d`、`ret_30d`） | `research/bar_factors.py`。日足 200 本超の履歴が要る | M | 2 |
| A8 | 他市場（DXY の騰落と z-score、VIX の区分、関連通貨の相関） | `T/src/fx/correlation.py:18-100`、`T/src/fx/macro.py:34-141`、`T/src/fx/decision_trace_build.py:453-466`、`T/src/fx/parameter_defaults.py:138-155` | テストあり（未実行） | 中 | 因子として追加（グループ `grp_INTERMARKET`、日足の文脈だけ） | `research/factor_groups.py`。データ取得は隔離側（B20）に置き、研究側は CSV を読むだけ | M | 3 |
| A9 | 波形の類似検索（正規化、DTW、ライブラリ、偏り） | `T/src/fx/waveform_matcher.py:50-315`、`waveform_library.py:134-242`、`waveform_backtest.py:141-291` | テストあり。ただし **判断の入力として測った結果は無く**（`T/src/fx/backtest_engine.py:516-519`）、T の後の検証は逆向きの手がかりを残した（R3 `T/src/fx/decision_trace_r_candidates.py:200`、R4 `:215`「最も強い候補」、R7 `:276`「一致の有利さは見つからず」。数字は無い） | 中〜低 | 比較検証に使う（pandas を numpy に書き換えて移植し、出力は測るだけの因子 `wf_bias_align`、`wf_top_similarity`、`wf_confidence`。拒否権にも加点にもしない）。R3／R4／R7／R11 を T が書いた向きのまま事前登録する（A32） | 新規 `src/fx_monitor/similarity/`。ライブラリは発見期間だけで作る。閾値は距離のパーセンタイル（T 自身の推奨: `T/src/fx/parameter_defaults.py:182-197`）。DTW の前にコサインで絞る | L | 3（A13 の後） |
| A10 | 絶対値の類似度の閾値（0.55） | `T/src/fx/waveform_backtest.py:141-169` | テストあり | — | 不採用（T の台帳自身が `not_recommended`: `T/src/fx/parameter_defaults.py:182-197`） | — | — | — |
| A11 | 防いだ／逃した（`gate_effect`、止めた足の影の結果、件数の読み方） | `T/src/fx/decision_trace_build.py:1886-2106`、集計は `T/src/fx/decision_trace_stats.py:400-1130`、`T/docs/TRACE_ANALYSIS_WORKFLOW.md:233-258` | テストあり | 高 | 考え方を採用（ラベルの付け方と表の形。計算は M の `sim.py` を使う）。**T は足ごとに数える**（`:1964-2030`。各足に最長 48 本の重なり合う仮想取引、コストなし、損切り優先 `:1886-1940`）。M では **独立した機会（エピソード）ごと**に数え、行数とエピソード数の両方を出す | `research/analysis.py` と `research/report.py` に「因子ごとの 防いだ／逃した 表」 | M | 2 |
| A12 | イベントの時間窓の表と、名前の読み替え表 | `T/src/fx/risk_gate.py:87-154`、束 `T/src/fx/parameter_defaults.py:239-268` | テストあり | 中 | 因子として追加（今の ±60 分と比べる `ev_*` の別定義として事前登録） | `market/events.py` の区分に読み替え表、`research/bar_factors.py` | M | 2 |
| A13 | イベント前後の値動きの調査 | `T/src/fx/event_overlay.py:244-347` | テストあり | 中 | そのまま移植（型を M の `BarArray`／イベントに合わせる） | 新規 `research/event_study.py` | M | 3 |
| A14 | 重要イベント 40 件（2025-09〜2026-05） | `T/data/events.json` | テストあり（`T/tests/test_events_json_seed.py`） | 低〜中 | 比較検証に使う（M の `owner_inputs/history_events.csv` と重なる月を突き合わせる） | `owner_inputs/` へ入れるのは ownerさんの判断 | S | 2 |
| A15 | パラメータ台帳（根拠の強さ、試す候補） | `T/src/fx/parameter_defaults.py:54-281`、`T/src/fx/runtime_parameters.py:135-191` | テストあり | 中 | 考え方を採用（`FactorDef` に `evidence_level` を足す。候補は事前登録の感度表に使う） | `research/factor_registry.py`、`research_state/c2/prereg/` | S | 2 |
| A16 | 安定度の点数 | `T/src/fx/calibration.py:73-197` | テストあり（未実行） | 低 | 考え方を採用（隣の値で崩れないかの検査列。式の定数は恣意的なので順位付けの主役にしない） | `research/analysis.py` | S | 3 |
| A17 | 原因ラベル 14 個の分類 | `T/src/fx/attribution.py:59-76, 158` | テストあり | 低 | 考え方を採用（負けの記録のラベル） | `postmortem/learning_journal.py` に追記 | S | 3 |
| A18 | 軸別の寄与と偏りの警告 | `K/src/kabu/attribution/aggregate.py:102-201`、`K/src/kabu/attribution/concentration.py:39-110` | テストあり | 高 | そのまま移植（軸を週・日・時間帯・トリガ種類・水準系統に、円を R／pips に。`:127` の件数の混ぜ方は直す） | 新規 `research/attribution.py`、警告は `report_c*.md` の先頭 | M | 2 |
| A19 | 出どころの強制（run_id、git_sha、schema_version が無ければ統計を作らない） | `K/src/kabu/stats/loaders.py:42-126`、`K/src/kabu/run_metadata_io.py:24-83`、`T/src/fx/backtest_engine.py:733-757` | テストあり | 高 | 考え方を採用 | `research/table.py:248-262` のマニフェストに追加、`research/analysis.py` の読み込みで検査（`M/docs/DESIGN_v2.md:364, 1319` が既に要求している） | S | 2 |
| A20 | 未来を足しても過去が変わらないテスト | `K/tests/invariants/test_no_lookahead_indicators.py:39-104` | テストあり | 中 | 考え方を採用（極端な上げ・下げ・一定の 3 種の尾を、全因子と A2〜A4・A36 に）。あわせて K の契約 `K/docs/BACKTEST_CONTRACT.md`、`K/docs/POINT_IN_TIME.md` と、不変条件のテスト `test_fee_and_slippage_applied`／`test_same_close_fill_forbidden`（`K/tests/invariants/`）を M の `sim.py` に対して書く | `tests/research/test_factors_truncation.py` の拡張 | S | 2 |
| A21 | 判断側が結果を import しないことの検査 | `K/tests/invariants/test_future_outcome_backfill_separate.py:31-43` | テストあり | 中 | 考え方を採用 | 新規 `tests/research/test_import_separation.py` | S | 2 |
| A22 | 区切りと文書の結び付け、`analytics_version` | `K/src/kabu/stats/buckets.py:29-82`、`K/docs/STATS.md:18-67` | テストあり | 中 | 考え方を採用 | `research/stats.py` に定数、テストで `params.py` と計画書の数字を照合 | S | 2 |
| A23 | 固定期間の先の値動き（出口に依存しない結果の軸） | `K/src/kabu/outcome.py:70-143` | テストあり | 中 | 考え方を採用（MFE/MAE は M の `sim.py:140-151` の高値安値方式を使う） | `research/sim.py` の隣に `research/forward_returns.py` | M | 3 |
| A24 | 報告の禁止語を広げる（確定、これが原因、これで勝てる、絶対、100%） | `K/docs/ATTRIBUTION.md:93-112`、`K/docs/AI_REVIEW_SAFETY.md:34-47` | テストあり | 中 | そのまま移植 | `research/report.py:14` | S | 2 |
| A25 | 実行ごとのフォルダ `RunPaths` | `K/src/kabu/run_paths.py:28-97` | テストあり | 低 | そのまま移植。上書き防止（A35）だけは第 2 周に先に入れる | `research/run_paths.py`（周や実行が増えた時） | S | 3 |
| A26 | K の指標（SMA、RSI、ATR、MACD、BB） | `K/src/kabu/indicators/rsi.py:10` ほか | テストあり | 低 | 比較検証に使う（M の `structure/indicators_series.py` の値の検算） | `tests/structure/` のテストだけ | S | 3 |
| A27 | K のバックテスト本体 | `K/src/kabu/backtest/engine.py:153-381` | テストあり | — | 不採用（買いだけ・日足・建玉 1 つ・損切りなし・足の中の経路なし。M の `sim.py` が上） | — | — | — |
| A28 | 王道 17 段階の手順書と READY の決定規則 | `git show 2c8f4b0^:docs/ROYAL_ROAD_KNOWLEDGE_PACK_v1.md`、`git show 2c8f4b0^:src/fx_monitor/core/rule_engine.py:101-224` | 削除前はテストあり（読み手は未実行） | 高 | 因子として追加（P0 の各段: 終値抜け、リテスト、確認足、構造の損切り対 ATR だけの損切り、RR ≥ 2.0 を、段ごとに測る） | 手順書は `docs/` に戻す。段は `research/factor_registry.py` | M | 2 |
| A29 | 王道ペイロードの生成コード（`entry_plan`、`structural_lines_v1`、`pattern_levels`） | T の PR #22／#23（**クローンに無い**）。形の見本: `git show c6512ad:tests/fixtures/royal_road_ready_sell_payload.json` | 不明（未取得） | 高 | 比較検証に使う（取得できたら M の `structure/` と突き合わせる） | ownerさんがブランチを取得できる状態にする必要あり | ? | 3 |
| A30 | 旧 `run_backtest`（4 票だけ） | `T/src/fx/backtest.py:76-140` | テストあり | — | 不採用（A1 と B29 が同じ役目をコスト込みで果たす。損切りもコストも無い） | — | — | — |
| A31 | 記録の集計（掛け合わせ表の形と、区切りの値） | `T/src/fx/decision_trace_stats.py:400-1130, 1259-`、区切り `:102-328`、`usd_exposure_for` `:160` | テストあり（70 本、未実行） | 中 | 考え方を採用（表の形と区切りの値を A11・A7・A8 に使う: 終値と SMA200 の位置、DXY の 5 日騰落、金利、VIX、波形の自信。区切りは A22 の決まりで文書に固定） | `research/analysis.py`、`research/stats.py` の定数 | S | 2 |
| A32 | 仮説の一覧 R1〜R11 | `T/src/fx/decision_trace_r_candidates.py:168-355`（R1 VIX 25 以上は弱い／R2 VIX 20〜25 で波形 HOLD は強い／R3 波形の自信が高いと弱い／R4 類似度 0.85 以上は弱い／R5 DXY の流れ × ドルの持ち高／R6 NY 時間は弱い／R7 波形 HOLD 対 一致／R8 損切りと利確で保有時間が違う／R9 SMA200 の上 × 売りは効く／R10 SMA200 付近 × 買いは弱い／R11 月の騰落 −2〜0% × 波形 HOLD は強い） | テストあり（16 本、未実行）。**元の数字は無い。仮説の文だけが残っている** | 高 | 比較検証に使う（1 つずつ、T が書いた向きのまま、**結果を見る前に**第 2 周の仮説として登録する。1 時間足・3 通貨・コスト抜きから出た仮説なので、5 分足の EUR/USD で成り立つ保証は無い） | `research_state/c2/prereg/`。第 2 周で測れるのは R6（時間帯。M に因子 `session` が既にある: `M/src/fx_monitor/research/factor_registry.py:114`）、R8、R9・R10（A7 が入れば）。R1・R2・R5 は A8 のデータが入る第 3 周、R3・R4・R7・R11 は A9 が入る第 3 周に測る。登録は全部第 2 周に済ませる | S | 2 |
| A33 | 足ごとの時系列表 | `T/src/fx/market_timeline.py:221` | テストあり（6 本、未実行） | 中 | 比較検証に使う（M の研究の表の、2 つ目の照合相手。同じ足について指標の値、上位足の方向、イベントの印を列ごとに比べる。§8 の 3） | `scripts/crosscheck_legacy.py`、結果は `research_state/c2/crosscheck/` | S | 2 |
| A34 | 外部シグナルとの比較 | `T/src/fx/external/comparison.py:117-278`、`csv_reader.py` | テストあり（9 本、未実行） | 中 | そのまま移植（ownerさんの売買記録 `owner_inputs/owner_log.csv` と研究のトリガの一致: 同じ時刻・同じ向きか、entry／stop／target の差） | 新規 `research/owner_log_compare.py`。pandas を使っていれば numpy に書き換える | S | 2 |
| A35 | 記録の書き出しの上書き防止 | `T/src/fx/decision_trace_io.py:129` | テストあり（16 本、未実行） | 低 | 考え方を採用（同じ実行 ID の出力があれば、全部を止めて何も書かない） | `research/table.py` の書き出し、後で A25 に統合 | S | 2 |
| A36 | M 自身の検出器を研究の因子にする（三尊、三角、チャネル、トレンドライン、ダウの状態） | `M/src/fx_monitor/live/structure_detector.py:369`（`detect_head_and_shoulders`。天井側だけ）、`:413`（`detect_triangle`）、`:216`（`detect_channels`）、`:89`（`enumerate_trendlines`）、`:468`（`detect_dow_state`） | テストあり（20 本）。**研究の表にはつながっていない**。T には三尊の検出器が無い（`T/src/fx/decision_engine.py:131-135` は名前の文字列だけ） | 高 | 因子として追加（`pat_hs`、鏡写しで作る `pat_ihs`、`pat_triangle`、`ch_inside`、`tl_near`）。A20 の先読みテストが必須（検出器が確定前のピボットを使っていないことは未確認） | `research/pattern_factors.py`（A2 と同じファイル） | M | 2 |

### 4.2 執行・通知・収集・LLM（今日の方針変更で対象になった部分）

**共通の置き場所。** 新しい隔離フォルダ `src/fx_monitor/execution/`。依存は一方向: `execution` は `research`／`market`／`structure` を import してよい。**`live`／`research`／`market`／`structure`／`corpus`／`tools`／`offline` は `execution` を import してはいけない。** 起動は専用の入口（`python -m fx_monitor.execution.cli`）で、`fx_monitor.live` と同じプロセスに載せない（理由は §4.3 の 4）。

**共通の既定値。** ブローカー = 模擬、`--dry-run` = ON、通知先 = log、LLM = OFF（鍵があっても明示の指定が無ければ呼ばない）、収集 = 全部 OFF。

| # | 項目 | 出典 | 成熟度 | 価値 | 決定 | 入れる場所（M） | 残す安全錠 | お金 | ownerさんが用意するもの | 工数 | 周 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | 枚数計算とリスク計画（ATR、損切り／利確、ケリー、1/4 ケリー、1% 定率、`RiskPlan`） | `T/src/fx/risk.py:22-150` | テストあり（15 本、通過）。**通貨の換算・証拠金の検査は無い**（§1.3「枚数の穴」） | 高 | **そのまま移植 ＋ 修理**（pandas を numpy に。損切りは ATR の 2 倍ではなく `Trigger.stop` の構造の値を渡す）。修理: (1) 口座の通貨 → 価格の通貨への換算（円口座の EUR/USD なら USDJPY のレート、USDJPY なら換算不要の側）、(2) 資金は CLI の引数ではなく B4 の台帳／ブローカーの残高から取る、(3) 価格はブローカーの気配から取る、(4) 枚数の上限と、想定元本・必要証拠金の上限、(5) 切り捨ての単位を明示。テスト: 円口座 × EURUSD、円口座 × USDJPY、ドル口座 × EURUSD で、損切り時の損失が口座通貨で残高の指定 % になること。**この修理とテストが通るまで B8 は実装しない** | `execution/risk.py`、テスト `tests/execution/test_risk.py` | リスク 1% 超を既定で拒否（`M/docs/DESIGN_v2.md:486-496` の 0.25〜0.5% 開始に合わせる）。上限枚数を超える計算結果は拒否 | 無料 | 口座の通貨、口座残高の想定額、1 回の注文の上限枚数 | M | 2 |
| B2 | リスク関門（データ品質、カレンダーの鮮度、イベント窓、スプレッド上限、1 日の損失上限、3 連敗、規則変更 24h、センチメント急変） | `T/src/fx/risk_gate.py:65-435` | テストあり | 高 | そのまま移植 ＋ 修理。(1) 損失・連敗・規則の年齢を B4 の台帳から **必ず渡す**。(2) イベントの関門は前後対称のまま移植する（`:201`）。直すのは呼び出し側で、過去のイベントも窓の長さ分だけ渡し（T は `T/src/fx/calendar.py:254` で落としている）、通貨で絞る。(3) **スプレッド上限 0.05%（`:217-225`）は使わない**。`research/costs.py` の時間帯別の基準スプレッド × 倍率から出した **pips の上限**に置き換え、dry-run 以外の経路では `require_spread=True`。テスト: EUR/USD で 2 pips のスプレッドは止まる、スプレッドが取れない時は止まる | `execution/risk_gate.py` | 「最初に止めた理由 ＋ 止めた理由の全部」を記録。関門は HOLD しか出せない | 無料 | 1 日の損失上限と連敗の数字（既定: −2R、3 連敗）、スプレッド上限の倍率 | M | 2 |
| B3 | 模擬ブローカー（`Broker` の共通の形、`PaperBroker`） | `T/src/fx/broker.py:14-305` | テストあり（10 本） | 中 | そのまま移植 ＋ 修理（約定に `research/costs.py` のスプレッドと滑りを使う。ゼロコストの約定はやめる） | `execution/sim_gateway.py`（ファイル名に lint の語を入れない。理由は §4.3 の 4） | 既定のブローカー。ネットワークに触れない | 無料 | なし | M | 2 |
| B4 | **模擬の台帳と、建玉を閉じる巡回**（T に無い。新規） | 穴の根拠: `T/src/fx/cli.py:998-1001`、`T/src/fx/storage.py:325`（呼び出し元なし） | — | 高 | 新規に作る（追記専用の JSONL、`{seq, prev_sha256, payload}` の連鎖は `M/docs/DESIGN_v2.md:464-470` のフォワード記録と同じ形） | `execution/ledger.py`、`execution/mark_loop.py` | 記録は結果が出る前に書く。実現損益から B2 の入力を計算 | 無料 | なし | L | 2 |
| B5 | 約定の監査記録 `ExecutionFill` と取引表の列 | `T/src/fx/broker.py:61-123`、`T/src/fx/storage.py:24-56`、テスト `T/tests/test_execution_fill.py:20-114` | テストあり | 高 | そのまま移植 | `execution/fills.py`。デモ口座の実測スプレッド／滑りを `research/costs.py` の仮定と比べる表を出す | — | 無料 | なし | S | 2 |
| B6 | 取引コマンドの流れ（判断 → 計画 → dry-run → 発注 → 監査 → 1 回 1 記録、記録の書き出し失敗は終了コード 2） | `T/src/fx/cli.py:655-866` | テストあり（`T/tests/test_cmd_trade_live_trace.py` 17 本、未実行） | 中 | 考え方を採用（入口は 1 つ） | `execution/cli.py` | `--dry-run` が既定。外すには明示の `--no-dry-run` | 無料 | なし | M | 2 |
| B7 | 固定規則の決定の連鎖（LLM は止められるが、始められない・向きを変えられない） | `T/src/fx/decision_engine.py:87-251` | テストあり（通過） | 高 | そのまま移植（`technical_signal` を「検証を通った研究のトリガが出た」に置き換える。`analyst` の import は遅延にする） | `execution/decision_chain.py` | 順番は 関門 → 確認 → 助言。`rule_chain`／`blocked_by` を記録 | 無料 | なし | M | 3 |
| B8 | **OANDA デモ口座ブローカー** | `T/src/fx/oanda.py:27-285`、錠のテスト `T/tests/test_broker.py:94-125`、スプレッド必須のテスト `T/tests/test_spread_enforcement.py`（8 本、未実行） | **錠はテストあり、通信は一度も動かされていない** | 中 | そのまま移植（錠は 1 つも外さない）。**前提条件（満たすまで実装しない）**: B1 の修理とテスト、B21 の修理、B2 の pips 上限、B4 の台帳。**ownerさんの以前の決まり**: デモ発注は「PF > 1.3、最大 DD < 20%、別期間での頑健性、1 か月以上の模擬取引」の後（`T/README.md:174`、`T/docs/ARCHITECTURE.md:250-254`）。移植ではこれを B4 の台帳から計算した **チェック表として入口に表示**し、守るか外すかは ownerさんが明示して選ぶ（外す時は `DECISIONS.md` に記録。こちらで勝手に外さない） | `execution/demo_gateway.py` | (1) `OANDA_ENV` が `practice` 以外なら例外、(2) 環境変数での明示の許可、(3) `--confirm-demo`、(4) `environment="practice"` の直書き、(5) 気配が無ければ発注しない、(6) 予定が先まで入っているカレンダーが必須（B21 の修理後の定義）、(7) B2 の関門、(8) `--dry-run` 既定、(9) **1 回の注文の上限枚数**（新規。超えたら拒否）、(10) 開始条件のチェック表の表示。**本物のお金の経路は作らない**（T にもコードは無い）。CI で `environment="live"` と本番のホスト名を禁止（§4.3） | 無料（デモ口座） | OANDA の practice 口座、`OANDA_API_KEY`、`OANDA_ACCOUNT_ID`。パッケージ `oandapyV20` の追加の承認。上限枚数。開始条件を守るか外すか。**最初の数回は ownerさんの立ち会いで 1 回ずつ**（価格の桁と数量の丸め `:166-178`、決済価格の記録 `:254-256` が未検証のため） | L | 3 |
| B9 | 通知（LINE Messaging API、Log、Null、文面の整形、購読者の表、チャットのコマンド） | `T/src/notify/line.py:30-120`、`factory.py:20-30`、`formatters.py`、テスト `T/tests/test_notify.py`（26 本、未実行） | テストあり | 中 | そのまま移植 ＋ 修理（シークレットが無い時に署名検査を飛ばす `T/src/fx/web/routes.py:168-170` は、拒否に変える） | `execution/notify/` | 既定は log。v1 の 900 秒の抑制、イベントの見張り、DRY_RUN を上にかぶせる（`git show 2c8f4b0^:src/fx_monitor/notify/notifier.py:30-152`）。通知の文に「買え／売れ」の断定を書かない。`live/`／`tools/`／`corpus/` からは呼べないまま | 無料枠 | LINE のチャネルのトークンとシークレット（受信のコマンドを使う時だけ公開の https が要る） | M | 3 |
| B10 | Discord の Webhook 通知（PNG 添付） | `git show 2c8f4b0^:src/fx_monitor/notify/discord_notifier.py` | 削除前はテストあり（未実行） | 中 | そのまま移植 | `execution/notify/discord.py` | B9 と同じ | 無料 | Webhook の URL | S | 3 |
| B11 | 消した v1 の LINE Notify | `git show 2c8f4b0^:src/fx_monitor/notify/line_notifier.py` | — | — | 不採用（サービスが終了している。B9 の Messaging API が代わり） | — | — | — | — | — | — |
| B12 | 予想の採点（方向・幅・期限・無効化価格 → CORRECT／PARTIAL／WRONG／INCONCLUSIVE） | `T/src/fx/prediction.py:51-205`、テスト 10 本（通過） | テストあり | 高 | そのまま移植 ＋ 修理（T は有料の LLM が走った時しか保存しない `T/src/fx/cli.py:557`。**LLM なしでも、ownerさん自身の予想も**記録できるようにする） | `corpus/` の outcome の流れに追加（`corpus/outcome.py` は編集せず、新規 `corpus/prediction_score.py`） | 採点は結果が出てから。判断側は結果を読めない（A21） | 無料 | なし | M | 2 |
| B13 | 反省の分類（原因 11 個、損失区分 A〜F、事故の印、「5 回繰り返すまで規則を変えない」） | `T/src/fx/postmortem.py:21-45`、`T/src/fx/storage.py:123-143` | テストあり | 中 | そのまま移植（分類と表の形）。LLM に分類させる部分（`postmortem.py:82-131`）は B14 と同じ扱い | `postmortem/` に新規ファイル | 規則の変更は ownerさんの承認が必須 | 分類を手や Claude Code でやれば無料。API なら有料 | なし | S | 3 |
| B14 | **Claude API の分析**（助言だけの prompt、JSON の形、プロンプトキャッシュ、過去の失敗の注入、週次レビュー） | `T/src/fx/analyst.py:17-314` | 偽のクライアントでだけテスト。**API 呼び出し自体は未テスト** | 中 | そのまま移植 ＋ 修理（`import anthropic` を遅延にする。モデル ID `claude-opus-4-7` は実装時に今のものへ直す。K の決まりを契約にする: 入力は集計済みの統計、引用できなければ言わない、人の承認が必須、上限つき `K/docs/AI_REVIEW_SAFETY.md:17-147`） | `execution/llm/analyst.py` | 止められるが始められない（B7）。既定 OFF。1 日の呼び出し回数と金額の上限を設定で強制。`M/docs/DESIGN_v2.md:454-462` の「LLM も 1 つの因子として測る」に結合し、知識の締め日より後の行だけ根拠に数える | **有料**（T の見積り 1 回 約 0.05 ドル） | `ANTHROPIC_API_KEY`、月の上限額。`owner_inputs/models.json` の締め日 | M | 3 |
| B15 | 二重 AI レビュー（OpenAI と Claude を比べる） | `git show 2c8f4b0^:src/fx_monitor/ai/openai_reviewer.py`、`claude_reviewer.py`、`decision_screen_spec_compare.py` | 削除前はテストあり（未実行。中身は今回読んでいない） | 低〜中 | そのまま移植（B14 が動いてから） | `execution/llm/` | B14 と同じ | **有料**（2 社分） | OpenAI の API キーも要る | M | 4+ |
| B16 | センチメント収集（Reddit、Stocktwits、RSS）と集計、原子的な JSON の保存 | `T/src/sentiment/refresh.py:49`、`collectors/*.py`、`aggregator.py:16-61`、`snapshot.py`、テスト 19 本（偽の HTTP） | テストあり（本物の接続先では未検証） | 低〜中 | そのまま移植（K の形: `as_of` 必須、偽の取得関数でテスト `K/src/kabu/data/source.py:65-91`） | `execution/collectors/` | 既定 OFF。**初日から時刻つきで全部保存**（蓄積が無いと因子として測れない）。エンジンでは HOLD にするだけ | 収集は無料。採点（`scoring.py:70-147`）は **有料** | 採点を使うなら API キー | M | 3 |
| B17 | TradingView の HTML 読み取り、snscrape／nitter | `T/src/sentiment/collectors/` | テストあり（偽の HTTP） | 低 | そのまま移植（ただし個別に既定 OFF。T 自身が「壊れやすい」と記録 `T/docs/DESIGN.md:842-843`。サイトの利用規約に触れる恐れがあり、ON にするかは ownerさんの判断） | `execution/collectors/` | 既定 OFF、失敗しても他を止めない | 無料 | 規約の確認 | S | 4+ |
| B18 | X の公式 API | 同上（`TWITTER_BEARER_TOKEN`） | テストあり（偽の HTTP） | 低 | そのまま移植 | `execution/collectors/` | 既定 OFF | **有料** | ベアラートークン | S | 4+ |
| B19 | ニュース見出し（yfinance） | `T/src/fx/news.py:82-110` | テストあり | 低 | そのまま移植（ただし T 自身が「FX では空が多い」と書く。RSS の方が実用的） | `execution/collectors/headlines.py` | 既定 OFF | 無料 | なし | S | 4+ |
| B20 | 他市場のデータ取得（DXY、VIX、金利。yfinance の日足） | `T/src/fx/macro.py:34-70` | テストあり（未実行） | 中 | そのまま移植（取得は隔離側、研究側は CSV を読むだけ。A8 の材料） | `execution/collectors/macro.py` → `owner_inputs/` に CSV | 取得時刻とハッシュを記録 | 無料（非公式の取得元） | なし | S | 3 |
| B21 | カレンダーの読み込み診断、ハッシュ、鮮度の 5 状態 | `T/src/fx/calendar.py:135-409` | テストあり（`T/tests/test_calendar_freshness.py:70, 107`）。**ただし鮮度はファイルの更新時刻だけで決まる**（`:335, :387, :400-408`） | 中 | そのまま移植 ＋ 修理（5 状態は残す。**fresh の定義を変える**: 更新時刻ではなく、(a) ファイルの中に記録した取得元と取得時刻が期限内、かつ (b) 一番先のイベントが 今 ＋ 7 日 以上。発注は fresh 以外で拒否。研究の実行はどのカレンダーを使ったか記録）。テスト: 「古いイベントだけ ＋ 新しい更新時刻 → fresh にならない」「取得時刻の記録が無い → fresh にならない」 | `execution/calendar_guard.py`。取得は既存の `offline/forex_factory_calendar.py` | 古い／無い／空／読めない／先の予定が無い → 発注しない | 無料 | なし | S | 2 |
| B22 | `calendar-seed`（見本のイベントを書く） | `T/src/fx/calendar.py:412-444` | — | — | 不採用（偽のイベントを書き込む。研究にも発注の関門にも害） | — | — | — | — | — | — |
| B23 | 判断の記録の形（`RuleCheck` の 6 状態、`*_used` のパラメータ監査、約定の前提の申告） | `T/src/fx/decision_trace.py:49-76, 343-354, 637-697, 795-821`、`K/src/kabu/decision_trace.py:154-321` | テストあり | 中 | 考え方を採用（発注の判断 1 回につき、関門ごとに 1 行。データが無い時は SKIPPED と理由） | `execution/trace.py` | — | 無料 | なし | M | 3 |
| B24 | 約定しなかった記録（理由コード） | `K/src/kabu/backtest/engine.py:80-114` | テストあり | 中 | 考え方を採用（M の `sim.py:24, 82-104` の NO_ENTRY の理由と同じ分類にそろえる） | `execution/ledger.py` | — | 無料 | なし | S | 2 |
| B25 | 秘密情報の走査、禁止パスの走査 | `K/scripts/check_secrets.py:55-75`、`K/scripts/check_no_forbidden_paths.py`、`K/.pre-commit-config.yaml` | テストあり | 中 | そのまま移植（鍵やトークンが入り始めるので必要になる）。K の `.pre-commit-config.yaml` も写し、コミット前に同じ走査を走らせる | `scripts/` ＋ CI に手順を追加 ＋ `.pre-commit-config.yaml` | — | 無料 | なし | S | 2 |
| B26 | 業者コードを 1 フォルダに閉じ込めるテスト | `K/tests/invariants/test_vendor_layer_isolation.py:19-80` | テストあり | 高 | そのまま移植（§4.3 の 3） | `tests/execution/test_isolation.py` | — | 無料 | なし | S | 2 |
| B27 | v1 の READY／WATCH／INFO／SUPPRESSED の通知判断、チャートカード、5 分の cron | `git show 2c8f4b0^:src/fx_monitor/notify/notifier.py:30-152`、同コミットの `render/`、`app/` | 削除前はテストあり（未実行） | 中 | そのまま移植（通知判断は B9 に含む。チャートカードは今の `render/` を使い、cron は B4 の巡回と一緒に） | `execution/notify/policy.py`、`execution/app.py` | DRY_RUN 既定。READY は **研究で検証を通った規則がある時だけ**。AI の出力からそのまま READY にしない（lint の 4 本目は残す） | 無料 | なし | M | 3 |
| B28 | Flask のダッシュボード、段階表示、ダブルクリック起動 | `T/src/fx/web/routes.py:44-220`、`T/launch.py:64-137`（`T/tests/test_web.py` は未実行） | テストあり | 低 | 考え方を採用（予想の状態別の一覧と教訓のページの並び、起動の作り）。M は静的 HTML が既にあるので Flask 本体は後回し | `tools/dashboard.py` の出力に 2 ページ追加 | — | 無料 | なし | M | 4+ |
| B29 | T のバックテスト本体 `run_engine_backtest` | `T/src/fx/backtest_engine.py:498-1123` | テストあり | 中 | **比較検証に使う**（主役にはしない。理由: 終値約定・コストなし・窓越えでも損切り価格・あいまいの印なし `:201-215, :786-795`。M の `sim.py:80-118, 194-222` が上）。使い方は §8 の 3 | リポジトリの外（一時フォルダ）で動かし、結果の CSV だけ `research_state/c2/crosscheck/` に置く | ネットワークなし、偽の `anthropic` | 無料 | なし | M | 2 |

### 4.3 CI の lint と README を、どこをどう変えるか（最小の変更）

**原則。** 今の lint は他の全部のフォルダで残す。禁止語を許すのは `src/fx_monitor/execution/` の中だけ。安全錠は 1 つも外さない。既定は全部 dry-run／模擬。T に無かった本物のお金の経路は足さない。

1. **`.github/workflows/safety_lint.yml` の 1 本目**（「Forbid broker / order / live-trading identifiers in src」）。語の一覧は変えず、除外を 1 つ足すだけ:
   - 今: `if grep -rn -E "(…語の一覧…)" src/; then`
   - 変更後: `if grep -rn -E "(…同じ一覧…)" src/ --exclude-dir=execution; then`
   - `--exclude-dir` は名前で効くので、**`execution` という名前のフォルダを `src/fx_monitor/` の直下以外に作らない**ことを手順 2 で検査する。
2. **同じファイルに手順を 3 つ追加**:
   - (a) `src/fx_monitor/execution/` の外のファイルが `fx_monitor.execution` を import していたら失敗。
   - (b) `src/fx_monitor/execution/` の中に `environment="live"`、本番のホスト名（`fxtrade`）があれば失敗。`environment="practice"` が `demo_gateway.py` に無ければ失敗。
   - (c) `execution` という名前のフォルダが `src/fx_monitor/execution` 以外にあれば失敗。
   - **注意**: `M/tests/test_safety_lint_c1.py` はワークフローの `grep -rn -E "…"` を正規表現で拾い、**ちょうど 4 本**であることを確かめている（`assert len(checks) == 4`）。新しい手順は `grep -rn -E` という綴りを使わない（例: `grep -rnE` や Python のスクリプト）か、このテストの本数を同じコミットで直す。前者なら既存テストに触れずに済む。1 本目に足す `--exclude-dir=execution` は、このテストの拾い方（`src` で始まる語だけをフォルダとして数える）を壊さない。
3. **pytest 側**: K の `test_vendor_layer_isolation.py` を写した `tests/execution/test_isolation.py` を足す。内容は、lint の語と業者の SDK の名前（`oandapyV20`、`anthropic`、`requests` など）が `src/fx_monitor/execution/` の中だけにあり、しかもモジュールの先頭ではなく関数の中で import されていること。`M/tests/test_safety_lint_c1.py` の 2 つのテストは `market`／`structure`／`research` だけを見るので、変更は不要。
4. **実行時の見張り `M/src/fx_monitor/live/safety_guard.py:23-44` は変えない。** これは読み込まれたモジュール名を部分一致で調べ、禁止の文字列を含むものがあれば例外にする（テスト `M/tests/live/test_safety_guard.py:20-72` で固定）。そのため:
   - デモ口座の経路は **別のプロセス**で動かす（`python -m fx_monitor.execution.cli`）。`fx_monitor.live` を import しない。外部の `oandapyV20` はモジュール名に禁止の文字列を含むので、同じプロセスに載せると見張りが止める。これは望ましい動作として残す。
   - `execution/` の中の **ファイル名**には禁止の文字列を入れない（`sim_gateway.py`、`demo_gateway.py`、`ledger.py`）。クラス名や関数名（T の `OANDABroker`、`place_order` など）はファイルの中なのでそのままでよい。
5. **通知の lint（2 本目）、汚染キーの lint（3 本目）、AI → READY の近道の lint（4 本目）は変えない。** 通知のコードは `execution/notify/` に置くので 2 本目に当たらない。入口を `tools/` に置くと当たるので、入口は `execution/cli.py` に置く。
6. **`M/README.md`**:
   - 8 行目「コスト $0 想定（…API キー不要）」→「研究と観測の本体は 0 円・API キー不要。`execution/` の一部の機能（Claude API の分析、X の公式 API）だけが有料で、既定は OFF」。
   - 12 行目「観測専用。READY 通知 / 自動売買 / 手動売買連動はすべて永久禁止」→「研究（`market`／`structure`／`research`）と観測（`live`／`corpus`／`tools`）の層は観測専用のまま。隔離した `execution/` に、模擬取引（既定）、dry-run、デモ口座での発注（三重錠の後ろ）、通知、有料の LLM 分析がある。**本物のお金の発注経路は存在しない。**」
   - 14 行目「ブローカー / 取引執行 / 通知ディスパッチコードは CI grep で検知 → 混入時は失敗」→「`execution/` の外への混入は CI が検知して失敗。`execution/` の中は、practice 固定と一方向の依存を CI が検査」。
   - 見出し「安全方針(永久不変)」は、ownerさんが方針を変えた日付（2026-12-22）と変更点を 1 行で残す。
7. **`M/.env.example`** の冒頭の「OBSERVATION-ONLY … no broker … no API key requirement」の段を 6 と同じ文に直し、§1.3 の環境変数の **名前だけ**を、全部コメントアウトした形で足す。
8. **設計書への追記**（既存の文は消さず、追補を足す形）:
   - `M/docs/DESIGN_v2.md:526-538`（§6.1。lint の語をコメントにも書かない）に「`execution/` の中だけは例外」の 1 行。
   - `M/docs/DESIGN_v2.md:486-498`（§5.10「発注機能・自動計算での建玉指示はない」）に「`execution/` の B1 が枚数を計算する。研究側は表示だけのまま」。
   - `M/docs/DESIGN_v2.md:464-484`（§5.9「発注機能は存在しない」）に、証拠の段階と `execution/` の関係: 模擬は段階を問わず可、デモ口座は ownerさんの判断、どちらも段階の条件を満たした証拠にはならない。
   - `M/docs/CYCLE1_PLAN.md:20-31`（§0.2 の 2・3・5: lint の語、ネットワーク、依存の追加の禁止）は第 1 周の 3 パッケージへの決まりで、そのまま残る。第 2 周の計画書に「`execution/` は `requests`・`oandapyV20`・`anthropic` を遅延 import で使ってよい。`pyproject.toml` では任意の追加依存（extras）にする」と書く。
   - `M/docs/DECISIONS.md` に、方針変更の日付と ownerさんの言葉を記録する。
   - `M/docs/DESIGN_v2_addendum.md:53`（表の 24 行目「方針変更は不採用」）、`:51`（22 行目。資金管理は「表示のみ」）、`:1335-1339`（lint の説明）、`:1364`（「方針は変えない。アラート・通知・MT5 連携は実装しない」）。それぞれに日付つきの追補「2026-12-22 に owner が方針を変更。`execution/` の中だけ例外」を足す。
   - `M/docs/SPEC.md:40`（「READY 通知不可 / 売買未使用」を明記、の行）と `M/docs/doctrine_v7.md:228`（「READY 通知は出さない観測専用システム」）。観測の層については正しいままなので文は残し、「`execution/` は別。§（追補）を参照」を足す。
   - `M/src/fx_monitor/live/__init__.py:4`（"no order placement, no broker integration, no notification dispatch"）。`live/` については正しいままなので文は残し、「隔離した例外は `execution/` を参照」の 1 行を足す。lint の語を書かないよう、言い回しに注意する。
   - `M/.claude/commands/royal-road-check.md:8-9`（"your judgement never triggers notifications or trades"）。このコマンドの範囲では正しいままなので文は残し、`execution/` の存在を 1 行で足す。
   - 上の全部に同じ決まり: **既存の文は消さず、日付つきの追補を足す。** 直さずに残すと、リポジトリの中で文書どうしが食い違います。
9. **依存**: `oandapyV20`、`anthropic`、`requests`、`flask` は `pyproject.toml` の extras（例: `[project.optional-dependencies] execution = [...]`）に置く。研究の本体は今まで通り numpy と pydantic だけで動く。

---

## 5. 過去に記録された結果と、それが示すこと・示さないこと

**数字の結果が残っているのは 1 か所だけです**（`T/docs/TRACE_ANALYSIS_WORKFLOW.md:263-320`、PR #10 の時点）。条件: 1 時間足、180 日、yfinance、エンジンのバックテスト、**終値約定、スプレッドと滑りなし、現金全部の枚数**。実行の出力ファイルはリポジトリに無く（`T/data/` は `events.json` だけ、`runs/` は gitignore）、その後イベントのデータと名前の読み替えが変わった（PR #18）ので、同じ数字は再現できません。**取引の回数は、4 票の多数決の後に、リスク関門・パターン・上位足・RR の検査を通り、建玉 1 つの制限をかけた後の数です**（`T/src/fx/decision_engine.py:107-174`、`T/src/fx/backtest_engine.py:939`）。多数決そのものが出た回数は記録されていません。**関門の表の件数は足の本数です**（`T/src/fx/decision_trace_build.py:1964-2030`。4 票の向きと最終の HOLD が違う足の全部に印が付き、各足に、その足の終値で入る最長 48 本の重なり合う仮想取引が当てられる `:1886-1940`。コストなし、損切り優先）。同じシグナルが数本続けば数本に数えられるので、独立した機会の数は表の件数より少なくなります。

| 結果 | 数字 | 出典 | 示すこと | 示さないこと |
|---|---|---|---|---|
| USDJPY | 19 回、勝率 26.3%、PF 0.58、−1.59% | `:315` | この設定は USDJPY でコスト抜きでも負けた | 手法が悪いとも言えない（n = 19） |
| EURUSD | 11 回、勝率 45.5%、PF 1.38、+0.55% | `:316` | **以前の EUR/USD の数字はこれだけ** | 何も主張できない（n = 11、コスト抜き） |
| GBPUSD | 23 回、勝率 60.9%、PF 2.37、+2.90% | `:317` | — | 文書自身が「GBPUSD に合わせ過ぎの疑い」（`:319`） |
| 上位足の関門（3 通貨の合計） | 上昇の上位足に逆らう売りを止めた **足 16 本**のうち 15 本が勝ちだった（合計 +4.86%）。下降に逆らう買いは 18 本のうち 10 本が勝ち（+2.12%）。連続する足を含むので独立した機会はもっと少ない。各足に重なり合う仮想取引を当てた結果 | `:266-281` | 「上位足に逆らうな」は公理ではなく、測るべき仮説 | 関門が有害だとは言えない（足で 16〜18 本、独立な機会はそれ未満。作者も規則を変えなかった）。M の第 1 周も H6（上位足そろい）は不支持 |
| ネックライン未抜けの関門 | ダブルトップ: 止めた **足 8 本**のうち 7 本は負けだった（−1.73%、関門が効いた）。ダブルボトム: 4 本で 2 対 2（+0.17%）。同じく足の本数で、独立した機会はもっと少ない | `:281-293` | 終値でのネックライン抜け待ちが、今ある中で一番ましな手がかりのある王道の要素 | 足で 8 本（独立な機会は数個かもしれない）。コスト抜き。1 時間足の話で 5 分足の話ではない。「裏付け」と呼べる件数ではない |
| イベントの関門 | 798 本に触れたが、判断を変えたのは **足 13 本**だけ（勝ちを逃した 8、損を防いだ 5、+1.77%）。同じく足の本数 | `:295-309` | イベント窓はほとんど判断を変えていなかった | イベントを避けるのが損だとは言えない。しかも通貨で絞っていないので、他通貨のイベントが混ざっている |
| 一番多い HOLD の理由 | 数字の記録は無い。文書は「普通は『指標が HOLD』が一番多い」と書くだけ（`:129-130`）。同じ場所の JSON（`:121-126`）は欄の説明用の見本で、結果ではない | `:121-130` | 定性的に、4 票の多数決はめったに出ない | 何本中何本か、は分からない |
| 文書中の JSON（買い 28 勝 30 敗、売り 26 勝 34 敗） | — | `:190-196` | — | **結果ではない**。出力の欄の説明に置かれた見本で、上の 53 回の表と合わない |
| 文献の基準プロファイル `literature_baseline_v1` | RSI 14／70／30、MACD 12/26/9、BB 20／2.0、ATR 14 で損切り 1.5・利確 3.0、リスク 1%、最長 48 本 | `T/src/fx/parameter_defaults.py:18-19, 35-36, 94-104` | 出発点。自分で「最適化した戦略ではない」と書く | 成績の数字は無い。当時の既定との違いは損切りの倍率（1.5 対 2.0）だけ（HEAD のコミット文） |
| T の開始条件 | PF > 1.3、最大 DD < 20%、6 か月以上 | `T/README.md:174` ほか | ownerさんが自分に課した基準 | 満たした記録は無い |
| LLM の費用 | 1 回 約 0.05 ドル、月 5〜30 ドル | `T/docs/DESIGN.md:845`、`T/docs/USER_GUIDE.md:307` | 作者の見積り | 実際の請求額ではない |
| 「PR #19 の検証」から出た仮説 R1〜R11 | **数字は無い**。仮説の文だけがコードに残っている: VIX 25 以上は弱い、NY 時間は弱い、SMA200 の上 × 売りは効く、SMA200 付近 × 買いは弱い、類似度 0.85 以上は弱い（「最も強い候補」）、波形の自信が高いと弱い、波形の一致に有利さは見つからず、ほか | `T/src/fx/decision_trace_r_candidates.py:174-347` | 次に測るべき向きつきの仮説の一覧（A32） | 件数も勝率も分からないので、何の根拠にもならない。1 時間足・コスト抜きのエンジンから出たもの |
| 波形の類似検索 | 判断の入力として測った結果は **無い**（バックテストでは `decide_action` に渡されない: `T/src/fx/backtest_engine.py:516-519`。HEAD のコミット文も、実行時につながっていない部分に波形を挙げる） | 同左 | T の後の検証は「似ているほど弱い」向きを示唆した（R3／R4／R7） | 効くとも効かないとも言えない |
| K | 結果なし。規則なし | `K/src/kabu/decision_trace_build.py:177-194` | — | K は「何が勝つか」を何も教えない |
| M の初期（`022cce0`） | AI が書いたコーパス 6 件中 5 件が、決定的な線・チャネル検出を足した後の検査（F15／F16）に落ちた | `M/docs/SPEC.md`（F14〜F16） | AI の線引きは、コードが得意な網羅で負ける | 取引の成績ではない |
| M の第 1 周 | H1〜H6 不支持、H7 測定不能、候補なし | `M/docs/research/report_c1.md` §0 | 12 週・仮定のスプレッドでは、どのトリガもランダムより良いと言えなかった | 「王道は効かない」とは言えない（期間が短く、価格の刻みが粗い） |

**記録が存在しないもの**: 模擬取引の実績、OANDA デモの注文、センチメントや LLM が精度に効いたかどうか、予想の CORRECT／WRONG の割合、パラメータの総当たりの結果、PR #19 の検証の数字、4 票の多数決そのものが出た回数。

**まとめ。** 過去の数字は「何が勝つか」を 1 つも示していません。使えるのは、(1) 測るべき仮説の一覧（ネックライン抜け待ちは弱い手がかりあり、上位足の関門とイベント窓は疑わしい、波形の類似は逆向きの疑い、R1〜R11）、(2) 件数が足りない時の言い方の決まり（n < 10 は弱い手がかり、10〜29 は強い疑い、30 以上で初めて変更を検討、複数通貨で同じ向き、1 件の外れ値に引っ張られていないこと: `T/docs/TRACE_ANALYSIS_WORKFLOW.md:233-258, 330-368`）の 2 つです。

---

## 6. 教訓と、M での防ぎ方

| # | 過去の失敗・教訓 | 根拠 | M での防ぎ方（既にある／足す） |
|---|---|---|---|
| L1 | カレンダー・センチメント・スプレッド・RR が、AI への文に貼っただけで判断に効いていなかった | `T/docs/AUDIT.md:5-36` | **足す**: 移植する部品ごとに「これが無いと結果が変わる」ことを示すテスト（関門なら HOLD になる、因子なら列に値が入る）。既にある: 研究側は因子が全部、表の列になる（`M/docs/DESIGN_v2.md:296-310`） |
| L2 | 関門の関数はあるのに、誰も値を渡していない（1 日の損失、連敗、規則の年齢）。建玉は閉じられない | `T/src/fx/storage.py:325`、`T/src/fx/cli.py:998-1001`、`T/docs/DESIGN.md:878-880` | **足す**: B4 の台帳。端から端までのテスト「模擬で 3 連敗させる → 4 回目は HOLD」「1 日の損失上限を超える → HOLD」 |
| L3 | 過去の結果は全部コスト抜き、終値約定、現金全部の枚数 | `T/src/fx/backtest_engine.py:201-215, 948-951` | 既にある: 次の足の始値、スプレッド、滑り、×2 の負荷（`M/src/fx_monitor/research/sim.py:80-118`、`costs.py:19-31`）。**足す**: 模擬ブローカーにも同じコスト（B3） |
| L4 | 4 票の多数決 ＋ 関門の連鎖を通った取引は件数が少なすぎ、通貨で結果が逆。多数決だけの回数は記録なし | `T/src/fx/indicators.py:155-181`、`T/docs/TRACE_ANALYSIS_WORKFLOW.md:313-319` | **足す**: A1 を基準トリガとして測るだけにする（採用候補にしない）。関門なしの `LEGACY_VOTE` は T の 11〜23 回とは件数が違って当然なので、件数の比較はしない。既にある: MIN_CELL 30、BH-FDR、検証期間（`research/stats.py:11-208`、`splits.py`） |
| L5 | 上位足の関門・イベント窓は、絶対の規則にすると勝ちを逃すかもしれない | `T/docs/TRACE_ANALYSIS_WORKFLOW.md:266-309` | 既にある: 研究では行を消さず、関門は列（`M/docs/DESIGN_v2.md:71-79, 311-338`）。**足す**: A11 の「防いだ／逃した」表。T の件数は足の本数（重なり合う仮想取引）だったので、M ではエピソード単位で数え、行数と両方を出す |
| L6 | 形の検出のテストが無かった（docstring は「ある」と書いていた） | `T/src/fx/patterns.py:13`、`T/tests/test_decision_engine.py:78, 99` | **足す**: A2〜A4 には合成データでの形のテスト（`tests/helpers/synth.py` を使う）と A20 の先読みテストを必須にする |
| L7 | 配線されていないつまみ。`StrategyConfig.swing` の 4 つ（`lookback`、`min_prominence_atr`、`triple_top_tolerance_atr`、`neckline_break_atr`）は検出の関数に渡されていない（`T/src` に `.swing.` の参照が無い）。`detect_swings` は自分の引数の既定値 0.3 を使い（`T/src/fx/patterns.py:98, :136`）、0.8 は直書き（`:259`）、`neckline_break_atr` に対応する処理は存在しない（`:302` に抜けの余裕は無い）。`WaveformConfig.min_confidence` が LLM の下限に流用 | `T/src/fx/strategy_config.py:24-28`、`T/src/fx/cli.py:505-507` | **足す**: 「`research/params.py` の定数は全部、どこかで参照されている」ことのテスト。A19 のマニフェストに実際に使った値を書く |
| L8 | RR の下限 1.5 は、損切りと利確が ATR の定数倍なので常に同じ値で、何も弾かない | `T/src/fx/cli.py:441-449`、`T/src/fx/decision_engine.py:169`、`T/src/fx/risk.py:140` | 既にある: 損切りは構造から（`Trigger.stop`）、出口は 19 種を事前登録（`research/exits.py:38-58`）。**足す**: B1 に構造の損切りを渡す |
| L9 | ネックライン抜けが「一度でも抜けたら真のまま」 | `T/src/fx/patterns.py:298-304, 354, 381` | **足す**: A2 は「N 本以内の最初の終値抜け」と定義し、戻った場合の状態も列にする |
| L10 | トリプルトップが先に試され、ゆるく並んだ高値 3 つがダブルトップの読みを奪う | `T/src/fx/patterns.py:258-269, 356-369` | **足す**: A2 と A3 は別々の因子として両方記録する（どちらかに決めない） |
| L11 | 売り側だけの RSI ダイバージェンス | `T/src/fx/patterns.py:308-316` | **足す**: A4 は両方向。鏡写しのテスト（上下を反転したデータで結果も反転） |
| L12 | バックテストとライブでイベントの絞り方が違う | `T/src/fx/backtest_engine.py:270-280`、`T/src/fx/calendar.py:254` | **足す**: イベントの判定は `market/events.py` の 1 つの関数を、研究と `execution/` の両方が呼ぶ。そのことのテスト |
| L13 | 予想の記録が有料の LLM が走った時だけ。週次レビューは損益の無い行を LLM に読ませるだけ | `T/src/fx/cli.py:557, 1763-1771` | **足す**: B12 は LLM なしで動く。週次の数字は B4 の台帳から機械的に集計し、LLM は文章だけ |
| L14 | `import anthropic` がモジュールの先頭にあり、規則エンジンまで読み込めなくなる | `T/src/fx/decision_engine.py:46`、`T/src/fx/analyst.py:17` | **足す**: B26 のテスト（SDK は関数の中でだけ import）。研究の本体は今まで通り依存なし |
| L15 | センチメントの蓄積が無く、バックテストできなかった | `T/src/fx/backtest_engine.py:214` | **足す**: B16 は初日から時刻つきで保存。因子にするのは蓄積ができてから |
| L16 | カレンダーの自動取得が無く、偽の見本を書くコマンドがあった | `T/src/fx/calendar.py:412-443`、`T/docs/DESIGN.md:841` | 既にある: `offline/forex_factory_calendar.py`。**足す**: B21 の鮮度検査。**T の鮮度はファイルの更新時刻だけを見ていた**ので、「先の予定が入っているか」と「ファイルの中の取得時刻」で判定し直す。B22 は入れない |
| L17 | イベントを整える前に形の研究をすると、作り直しになる | `K/docs/ROADMAP.md:58`、`M/docs/research/report_c1.md`（H7 測定不能） | **足す**: 第 2 周の最初の仕事をカレンダーにする（§8 の 1） |
| L18 | 1 つの期間だけで良く見える結果を見抜けない | `K/docs/ATTRIBUTION.md:43-55`、`M/src/fx_monitor/research/analysis.py:83-86`（`week_id` はブートストラップの塊にしか使っていない） | **足す**: A18 |
| L19 | 実行の記録に版が無い | `M/src/fx_monitor/research/table.py:248-262`（`M/docs/DESIGN_v2.md:364, 1319` は要求済み） | **足す**: A19 |
| L20 | AI に線を引かせると、多数回触れた線を見落とす | `M/docs/SPEC.md` F14〜F16、コミット `022cce0` | 既にある: 構造の検出はコード（`live/structure_detector.py`、`structure/`）。LLM は因子の 1 つとして測る（`M/docs/DESIGN_v2.md:454-462`） |
| L21 | 文書がコードより 10 PR 遅れていた。README が「実発注は未実装」のまま | `T/README.md:3`、`T/docs/TRACE_ANALYSIS_WORKFLOW.md:23` | **足す**: §4.3 の README と設計書の変更を、コードと同じコミットで行う |
| L22 | 遅いテストは実行されなくなる（T の全体は 25 分で終わらず） | §1.4 | **足す**: A9 の DTW はテストでは小さい窓だけ。既にある: M のテストは全体で短時間 |
| L23 | 紛らわしい名前（`OANDA_ALLOW_LIVE_ORDERS`、`"mode": "live"`）が本物のお金のスイッチに読める | `T/src/fx/oanda.py:70-74`、`T/src/fx/cli.py:838-839` | **足す**: 移植時は錠の意味を変えずに、説明と表示を「デモ」と書く。環境変数の名前を変えるかどうかは ownerさんに聞く（変える場合も錠は 3 つのまま） |
| L24 | デモ口座の通信は一度も動かされていない | `T/src/fx/oanda.py:57-61`、`T/docs/DESIGN.md:879-880` | **足す**: B8 は、偽のクライアントでのテスト → ownerさんの立ち会いで 1 回ずつ → 模擬の台帳との突き合わせ、の順 |
| L25 | K の欠点（終値だけの MFE/MAE、追記と書いて上書き、件数の混在） | §2.4 | 写さない。A18 と A23 に修正を明記した |
| L26 | 波形の類似検索は、作った後の検証で「似ているほど・自信が高いほど弱い」「一致しても有利でない」という手がかりが出た。しかもバックテストでは判断に使われておらず、測った結果が無い | `T/src/fx/decision_trace_r_candidates.py:200, :215, :276`、`T/src/fx/backtest_engine.py:516-519` | **足す**: A9 は測るだけの因子として入れ、R3／R4／R7 を T の向きのまま事前登録する。拒否権にも加点にもしない。第 3 周の順番を下げた |
| L27 | 枚数計算に通貨の換算も上限も無く、資金は CLI の引数、価格は yfinance の終値。円口座では桁が 2 つ狂う | `T/src/fx/risk.py:86-103`、`T/src/fx/cli.py:763-765, :2062`、`T/src/fx/oanda.py:166` | **足す**: B1 の修理（換算、残高は台帳から、上限枚数）と、円口座のテスト。通るまで B8 を作らない |
| L28 | 関門の効果を足の本数で数え、独立した機会の数に見えていた | `T/src/fx/decision_trace_build.py:1886-2030` | **足す**: A11 はエピソード単位。報告は「行数／エピソード数」を並べる |
| L29 | スプレッドの上限が価格の % で、EUR/USD では約 5.8 pips。何も止めない | `T/src/fx/risk_gate.py:217-225`、`T/docs/DESIGN.md:840` | **足す**: B2 は pips の上限（`research/costs.py` 由来）と `require_spread=True`。「2 pips で止まる」テスト |
| L30 | M 自身が持つテスト済みの検出器を見ずに、T のテストなしの検出器を移植しようとした（この文書の初版の誤り） | `M/src/fx_monitor/live/structure_detector.py:89-468`、`M/tests/live/test_structure_detector.py` | **足す**: 移植の前に M の中を必ず検索する。A2・A36 は M の検出器を使う |

---

## 7. どちらが優れているか（遠慮なしに）

### 過去のアプリの方が優れている所

1. **「この関門は損を防いだのか、勝ちを逃したのか」を数える仕組み**（T）。M には因子ごとのこの表が無い。
2. **端から端まで動く形**（T）。判断 → リスク計画 → 模擬／デモ口座 → 約定の監査 → 通知 → 予想の採点 → 反省、という 1 本の線がある（穴はあるが）。M の第 1 周は研究の表を作るだけで、ownerさんが毎日使う物がまだ無い。
3. **枚数計算と口座単位の関門**（T）。M は説明文だけ（`M/docs/DESIGN_v2.md:486-496`）。
4. **他市場と長期の文脈**（T）。M は日足の SMA75 の側と傾きだけ（`M/src/fx_monitor/research/factor_registry.py:56-61`）。
5. **似た形の検索の道具がある**（T。テストあり）。M の研究側には無い。ただし「ある」だけで、効くことは示されていません。T 自身の後の検証は逆向きの手がかりを残しています（L26）。
6. **ネックライン抜けの状態、トリプルトップ、RSI ダイバージェンス**（T）。M の研究の因子に入っていない。ダブルトップ／ボトム、三尊、三角、チャネル、トレンドラインの検出器は M の `live/` に既にあり（テスト 20 本）、**研究の因子としてつながっていないだけ**です。T には三尊の検出器がありません。
7. **反証できる予想の形と採点**（T）。
8. **成績の偏りの警告、出どころを読む側で強制、版の決まり、AI レビューの決まり**（K）。M には無い、または設計書に書いただけ。
9. **ownerさんの王道の手順が、そのまま文書と規則になっていた**（M の消した v1 と T の PR #22／#23）。今の研究のトリガは汎用で、ownerさんの 17 段階と 1 対 1 に対応していない。
10. **根拠の強さを付けたパラメータ台帳**（T）。M の定数には「文献の標準か、ただの初期値か」の印が無い。
11. **後の検証から出た仮説を、コードに固定して残していた**（T の R1〜R11）。数字は残っていないが、次に何を測るかの一覧として使えます。
12. **ownerさんの記録や外部のシグナルと突き合わせる道具**（T）。M には無い。

### 第 1 周（M）の方が優れている所

1. **約定とコスト**。次の足の始値、時間帯別のスプレッド、滑り、同じ足のあいまいの印、窓越え、週末（`research/sim.py`、`costs.py`）。T はコストなし・終値約定。
2. **統計**。Wilson の区間、ブロック・ブートストラップ、BH-FDR、プラセボとランダムの基準、発見／検証の分割。T は点の数字と「n ≥ 30」の目安、K は文書だけ。
3. **構造の検出**。階層 ATR ジグザグ、複数スケールのピボット、10 系統の水準。T はフラクタル 1 種。トレンドライン／チャネルの検出は `live/structure_detector.py` にあるが、**研究の表にはまだ入っていない**（研究側にあるのは ownerさんの手描きの線 `research/owner_line.py` だけ）。つなぐのは第 2 周の仕事です（A36）。
4. **出口**。事前登録の 19 種。T は ATR の 2／3 倍の 1 種。
5. **時間足**。5 分足が主役。T は 1 時間足で、5 分足の深い履歴を持てなかった。
6. **行を消さない設計**。T は関門で HOLD にして、後から影の結果で補っていた。
7. **形の検出のテスト**。M の `live/structure_detector.py` には 20 本のテストがある。T はパターンの形のテストが無い。

### どちらも足りない所

- **円口座での枚数計算**。T は換算なし、M は計算そのものが無い。
- **先の予定まで入ったカレンダー**。T の鮮度検査は更新時刻だけ、M の第 1 周は H7 が測定不能。
- **5 分足で意味のあるスプレッドの上限**。T は約 5.8 pips、M は発注側が無い。

### 正直な結論

M の第 1 周は「測り方」では T と K の両方を上回っていますが、**何を測るか**と**測った後にどう使うか**では、ownerさんが以前に作った物を半分も使っていませんでした。T の関門や形は、M の測り方で測り直す価値があります。逆に T の数字は、M の測り方の水準では 1 つも根拠になりません。

---

## 8. 第 2 周への提案（優先順）

順番の理由: K の教訓（イベントが先）、第 1 周の H7 が測定不能だったこと、ownerさんの「取り込め」の指示、の 3 つです。各項目は「ファイル／関数／テスト」まで書きます。

1. **カレンダーを使える状態にする**（L16、L17、B21）。
   - `market/events.py` に T の名前の読み替え表（`T/src/fx/risk_gate.py:115-154`）を追加: 関数 `classify_event_title(title) -> kind`。
   - `T/data/events.json` の 40 件と `owner_inputs/history_events.csv` を突き合わせる道具（出力は差分の表だけ。取り込むかは ownerさん）。第 1 周で足りなかった「出典と対象期間の申告」を `owner_inputs/history_events_README.md` の形式で埋める。
   - `execution/calendar_guard.py`: `calendar_freshness()`（`T/src/fx/calendar.py:305-409` の 5 状態を移植し、**fresh の定義を直す**: ファイルの更新時刻ではなく、ファイルの中の取得元・取得時刻と、「一番先のイベントが 今 ＋ 7 日 以上」で判定）。
   - テスト: `tests/market/test_event_aliases.py`（"Non-Farm Payrolls"、"BoE Rate Decision" が正しい種類になる）、`tests/execution/test_calendar_guard.py`（5 状態、「古いイベントだけ ＋ 新しい更新時刻 → fresh にならない」「取得時刻の記録なし → fresh にならない」）。

2. **記録の土台**（A19、A22、A24、A21、A20、A35、B25、B26）。全部 S。
   - `research/table.py` のマニフェストに `run_id`、`git_sha`、`schema_version`、`analytics_version`、`params_hash`。`research/analysis.py` の読み込みで無ければ例外。同じ実行 ID の出力があれば上書きせずに止まる（A35）。
   - `research/report.py:14` の禁止語を広げる。
   - テスト: `tests/research/test_manifest_required.py`、`tests/research/test_import_separation.py`、`tests/research/test_params_all_used.py`（L7）、`tests/execution/test_isolation.py`、K の不変条件を M の `sim.py` に対して書いた `tests/research/test_sim_contract.py`（スプレッドと滑りが必ず引かれる、判断と同じ足の終値では約定しない。K の `test_fee_and_slippage_applied`／`test_same_close_fill_forbidden` に対応）。
   - `scripts/check_secrets.py` と `.pre-commit-config.yaml` を移植し、CI に手順を追加。

3. **T のエンジンを、M のシミュレータの独立した照合役にする**（B29、A33、A2 の照合）。**実現できるかは未確認で、次の形なら可能と見込んでいます。**
   - 同じ入力: `yf_eurusd_h1_730d_20261222.csv`（第 1 周の入力。まず数百本に切って試す。T のエンジンは足ごとに窓を計算し直すので遅い）。
   - T 側: リポジトリの外の一時フォルダで、偽の `anthropic` を置き、`run_engine_backtest`（`T/src/fx/backtest_engine.py:498`）を、イベントなし・LLM なし・波形なしで実行。取引の一覧（入った足、向き、損切り、利確、出た足、出た理由）を CSV に出す。
   - M 側: A1 の `LEGACY_VOTE` トリガ ＋ 損切り 2×ATR・利確 3×ATR・最長 48 本の出口 ＋ コストの札 `zero`（`research/costs.py:31`）で `sim.py` を実行。
   - 比べ方: 既知の違いは「T は同じ足の終値で入る、M は次の足の始値で入る」「T は窓越えでも損切り価格、M は始値」「T の関門（上位足・ネックライン）で止まった分」。この 3 つで説明できない食い違いを 1 件ずつ調べる。入った足・向き・出た理由が一致する割合を報告する。
   - 2 つ目の照合相手: T の足ごとの時系列表 `build_timeline`（`T/src/fx/market_timeline.py:221`）と M の研究の表を、同じ足について列ごとに比べる（RSI、MACD、BB、ATR の値、上位足の方向、イベントの印）。T の指標（pandas）と M の指標（numpy）の検算になる。
   - 3 つ目: 同じ合成ピボットに T の `detect_double_top`（`T/src/fx/patterns.py:223`）と M の `detect_double_top`（`M/src/fx_monitor/live/structure_detector.py:283`）をかけ、食い違いを一覧にする。
   - 置き場所: 道具は `scripts/crosscheck_legacy.py`（`src/` の外。T を import するので lint と依存の決まりの外に置く）、結果は `research_state/c2/crosscheck/`。
   - **照合の限界**: 両方が同じ間違いをしていれば見つかりません。食い違いが無いことは正しさの証明ではありません。

4. **以前の手法と、既にある検出器を、今の測り方で測る**（A1、A2、A3、A4、A5、A7、A28、A12、A31、A32、A36）。
   - **先に事前登録**（`research_state/c2/prereg/`。結果を見る前に全部）:
     - 「ネックライン終値抜けを待つと、待たない時より良い」（T の足 8 本の手がかりを、5 分足・コスト込みで測り直す）。
     - R1〜R11 を T が書いた向きのまま（`T/src/fx/decision_trace_r_candidates.py:174-347`）。第 2 周で測るのは R6（NY 時間は弱い）、R8（損切りと利確で保有時間が違う）、R9（SMA200 の上 × 売りは効く）、R10（SMA200 付近 × 買いは弱い）。R1・R2・R5（VIX、DXY）と R3・R4・R7・R11（波形）は登録だけして、データと道具が入る第 3 周に測る。
     - 区切りの値は T のもの（`T/src/fx/decision_trace_stats.py:102-328`）を使い、文書に固定する（A22、A31）。
   - `research/triggers.py`: 種類 `LEGACY_VOTE` を追加（`KINDS` に追記）。関門なしの多数決なので、T の「180 日で 11〜23 回」とは件数が違います。
   - 新規 `research/pattern_factors.py`: M の `live/structure_detector.py` の `detect_double_top`／`detect_double_bottom`／`detect_head_and_shoulders`／`detect_triangle`／`detect_channels`／`enumerate_trendlines` を呼び、足ごとの因子にする。入力は `structure/waves.py` の確定ピボット。逆三尊は鏡写しで足す。
   - 新規 `structure/patterns.py`: `neckline_break_state()`（T の規則 `T/src/fx/patterns.py:287-305` を「N 本以内の最初の終値抜け」に直したもの）、`triple_top_asof()`、`triple_bottom_asof()`（T の条件だけを取り、テストつきで書き直す）。
   - `research/factor_registry.py`: `pat_dtop_neck_break`、`pat_dbot_neck_break`、`pat_neck_dist_atr`、`pat_hs`、`pat_ihs`、`pat_triangle`、`ch_inside`、`tl_near`、`pat_triple_top`、`pat_triple_bot`、`rsi_div`、`macd_fade`、`sma50_200_state`、`close_vs_sma200d_pct`、`ret_7d`、`ret_30d`、王道 P0 の段（終値抜け／リテスト／確認足／構造の損切り）、イベント窓の別定義 2 束。
   - テスト: `tests/research/test_pattern_factors.py`（合成の M 字・W 字・三尊・三角で検出する／しない、鏡写し、**未来の足を足しても過去の値が変わらない**）、`tests/structure/test_patterns.py`（トリプルトップ、ネックライン抜けの状態）、`tests/research/test_legacy_vote.py`（T のテスト `T/tests/test_indicators.py` と同じ入力で同じ票になる）。

5. **防いだ／逃した の表と、偏りの警告**（A11、A18、A31）。
   - 新規 `research/attribution.py`: `by_axis(rows, axis)`、`concentration_warnings(rows)`（K の移植）。軸は `week_id`、`day_id`、時間帯、トリガ種類、時間足、水準の系統。
   - `research/analysis.py`: 因子ごとに「因子が不成立の行」を PROTECTED（負けだった）／COST_OPPORTUNITY（勝ちだった）に分けて数える `gate_effect_table()`。**数える単位はエピソード**（同じトリガ種類・同じ向き・同じ水準で続いた行は 1 つ）。行数とエピソード数の両方を出す。T は足の本数で数えていたので、同じ間違いをしない（L28）。
   - `research/report.py`: 警告を報告の先頭に。件数の言い方は T の決まり（n < 10、10〜29、30 以上）を、エピソード数に当てる。
   - テスト: `tests/research/test_attribution.py`（1 週に 60% 集めたデータで警告が出る）、`tests/research/test_gate_effect.py`（同じシグナルが 5 行続くデータで、エピソード数が 1 になる）。

6. **`execution/` の骨組みを、模擬だけで動かす**（B1、B2、B3、B4、B5、B6、B21、B24）。ownerさんの「1 か月の模擬取引」の条件を初めて実行できる形にします。
   - §4.3 の 1〜8（lint、README、`.env.example`、設計書・追補・SPEC・doctrine・`live/__init__.py`・コマンド文書への追記）を同じコミットで。
   - ファイル: `execution/__init__.py`、`risk.py`、`risk_gate.py`、`sim_gateway.py`、`ledger.py`、`mark_loop.py`、`fills.py`、`calendar_guard.py`、`cli.py`。
   - **枚数計算の修理**（B1、L27）: 口座の通貨から価格の通貨への換算、資金は台帳の残高から、上限枚数、想定元本の上限。テスト: 円口座 × EURUSD、円口座 × USDJPY、ドル口座 × EURUSD で、損切り時の損失が口座通貨で残高の指定 % になる。上限を超える枚数は拒否される。
   - **スプレッド上限の修理**（B2、L29）: pips の上限。テスト: EUR/USD で 2 pips は止まる、気配が無い時は止まる。
   - 入口: `python -m fx_monitor.execution.cli plan|paper|mark|report`。既定は dry-run。`report` は ownerさんの開始条件（PF、最大 DD、模擬の日数）のチェック表を台帳から計算して表示する。
   - テスト: T の `tests/test_risk.py`、`tests/test_broker.py:23-84`、`tests/test_execution_fill.py`、`tests/test_spread_enforcement.py` を移植。新規に L2 の端から端までのテスト、「コマンドを 2 回に分けても建玉が残っている」テスト、「台帳の連鎖のハッシュが壊れたら検出する」テスト。
   - この周では **ネットワークに触れるコードを 1 行も入れない**。

7. **予想の記録と採点、ownerさんの記録との突き合わせ**（B12、A34）。
   - 新規 `corpus/prediction_score.py`: `evaluate_prediction()`（`T/src/fx/prediction.py:51` の移植）。ownerさんの手入力（`owner_inputs/owner_log.csv`、`M/docs/DESIGN_v2.md:472`）にも同じ採点を適用。
   - 新規 `research/owner_log_compare.py`: T の `compare_signals`／`aggregate_comparisons`（`T/src/fx/external/comparison.py:193, 237`）の移植。ownerさんの売買記録と研究のトリガが、同じ時刻・同じ向きだった割合と、entry／stop／target の差を出す。
   - テスト: `T/tests/test_prediction.py` の 10 本と `T/tests/test_external_comparison.py` の 9 本を移植。

8. **第 3 周に回すもの**（順番）: デモ口座（B8。**前提: 6 の枚数計算・スプレッド・カレンダーの修理とテストが通っていること、上限枚数が決まっていること、開始条件のチェック表を見た上で ownerさんが「守る／外す」を選んだこと**。ownerさんの口座と立ち会いが要る）→ 通知（B9、B10、B27）→ LLM 分析（B14。鍵と上限額が要る）→ 決定の連鎖（B7）→ 他市場の因子（A8、B20。ここで R1・R2・R5 を測る）→ イベント前後の調査（A13）→ 波形の類似検索（A9。測るだけの因子。ここで R3・R4・R7・R11 を測る）→ 収集（B16）→ T の PR #22／#23 の取得と突き合わせ（A29）。

9. **ownerさんへのお願い（第 2 周の間に）**:
   - T の PR #22／#23 のブランチを取得できるようにする（王道ペイロードの生成コード）。
   - T の元の指示書（§1-§19）と、「PR #19 の検証」の出力（R1〜R11 の元の数字）があれば `docs/` に置く。
   - 口座の通貨（円か）、想定残高、1 回の注文の上限枚数を決める。
   - 以前ご自分で決めた開始条件（PF > 1.3、最大 DD < 20%、1 か月以上の模擬取引）を、デモ口座の前に守るか外すかを決める。
   - デモ口座・LINE／Discord・API キーのうち、どれを使うかを決める（§0 の表）。使わないものは既定の OFF のまま残ります。
   - 環境変数の名前 `OANDA_ALLOW_LIVE_ORDERS` をそのまま使うか、「デモ」と分かる名前に変えるか（L23）。

10. **やらないこと（第 2 周）**: 本物のお金の経路を作る、lint の語の一覧を減らす、`safety_guard` を緩める、T の約定の計算を主役にする、結果を見てから因子や閾値を足す、T のテストなしの形の検出を移植する（M の検出器を使う）、波形の類似度を測る前に拒否権や加点に使う、足の本数を独立した件数として報告する、枚数計算の修理の前にデモ口座の経路を作る。

---

## 付記: この文書で確かめていないこと

- T と K のコードは、読み手が読んだ範囲と実行したテスト（§1.4、§2.4）だけが根拠です。T の `test_notify.py`、`test_web.py`、波形パイプラインの最後の数本、上位足・長期・他市場・イベント前後・安定度のテストは実行されていません。
- 削除前の v1（`2c8f4b0^`）のコードは、3 つのファイルの存在を見ただけで、テストは実行していません。二重 AI レビューとチャートカードの中身は読んでいません。
- OANDA、LINE、Discord、Anthropic、各収集先への接続は 1 回も行っていません。OANDA の日本法人でデモ口座の API が使えるか、各サイトの利用規約、API の料金は、ownerさんの確認が必要です。
- §8 の 3（照合）が実際に動くかは、やってみるまで分かりません。
- 工数は見積りです。
- 改訂で足した T のモジュール（`decision_trace_stats.py`、`decision_trace_r_candidates.py`、`market_timeline.py`、`external/`、`decision_trace_io.py`、`test_spread_enforcement.py`）は、場所と行番号を確かめ、テストの本数を数えただけです。テストは実行していません。
- M の `live/structure_detector.py` が、確定前のピボットを使わない（先読みしない）かどうかは確かめていません。A36 の先読みテストで確かめます。逆三尊とトリプルトップの検出器は M に無いことを grep で確かめました。
- §1.3 の枚数の例（約 150%）は、1 ドル 150 円と置いた計算です。
