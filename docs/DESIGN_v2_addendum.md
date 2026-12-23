# DESIGN v2 追補（addendum）— RESEARCH_v1 §6 の 27 項目を設計に反映する

> **設計のみ・未実装。** この文書に書かれた機能は 1 行も実装されていません。動作確認もしていません。
> **この文書で確認済みと言えることはありません。** 数値の既定値は **[提案]** か、RESEARCH_v1 の暫定値（7 日分・1.37 pips 刻みの M5 だけで測ったもの）です。
> **位置づけ**: `docs/DESIGN_v2.md`（以下「設計」）に対する拘束力のある追補です。設計と食い違う箇所は、この追補に「設計を上書きする」と明記した箇所だけ追補が優先し、それ以外は設計が優先します。
> **追加のみ**: 既存の条件・既存コード・既存テスト・設計が定めた生成器や因子は、1 つも削除・置換しません。この追補が足すものはすべて「追加の生成器」「追加の列」「追加の表」です。`docs/SPEC.md` は編集しません。
> 参照: `docs/RESEARCH_v1.md`（以下「研究」）。研究 §4 の参照実装は `docs/research_assets/wave_study/algos.py` に実在します（`zigzag`、`hierarchical`、`wilder_atr`）。

作成日: 2026-12-22 ／ 実装担当: 別のモデル（フェーズごとに機械的に作業する前提）
改訂: 2026-12-22 第 2 版（設計レビューの指摘 39 件を本文に反映。対応の一覧は §6。この改訂も机上の修正で、コードは 1 行も実行していません）

---

## 0. 読み方と用語

- 「設計 §x」= `DESIGN_v2.md` の節。「研究 §x」= `RESEARCH_v1.md` の節。「項目 n」= 研究 §6 の番号。
- **フラクタル・ピボット** = 設計 §8.1.1 の `structure/pivots.py`（左右 N 本の局所極値。既存 `live/pivots_v2.py` と同じ規則の as-of 版）。
- **波（wave）** = この追補 §2.1 の階層型 ATR ジグザグ。フラクタル・ピボットとは**別の骨格**で、両方が並存します。
- **フロア・ピボット** = 前日の高値・安値・終値から計算する水準（Traditional / Fibonacci / Camarilla）。スイングの山谷（ピボット）とは別物なので、コード上の名前は必ず `floor_pivot` とします。
- owner の質問（設計 §3 の Q1〜Q16）は、owner の委任により **設計 §3 の表の「AI の推奨」列**で進めます。ただし owner 本人の作業が物理的に必要なもの（Q2 のデータ取得、Q4 の画像保存、Q13 のスプレッド実測）は「答えるまでの既定」列のままです。実装者は `docs/DECISIONS.md` に「owner の委任による既定採用（owner 本人の回答ではない）」と書き、画面の「owner決定／owner未決定」表示は **owner未決定** のままにします。

---

## 1. 研究 §6 の 27 項目の採否

採否: **採用** = 研究の通り足す ／ **変形** = 形を変えて採用（追加のみの原則・設計との整合のため） ／ **不採用** = 今回は入れない（理由つき） ／ **既採用** = 設計にすでにある（追補での変更なし、または小さな追加だけ）。

| # | 項目（要約） | 採否 | 入る場所（設計の節 → 追補の節／フェーズ） | 理由と、追加のみでの解決方法 |
|---|---|---|---|---|
| 1 | 物差しを「コスト後の期待値（pips と R）」に。勝率は必ず損益分岐勝率と並べる | 採用 | 設計 §5.6.5 → 追補 §2.10／フェーズ6 | 設計の `assert_complete` は `breakeven_win_rate` を必須にしている。追補で `exp_pips`・`win_margin_pt`（勝率 − 損益分岐勝率）・ランダム基準を必須キーに足す |
| 2 | コストモデルを最初に作る（時間帯別、ロールオーバー・指標時、同一足は損切り、手動の遅れ） | 変形 | 設計 §5.3 → 追補 §2.7／フェーズ5 | 同一足=損切り・ロールオーバー・イベント前後は設計に既にある。追補は「時間ごとのスプレッド表（任意）」と「手動発注の遅れ」を `CostModel` の末尾フィールドとして足す。**フェーズの順番は変えない**（設計 §14 が固定のため「最初に」は不採用）。import の向きと作る順は §2.7 に固定（`sim.py` の `CostModel` → `costs.py` → `exits.py` → `simulate` の変更）。依存がないのは `breakeven_win_rate_fixed`・`breakeven_win_rate_net` の 2 つだけ |
| 3 | トリガ 1 件 = 1 行（時刻・方向・全因子・グループ・スプレッド・結果・最大順行/逆行・所要時間） | 既採用＋追加 | 設計 §5.4 → 追補 §2.4, §2.10／フェーズ6 | 設計の因子表がこれ。追補は列 `spread_entry_pips`、`mfe_pips`、`mae_pips`、`hold_min`、`cost_scenario`、`n_rollovers`、`stop_inside_spread`（定義と持ち主は §2.7 の `SimResult` 末尾フィールド）、グループ集計列 `grp_*`・`c_groups`・`c_groups_tech` を足す |
| 4 | 重なりは因子数ではなくグループ数で数える | 採用（追加） | 設計 §5.6.3 H1・付録C → 追補 §2.4／フェーズ6 | `c_triple`・`c_five`・`score` は**そのまま残す**。`c_groups`（0〜9）と `c_groups_tech`（FUNDAMENTAL を除く 8 グループ。0〜8）を追加の列にし、H1 に同じ形の表を足す。登録する統計量は `c_groups_tech`（§2.4.4。過去カレンダーが無い間は FUNDAMENTAL が判定不能になるため） |
| 5 | 比較相手（同じ時間帯・同じ方向のランダム入場、プラセボ水準。重なり n はプラセボ n と比べる） | 採用 | 設計 §5.6.3 H0 → 追補 §2.3, §2.9／フェーズ5・6 | 設計の「腕なし」(i)(ii) は残す。(iii) 時間帯・方向一致のランダム入場と、全水準に対のプラセボを足す |
| 6 | 発見用／確認用／最後まで触らない期間、試行の全記録、検定数の補正 | 既採用 | 設計 §5.6.1, §5.6.2 | 変更なし。追補で増える検定は登録簿に数える（§2.4.4） |
| 7 | 件数の下限、信頼区間の必須表示、日単位ブロック | 変形 | 設計 §5.6.3, §5.6.4 → 追補 §2.10／フェーズ6 | 設計は **週ブロック**（日より厳しい）で、n<30 非表示・n<100 参考・支持は 300 件以上。これを維持。日ブロック `day_ids`（NY 17:00 区切り）は水準タッチ研究（§2.3.5）の再抽出にだけ使う |
| 8 | 波形認識を階層型 ATR ジグザグに**置き換える**。`pivots_v2` を使わない | **変形（置換しない・追加する）** | 設計 §8.1 → 追補 §2.1, §2.2／フェーズ1・2・3 | 追加のみの原則と衝突。**両方を並存**させる。`live/pivots_v2.py`（既存）も `structure/pivots.py`（設計のフラクタル）も触らない。波は `structure/waves.py` の追加の骨格。対象には `attrs["pivot_source"]`、因子には `f_obj_src` を付けて区別する。下流の既定は §2.2 の表の通り（owner 線・設計の線/水準/波形/Dow/関門 = フラクタルのまま。新しく足す水準・構造因子・フィボの波 = 波） |
| 9 | 全ピボットに `confirmed_at`。因子は `confirmed_at <= t` だけ。仮の先端は `provisional` | 採用 | 設計 §7.4, §8.1.1 → 追補 §2.1／フェーズ1 | フラクタル側は設計の `conf_micro/swing/major` が同じ役割。波側は `conf[j]`。仮の先端は表示と名前に `_prov` が付く因子だけ |
| 10 | 60 本窓での計算を**やめる**。連続データで状態を持つ（準備 300 本以上） | **変形（やめない・追加する）** | 設計 §8.4.1, §7.4 → 追補 §2.1.6／フェーズ1・2 | owner の従来の線 `LEGACY60` は 60 本窓で既存関数を呼ぶ（設計 G1a）。これは**残す**。従来経路 `tools/check_prepare.py` の窓 60 も触らない。新しい波は全系列で 1 回計算し、準備 300 本（`warmup=True`）。窓は表示専用。設計の新経路は元々全系列計算（設計 §7.4-6）なので矛盾はない |
| 11 | 許容幅を ATR 単位に。しきい値の下限「価格 2 刻み＋スプレッド」。同値は最初の足＋`retest_count`。`spans_gap` | 変形 | 設計 §8.3, §8.1.1 → 追補 §2.1／フェーズ1 | 設計の許容幅は既に ATR 比例（下限 0.5 pip）で、owner の値（0.6）は変えない。フラクタル側の「同値の重複を消さない」（設計 A3）も変えない。下限・同値・`retest_count`・`spans_gap` は**波にだけ**適用 |
| 12 | 下流のパターン（ダウ、N 波動、ダブルトップ、三尊、三角、チャネル、トレンドライン）を研究 §4.5 の規則で**作り直す** | **変形（作り直さない・追加する）** | 設計 §8.4.2, §8.5, §8.6 → 追補 §2.2／フェーズ2 | 設計の生成器と数字は変えない。(a) 同じ生成器を `pivot_source="WAVE"` でもう 1 回走らせ、印 `W` の対象を**追加**する。(b) 研究 §4.5 にしかないもの（波のダウ、推進/調整、N 波動、BOS/CHOCH/スイープ）は因子として追加（§2.4.2）。(c) 研究 §4.5 の別のしきい値（0.3×ATR、0.2×ATR など）は `Params` に `alt_r45_*` として**名前だけ**置き、既定では使わない（使うには登録簿への登録と owner の決定） |
| 13 | フィボの基準を「1 つ上の段で最後に確定した推進の脚」に**固定**。60 本窓の極値を**やめる**。78.6 か 76.4 かを明記 | **変形（3 つの基準が並存）** | 設計 §8.6 フィボ → 追補 §2.3.4／フェーズ2 | (a) 既存 `live/indicators.py: compute_fib_levels`（60 本窓の極値）は従来経路に残す。(b) 設計の `trend_leg`（H1 の Dow＋major フラクタル）は残し、因子 `f_fib_zone`・`c_triple`・手順 13 は**この定義のまま**。(c) 波の基準を追加し、新しい水準因子 `lv_FIBR_*`・`lv_FIBE_*` とプラセボはこれを使う。比率は **0.786**（既存 `fib_786` と同じ）。76.4 は計算しない。各水準に `attrs["fib_anchor"] ∈ {"WINDOW60","DOW_MAJOR","WAVE_UP1"}` を持たせる |
| 14 | フロア・ピボットは M1 から NY 17:00 区切りの日足を組んで計算。種類別の因子。UTC 区切り版を頑健性用に | 採用 | 設計 §8.6 水準 → 追補 §2.3.3／フェーズ2 | 設計の D1 は元々 NY 17:00。`structure/floor_pivots.py` を追加。Traditional / Fibonacci / Camarilla を別の `level_type` に。Classic・Woodie・DeMark は不採用（Woodie は定義が割れている。種類を増やすと検定が増える） |
| 15 | 水準因子の共通形式（`dist_atr`、`near`、`side`、`first_touch`、`level_type`、`cluster_count`、水準帯の割合） | 採用 | 設計 付録C → 追補 §2.3／フェーズ2・6 | 設計の `f_round_near`・`f_htf_wall_clear`・`f_fib_zone` は残す。共通形式の列 `lv_*` を追加 |
| 16 | ファンダを第一級の因子に（`event_proximity` ほか）。指標の内と外で必ず別集計 | 採用 | 設計 §7.3, 付録C → 追補 §2.5／フェーズ4a・6 | 設計の `f_event_clear60/30`・`g_event` は残す。区分（S/A/B）別の列を追加。`spread_now` は bid のみの履歴では取れないので、研究表ではモデル値 `f_spread_model_pips`、実測は `owner_log.csv` にある行だけ |
| 17 | 固定ゲートは最初 2 つだけ（S 区分の時間帯、カレンダー不明の日）。区分の対応規則を明文化 | **変形（関門は消さない・行も消さない）** | 設計 §5.5, §2.2 → 追補 §2.5.4／フェーズ5 | 設計の 7 つの関門（ドクトリン由来・未検証と表示）は**残す**。関門 `g_event_s`・`g_calendar` を**追加**し、この 2 つだけを「固定ゲート」と呼ぶ。研究表では従来どおり列（行は消さない）。報告は「全行」と「固定ゲートの外側」を並べる |
| 18 | カレンダーを毎週・日付つきで保存。上書きを改める。HTML 応答の `JSONDecodeError` を捕捉。空/古いは「不明」 | 変形 | 設計 §7.3 → 追補 §2.5.1／フェーズ4a | 既存 `offline/forex_factory_calendar.py` は**編集しない**（既存テストを守る）。新モジュール `market/calendar_archive.py` が既存の `fetch_weekly_calendar` を包み、`Exception` を丸ごと捕捉し（`ValueError`・`AttributeError`・`http.client.IncompleteRead` などを含む）、追記型の保存をする。保存分の対象週は取得時刻ではなく**中身のイベント時刻**から決める |
| 19 | 司令塔のブリーフィング様式（値・基準日・出典 URL・本日取得。未取得は不明。7 日で失効。`last_surprise_sign` は事後専用） | 変形 | 設計 §7.3, §5.8 → 追補 §2.11／フェーズ4a・9 | 設計は「スタンスは owner 入力。AI は作らない」。これを守るため、司令塔のメモは **別ファイル** `research_state/briefings/` に置き、`owner_inputs/fundamentals.json` には書かない。関門 `g_fund` は司令塔メモでは通らない（owner 入力だけ）。因子 `f_brief_*` はフォワード分だけ |
| 20 | 時刻は UTC 保存、現地時刻は夏時間つきで変換。発表時刻を直書きしない。MT5 の時刻は実測 | 採用（MT5 部分は不採用） | 設計 §7.2 → 追補 §2.5, §4／フェーズ1・4a | 設計と同じ方針。フィックス等の時計は `zoneinfo` で現地時刻から計算。MT5 は項目 26 と同じ理由で対象外 |
| 21 | ボラ環境・トレンド/レンジのラベルを持ち、全因子を環境別・時間帯別に集計 | 採用 | 設計 §5.6.5 本体 → 追補 §2.6／フェーズ6 | 設計の内訳（セッション、時間帯、ボラ 3 分位）に `f_vol_regime`・`f_tr_regime`・UTC 時を足す |
| 22 | 資金管理をアプリに組み込む（1 日 2R・週 5R・同日 3 連敗で停止 等） | 変形 | 設計 §5.10 → 追補 §2.12／フェーズ6 | 設計は「表示のみ」（発注・建玉指示なし）。週 −5R、同日 3 連敗、負けた後に増やさない、を**表示文に追加**。アラートを黙らせる機能は作らない（アラート自体がない）。数値は owner の決定待ち |
| 23 | 全アラートを「取った／見送った／変更した」つきで記録。予定と実際の約定の差 | 変形 | 設計 §5.9 owner 記録 → 追補 §2.12／フェーズ9 | `owner_inputs/owner_log.csv` に列を**末尾追加**（`action`、`planned_entry`、`actual_entry`、`planned_stop`、`actual_exit` の 5 列。§2.12 と同じ）。既存列 `would_take` は残す |
| 24 | 「発注しない」をテストで保証。CI の禁止語と通知禁止の扱いは owner の決定 | 採用（方針変更は不採用） | 設計 §6.1 → 追補 §4／フェーズ0 | 既存の safety_lint をそのまま維持。テスト `test_safety_lint_patterns_absent_in_src` がワークフローの正規表現を**ファイルから読んで** `src/` を検査する（テストに禁止語を直書きしない）。通知禁止の方針は変えない |
| 25 | 過去検証と本番で同じコード。MQL5 に分けるなら一致テスト | 既採用 | 設計 §8.8 | `StructureEngine` が共通。波も同じ `compute_waves` を両方で使う。MQL5 は作らない |
| 26 | データの主軸を HistData M1 と MT5 履歴に。実データで波の全数値を測り直す | 変形 | 設計 §7.1 → 追補 §3 フェーズ4b・7 | HistData は設計どおり。**MT5 は不採用（保留）**: Windows PC が必要、業者名を `src/` に書けない、owner の決定が要る。「測り直し」は採用: `tools/wave_study.py` を追加し、実 M1 が入ったら研究 §4.2 の表を再計算する |
| 27 | 建玉報告（COT）の週 2 回化に合わせて見直す | 不採用（該当なし） | — | `src/` に COT を扱うコードは無い（`grep -rni "cot\|cftc" src/` が 0 件）。今回 COT 因子は足さない。`docs/DECISIONS.md` に「COT は未実装。足す時は週 2 回公表を前提にする」と 1 行書く |

### 1.1 追加のみの原則と衝突した 4 項目のまとめ

| 項目 | 研究の言い方 | 追補での扱い | 既定で誰がどちらを使うか |
|---|---|---|---|
| 8 | 置き換える | 波を**追加の骨格**にする。`pivot_source` で区別 | §2.2 の表 |
| 10 | 60 本窓をやめる | `LEGACY60` と従来経路は残す。波は全系列 | owner 線 = 60 本窓（従来）＋120/240（設計）。波 = 全系列 |
| 12 | 作り直す | 設計の生成器を波でも走らせて**追加**。研究のしきい値は別案として名前だけ | 既定ページの描画・関門・手順文 = フラクタル由来。波由来は因子・デバッグ層・比較ページ |
| 13 | 固定する／やめる | 3 つの基準を `fib_anchor` で区別して並存 | 手順 13・`f_fib_zone`・`c_triple` = `DOW_MAJOR`（設計）。`lv_FIB*` とプラセボ = `WAVE_UP1`。従来経路 = `WINDOW60` |

---

## 2. 追加する仕様（機械的な指定）

新規ファイルの一覧（すべて `src/fx_monitor/` の下。既存ファイルの編集は §3 に挙げた末尾追加だけ）:

```
structure/waves.py            階層型 ATR ジグザグ（§2.1）
structure/indicators_extra.py ストキャスティクス・一目・効率比（§2.4.1）
structure/level_sets.py       水準の共通型と、キリ番・前日/前週・フィボ・プラセボ（§2.3）
structure/floor_pivots.py     フロア・ピボットの式（§2.3.3）
market/calendar_archive.py    カレンダーの追記保存・区分・as-of 読み出し（§2.5.1）
market/clock.py               セッション・フィックス・月末・祝日の時計（§2.5.2）
market/briefing.py            司令塔ブリーフィングの型と検査（§2.11）
research/costs.py             損益分岐の算数・時間別スプレッドの読み込み（§2.7）
research/exits.py             出口の一覧（§2.8）
research/baseline.py          時間帯・方向一致のランダム入場（§2.9）
research/level_factors.py     水準因子（§2.3.2）
research/factor_groups.py     因子 → グループの対応と c_groups（§2.4.3）
research/regime.py            ボラ・トレンド/レンジのラベル（§2.6）
research/level_study.py       水準タッチ研究とプラセボ検定（§2.3.5）
tools/wave_study.py           波の数値の測り直し（§3 フェーズ4b）
tools/calendar_snapshot.py    カレンダーの週次保存（§2.5.1）
tools/briefing.py             ブリーフィングの雛形出力と検査（§2.11）
```

### 2.1 階層型 ATR ジグザグ（`structure/waves.py`）

#### 2.1.1 型

```python
# src/fx_monitor/structure/waves.py
WAVE_LEVELS: tuple[str, ...] = ("S", "M", "L")          # 段 0,1,2 = 小・中・大

@dataclass(frozen=True)
class WaveParams:
    ks: tuple[float, float, float] = (1.5, 3.0, 6.0)   # 研究 §4.3 の出発点。実 M1 で測り直す [暫定]
    atr_period: int = 14
    atr_valid_from: int = 70          # 5 × period。設計 §8.1.2 の再帰型指標の規則に合わせる
    tick_pips: float = 0.1            # データの価格刻み（pips）。データごとに呼び出し側が渡す
    spread_floor_pips: float = 0.6    # CostModel.spread_day_pips と同じ値 [提案]
    use_floor: bool = True
    use_gap_rule: bool = True
    max_gap_s: int = 1800             # 30 分
    warmup_bars: int = 300
    same_bar_cand: Literal["EXTREME", "CLOSE"] = "CLOSE"
        # 同じ足で反転した直後の、次の候補の価格。"CLOSE" = その足の終値（極値の後に付いたと分かっている唯一の価格）。
        # "EXTREME" = その足の反対側の極値（参照実装 algos.py と同じ。参照との一致テスト専用）

LEGACY_7DAY_TICK_PIPS: float = 1.37   # 研究 §4.1 の実測（暫定）。experiment_7day.json を読む時だけ使う

@dataclass(frozen=True)
class WavePivot:
    i: int; t: int                    # 足の index（その tf の BarArray 上）と始値時刻
    price: float
    kind: Literal["H", "L"]
    conf: tuple[int | None, int | None, int | None]   # 段 0,1,2 として確定した足の index。未確定は None
        # ※ ws.pivots に入っている conf は「全系列を走り終えた後」の値（未来の昇格を含む）。
        #    因子・表示・直列化は必ず wave_pivots_asof が返す「asof で隠した写し」を使う（§2.1.2）
    retest_count: int                 # 確定までに同値で触れた回数（段 0 の確定時に凍結）
    warmup: bool                      # conf[0] < t0 + warmup_bars（t0 は §2.1.3 の index）
    from_close: bool = False          # price がその足の極値（"H" なら h[i]、"L" なら l[i]）と違う時 True（same_bar_cand="CLOSE" で起こる）

@dataclass(frozen=True)
class WaveLeg:
    level: int
    i0: int; p0: float; i1: int; p1: float
    up: bool                          # p1 > p0
    confirmed_at: int                 # 終点ピボットの conf[level]
    spans_gap: bool                   # (i0, i1] にギャップ足がある
    impulse: bool | None              # 推進なら True、調整なら False、判定不能は None（§2.1.5）
    len_atr: float                    # |p1 − p0| / atr_w[confirmed_at]
    bars: int                         # i1 − i0
    n_sub: int | None                 # 1 つ下の段のピボット数（i0 < i < i1）。段 0 は None

@dataclass(frozen=True)
class ProvisionalTip:
    level: int; i: int; price: float; kind: Literal["H", "L"]; provisional: bool = True

@dataclass(frozen=True)
class WaveSeries:
    tf: str
    params: WaveParams
    atr_w: np.ndarray                 # float64 (n,)  Wilder ATR14。無効は NaN
    thr: np.ndarray                   # float64 (3, n) 段ごとのしきい値（§2.1.3）。atr が NaN の足は NaN
    gap: np.ndarray                   # bool (n,)     ギャップ足
    pivots: tuple[WavePivot, ...]     # (i, kind) 昇順（同じ i では "H" が先）
    legs: tuple[tuple[WaveLeg, ...], tuple[WaveLeg, ...], tuple[WaveLeg, ...]]   # 段ごと、confirmed_at 昇順
    dir: np.ndarray                   # int8 (3, n)   足 t の処理後の向き: +1 上昇中 / −1 下降中 / 0 未定
    tip_i: np.ndarray                 # int32 (3, n)  足 t の処理後の仮の先端の index。なければ −1
    # 初期値: dir は全要素 0、tip_i は全要素 −1 で作り、t0 より後の足だけ §2.1.4 が上書きする（t <= t0 は 0 / −1 のまま）
```

#### 2.1.2 関数

```python
def gap_flags(bars: BarArray, max_gap_s: int = 1800) -> np.ndarray
def wilder_atr14(bars: BarArray, gap: np.ndarray, period: int = 14, valid_from: int = 70) -> np.ndarray
def compute_waves(bars: BarArray, pip: float, params: WaveParams = WaveParams(), *,
                  atr_override: np.ndarray | None = None) -> WaveSeries
    # 全系列を左から 1 回だけ走る。pip は呼び出し側が symbol_meta(symbol).pip を渡す（BarArray は通貨ペアを持たない）。
    # atr_override は参照実装との一致テスト専用
def wave_pivots_asof(ws: WaveSeries, asof_i: int, level: int, lo_i: int = 0) -> list[WavePivot]
    # 選ぶ条件: conf[level] is not None and conf[level] <= asof_i and i >= lo_i。
    # 返す時に必ず未来の conf を隠す:
    #   dataclasses.replace(p, conf=tuple(c if (c is not None and c <= asof_i) else None for c in p.conf))
    # → 返ってきたピボットの conf は None か asof_i 以下。「後で中・大の段に昇格する」という未来の事実は見えない。
    # warmup=True は含めるが呼び出し側で除外できるよう残す
def wave_legs_asof(ws: WaveSeries, asof_i: int, level: int) -> list[WaveLeg]
    # confirmed_at <= asof_i の脚だけ（WaveLeg の全フィールドは confirmed_at 時点で凍結済み。§2.1.5）
def provisional_tip(ws: WaveSeries, asof_i: int, level: int) -> ProvisionalTip | None  # dir/tip_i の列から作る
def last_impulse_leg(ws: WaveSeries, asof_i: int, level: int) -> WaveLeg | None
    # wave_legs_asof を後ろから見て impulse is True かつ端点が warmup でない最初の脚
def wave_dow_state(ws: WaveSeries, bars: BarArray, asof_i: int, level: int) -> tuple[Literal["UP","DOWN","MIXED","UNKNOWN"], bool]
def as_design_pivots(ws: WaveSeries, bars: BarArray) -> list[Pivot]
    # 設計 §8.1.1 の Pivot へ変換: conf_micro=conf[0], conf_swing=conf[1], conf_major=conf[2]。warmup=True は除く
def wave_json(ws: WaveSeries, asof_i: int) -> str
    # 直列化するのは次のものだけ（キー順固定・%.10g）:
    #   段 0,1,2 ごとの wave_pivots_asof(ws, asof_i, j)（＝ conf を隠した写し）、wave_legs_asof(ws, asof_i, j)、
    #   provisional_tip(ws, asof_i, j)、ws.dir[:, asof_i]、ws.tip_i[:, asof_i]
    # ws.pivots・ws.legs を直接は直列化しない
```

#### 2.1.3 前処理

```
real[t] = bars.n_src[t] > 0                         # 合成足（n_src == 0）は実足ではない
gap[t]  = real[t] かつ（t が最初の実足、または bars.t[t] − bars.t_close[直前の実足] > max_gap_s）
          use_gap_rule=False の時は「最初の実足」だけ True

wilder_atr14:
  実足だけを順に数える（r = 1, 2, ...）。pc = 直前の実足の終値。
  tr[t] = h[t] − l[t]                                           （gap[t] が True の時。週末の窓を入れない）
        = max(h−l, |h−pc|, |l−pc|)                              （それ以外）
  r <  period : 合計に足すだけ。出力 NaN
  r == period : a = 最初の period 本の tr の単純平均
  r >  period : a = (a × (period − 1) + tr[t]) / period         （Wilder）
  出力は r < valid_from の間 NaN。合成足の出力は直前の出力をそのまま写す（NaN なら NaN）
  ※ 設計 §8.1.2 の atr14（単純平均）は別の系列としてそのまま残す。波だけが atr_w を使う。

pip   = compute_waves の引数（呼び出し側が symbol_meta(symbol).pip を渡す。waves.py は symbol_meta を呼ばない）
floor = (2 × tick_pips + spread_floor_pips) × pip   （use_floor=False なら 0）
thr[j][t] = max(ks[j] × atr[t], floor)              （atr = atr_override があればそれ、なければ atr_w。atr[t] が NaN なら thr[j][t] も NaN）
            → WaveSeries.thr に (3, n) でそのまま保存する（因子 f_wave_nwave が読む）
t0 = atr[t] が NaN でない最初の実足（index）。実足がない、または全部 NaN なら pivots=()、legs=((),(),())、dir=0、tip_i=−1 を返す
warmup = ピボットの conf[0] < t0 + params.warmup_bars

l_real = np.where(real, l, +np.inf)                  # 合成足を極値の探索から外すための写し
h_real = np.where(real, h, −np.inf)                  # §2.1.4 の argmin / argmax / min / max は必ずこの 2 本に対して行う
```

#### 2.1.4 本体（参照実装 `docs/research_assets/wave_study/algos.py` の `zigzag` と `hierarchical` と同じ順序。違いは「合成足を飛ばす」「ギャップ足では確定しない」「下限」「同値の数え上げ」だけ）

```
状態: d[0..2] = 0,  cand0 = None（段 0 の候補: (idx, price, retest)）
      hi_i = lo_i = t0                       # 段 0 の立ち上げ用
      cand[j] = None, pool[j] = []  (j = 1, 2)   # pool = その段の最後のピボットより後に確定した 1 つ下の段のピボット
      new_ev[j] = []                         # この足で段 j として確定したピボット

for t in range(t0 + 1, n):
    実足でない → dir[:, t] = dir[:, t−1]; tip_i[:, t] = tip_i[:, t−1]; continue
    ok = not gap[t]                          # ギャップ足では、どの段も確定させない（候補の更新はする）
    new_ev = [[], [], []]

    # ---------- 段 0 ----------
    th = thr[0][t]
    if d[0] == 0:                                            # 立ち上げ
        if h[t] > h[hi_i]: hi_i = t                          # 厳密な不等号（同値は最初の足を残す）
        if l[t] < l[lo_i]: lo_i = t
        if ok and hi_i != lo_i and h[hi_i] − l[lo_i] >= th:
            if hi_i < lo_i: 確定(0, idx=hi_i, "H", h[hi_i], retest=0); d[0] = −1; cand0 = (lo_i, l[lo_i], 0)
            else:           確定(0, idx=lo_i, "L", l[lo_i], retest=0); d[0] = +1; cand0 = (hi_i, h[hi_i], 0)
    elif d[0] == +1:                                         # 上昇中。候補は高値
        if h[t] > cand0.price:
            cand0 = (t, h[t], 0)                             # 仮の先端を更新
            if ok and h[t] − c[t] >= th:                     # 同じ足での反転は「高値 − 終値 >= しきい値」の時だけ
                確定(0, t, "H", h[t], 0); d[0] = −1
                cand0 = (t, c[t], 0)   （same_bar_cand == "CLOSE"。既定）
                      = (t, l[t], 0)   （same_bar_cand == "EXTREME"。参照実装と同じ）
        else:
            if h[t] == cand0.price: cand0.retest += 1        # 同値は最初の足がピボット。後の接触は数えるだけ
            if ok and cand0.price − l[t] >= th:
                確定(0, cand0.idx, "H", cand0.price, cand0.retest); d[0] = −1
                m = cand0.idx + 1 + argmin(l_real[cand0.idx + 1 : t + 1])   # 実足の中で最初に出た最安値（np.argmin は最初を返す）
                cand0 = (m, l[m], 0)
    else:                                                    # d[0] == −1 は鏡写し
        if l[t] < cand0.price:
            cand0 = (t, l[t], 0)
            if ok and c[t] − l[t] >= th:
                確定(0, t, "L", l[t], 0); d[0] = +1
                cand0 = (t, c[t], 0)   （"CLOSE"） ／ (t, h[t], 0)   （"EXTREME"）
        else:
            if l[t] == cand0.price: cand0.retest += 1
            if ok and h[t] − cand0.price >= th:
                確定(0, cand0.idx, "L", cand0.price, cand0.retest); d[0] = +1
                m = cand0.idx + 1 + argmax(h_real[cand0.idx + 1 : t + 1])
                cand0 = (m, h[m], 0)

    # ---------- 段 j = 1, 2（入力は「この足までに段 j−1 として確定したピボット」だけ）----------
    for j in (1, 2):
        th = thr[j][t]
        for e in new_ev[j−1]:                                # この足で 1 つ下の段として確定したもの（確定順）
            pool[j].append(e)
            if d[j] == +1 and e.kind == "H" and (cand[j] is None or e.price > cand[j].price): cand[j] = e
            if d[j] == −1 and e.kind == "L" and (cand[j] is None or e.price < cand[j].price): cand[j] = e
        if d[j] == 0:                                        # 立ち上げ
            hs = pool[j] の "H"、ls = pool[j] の "L"
            if ok and hs と ls が両方あり:
                H = 価格最大の hs（同値は pool の並びで最初）、L = 価格最小の ls（同値は最初）
                if H.price − L.price >= th:
                    first = H if H.idx < L.idx else L        # idx が同じ時は L（参照実装の `(H, L) if H[1] < L[1] else (L, H)` と同じ）
                    確定(j, first)
                    d[j] = +1（first が "L" の時）/ −1（"H" の時）
                    pool[j] = [e for e in pool[j] if e.idx > first.idx]
                        # ※ first と同じ idx にある反対の種類のピボットも、ここで意図して捨てる（`>` であって `>=` ではない）
                    cs = pool[j] のうち kind が新しい向きの種類（d=+1 なら "H"、−1 なら "L"）
                    cand[j] = cs の中で最も極端なもの（同値は最初）。なければ None
            continue
        if cand[j] is None or not ok or t <= cand[j].idx: continue
        if d[j] == +1 and cand[j].price − min(l_real[cand[j].idx + 1 : t + 1]) >= th:
            確定(j, cand[j]); d[j] = −1
            pool[j] = [e for e in pool[j] if e.idx > cand[j].idx]
            cand[j] = pool[j] の "L" のうち価格最小（同値は最初）。なければ None
        elif d[j] == −1 and max(h_real[cand[j].idx + 1 : t + 1]) − cand[j].price >= th:
            確定(j, cand[j]); d[j] = +1
            pool[j] = [e for e in pool[j] if e.idx > cand[j].idx]
            cand[j] = pool[j] の "H" のうち価格最大（同値は最初）。なければ None

    # ---------- 足 t の記録 ----------
    dir[:, t] = d;  tip_i[0, t] = cand0.idx（なければ −1）;  tip_i[j, t] = cand[j].idx（なければ −1）

確定(j, ...): キー (idx, kind) のピボットに conf[j] = t を書く（段 0 なら新規作成）。new_ev[j] に追加。
              **一度書いた conf[j]・price・kind・retest_count は二度と変えない。削除もしない。**
```

- 段 j のピボットは必ず段 j−1 のピボット（入れ子 100%）。`conf[0] <= conf[1] <= conf[2]`。
- 同じ足 `i` に "H" と "L" の両方ができることがある（同じ足での反転）。キーは `(i, kind)`。
- **極値の探索は実足だけ**: 段 0 の `argmin`／`argmax` と、段 j の `min`／`max` の 3 か所（上昇・下降で計 4 行）は、必ず `l_real`／`h_real`（§2.1.3）に対して行う。合成足は「直前の終値で平ら」だが、候補の足がギャップ足で確定できなかった時や、しきい値が縮んだ時には、その平らな値が確定足の安値より低い（高値より高い）ことがあり、素の `l`／`h` を使うと合成足の index が候補やピボットになってしまう。スライスの最後の足 `t` は実足なので、結果が `±inf` になることはない。
- **同じ足での反転の後の候補（`same_bar_cand`）**: 1 本の足の中で高値と安値のどちらが先だったかは分からない。高値で反転を確定した足の安値は、その高値より**前**に付いた可能性があるので、既定 `"CLOSE"` では次の候補をその足の**終値**にする（終値だけは極値より後だと分かる）。以後の足は通常の規則（`l[t] < cand0.price` で更新、同値は `retest += 1`）で更新する。どの足も更新しないまま確定した時は、ピボットの `price` は終値で、`from_close = True`（`i` はその足、`kind` は通常どおり）。0.1 pip 刻みのデータでは「極値 = 終値」がほぼ起きないので、`"EXTREME"` だと実際には無かった脚（`bars = 0`）ができやすい。`"EXTREME"` は参照実装との一致テストだけが使う。**[提案・未検証]**
- 研究 §4.4 の「ギャップ直後の数本は ATR を固定」は、「ギャップ足の TR は `h − l`」で代用する **[提案・未検証]**。下限・ギャップ規則・同値の数え上げは研究でも未実装・未検証（研究 §4.3 末尾）。

#### 2.1.5 脚・推進/調整・波のダウ（全系列を走り終えた後に、記録した列から作る）

```
脚: 段 j の確定ピボットを conf[j] 昇順に並べ、隣り合う 2 つ (P_prev, P) で 1 本。confirmed_at = P.conf[j]
impulse（confirmed_at = s の時点の情報だけで決め、以後変えない）:
    longer = 同じ段の 1 本前の脚があり、|この脚| > |前の脚|        （前の脚がなければ None）
    same   = j < 2 かつ dir[j+1][s] != 0 の時: (dir[j+1][s] == +1) == up     （それ以外は None）
    impulse = True  （same is True または longer is True）
            = None  （same と longer が両方 None）
            = False （それ以外）
wave_dow_state(ws, bars, asof_i, level):
    P = wave_pivots_asof(...) から warmup を除いたもの。"H" 2 つ・"L" 2 つが揃わなければ ("UNKNOWN", False)
    a = ws.atr_w[asof_i]。H1,H2 = 最後の 2 つの高値（時刻順）、L1,L2 = 最後の 2 つの安値
    H2 − H1 > 0.25a かつ L2 − L1 > 0.25a → "UP" ／ H1 − H2 > 0.25a かつ L1 − L2 > 0.25a → "DOWN" ／ 他 → "MIXED"
    broken = ("UP" で c[asof_i] < L2 − 0.25a) または ("DOWN" で c[asof_i] > H2 + 0.25a)
    返り値 (状態, broken)                                  # 0.25 は研究 §4.5 の出発点 [暫定]
```

設計 §8.1.3 の `dow_state`（フラクタル由来）は変えません。関門 `g_htf` と因子 `f_htf_*` は設計どおりフラクタル由来のままです。

#### 2.1.6 先読み禁止と組み込み

- `BarStore`（設計 §8.1）は時間足ごとに `compute_waves(bars, symbol_meta(symbol).pip, params)` を **全系列で 1 回だけ** 呼び、`TFView` に `wave: WaveSeries` を足す（設計の `TFView` へのフィールド追加。設計はまだ未実装なので既存コードへの影響はない）。
- as-of の読み出しは `wave_pivots_asof`・`wave_legs_asof`・`provisional_tip`・`wave_dow_state` だけを通す。`ws.pivots` を直接読んで `conf` を無視するコードは禁止（テスト `test_no_direct_pivot_access` は作らない。レビュー項目として §4 に書く）。
- 因子が使ってよいのは `conf[level] <= k` かつ `warmup == False` のピボットだけ。仮の先端を使う因子は名前の末尾が `_prov`。
- 過去検証で波を引く時刻は「ピボットの足 `i`」ではなく `conf`。
- `tick_pips` はデータの性質であって価格の情報ではないので、呼び出し側が定数で渡す（7 日ファイルは `LEGACY_7DAY_TICK_PIPS`、HistData 5 桁は `0.1`。取り込み時に `quality.py` が「隣り合う異なる終値の差の最小値」を**報告するだけ**で、自動では設定しない。`docs/DECISIONS.md` に採用値を書く）。

#### 2.1.7 テスト（`tests/structure/test_waves.py`。データは `tests/helpers/synth.py` と 7 日ファイル）

| テスト | 内容 |
|---|---|
| `test_wave_truncation_invariant` | `rng = np.random.default_rng(0)`。`asof` を `range(400, n − 1)` から 200 個。`wave_json(compute_waves(full, pip), i) == wave_json(compute_waves(full.slice(0, i + 1), pip), i)`。合成 M5（seed 0〜4）と 7 日ファイルの両方 |
| `test_wave_no_repaint` | **段ごとに**調べる。`ws = compute_waves(full, pip)` を 1 回。`j ∈ {0,1,2}` と `a = 400..n−1` について `S_j(a) = {(p.i, p.kind, p.price, p.conf[j]) for p in wave_pivots_asof(ws, a, j)}`。(1) `S_j(a−1) <= S_j(a)`（部分集合。消えない・変わらない）、(2) `S_j(a) − S_j(a−1)` の要素はすべて `conf[j] == a`（新しく見えるのは、その足で確定したものだけ）。要素に他の段の `conf` を**入れない**（昇格で値が増えるため、入れると必ず落ちる） |
| `test_wave_asof_masks_future_conf` | 200 個の `asof_i` と段 0,1,2 で、`wave_pivots_asof` が返す全ピボットの `conf` の各要素が `None` か `<= asof_i`。`wave_legs_asof` の全脚が `confirmed_at <= asof_i`。`wave_json(ws, asof_i)` を `json.loads` して、中の `conf`・`confirmed_at` の数値がすべて `<= asof_i` |
| `test_wave_same_bar_close_candidate` | 台本: 下降中（`d[0] == −1`）に、`o = h = 1.1050`、`l = 1.1000`（新安値）、`c = 1.1010`、しきい値 5 pips（`atr_override` で固定）の足 `t` を置く。既定（`"CLOSE"`）で: `(t, "L", 1.1000)` が確定し、`tip_i[0, t] == t`、`provisional_tip(ws, t, 0).price == 1.1010`。続く足が 1.1010 を超えないまま下げて確定した時、`(t, "H")` のピボットの `price` は `1.1010` で `from_close is True`。**`price == 1.1050` の "H" ピボットが足 `t` にできない**。`same_bar_cand="EXTREME"` では `1.1050` になる（違いが出ることの確認） |
| `test_wave_extrema_skip_synthetic` | 台本: 上昇中に、ギャップ足 `G`（新高値 `H`、終値は `H − 3×thr`）→ 合成足 1 本（`o=h=l=c=c[G]`、`n_src=0`）→ 実足 `R`（安値は `c[G]` より高い、`H − l[R] >= thr`）。`R` で `(G, "H")` が確定し、次の候補の index は `R`（合成足の index ではない）。段 1 でも、合成足の平らな値だけで確定が起きないこと（`R` を「安値が `cand − thr` に届かない」足に替えると確定しない） |
| `test_wave_future_swap` | 足 `i` より後を別 seed の続きに差し替えても `wave_json(…, i)` が同じ |
| `test_wave_alternation` | 各段で確定ピボットを `conf[j]` 順に並べると "H" と "L" が必ず交互 |
| `test_wave_nesting` | `conf[1] is not None` ⇒ `conf[0] is not None` かつ `conf[0] <= conf[1]`。段 2 も同様 |
| `test_wave_confirmed_at_not_before_pivot` | すべてのピボットで `conf[0] >= i` |
| `test_wave_tie_first_bar` | 高値が同値の足を 3 本並べた台本で、ピボットは最初の足、`retest_count == 2` |
| `test_wave_gap_bar_never_confirms` | 40 分の空白の直後に大きく窓を開ける台本で、ギャップ足に `conf` が付かない。その脚の `spans_gap is True` |
| `test_wave_floor` | `atr_override` を 0 に近い定数にしても、`|p1 − p0| >= floor` の脚しかできない（段 0） |
| `test_wave_synthetic_bars_skipped` | 合成足を挟んでも、合成足の index がピボットにならず、`dir`・`tip_i` が前の足と同じ |
| `test_wave_matches_study_reference` | 手順を固定する。(1) `tests/structure/fixtures/__init__.py`（空）と `tests/structure/fixtures/wave_reference.py` を作る。後者には `docs/research_assets/wave_study/algos.py` から **3 つの関数 `wilder_atr`・`zigzag`・`hierarchical` だけ**を 1 文字も変えずに写す（先頭の `import numpy as np` と定数 `PIP = 1e-4` は要る — `hierarchical` が `PIP` を読むため。`DATA`・`load` とその他の関数は写さない。絶対パスを持ち込まない）。(2) `from tests.structure.fixtures.wave_reference import hierarchical, wilder_atr`。(3) `bars = load_legacy_m5_json(Path("data/ohlc/experiment_7day.json"))`、`assert bars.n_src.min() > 0`（合成足なし）。(4) `atr = wilder_atr(bars.h, bars.l, bars.c)`、`ws = compute_waves(bars, pip, WaveParams(use_floor=False, use_gap_rule=False, same_bar_cand="EXTREME"), atr_override=atr)`。(5) 参照の `hierarchical(bars.h, bars.l, bars.c, atr, ks=(1.5, 3.0, 6.0))` の返り値は「段ごとのイベント列のリスト」（docstring の記述。写した関数の `return` 文でも確かめる）。その `[j]` が段 `j` のイベント列 `(confirm_bar, pivot_idx, kind, price)` を取り出す。参照の `kind` は `+1`／`−1` なので `+1 → "H"`、`−1 → "L"` に直す。(6) こちら側は段 `j` ごとに `[(p.conf[j], p.i, p.kind, p.price) for p in ws.pivots if p.conf[j] is not None]` を `conf[j]` 昇順（同じ足の中は確定した順）に並べ、(5) と **リストとして完全一致**（`price` は `==`。許容誤差なし）。一致しない時は実装を直す。参照側を直さない。このテストでは `atr_override` に NaN が無いので `t0 = 0` になり、参照の `range(1, n)` と同じ足から始まる |
| `test_wilder_atr_matches_live_atr` | ギャップも合成足もない 200 本で、`wilder_atr14(...)[-1]` と既存 `fx_monitor.live.atr.atr(candles)` の差が 1e-12 以内 |
| `test_as_design_pivots_scales` | `as_design_pivots` の結果を設計の `scale_asof` に通すと、段 0/1/2 が micro/swing/major になる |
| コールドスタート同等（設計 §5.7 への追加・slow） | 200 個の asof で「直近 `REPLAY_BARS` 本だけで `compute_waves`」と「全履歴」の、直近 300 本に入る確定ピボット `(t, kind, price, 段ごとの conf の時刻)` が一致。**不一致なら `REPLAY_BARS` を増やす。テストは緩めない**（Wilder ATR と波の状態は全履歴に依存するので、一致は保証されていない。結果をそのまま台帳に書く） |

主張台帳に足す主張: `WAVE_TRUNCATION`、`WAVE_NO_REPAINT`、`WAVE_REFERENCE_MATCH`、`WAVE_COLDSTART`（slow）、`WAVE_VISUAL`（owner。§3 フェーズ3）。

### 2.2 波とフラクタルの並存（どの下流がどちらを使うか）

設計の生成器に、省略可能な引数 `pivot_source: Literal["FRACTAL", "WAVE"] = "FRACTAL"` を足します。`"WAVE"` の時は `view.pivots` の代わりに `as_design_pivots(view.wave, view.bars)` を使うだけで、規則と数字は同じです。

| 下流 | フラクタル（設計・既存） | 波（追加） | 既定 | 理由 |
|---|---|---|---|---|
| owner の線 G1a `LEGACY60` | 既存関数＋既存ピボット | 走らせない | フラクタル | owner の条件そのもの。1 文字も変えない |
| owner の線 G1b `CORE120/240`・`CAND*` | 設計どおり | 走らせない | フラクタル | 同上。「owner の線」は owner の規則＋従来のピボットで定義する |
| 3 点線 G2 `gen_pivot3_lines` | 印 `P3` | 印 `P3W`（追加） | 両方 | 波由来は `kind="TL_PIVOT3"`、`attrs["pivot_source"]="WAVE"` |
| 水平水準 `gen_levels` | 設計どおり | 印 `LVW`（追加） | 両方 | 同上 |
| 波形 `gen_patterns`（DT/DB/HS/IHS） | 設計どおり | `Pattern` の id に `-W` を付けて追加 | 両方 | 惜しい候補も両方出す |
| チャネル `pair_channels` | メニューの線の組 | 波由来の線も候補に入る（線として入るだけ） | — | チャネルは線の組なので追加の実装は不要 |
| Dow 状態・関門 `g_htf`・因子 `f_htf_*`・手順 5〜7, 22 | 設計 `dow_state` | 因子 `f_wave_dow_s/m/l` を追加 | フラクタル | 関門の定義を途中で変えない。波のダウは因子として横に並べて測る |
| フィボ（手順 13・`f_fib_zone`・`c_triple`） | 設計 `trend_leg` | — | フラクタル | 設計の定義を変えない |
| 新しい水準因子 `lv_FIBR_*`・`lv_FIBE_*` | — | `last_impulse_leg` | 波 | 「どの波に当てるか」を 1 つに決める必要があり、交互・確定つきの骨格が要る（研究 §2.2） |
| 新しい構造因子（BOS/CHOCH/スイープ/N 波動/推進） | — | §2.4.2 | 波 | 山谷が交互に並ぶ前提の定義だから |
| 波形の段（骨格）の描画 | 既存の骨格 | 追加の層（§3 フェーズ3） | 既存 | 既定ページは変えない。比較ページを owner に見せて決めてもらう |

追加の決まり:

- **`attrs["pivot_source"]`**（全 `StructObject`）: `"LEGACY"`（G1a）／`"FRACTAL"`／`"WAVE"`／`"CANDLE"`（設計の A1）／`"NONE"`（丸い数字・前日高安など、ピボットを使わないもの）。重複をまとめた時は `"FRACTAL+WAVE"` のように昇順で連結。
- **因子**: `f_obj_src`（C。`pivot_source` の値。指示列に展開）、`f_obj_src_wave`（B。`"WAVE" in pivot_source`）。
- **波由来は既存を押し出さない**: メニューの上限（設計 §8.4.5: 線 6・波形 3・水準 8）は `pivot_source` が `"WAVE"` だけの対象には適用せず、**別枠**（時間足・側ごとに線 4、波形 3、水準 4 **[提案]**）で数える。重複をまとめる時は、フラクタル／owner 由来の対象が波由来を吸収する（ID はフラクタル側が残る）。
- テスト `test_wave_source_never_reduces_menu`: 波の生成を止めた時のメニューの ID 集合 ⊆ 波を入れた時の ID 集合（6 場面＋乱数 200 窓）。`test_legacy_lines_all_in_menu`（設計）はそのまま通ること。
- **波由来の対象もトリガを出す**（行は残す。`f_obj_src` が出どころを記録する）。ただし**既存の代表を入れ替えない**:
  - 設計 §5.2「同じ足の重複」の並び順を、設計の `(−menu_score, object_id)` から **`(is_wave_only, −menu_score, object_id)`** に広げる（この 1 点は**設計を上書きする**）。`is_wave_only = (その対象の attrs["pivot_source"] == "WAVE")`（`"FRACTAL+WAVE"` などは False）。`False < True` なので、同じ `(kind, tf, side, k)` に波だけの対象とそれ以外の対象が両方ある時、代表は必ず「それ以外」の側になり、波だけの対象のトリガは `dup_of` が付く。波だけの対象しかない時は、その中の先頭が代表になる。
  - 波の生成の有無で、**波だけでない対象の `id`・`menu_score`・状態（設計 §8.7）を変えない**。波由来を吸収した時に変わってよいのは `attrs["pivot_source"]` の文字列だけ。
  - テスト `test_wave_source_never_changes_representative`: 波の生成を止めた時の `{(trigger.id, trigger.dup_of)}` と、波を入れた時の同じ集合から `is_wave_only` の対象のトリガを除いたものが**完全に一致**（6 場面＋乱数 200 窓、M5/M15/H1）。
  - 報告の主構成の表（設計 §5.6.3）は 2 通りを並べて出す: **「波だけの対象を除いた行」（`f_obj_src != "WAVE"`。設計の定義どおりで、事前登録の主結果はこちら）** と「全行」。除くのは表の集計だけで、因子表の行は消さない。
- 研究 §4.5 の別のしきい値は `Params` に `alt_r45_dt_tol_atr = 0.3`、`alt_r45_hs_head_atr = 0.5`、`alt_r45_tl_touch_atr = 0.2`、`alt_r45_tl_body_atr = 0.1` として置くだけ（どの生成器も読まない）。テスト `test_alt_params_unused`: これらを変えても `menu_json` が変わらない。

### 2.3 水準因子の共通形式とプラセボ

#### 2.3.1 型と生成（`structure/level_sets.py`、`structure/floor_pivots.py`）

```python
# src/fx_monitor/structure/level_sets.py
LevelFamily = Literal["ROUND", "PDHL", "PWHL", "PP_TRAD", "PP_FIB", "PP_CAM", "FIBR", "FIBE"]
PLACEBO_SEED: int = 20261222
PLACEBO_REPS: int = 200              # [提案] 登録する最終実行では 1000
LEVEL_TAU: float = 0.25              # near の基準（ATR 倍）。結果を見る前に固定 [研究 §2.4 の例]。level_factors.py はここから import する
FIB_PLACEBO_MAX_DRAWS: int = 200
# 水準の「出どころ」。同じ日足の H/L/C から機械的に決まる水準は 1 つの出どころとして数える（重なりの数え方 §2.3.2）
ORIGIN: dict[str, str] = {"ROUND": "ROUND", "PDHL": "DAY", "PP_TRAD": "DAY", "PP_FIB": "DAY", "PP_CAM": "DAY",
                          "PWHL": "WEEK", "FIBR": "WAVE", "FIBE": "WAVE"}          # 出どころは 4 種
# 式の上で必ず同じ値になる水準。Level としては出さない（floor_pivot_levels の辞書には残る）
PP_FIB_DUP: dict[str, str] = {"pp_fib_R3": "pp_trad_R2", "pp_fib_S3": "pp_trad_S2"}

@dataclass(frozen=True)
class Level:
    price: float
    level_type: str                  # 例 "round_00", "prev_day_high", "pp_trad_R1", "pp_cam_S3", "fibr_618", "fibe_1618"
    family: LevelFamily
    source: Literal["REAL", "PLACEBO"]
    rep: int                         # REAL は 0。PLACEBO は 0..PLACEBO_REPS−1
    valid_from_t: int                # この水準が分かった時刻（epoch 秒, UTC）。これより前の足では使えない
    valid_to_t: int | None           # 常に None。例外は ROUND のプラセボだけ（その取引週の終わり = 暦から決まる値で、未来の価格を使わない）
    anchor_key: str                  # 乱数のキー（下の表）
    fib_anchor: str | None = None    # FIBR/FIBE だけ: "WAVE_UP1"
    leg_i1: int | None = None        # FIBR/FIBE だけ: 基準の脚の終点の足 index（その tf の BarArray 上）
    leg_conf_i: int | None = None    # FIBR/FIBE だけ: 基準の脚の confirmed_at

@dataclass(frozen=True)
class PlaceboContext:                # placebo_levels が乱数以外に必要とする「その足で分かっている値」
    pip: float
    asof_t: int                      # 足 k の終値時刻（epoch 秒, UTC）
    day_h: float | None; day_l: float | None; day_c: float | None; day_t: int | None     # 最後に完成した NY 日足（なければ None）
    week_h: float | None; week_l: float | None; week_t: int | None                       # 最後に完成した W1
    leg: WaveLeg | None              # FIBR/FIBE の基準の脚（family がそれ以外の時は None）
    leg_tf: str | None               # その脚の時間足
    leg_atr: float | None            # atr14_tf[leg.confirmed_at]（設計の単純平均 ATR）

def placebo_rng(family: str, anchor_key: str, rep: int) -> np.random.Generator
    # seed = int.from_bytes(hashlib.sha256(f"{PLACEBO_SEED}|{family}|{anchor_key}|{rep}".encode()).digest()[:8], "big")
    # return np.random.default_rng(seed)
    # → データの長さや呼び出し順に依存しない。同じキーなら必ず同じ乱数（切り詰め不変）

def daily_bars_ny(bars: BarArray) -> BarArray        # 任意の日中足 → NY 17:00 区切りの D1（7 日ファイルの M5 でも使える）
def daily_bars_utc(bars: BarArray) -> BarArray       # UTC 0 時区切り（頑健性の確認専用。因子表には入れない）
def round_levels(ref_price: float, pip: float, asof_t: int, span_pips: float = 150.0) -> list[Level]
    # REAL だけを返す。valid_from_t = 0、valid_to_t = None、anchor_key = "ROUND"。asof_t はプラセボ側（placebo_levels）が取引週を決めるのに使う
def prev_period_levels(d1: BarArray, w1: BarArray, asof_t: int) -> list[Level]
def fib_levels(leg: WaveLeg, bars: BarArray, tf: str, *, suffix: str = "") -> list[Level]
    # FIBR 5 本＋FIBE 4 本を 1 回で返す（REAL）。level_type = f"fibr_{比率}{suffix}" / f"fibe_{比率}{suffix}"。
    # 中の段（level=1）の脚は suffix=""、大の段（level=2）の脚は suffix="_L"。
    # anchor_key = f"{tf}:{bars.t[leg.i0]}:{bars.t[leg.i1]}"、valid_from_t = bars.t_close[leg.confirmed_at]、
    # leg_i1 = leg.i1、leg_conf_i = leg.confirmed_at、valid_to_t = None
def placebo_levels(real: Sequence[Level], family: LevelFamily, rep: int, *, ctx: PlaceboContext) -> list[Level]
    # real = その family の REAL 水準（同じ足のもの）。返すのは同じ family の PLACEBO。作れない時は []（下の表）
def levels_asof(view: AsOfView, tf: str, *, reps: Sequence[int] = (0,)) -> list[Level]
    # 足 k（view の時点）で有効な REAL 全部＋指定 rep の PLACEBO 全部。
    # 「有効かどうか」は毎回その足で作り直して決める（最後に完成した日足・週足、last_impulse_leg）。
    # 「次の水準に置き換わる時刻」は未来の情報なので Level に書かない（valid_to_t は上の例外を除き常に None）

# src/fx_monitor/structure/floor_pivots.py
def floor_pivot_levels(h: float, l: float, c: float) -> dict[str, float]
    # キー: "pp_trad_P","pp_trad_R1".."pp_trad_R3","pp_trad_S1".."pp_trad_S3",
    #       "pp_fib_R1".."pp_fib_R3","pp_fib_S1".."pp_fib_S3", "pp_cam_R1".."pp_cam_R4","pp_cam_S1".."pp_cam_S4"
    # （pp_fib の P は pp_trad_P と同じ値なので出さない）
    # pp_fib_R3 / pp_fib_S3 は式の上で pp_trad_R2 / pp_trad_S2 と同じ値（P ± 1.000(H−L)）。この辞書には残すが、
    # levels_asof は PP_FIB_DUP のキーを Level にしない（PP_FIB の Level は R1,R2,S1,S2 の 4 本）
```

プラセボの乱数の引き方（**公平な比較のための決まり**）:

- **同じ日足から作る 4 family（`PDHL`・`PP_TRAD`・`PP_FIB`・`PP_CAM`）は、rep ごとに 1 つのずらし量を共有する。** `rng = placebo_rng("DAY", str(ctx.day_t), rep)`、`u = rng.uniform(0.15, 1.0) × rng.choice([−1, 1])`（この順で 2 回引く）、`shift = u × (day_h − day_l)`。4 family の全水準に**同じ** `shift` を足す。本物の水準どうしの「同じ値」「式で決まる間隔」が、プラセボ側でもそのまま保たれる（family ごとに別々にずらすと、本物にだけ機械的な重なりが残り、重なりの比較が算数の理由だけでずれる）。
- `PWHL` は `placebo_rng("WEEK", str(ctx.week_t), rep)` で同じ引き方（`week_h − week_l` を使う）。
- `ROUND`・`FIBR`・`FIBE` は下の表のとおり family ごと。
- テスト `test_placebo_preserves_coincidences`: 合成データの 50 日 × rep 0〜9 で、DAY の出どころの本物の水準の集合とプラセボの集合について、「価格が完全に同じ（`==`）水準の組の数」が等しい（どちらも 0 のはず。`PP_FIB_DUP` を Level にしていれば 2 になるので、それも 2 と 2 で等しいことを別の枝で確かめる）。隣り合う水準の間隔の並びも一致（許容 1e-12）。

| family | 本物の水準（その足で分かる情報だけ） | `valid_from_t` | 対のプラセボ（`rep` ごと。`u` などは `placebo_rng(family, anchor_key, rep)` から、表の順番で引く） | `anchor_key` |
|---|---|---|---|---|
| `ROUND` | 50 pip 刻みの格子。`round_00`（100 pip の倍数）と `round_50`。`ref_price ± 150 pips` | 本物: 常に有効（`0`）。プラセボ: `w0 = trading_week_start(ctx.asof_t)`（§2.5.2。日曜 17:00 NY）が `valid_from_t`、次の日曜 17:00 NY（`zoneinfo` で計算）が `valid_to_t` | 同じ 50 pip 間隔の格子を `off` pips ずらす。`off = rng.uniform(8.0, 42.0)`。`level_type` は `pb_round_00` / `pb_round_50`。ずらし量は**取引週ごと**に変わる（週の途中で変わらない） | 本物 `"ROUND"`。プラセボ `str(w0)`（取引週の開始の epoch 秒） |
| `PDHL` | 最後に完成した NY 日足の高値・安値 `prev_day_high` / `prev_day_low` | その D1 の `t_close` | 高値・安値を、上の **DAY 共有の `shift`** だけずらす | その D1 の `t`（整数を文字列に）。乱数の family 名は `"DAY"` |
| `PWHL` | 最後に完成した W1 の高値・安値 `prev_week_high` / `prev_week_low` | その W1 の `t_close` | 同じ引き方で W1 の `H − L` を使う | その W1 の `t`。乱数の family 名は `"WEEK"` |
| `PP_TRAD` | 下の式。`pp_trad_P, R1〜R3, S1〜S3` | 前日 D1 の `t_close`（次の D1 の完成まで有効） | (a) 一式を **DAY 共有の `shift`** だけずらす（`pb_pp_trad_*`）。(b) 係数入れ替え版 `P' = 0.45H + 0.20L + 0.35C` で同じ式を計算した `pb_ppcoef_*`（乱数なし）は、**`lvp_*` の因子列・`placebo_near_matrix`・重なりの数には入れない**（本数が倍になり公平でなくなるため）。`levels_asof` は返さず、水準タッチ研究（§2.3.5）だけが `ppcoef_levels(h, l, c) -> list[Level]` で作って別の行として比べる | その D1 の `t`（乱数の family 名は `"DAY"`） |
| `PP_FIB` | `pp_fib_R1, R2, S1, S2`（`R3`・`S3` は `PP_FIB_DUP` なので Level にしない） | 同上 | (a) だけ | 同上 |
| `PP_CAM` | `pp_cam_R1〜R4, S1〜S4` | 同上 | (a) だけ | 同上 |
| `FIBR` | `leg = last_impulse_leg(view.views[tf].wave, asof_i, level=1)`（トリガ時間足の**中の段** = 小の段の 1 つ上）。上昇脚（安値 `L` → 高値 `H`、`R = H − L`）で `level(r) = H − r × R`、`r ∈ (0.236, 0.382, 0.5, 0.618, 0.786)` → `fibr_236`…`fibr_786`。下降脚は鏡写し | `bars.t_close[leg.confirmed_at]` | 同じ脚で比率だけ乱数: `rng = placebo_rng("FIBR", anchor_key, rep)`。`r' = rng.uniform(0.15, 0.90)` を 1 つずつ引き、**すべての本物の比率 `r` について `|r' − r| × R >= 2 × LEVEL_TAU × ctx.leg_atr`** を満たすものだけ採る（価格の距離で、本物の near の帯の外にあること。比率の差で測らない）。5 個そろったら終わり。**引いた回数が `FIB_PLACEBO_MAX_DRAWS`（200）に達しても 5 個そろわなければ、その脚・その rep のプラセボは作らない（`[]`）**。`pb_fibr_0`…`pb_fibr_4`（小さい順）。`leg_i1`・`leg_conf_i` は本物と同じ値を入れる | `f"{tf}:{bars.t[leg.i0]}:{bars.t[leg.i1]}"` |
| `FIBE` | 同じ脚で `level(e) = L + e × R`、`e ∈ (1.272, 1.618, 2.0, 2.618)` → `fibe_1272`, `fibe_1618`, `fibe_2000`, `fibe_2618` | 同上 | `placebo_rng("FIBE", anchor_key, rep)`、`e' = rng.uniform(1.10, 2.80)`。採否の条件と打ち切りは FIBR と同じ（`|e' − e| × R >= 2 × LEVEL_TAU × ctx.leg_atr`、200 回まで）。4 個 | 同上 |

- `FIBR`/`FIBE` は「その足での `last_impulse_leg`」から毎回作り直す（次の推進の脚が確定した足からは、新しい脚の水準に自然に入れ替わる。`valid_to_t` は書かない）。脚がなければ水準なし（因子は `None`）。重なり確認用に**大の段（level=2）の脚**でも同じ計算をし（`fib_levels(..., suffix="_L")`）、`level_type` に `_L` を付ける（`fibr_618_L`）。family は同じ。`_L` のプラセボは `anchor_key` が違う（大の段の脚の端点）ので別の乱数になる。
- **分離できない脚**: rep 0 のプラセボが作れなかった family（FIBR または FIBE）は、その行の `lv_{F}_*` と `lvp_{F}_*` を**両方 `None`** にし、列 `lv_{F}_separable = 0` を立てる（作れた時は 1、脚がない時は None）。本物だけ残すと「プラセボと比べられない本物」が表に混ざるため。行は消さない。脚が短い（`R` が ATR の数倍しかない）と起きやすい。起きた率を報告に印字する。
- `valid_to_t` は切り詰め不変・決定性の比較の対象に**入れない**（比較する組は §2.3.3-6）。ROUND プラセボの `valid_to_t` は暦だけで決まるので切っても変わらないが、比較の組は 1 つに統一する。
- 0.5 はフィボナッチ比率ではないが慣習として入れる。0.786 を使い、0.764 は使わない（`factors` の事前登録に `fib_786_variant: "0.786"` と書く）。
- 3 点のエクスパンション（COP/OP/XOP）は今回入れない（検定数を増やさない）。

フロア・ピボットの式（研究 §2.3。`H, L, C` = 最後に完成した NY 日足）:

```
Traditional: P = (H + L + C) / 3;  R1 = 2P − L;  S1 = 2P − H;  R2 = P + (H − L);  S2 = P − (H − L)
             R3 = H + 2(P − L);    S3 = L − 2(H − P)
Fibonacci:   R1/S1 = P ± 0.382(H − L);  R2/S2 = P ± 0.618(H − L);  R3/S3 = P ± 1.000(H − L)
Camarilla:   k = 1.1 × (H − L);  R1/S1 = C ± k/12;  R2/S2 = C ± k/6;  R3/S3 = C ± k/4;  R4/S4 = C ± k/2
```

テストの数値例（`tests/structure/fixtures/floor_pivot_example.json` に入れる。許容 1e-9）: `H=1.1050, L=1.0950, C=1.1020` →
`pp_trad_P=1.1006666667, R1=1.1063333333, S1=1.0963333333, R2=1.1106666667, S2=1.0906666667, R3=1.1163333333, S3=1.0863333333`、
`pp_fib_R1=1.1044866667, R2=1.1068466667, R3=1.1106666667, S1=1.0968466667, S2=1.0944866667, S3=1.0906666667`、
`pp_cam_R1=1.1029166667, R2=1.1038333333, R3=1.1047500000, R4=1.1075000000, S1=1.1010833333, S2=1.1001666667, S3=1.0992500000, S4=1.0965000000`。

#### 2.3.2 共通形式の因子（`research/level_factors.py`）

```python
from fx_monitor.structure.level_sets import LEVEL_TAU, ORIGIN      # 定数は level_sets.py に 1 か所だけ
ROUND_NEAR_PIPS: float = 3.0
RANGE_BARS: dict[str, int] = {"M5": 288, "M15": 96, "H1": 24}    # 「直近レンジ」= 約 1 日

def level_factors(view: AsOfView, trg: Trigger, levels: Sequence[Level]) -> dict[str, int | float | str | None]
def placebo_near_matrix(view: AsOfView, trg: Trigger, reps: Sequence[int]) -> dict[str, np.ndarray]
    # キー: f"{F}_near_behind"、f"{F}_near_ahead"（F は 8 family）、"any_behind_count"、"any_ahead_count"。
    # 値: int8、長さ len(reps)。要素 = その rep のプラセボで level_factors を呼んだ時の lvp_ 側の値（None は −1）。
    # 中では rep ごとに levels_asof(view, trg.tf, reps=(rep,)) → level_factors(...) を呼ぶだけ（別の計算経路を作らない）
def placebo_summary(flag_real: np.ndarray, flags_rep: np.ndarray, r: np.ndarray, win: np.ndarray,
                    min_n: int = 30) -> dict[str, float | int | None]
    # flag_real: (n_trg,) の 0/1/−1、flags_rep: (n_trg, n_reps) の 0/1/−1、r: (n_trg,) の実現 R、win: (n_trg,) の 0/1。
    # 返り値キー: real_exp_r, real_win_rate, n_real, placebo_exp_r, placebo_win_rate, placebo_p, n_reps_used, n_reps_skipped（§2.3.3-3）
```

記号: `k` = トリガ足、`X` = トリガ時間足、`a = atr14_X[k]`（設計の単純平均 ATR）、`c = c_X[k]`、`pip`。`levels` は `valid_from_t <= t_close_k` かつ（`valid_to_t is None` または `t_close_k < valid_to_t`）のものだけ。

family `F`（8 種）と `P ∈ {"lv", "lvp"}`（`lv` = REAL、`lvp` = PLACEBO の rep 0）ごとに、水準を **3 つ**選ぶ（同距離は価格が低い方）:

- `Lv` = `c` に最も近い水準（側を問わない）。`type`・`side`・`first_touch`・`cluster` などに使う。
- `Lv_b` = **背中側**で最も近い水準（LONG: `price <= c` の中で最大。SHORT: `price > c` の中で最小）。なければ None。
- `Lv_a` = **進行方向側**で最も近い水準（LONG: `price > c` の中で最小。SHORT: `price <= c` の中で最大）。なければ None。

`near_behind` と `near_ahead` は `Lv_b`・`Lv_a` から**別々に**決める（1 本だけ選ぶと、水準の多い family では「すぐ後ろに水準、すぐ前にも水準」の時に片方しか立たず、family の本数で値が偏るため）。その family の水準が 1 本もなければ全部 `None`。`Lv_b`（`Lv_a`）だけが無い時は、その側の `dist_*` は None、`near_*` は 0。

| 列 | 型 | 定義 |
|---|---|---|
| `{P}_{F}_dist_pips` | F | `|c − Lv.price| / pip` |
| `{P}_{F}_dist_atr` | F | `|c − Lv.price| / a` |
| `{P}_{F}_near` | B | `dist_atr <= LEVEL_TAU` |
| `{P}_{F}_side` | C | `"SUP"`（`Lv.price <= c`）／`"RES"`（`Lv.price > c`） |
| `{P}_{F}_dist_behind_atr` | F | `|c − Lv_b.price| / a`。`Lv_b` がなければ None |
| `{P}_{F}_dist_ahead_atr` | F | `|c − Lv_a.price| / a`。`Lv_a` がなければ None |
| `{P}_{F}_near_behind` | B | `Lv_b` があり `dist_behind_atr <= LEVEL_TAU`。**背中を支える水準** |
| `{P}_{F}_near_ahead` | B | `Lv_a` があり `dist_ahead_atr <= LEVEL_TAU`。**進行方向の壁**（`near_behind` と同時に 1 になりうる） |
| `{P}_{F}_first_touch` | B | 走査の開始 `s`: `F ∈ {FIBR, FIBE}` なら足 `Lv.leg_i1 + 1`（脚の終点の次の足。確定を待つ間に通り過ぎた水準を「初接触」と数えないため）。それ以外は「`max(Lv.valid_from_t, trading_day_start(t_close_k))`（§2.5.2）以降に終値時刻が来る最初の足」。`j ∈ s..k−1` の実足で `l[j] − LEVEL_TAU×atr14[j] <= Lv.price <= h[j] + LEVEL_TAU×atr14[j]` を満たす足が 1 本もなければ 1。どの足も `<= k` なので先読みではない |
| `{P}_{F}_crossed_before_valid` | B | `F ∈ {FIBR, FIBE}` だけ（他は None）: `j ∈ Lv.leg_i1+1 .. Lv.leg_conf_i` の実足のどれかで `l[j] <= Lv.price <= h[j]`。**確定した時点で、もう通り過ぎていた水準**の印（浅い比率 23.6%・38.2% は、確定に `thr[1]` の戻りが要るので大抵 1 になる）。プラセボにも同じ式 |
| `{P}_{F}_type` | C | `Lv.level_type` |
| `{P}_{F}_cluster` | O | `Lv.price` から `LEVEL_TAU × a` 以内に水準を持つ **出どころ（`ORIGIN[family]`）の種類の数**（自分の出どころを含む。1〜4。同じ `source` の中で数える）。family の数ではない: 同じ日足から作る PDHL・PP_* は式でつながっているので、いくつ重なっても 1 |
| `{P}_{F}_near_round` | B | `Lv.price` が本物の 00/50 から `ROUND_NEAR_PIPS` 以内（`F == "ROUND"` の `lv` では常に 1 なので `None`） |
| `{P}_{F}_near_pdhl` | B | `Lv.price` が本物の前日高値・安値から `ROUND_NEAR_PIPS` 以内（`F == "PDHL"` の `lv` では `None`） |

全体の列:

| 列 | 型 | 定義 |
|---|---|---|
| `lv_any_behind_count`、`lvp_any_behind_count` | O | `{P}_{F}_near_behind == 1` の family を `ORIGIN` で出どころに直し、**出どころの種類の数**（0〜4）。8 family すべてが None なら None |
| `lv_any_ahead_count`、`lvp_any_ahead_count` | O | 同じく `near_ahead`（0〜4） |
| `lv_FIBR_separable`、`lv_FIBE_separable` | B | §2.3.1「分離できない脚」。1 = rep 0 のプラセボが作れた、0 = 作れなかった（その family の `lv_`・`lvp_` 列は None）、None = 脚がない。この 2 列は対のプラセボ列を持たない（`test_every_level_factor_has_placebo_twin` の例外として列名で除く） |
| `lv_band_share`、`lvp_band_share` | F | 区間 `[Lv.price − LEVEL_TAU×a, Lv.price + LEVEL_TAU×a]`（その `source` の全水準）の和集合が、`[min(l[k−R+1..k]), max(h[k−R+1..k])]`（`R = RANGE_BARS[X]`）に占める割合。0〜1。**これが大きい時は「近くに水準がある」が偶然でも成立する** |

- 種類を混ぜない: `level_type` は必ず持ち、報告は family ごと・`level_type` ごとの表を別に出す。
- 設計の `f_round_near`・`f_htf_wall_clear`・`f_fib_zone` は設計の定義のまま残す（二重に見えるが、定義が違うので別の列）。

#### 2.3.3 「本物は常に偽物と比べる」規則

1. 因子表には、本物 `lv_*` の列と**同じ式で計算した** `lvp_*`（rep 0）の列を必ず対で入れる。テスト `test_every_level_factor_has_placebo_twin`: 列名の集合で `lv_X` があれば `lvp_X` がある。
2. 本物とプラセボは**同じ関数** `level_factors` を通す（プラセボ専用の計算経路を作らない）。
3. 報告で `lv_*` の成績を出す時は、必ず同じ行に `lvp_*` の成績と、`rep 0..PLACEBO_REPS−1` のプラセボ分布を並べる。計算の道筋を固定する:
   - **作る場所**: 因子表を作る時（`fx-monitor-build`）に、代表トリガ（`dup_of is None`）ごとに `placebo_near_matrix(view, trg, range(PLACEBO_REPS))` を呼び、`data/research/runs/<run_id>/placebo_near.npz` に保存する。npz のキー: `trigger_ids`（文字列の配列、長さ n_trg、id 昇順）と、`placebo_near_matrix` の各キー（int8、形 `(n_trg, PLACEBO_REPS)`、None は −1）。
   - **成績の定義**（`placebo_summary`。出口・コスト場面・時間足ごとに 1 回。`r`・`win` は本物のトリガの `SimResult` — プラセボは**同じトリガ**を「その rep の印が 1 か」で選び直すだけで、トリガやシミュレーションは作り直さない）:
     `real_exp_r` = `flag_real == 1` の行の `r` の平均、`real_win_rate` = 同じ行の `win` の平均、`n_real` = その行数。
     rep `q` ごとに `exp_r_q` = `flags_rep[:, q] == 1` の行の `r` の平均。その行数が `min_n`（30）未満の rep は**使わない**（`n_reps_skipped` に数え、報告に「件数不足で外した rep: x 個」と印字）。
     `placebo_exp_r` = 使った rep の `exp_r_q` の平均、`placebo_win_rate` = 同じく勝率の平均、
     `placebo_p = (1 + #{使った rep q: exp_r_q >= real_exp_r}) / (n_reps_used + 1)`。`n_reps_used == 0` または `n_real < 30` なら 3 つとも None。
   - `report.assert_complete` は、キーが `lv_` で始まる因子の辞書に `placebo_exp_r`、`placebo_win_rate`、`n_reps_used`、`n_reps_skipped` が無いと例外。`placebo_p` は **family 単位の行（`lv_{F}_near_behind`・`lv_{F}_near_ahead`）× 主構成の出口・コスト場面**でだけ計算して印字する（§2.4.4 の H2p として登録簿に数える）。`level_type` ごと・他の出口の行は、差（本物 − プラセボ平均）と rep 間の 2.5%〜97.5% 点だけを出し、**p 値を出さない**（キー `placebo_p` を持たせない。`n_comparisons` が必須。§2.4.4）。
4. 「重なり n 個」の表（`lv_any_behind_count == n`）は、`lvp_any_behind_count == n` の表（rep 0）と、npz の `any_behind_count` から作った rep 全体の平均を横に並べる。数えるのは出どころの種類（§2.3.2）で、本物とプラセボは同じ `ORIGIN` と同じ `level_factors` を通る。
5. フィボ・ピボットがキリ番や前日高安の効果を借りていないかを見るため、`near_round == 0 かつ near_pdhl == 0` の行だけの表も出す。
6. テスト `test_placebo_deterministic`: 同じ入力で 2 回作ると全プラセボ水準が一致。データを途中で切っても（`slice(0, i+1)`）その時点の `levels_asof` が返す水準が一致。**比べる組は `(price, level_type, family, source, rep, valid_from_t, anchor_key)`**（`valid_to_t` は入れない）。`test_placebo_excludes_real_ratios`: 合成データの全脚 × rep 0〜19 で、作られた `pb_fibr_*`・`pb_fibe_*` のすべてが、すべての本物の水準から価格で `2 × LEVEL_TAU × leg_atr` 以上離れている。離せない台本（`R = 1.0 × leg_atr` の脚）では `placebo_levels` が `[]` を返し、`lv_FIBR_separable == 0` かつ `lv_FIBR_*`・`lvp_FIBR_*` が None。`test_placebo_near_matrix_matches_rep0`: `placebo_near_matrix(view, trg, [0])` の各値が因子表の `lvp_*` 列（rep 0）と一致。`test_near_behind_and_ahead_independent`: LONG で 0.24 ATR 後ろと 0.20 ATR 前に同じ family の水準を置くと `near_behind == 1` かつ `near_ahead == 1`。`test_cluster_counts_origins`: 前日高値と `pp_trad_R1` と `pp_cam_R3` を同じ価格帯に置いても `cluster == 1`、そこにキリ番が重なると 2。

#### 2.3.4 フィボの 3 つの基準（項目 13）

| `fib_anchor` | どこ | 誰が使う | 変更 |
|---|---|---|---|
| `WINDOW60` | 既存 `live/indicators.py: compute_fib_levels`（窓の最高値・最安値） | 従来経路（`MarketAnalysisPackV2`） | なし。触らない |
| `DOW_MAJOR` | 設計 §8.6 `structure/fib.py: trend_leg` | 手順 13、`f_fib_zone`、`c_triple` | なし。`FibLeg` に `anchor: str = "DOW_MAJOR"` を足すだけ |
| `WAVE_UP1` | §2.3.1 の `FIBR`/`FIBE` | `lv_FIBR_*`、`lv_FIBE_*`、プラセボ、水準タッチ研究 | 追加 |

#### 2.3.5 水準タッチ研究（`research/level_study.py`。トリガとは独立。**実 M1 が必要**）

研究 §2.4〜2.5 の Osler 型の測定です。登録簿では仮説 `H5` として数えます。

```python
@dataclass(frozen=True)
class LevelTouch:
    family: str; level_type: str; source: str; rep: int
    t_touch: int; price: float; side: Literal["SUP", "RES"]
    bounce15: bool | None; bounce30: bool | None
    mfe_pips: float | None; mae_pips: float | None      # 到達後 30 分の最大順行・逆行（反発方向を正）
    near_round: bool; near_pdhl: bool; hour_utc: int; day_id: int

def day_ids(t_utc: np.ndarray) -> np.ndarray             # NY 17:00 区切りの日の通し番号（trading_day_start を使う。§2.5.2）
def level_spans(levels_by_bar: Mapping[int, Sequence[Level]], t_close: np.ndarray) -> list[tuple[Level, int, int]]
    # levels_by_bar[k] = 足 k の levels_asof の結果（M5 で作る）。水準の同一性は (family, level_type, source, rep, anchor_key)。
    # 返り値 (Level, from_t, to_t): from_t = 初めて返った足の t_close、to_t = 返らなくなった最初の足の t_close（最後まで有効なら最後の足の t_close）。
    # to_t は「後から分かった区間」だが、到達の判定に使うのは from_t <= t < to_t の足だけで、その足の時点で水準は既に分かっている
def find_touches(m1: BarArray, spans: Sequence[tuple[Level, int, int]], reach_frac: float = 0.0001) -> list[LevelTouch]
def placebo_test(real: Sequence[LevelTouch], placebo: Sequence[LevelTouch], metric: str = "bounce15",
                 min_stratum_n: int = 20) -> dict[str, float | int | None]
    # 条件をそろえて比べる（研究 §2.5-4）。層 = (hour_utc // 4, side) の 12 層。
    #   使う層 = 本物の件数 >= min_stratum_n かつ プラセボ（全 rep 合計）の件数 >= min_stratum_n。
    #   w_s = 使う層の中での本物の件数の割合。rep q について
    #   D_q = Σ_s w_s × (real_rate_s − placebo_rate_{s,q})    （rep q がその層に 1 件も無ければ、その層を除いて w を割り直す）
    #   placebo_p = (1 + #{q: D_q <= 0}) / (reps + 1)         （層をそろえた上で、プラセボが本物以上だった rep の割合）
    # 返り値キー: real_rate, n_real, placebo_mean（層をそろえた加重平均）, diff_weighted（D_q の平均）, placebo_p,
    #             n_strata_used（0 なら placebo_p と diff_weighted は None）,
    #             real_ci_lo, real_ci_hi（day_id のブロック・ブートストラップ、n=2000、seed=0）,
    #             raw_placebo_mean（層をそろえない単純な平均。参考として並べるだけ）
```

- 到達: 水準が有効な間の実 M1 足で、`|c − Lv.price| <= reach_frac × Lv.price` に**外側から**入った足（直前の実足の終値は範囲の外。その側が `side`）。同じ水準への次の到達は 15 分以上あけて数える。
- 反発: `t_touch + 15 分`（30 分）の M1 終値が元の側にある（`side == "SUP"` なら `c > Lv.price`）。足がなければ `None`。
- 必要件数の目安（報告に印字）: 56% と 60% を見分けるには 1 群あたり約 2,400 回（研究 §2.5-9。同じ日の接触は独立でないので下限）。
- 判定は反発率ではなく、設計どおりコスト後の期待値（トリガの因子表の方）で行う。この研究は「水準そのものに何かあるか」の参考。
- 層をそろえる理由: 本物の前日高安は前日のレンジの端にあり、ずらしたプラセボは片方がレンジの内側・片方が外側に来る。到達する時刻と近づき方が系統的に違うので、単純な率の比較は水準の効果と時刻の効果を混ぜる。12 層（4 時間 × 側）は最小限の調整で、これで十分かは未確認。
- テスト `test_placebo_test_stratified`: 手作りの到達 200 件で、時刻の分布だけが違い層の中の率が同じ本物とプラセボを与えると `diff_weighted` が 0（許容 1e-12）で、`raw_placebo_mean != real_rate`。`n_strata_used` が期待どおり。

### 2.4 よくある指標の因子・グループ・グループ数での重なり

#### 2.4.1 追加の指標系列（`structure/indicators_extra.py`）

`stoch_k`・`stoch_d`・`tenkan`・`kijun`・`span_a`・`span_b`・`er20`・`bb_width` は「窓だけで決まる」計算（切り詰めても同じ値）。**`macd_hist` だけは別**: 設計の再帰型の MACD／EMA から作るので、設計の再帰型指標の規則（1,300 本の切り出しで相対誤差 1e-6 まで）を引き継ぐ。

```python
@dataclass(frozen=True)
class IndicatorExtra:
    stoch_k: np.ndarray; stoch_d: np.ndarray        # スロー(14,3,3): raw%K=100×(c−LL14)/(HH14−LL14)、%K=raw の SMA3、%D=%K の SMA3。HH==LL は NaN
    tenkan: np.ndarray; kijun: np.ndarray           # (HH9+LL9)/2、(HH26+LL26)/2
    span_a: np.ndarray; span_b: np.ndarray          # 足 j の雲 = 足 j−26 で計算した (tenkan+kijun)/2 と (HH52+LL52)/2  ← 26 本前の値。先読みなし
    er20: np.ndarray                                # 効率比 |c[j]−c[j−20]| / Σ_{i=j−19..j}|c[i]−c[i−1]|。分母 0 は NaN
    bb_width: np.ndarray                            # (bb_up − bb_lo) / bb_mid（設計の IndicatorSeries から）
    macd_hist: np.ndarray                           # macd − macd_signal
def compute_extra(bars: BarArray, ind: IndicatorSeries) -> IndicatorExtra
```

`TFView` に `indx: IndicatorExtra` を足します。SMA50/100/200・EMA21 などの「同じ情報の別期間」は足しません（研究 §1.0: 同じグループの中身は重複する）。

#### 2.4.2 追加の因子（LONG で記述。SHORT は鏡写し。記号は設計 付録C と同じ。`None` は `None` のまま）

| 因子 | 型 | 定義 | グループ | 投票 |
|---|---|---|---|---|
| `f_sma20_side` | B | `c[k] > sma20_X[k]` | TREND | ○ |
| `f_ma_po` | B | `sma20 > sma75 > ema200`（足 `k`）かつ `sma20[k] > sma20[k−5]` かつ `sma75[k] > sma75[k−5]` | TREND | ○ |
| `f_ma_gc_recent` | B | `j ∈ k−9..k` のどれかで `sma20[j] > sma75[j]` かつ `sma20[j−1] <= sma75[j−1]` | TREND | — |
| `f_ichi_tk` | B | `tenkan[k] > kijun[k]` | TREND | — |
| `f_ichi_kumo` | O | `c[k] > max(span_a[k], span_b[k])` → 1、`< min(...)` → −1、他 → 0。二値化 `== 1` | TREND | ○ |
| `f_ichi_chikou` | B | `c[k] > c[k−26]` | TREND | — |
| `f_wave_dow_s`、`_m`、`_l` | O | `wave_dow_state(view.views[X].wave, bars, k, level)`: UP → 1、DOWN → −1、MIXED → 0、UNKNOWN → None。二値化 `== 1` | TREND | `_m` だけ ○ |
| `f_bb_pctb` | F | `(c[k] − bb_lo[k]) / (bb_up[k] − bb_lo[k])`。二値化 `<= 0.2` | MEAN_REVERSION | — |
| `f_bb_rev2s` | B | `l[k] <= bb_lo[k]` かつ `c[k] > bb_lo[k]` かつ `bb_width[k] <= bb_width[k−3]` | MEAN_REVERSION | ○ |
| `f_ma_dev_low` | B | `(c[k] − sma20[k]) / a <= −1.5` [提案] | MEAN_REVERSION | ○ |
| `f_rsi_os` | B | `rsi14[k] <= 30` | MEAN_REVERSION | ○ |
| `f_stoch_os_cross` | B | `stoch_k[k] > stoch_d[k]` かつ `stoch_k[k−1] <= stoch_d[k−1]` かつ `stoch_k[k−1] <= 20` | MEAN_REVERSION | — |
| `f_rsi_50` | B | `rsi14[k] > 50` | MOMENTUM | ○ |
| `f_macd_zero` | B | `macd[k] > 0` | MOMENTUM | ○ |
| `f_macd_cross_recent` | B | `j ∈ k−9..k` のどれかで `macd[j] > macd_signal[j]` かつ `macd[j−1] <= macd_signal[j−1]` | MOMENTUM | — |
| `f_macd_hist_up3` | B | `macd_hist[k] > macd_hist[k−1] > macd_hist[k−2] > macd_hist[k−3]` | MOMENTUM | ○ |
| `f_wave_bos` | B | `f_wave_dow_m == 1` かつ、`P` = 中の段の最後の確定高値（`conf[1] <= k`）の価格として、`j ∈ k−2..k` のどれかで `c[j] > P` かつ `c[j−1] <= P` | STRUCTURE | ○ |
| `f_wave_choch` | B | `f_wave_dow_m == −1` かつ、同じ `P`（下降中の戻り高値）を同じ条件で終値が上抜け | STRUCTURE | — |
| `f_wave_sweep` | B | `Q` = 小の段の最後の確定安値（`conf[0] <= k − 3`）の価格。`j ∈ k−2..k` のどれかで `l[j] < Q` かつ `c[j] > Q` かつ `Q − l[j] <= 0.5 × atr14[j]` | STRUCTURE | — |
| `f_wave_nwave` | B | 小の段の最後の確定ピボット 3 つが `P0("L"), P1("H"), P2("L")`（すべて `conf[0] <= k`）で、`P1 − P0 >= 2 × ws.thr[0][P1.conf[0]]`（`ws = view.views[X].wave`。しきい値を因子側で計算し直さない）、`0.25 <= (P1 − P2)/(P1 − P0) <= 0.80`、`c[k] > P1 + 0.1 × a` | STRUCTURE | ○ |
| `f_wave_nwave_prov` | B | 同じ規則で `P2` に**仮の先端**（`provisional_tip(…, k, 0)` が "L" の時）を使う。名前のとおり「仮」。投票には使わない | STRUCTURE | — |
| `f_wave_leg_impulse` | B | 中の段の最後の確定脚が `up` かつ `impulse is True`。`impulse is None` なら None | STRUCTURE | ○ |
| `f_wave_spans_gap` | B | 小の段の最後の確定脚の `spans_gap` | META | — |
| `f_pin`、`f_engulf` | B | 設計 `f_confirm_kind` が `PIN` / `ENGULF`（指示列の別名。新しい計算はしない） | PATTERN | ○ |

研究 §1 のうち今回入れないもの（理由: 検定数を増やさない／データがない／定義が流派で割れる）: グランビル 8 法則、オーダーブロック、FVG、エリオット、フラッグ、はらみ足、セッション初動レンジ、アジアレンジ、仲値（EUR/USD では弱い）、ティック出来高（データなし）、金利差・リスク環境の自動取得（司令塔メモ §2.11 に手入力欄だけ）。`docs/DECISIONS.md` に「未採用の因子と理由」として列挙します。これらは因子カタログから消したのではなく、次の登録済み仮説の候補です。

#### 2.4.3 グループの対応と `c_groups`（`research/factor_groups.py`）

```python
Group = Literal["TREND", "MEAN_REVERSION", "MOMENTUM", "STRUCTURE", "PATTERN", "LEVEL", "TIME",
                "VOLATILITY", "FUNDAMENTAL", "COST", "META"]
COUNTED_GROUPS: tuple[str, ...] = ("TREND", "MEAN_REVERSION", "MOMENTUM", "STRUCTURE", "PATTERN", "LEVEL",
                                   "TIME", "VOLATILITY", "FUNDAMENTAL")          # 9 個。COST と META は数えない
FACTOR_GROUP: dict[str, Group]            # 因子表の全列（f_*, lv_*, lvp_*, c_*, g_*, grp_*）→ グループ。1 列 1 グループ
    # 決まり: lv_* → "LEVEL"。lvp_* → "LEVEL"（Group に「プラセボ」という値は作らない。lvp_* は level_prefix="lvp" の時だけ投票する）。
    #         grp_*、c_groups、c_groups_known、c_groups_tech、c_groups_tech_known、c_groups_placebo、c_groups_levelonly、
    #         その他の c_*、g_* → "META"
FUND_GROUP: str = "FUNDAMENTAL"
TECH_GROUPS: tuple[str, ...] = tuple(g for g in COUNTED_GROUPS if g != FUND_GROUP)        # 8 個
GROUP_VOTERS: dict[str, tuple[str, ...]]  # グループ → 投票する二値列（下の表）
def group_votes(row: Mapping[str, object], *, level_prefix: str = "lv") -> dict[str, int | None]
def count_groups(votes: Mapping[str, int | None], groups: Sequence[str] = COUNTED_GROUPS) -> tuple[int, int]
    # (groups のうち成立したグループ数, 判定できたグループ数)。None のグループは「成立」に数えない
```

| グループ | 属する列（設計 付録C の列を含む） | 投票する列（二値化後。向きは「トリガの方向に有利」が 1） |
|---|---|---|
| TREND | `f_htf_*_align`、`c_htf_align`、`f_tf_dow_align`、`f_next_dow_align`、`f_ma_side`、`f_ma_slope`、`f_ema200_side`、§2.4.2 の TREND | `f_htf_h4_align`、`f_tf_dow_align`、`f_ma_side`、`f_ma_slope`、`f_ema200_side`、`f_sma20_side`、`f_ma_po`、`f_ichi_kumo`、`f_wave_dow_m` |
| MEAN_REVERSION | §2.4.2 の MEAN_REVERSION | `f_bb_rev2s`、`f_ma_dev_low`、`f_rsi_os` |
| MOMENTUM | `f_rsi_div`、`f_macd_div`、`f_confirm_body`、`f_power_candle`、§2.4.2 の MOMENTUM | `f_rsi_50`、`f_macd_zero`、`f_macd_hist_up3`、`f_confirm_body` |
| STRUCTURE | `f_obj_kind`、`f_obj_src*`、`f_obj_touches3`、`f_line_*`、`f_inside_converging`、`f_converging_break`、`f_channel_boundary`、`f_buildup`、`f_break_body50`、`f_retest_single`、`f_stop_beyond_swing`、`f_wave_*`（`f_wave_dow_*` と `f_wave_spans_gap` を除く） | `f_obj_touches3`、`f_line_grade_a`、`f_buildup`、`f_wave_bos`、`f_wave_nwave`、`f_wave_leg_impulse` |
| PATTERN | `f_pattern_complete`、`f_confirm_kind`、`f_pin`、`f_engulf` | `f_pattern_complete`、`f_pin`、`f_engulf` |
| LEVEL | `f_role_reversal`、`f_round_near`、`f_htf_wall_clear`、`f_fib_zone`、`lv_*`、`lvp_*`（どちらも `FACTOR_GROUP` では `"LEVEL"`。`lvp_*` は比較用で、`level_prefix="lvp"` の時だけ投票する） | `f_role_reversal`、`f_htf_wall_clear`、`f_fib_zone`、`{level_prefix}_ROUND_near_behind`、`{level_prefix}_PDHL_near_behind`、`{level_prefix}_PP_TRAD_near_behind`、`{level_prefix}_FIBR_near_behind` |
| TIME | `f_session`、`f_hour_utc`、`f_fix_window`、`f_month_end`、`f_rollover`、`f_week_edge`、`f_fixed_thin_day`（§2.5.3） | `f_time_liquid`（§2.5.3） |
| VOLATILITY | `f_squeeze_before`、`f_shock_clear`、§2.6 の列 | `f_shock_clear`、`f_vol_mid`、`f_atr_ge_5x_spread` |
| FUNDAMENTAL | `f_event_clear60`、`f_event_clear30`、§2.5.3 のイベント・祝日の列、`f_brief_*` | `f_event_clear60`、`f_ev_s_clear`、`f_post_event_clear`、`f_holiday_clear`、`f_brief_aligned` |
| COST | `f_stop_ge_5x_cost`、`f_stop_ge_2x_cost`、`f_spread_model_pips` | —（数えない） |
| META | `f_menu_score`、`f_llm_*`、`c_*`、`g_*`、`grp_*`、`f_wave_spans_gap`、`f_calendar_status`、`f_calendar_age_h` | —（数えない） |

`group_votes` の規則（グループごと）:

```
vals = 投票する列の値のうち None でないもの
vals が空            → None（そのグループは判定不能）
mean(vals) >= 0.5    → 1（成立）
それ以外             → 0
```

- 列: `grp_TREND` … `grp_FUNDAMENTAL`（各 1/0/None）、`c_groups`（9 グループのうち 1 の数。0〜9）、`c_groups_known`（None でない数。0〜9）、**`c_groups_tech`**（`TECH_GROUPS` の 8 グループのうち 1 の数。0〜8。`count_groups(votes, TECH_GROUPS)`）、**`c_groups_tech_known`**（同じ 8 グループのうち None でない数）、`c_groups_placebo`（`level_prefix="lvp"` で同じ計算。LEVEL の投票から `f_role_reversal`・`f_htf_wall_clear`・`f_fib_zone` を除き、`lvp_*` の 4 列だけにしたもの）と、それと公平に比べるための `c_groups_levelonly`（`lv_*` の 4 列だけで LEVEL を投票したもの）。
- 「過半数」は当てはめではなく固定の規則 **[提案]**。投票する列の一覧と規則は `research_state/prereg/factors_v2_addendum.json` に最初の実行前に書く（項目: 設計 §5.4 と同じ＋`group`、`voter: bool`、`source: research_default`）。
- 設計の `c_triple`・`c_five`・`score`・`f_menu_score` は**そのまま**。`c_groups` は横に並ぶ追加の数え方。
- **FUNDAMENTAL を分けて数える理由**: 出典つきの過去カレンダーが整うまで（フェーズ7 の時点の状態）、FUNDAMENTAL の投票列はすべて None になり、`grp_FUNDAMENTAL` はほぼ全行で None。9 グループがそろった行だけで傾きを見ると、表が空になるか、祝日の行だけになる。そこで事前登録する統計量は `c_groups_tech` にし、`grp_FUNDAMENTAL`（1／0／None）は**表の別の軸**として持つ（§2.4.4・§2.10）。`c_groups`（0〜9）の列は残す。
- テスト: `test_every_factor_has_exactly_one_group`（因子表の全列が `FACTOR_GROUP` にあり、`lvp_*` はすべて `"LEVEL"`、`grp_*` と `c_groups*` はすべて `"META"`）、`test_c_groups_tech_ignores_fundamental`（FUNDAMENTAL の投票列を全部 None／全部 1 にしても `c_groups_tech` が同じ）、`test_group_vote_rule`（手作りの 6 行で期待値と一致）、`test_c_groups_counts_groups_not_factors`（TREND の投票列を全部 1 にしても `c_groups` は 1 しか増えない）。

#### 2.4.4 分析への追加（設計 §5.6.3 に足すだけ。順番は変えない）

| 追加 | 内容 | 検定数（登録簿に数える） |
|---|---|---|
| H1 に追加 | **登録する統計量は `c_groups_tech`**（0〜8）の値ごとの勝率・損益分岐勝率・期待値（R と pips）・件数・ぶれ幅と、その傾き（設計 H1 と同じ方法）。傾きの計算に使うのは `c_groups_tech_known == 8` の行（8 グループのどれかが判定不能な行は、この**集計**から外して件数を印字する。因子表の行は消さない）。`c_groups`（0〜9）・全行版・`grp_FUNDAMENTAL` 別は参考の表として並べる（§2.10。検定しない）。横に `c_groups_levelonly` 対 `c_groups_placebo` | 時間足ごと 1（計 3） |
| H2 の族 | 追補の二値列（`f_*` の新規、`lv_*_near_behind`、`lv_*_near_ahead`、`grp_*`）を設計 H2 の族に**加える**（族は 1 つのまま、BH q=0.10）。`lvp_*` は検定せず比較にだけ使う | 列数 × 3 |
| H0(iii)（新規） | 時間帯・方向一致のランダム入場との比較 `p_real_ge`（§2.9）。**主構成（`T1_BREAK_RETEST` × 主軸の出口 × `AUTO ×1.0`）でだけ**計算する | 時間足ごと 1（計 3） |
| H2p（新規） | 因子表の水準因子のプラセボ順位 `placebo_p`（§2.3.3-3）。family 単位の行（8 family × `near_behind`／`near_ahead`）× 主構成でだけ計算。1 族として BH q=0.10 | 8 × 2 × 3 = 48 |
| H5（新規） | §2.3.5 の水準タッチ研究。family ごとに `placebo_p`（層をそろえた版）。8 family を 1 族として BH q=0.10 | 8 |
| H6（新規・探索） | 出口グリッド（§2.8）とコストの場面（§2.7）の横並び。規則づくりには使えない（「探索」と表示）。**p 値は出さない** | `len(EXIT_SPECS) × 5 × 3 × N_EXIT_COST_SCENARIOS` = 18 × 5 × 3 × 2 = **540**（トリガ 5 種 × 時間足 3 × コスト場面 `AUTO ×1.0`・`MANUAL ×1.0`）。`exits_v1.json` から出口を外した時は外した後の数 |

**p 値を出す場所を限る決まり（数え漏れを作らない）:**

1. 報告に印字する p 値は、登録簿に行がある検定のものだけ。`report.assert_complete` は、キー `p_real_ge`・`placebo_p`・その他 `p_` で始まるキー・`_p` で終わるキーを持つ辞書に `registry_id`（登録簿の行の id）が無いと例外。
2. `p_real_ge` は H0(iii) の 3 個だけ。`placebo_p` は H2p の 48 個と H5 の 8 個だけ。それ以外の行（出口の横並び表、`level_type` ごとの水準の表、内訳の表）は **差とぶれ幅だけ**を出し、p 値のキーを持たせない。
3. 探索の表（H6 と、`level_type` ごとの水準の表、環境・時間帯の内訳）には、表のすぐ上に次の文を印字する: **「この表は N 個の比較です。効果がなくても約 N×0.05 個は 5% 水準で当たります」**（`N` = その表の行数 × 並べた列の組の数。小数は四捨五入）。`report.assert_complete` は、`"exploratory": true` を持つ表の辞書にキー `n_comparisons`（整数、1 以上）が無いと例外。
4. **探索の表から規則を作らない。** 出口グリッドで一番良く見えた出口を使いたい時は、その 1 つを**新しい単独の主仮説**として登録簿と `research_state/prereg/` に書き（結果を見た後であることも書く）、**VALIDATION の期間でだけ**評価する。DESIGN の期間（設計 §5.6.1 の `split_of`）で見た数字は根拠に数えない。ロックボックスは設計どおり最後まで触らない。

族が大きくなるほど 1 つの因子が「支持」に届きにくくなります。これは意図した副作用です（研究 §3.4）。支持の条件（設計 H2 の 4 条件）は緩めません。

### 2.5 ファンダメンタル・時間の因子と、2 つの固定ゲート

#### 2.5.1 カレンダーの追記保存と区分（`market/calendar_archive.py`、`tools/calendar_snapshot.py`）

```python
ARCHIVE_ROOT = Path("research_state/calendar_archive")
Tier = Literal["S", "A", "B", "C", "HOLIDAY"]

@dataclass(frozen=True)
class Snapshot:
    path: Path; fetched_at_utc: int
    cover_from_utc: int; cover_to_utc: int      # この保存分が「予定を知っている」と言える区間 [from, to)。中身から決める（下）
    n_outside_cover: int                        # 区間の外にあるイベントの数（0 のはず。0 でなければ報告に印字）
    events: tuple[EconomicEvent, ...]

def cover_week(events: Sequence[EconomicEvent]) -> tuple[int, int]
    # 配信は日曜〜土曜の 1 週間（ISO 週 = 月〜日 ではない）。取得時刻は中身の目印にならない
    #（手元の data/calendar/ff_weekly.json は fetched_at_utc が 2026-05-04 だが、中身は 2026-12-21〜25 のイベント）。
    # m = イベントの starts_at_utc の中央値（件数が偶数なら下側の中央の 1 件。平均しない）
    # d = m を America/New_York に直した暦の日付。s = d 以前で最も近い日曜（d が日曜なら d）
    # cover_from_utc = 「s の 00:00（America/New_York）」を UTC の epoch 秒にしたもの（zoneinfo。固定の時差を足さない）
    # cover_to_utc   = 「s + 7 日の 00:00（America/New_York）」を同じく UTC に（夏時間の切り替え週は 7×86400 秒にならない）
    # events が空なら ValueError
def fetch_weekly_calendar_safe(*, timeout_seconds: int = 15,
                               fetcher: Callable[..., list[EconomicEvent]] | None = None) -> tuple[list[EconomicEvent], str]
    # fetcher が None なら既存 fx_monitor.offline.forex_factory_calendar.fetch_weekly_calendar を呼ぶ（引数はテスト用の差し替え口）。
    # try: ... except Exception as exc: return ([], f"FAILED: {type(exc).__name__}")
    #   ※ Exception を丸ごと捕捉する（BaseException は捕捉しない = KeyboardInterrupt などは通す）。
    #     既存コードは応答が JSON の辞書（エラー本文）や辞書でない要素の時に AttributeError を、途中で切れた時に
    #     http.client.IncompleteRead を出し、どちらも RuntimeError / ValueError / OSError ではない。
    # 返ったものが list でない、または要素に EconomicEvent でないものがある → ([], "FAILED: bad_payload")
    # 空のリスト → ([], "FAILED: empty")。成功は (events, "FETCHED")。この関数から例外を外に出さない。
def save_snapshot(events: Sequence[EconomicEvent], fetched_at_utc: datetime, root: Path = ARCHIVE_ROOT) -> Path
    # events が空なら ValueError("empty events")（黙って何もしない、をやめる。返り値は必ず実在する Path）。
    # ファイル名 ff_<cover_from を UTC の YYYYMMDD>_<fetched を UTC の YYYYMMDDTHHMMSSZ>.json。既にあれば FileExistsError（上書きしない）。
    # 中身は既存 save_cached_calendar と同じ形（schema_version "ff_weekly_v1"、fetched_at_utc、events）。cover_* はファイルに書かず、読む時に cover_week で毎回計算する。
def load_snapshots(root: Path = ARCHIVE_ROOT) -> list[Snapshot]          # fetched_at_utc 昇順。壊れたファイルは飛ばして件数を返り値とは別にログへ
def calendar_asof(snapshots: Sequence[Snapshot], t_utc: int, *, max_age_h: int = 12) -> tuple[str, int | None, tuple[EconomicEvent, ...]]
    # 使える保存分 = fetched_at_utc <= t_utc（未来に取得した保存分は使わない）かつ cover_from_utc <= t_utc < cover_to_utc。
    # その中で fetched_at_utc が最新の 1 つだけを使う（複数の保存分を混ぜない）。
    # 返り値 (status, age_h, events)。age_h = (t_utc − fetched_at_utc) // 3600。
    # status: "KNOWN"（age_h <= max_age_h）/ "STALE"（それより古いが区間の中）/ "UNKNOWN"（使える保存分なし。events は ()）
def to_design_events(snap: Snapshot) -> tuple[Event, ...]
    # 設計 §7.3 の Event へ変換。**USD と EUR の行だけ**（他通貨は捨てる）:
    # Event(ts_utc=int(e.starts_at_utc.timestamp()), currency=e.currency, impact=e.impact, name=e.title,
    #       source=f"ff_archive:{snap.path.name}", checked_by="code")
def event_tier(title: str, currency: str, impact: str) -> Tier
```

設計 §7.3 の型とのつなぎ（**設計の型は消さず、末尾にフィールドを足すだけ**）:

```python
# src/fx_monitor/market/events.py（設計）への追加
@dataclass(frozen=True)
class CalendarResult:
    status: CalendarStatus; events: tuple[Event, ...]
    asof_status: Literal["KNOWN", "STALE", "UNKNOWN"] = "UNKNOWN"     # 追補。関門・因子が読むのはこちら
    age_h: int | None = None                                           # 追補。保存分の経過時間。履歴由来は None

# src/fx_monitor/market/calendar_archive.py
def calendar_for_row(t_utc: int, snapshots: Sequence[Snapshot], hist: CalendarResult,
                     coverage: Sequence[CoverageEntry]) -> CalendarResult      # 研究表の 1 行が使うカレンダー（下の規則）
```

| 設計の `status` | `asof_status` | `events` |
|---|---|---|
| `OK`（ライブ。`load_live_calendar`） | `calendar_asof` の `KNOWN` か `STALE` | `to_design_events(その保存分)` |
| `UNAVAILABLE`（取得失敗・空・使える保存分なし） | `UNKNOWN` | `()` |
| `NOT_APPLIED`（履歴が空、または健全性検査を通らない） | `UNKNOWN` | `()` |
| `SOURCED_HISTORY`（履歴） | **行ごとに決める**: 下の「履歴の範囲」を満たす `t` だけ `KNOWN`、それ以外は `UNKNOWN` | 履歴の行 |

- `load_live_calendar(now_utc)`（設計 §7.3）の実装: `fetch_weekly_calendar_safe` → `"FETCHED"` かつ 1 件以上なら `save_snapshot`（直近の保存分が 10 分以内なら取得しない）→ `load_snapshots` → `calendar_asof(snaps, now)` → 上の表で `CalendarResult` にする。
- **研究表の行は保存分を混ぜない**（`calendar_for_row`）: (1) `calendar_asof(snapshots, t_close_k)` が `UNKNOWN` でなければ、**その 1 つの保存分だけ**を使う（`status=OK`、`asof_status` はその値、`age_h` つき）。同じ週の別の保存分・後から取得した保存分は読まない（同じイベントが複数の保存分に載り、時刻や重要度が後で直されることがあるため。後の保存分の時刻を使うと先読みになる）。(2) そうでなく `hist.status == SOURCED_HISTORY` なら履歴（`history_events.csv`）を使い、`asof_status` は下の「履歴の範囲」で決める。(3) どちらでもなければ `UNKNOWN`。**保存分と履歴の両方がある `t` では保存分が勝つ。**
- 設計の `load_history_events` の引数は変えない（保存分を履歴に取り込まないので `archive_root` は足さない）。設計の健全性検査（値幅 2 倍の行が 90% 以上）は `history_events.csv` の行のうち **`event_tier(...) == "S"` または `impact == "HIGH"` の行だけ**で率を出す（LOW・MEDIUM・祝日の行は読み込むが 90% の分母・分子に入れない。全行を入れると通らなくなる）。対象の行が 0 件なら `NOT_APPLIED`。
- テスト `test_calendar_for_row_uses_asof_snapshot_only`: 同じ週の保存分 2 つ（2 つ目があるイベントの時刻を 30 分後ろへ直している）で、2 つ目の `fetched_at` より前の行は古い時刻を、後の行は新しい時刻を見る。保存分と履歴の両方がある行は保存分を使う。

履歴の範囲（`research_state/history_events_coverage.json`。**「行が無い」と「イベントが無い」を区別するためのファイル**）:

```python
CoverageFamily = Literal["NFP", "US_CPI", "FOMC", "ECB", "ALL_HIGH_MEDIUM", "HOLIDAY"]
S_FAMILIES: tuple[str, ...] = ("NFP", "US_CPI", "FOMC", "ECB")
@dataclass(frozen=True)
class CoverageEntry: family: CoverageFamily; start_utc: int; end_utc: int; source: str     # [start, end)
def load_coverage(path: Path = Path("research_state/history_events_coverage.json")) -> list[CoverageEntry]
def covered(coverage: Sequence[CoverageEntry], family: str, t_utc: int) -> bool
```

- ファイルの形: `[{"family": "FOMC", "start_utc": "2024-01-01T00:00:00Z", "end_utc": "2025-01-01T00:00:00Z", "source": "<URL かファイル名>"}]`。**空のリスト `[]` で始める**。意味は「この期間のこの種類のイベントは `history_events.csv` に**全部**入っている」という申告。
- 書いてよい人: `history_events.csv` と同じ規則（owner が開いた公式ページを `source` に持つ時だけ。実装者は記憶から書かない。`source` が空の行は読み込み時に拒否）。例外は `NFP` だけで、規則で生成した期間について `source="rule_generated_unverified"` の行を実装者が書いてよい。
- 規則で生成する NFP の行は、`name="Non-Farm Employment Change"`、`currency="USD"`、`impact="HIGH"`、`source="rule_generated_unverified"`、`checked_by="code"` に固定する（`event_tier` の規則 2 に当たる表記にするため）。
- 研究表での `asof_status`（履歴を使う行）: **4 つの S の種類（`S_FAMILIES`）すべてに、`t` を含む範囲がある時だけ `KNOWN`**。1 つでも欠ければ `UNKNOWN`（区分 S の列 `f_ev_s_*`・`g_event_s`・`f_top_tier_today`・`f_days_to_next_s` は None）。NFP だけの履歴では、CPI や FOMC の発表時刻が「イベントなし」に見えてしまうので `KNOWN` にしない。
- 区分 A・B の列（`f_ev_a_*`・`f_ev_b_*`・`f_post_event_regime`・`f_post_event_clear`）と設計の `f_event_clear60/30` は、`ALL_HIGH_MEDIUM` の範囲が `t` を含む時だけ値を持ち、それ以外は None。祝日の列は `HOLIDAY` の範囲が `t` を含む時だけ（§2.5.3）。保存分（配信の 1 週間分）を使う行は、6 種類とも範囲内として扱う。
- テスト `test_nfp_only_history_is_unknown`: NFP の行と NFP の範囲だけがある履歴で、NFP の 10 分前の行も、CPI の時刻の行も、`f_calendar_status == "UNKNOWN"`、`g_event_s` は UNKNOWN（PASS でない）、`f_ev_s_clear is None`。4 種類の範囲を足すと `KNOWN` になり、NFP の 10 分前が BLOCK。規則で生成した NFP の行の `event_tier` が `"S"`。

- `tools/calendar_snapshot.py`（`fx-monitor-calendar-snapshot = "fx_monitor.tools.calendar_snapshot:main"`。`pyproject.toml` への行の追加はこのモジュールを作るフェーズ4a で行う）: `fetch_weekly_calendar_safe` → 状態が `"FETCHED"` かつ `len(events) > 0` の時だけ `save_snapshot` を呼ぶ。直近の保存分が 10 分以内なら取得しない（配信元の取得制限の報告: 5 分に 2 回まで。研究 §4b.6・未確認）。失敗時は日本語で「カレンダーを取得できませんでした。今日は『不明』として扱います」と出して終了コード 1。
- 既存 `offline/forex_factory_calendar.py`・`live/calendar_service.py`・`data/calendar/ff_weekly.json`（上書き型のキャッシュ）は**そのまま**。従来経路は今までどおり動く。設計 §7.3 の `load_live_calendar` は `fetch_weekly_calendar_safe` と `calendar_asof` を使って実装する（上の「つなぎ」）。
- 保存分は履歴（`history_events.csv`）に**取り込まない・混ぜない**。研究表は行ごとに `calendar_for_row` で「その時点で持っていた 1 つの保存分」を読む。**実装者が日付を記憶から打ち込まない規則は変わらない。**
- 保存先をコミット対象（`research_state/`）にする理由: `data/` は git に無視され消える。週次配信は翌週以降取り直せない。ただし配信元の利用規約は未読（研究 §4b.6）。`docs/DECISIONS.md` に「規約未確認。個人利用・低頻度・再配布しない前提。リポジトリが公開なら owner の判断で `.gitignore` に入れる」と書く（§5 の未解決 3）。

`event_tier` の規則（上から順に、最初に当たったもの）。語の当て方は 1 つに固定する: `has(word) = re.search(r"\b" + re.escape(word) + r"\b", title.lower()) is not None`（**単語の境界つき**。ただの部分一致だと `ifo` が `uniform` に当たる）。表の「title が … を含む」はすべて `has(...)` のこと。

| 順 | 条件 | 区分 |
|---|---|---|
| 1 | `impact == "HOLIDAY"` | HOLIDAY |
| 2 | `currency == "USD"` かつ **`has("adp")` でない**（民間の雇用統計 `ADP Non-Farm Employment Change` を NFP と取り違えないため）かつ title が `non-farm employment change` / `cpi`（`Core CPI m/m` も当たる）/ `federal funds rate` / `fomc statement` / `fomc press conference` のどれかを含む | S |
| 3 | `currency == "EUR"` かつ title が `main refinancing rate` / `monetary policy statement` / `ecb press conference` | S |
| 4 | `currency ∈ {USD, EUR}` かつ title が `core pce price index` / `ism manufacturing pmi` / `ism services pmi` / `retail sales` / `advance gdp` / `flash manufacturing pmi` / `flash services pmi` / `cpi flash estimate` / `testifies` | A |
| 5 | `currency ∈ {USD, EUR}` かつ `impact == "HIGH"` | A |
| 6 | `currency ∈ {USD, EUR}` **かつ**（`impact == "MEDIUM"` **または** title が `unemployment claims` / `jolts` / `adp` / `ifo` / `zew` / `meeting minutes` のどれかを含む）。通貨の条件は語の条件にもかかる（他通貨の `Monetary Policy Meeting Minutes` は C） | B |
| 7 | それ以外 | C |

- 表の語のうち、手元の `data/calendar/ff_weekly.json`（50 件。この改訂でファイルを読んだ時点）に当たる title があるのは次の 6 つです: `Core PCE Price Index m/m`（USD, HIGH）、`Unemployment Claims`（USD, LOW）、`ADP Weekly Employment Change`（USD, LOW）、`Monetary Policy Meeting Minutes`（AUD と JPY, LOW）、`BOJ Core CPI y/y`（JPY, LOW）、`Tokyo Core CPI y/y`（JPY, MEDIUM）。後ろの 3 つは通貨が USD/EUR でないので区分 C。このほか語には当たらないが規則 5・6 に当たるものとして `Final GDP q/q`（USD, HIGH → A。同じ title が GBP, LOW にもあり、そちらは C）、`Final GDP Price Index q/q`（USD, MEDIUM → B）、祝日の行（`Bank Holiday`、`German Bank Holiday` など）があります。**区分 S の語は 1 つも実物を見ていません。他の文字列は未確認**（配信の実際の表記と違う可能性あり）。実装者は保存分がたまったら、区分 S の語が 1 件も当たらない月があれば台帳に `TIER_KEYWORDS: NOT_CHECKED` と書き、推測で語を足さず owner に見せる。区分 S/A/B の分け方自体も慣習で未検証（研究 §4b.2）。
- テスト（`tests/market/test_calendar_archive.py`）:
  - 区分（`(title, currency, impact) → 期待`）: `("Core PCE Price Index m/m","USD","HIGH") → A`、`("Final GDP q/q","USD","HIGH") → A`、`("Final GDP q/q","GBP","LOW") → C`、`("Final GDP Price Index q/q","USD","MEDIUM") → B`、`("Unemployment Claims","USD","LOW") → B`、`("ADP Weekly Employment Change","USD","LOW") → B`、`("Monetary Policy Meeting Minutes","JPY","LOW") → C`、`("BOJ Core CPI y/y","JPY","LOW") → C`、`("Bank Holiday","USD","HOLIDAY") → HOLIDAY`、`("Non-Farm Employment Change","USD","HIGH") → S`、`("ADP Non-Farm Employment Change","USD","HIGH") → A`（規則 2 に当たらず規則 5）、`("Uniform Something","USD","LOW") → C`（`ifo` に当たらない）。
  - 取得: 偽の `fetcher` が (a) HTML 文字列を読んだ時の `json.JSONDecodeError` を出す、(b) `AttributeError` を出す（応答が `{"error": "rate limited"}` の時の既存コードの挙動）、(c) `http.client.IncompleteRead` を出す、(d) `[1, 2]` を返す、(e) `[]` を返す — のどれでも `fetch_weekly_calendar_safe` は例外を出さず、状態が `"FAILED"` で始まる。(d) は `"FAILED: bad_payload"`、(e) は `"FAILED: empty"`。加えて、`urllib.request.urlopen` を差し替えて本文 `{"error":"rate limited"}` と `[1,2]` を返す 2 例を既存の `fetch_weekly_calendar` 経由で通し、どちらも `"FAILED"`。
  - 保存: `save_snapshot([])` が `ValueError`、同じ名前への 2 回目が `FileExistsError`（上書きしない）、ファイル名が `ff_<cover_from>_<fetched>.json` の形。
  - 対象週: 手元の `ff_weekly.json` を読ませると `cover_from_utc` が `2026-12-20T05:00:00Z`（日曜 00:00 NY）、`cover_to_utc` が `2026-12-27T05:00:00Z`、`n_outside_cover == 0`。
  - as-of: 未来に取得した保存分を使わない。日曜 21:00 UTC に取得した保存分（その週の中身）は、その週の水曜に `KNOWN` か `STALE`（`max_age_h` による）で `UNKNOWN` ではない。**前の週の金曜に取得した保存分しかない時、日曜 22:30 UTC は `UNKNOWN`**。月曜に取得した保存分は、次の日曜 22:00 UTC に `UNKNOWN`。

#### 2.5.2 時計（`market/clock.py`。時刻の直書き禁止。全部 `zoneinfo` で現地時刻から計算）

```python
def session_label(t_utc: int) -> Literal["OVERLAP", "LONDON", "NY", "TOKYO", "OFF"]     # 設計 付録C f_session と同じ定義
def fix_window(t_utc: int) -> Literal["LONDON_FIX", "NY_CUT", "TOKYO_FIX", "NONE"]
    # Europe/London 16:00 ±15 分 / America/New_York 10:00 ±15 分 / Asia/Tokyo 09:55 ±10 分。重なったらこの順で先勝ち
def is_rollover(t_utc: int) -> bool          # America/New_York 16:45〜18:15
def is_week_edge(t_utc: int) -> bool         # 設計 §5.2 の「週の最初/最後の 2 時間」と同じ
def is_month_end(t_utc: int) -> bool         # ny_date で、その月の最後の 2 営業日（営業日 = 月〜金。祝日は見ない [提案]）
def fixed_thin_day(t_utc: int) -> bool       # ny_date が 12/24〜1/2、または米感謝祭（11 月の第 4 木曜。規則で計算）
def ny_date(t_utc: int) -> date              # America/New_York の**暦の日付**（0 時〜24 時）
def trading_day_start(t_utc: int) -> int     # t 以前で最も近い「America/New_York 17:00」の epoch 秒（t がちょうど 17:00 ならその時刻）= **取引日**の開始
def trading_week_start(t_utc: int) -> int    # t 以前で最も近い「America/New_York 日曜 17:00」の epoch 秒 = 取引週の開始
```

**「NY の日」は 2 種類あり、混ぜない。** どちらを使うかは下の表で固定する:

| 意味 | 関数 | 使う場所 |
|---|---|---|
| 暦の日付（NY の 0 時〜24 時） | `ny_date` | `is_month_end`、`fixed_thin_day`、`f_top_tier_today`、`f_holiday_thin`、`f_fixed_thin_day`、`cover_week`（§2.5.1） |
| 取引日（NY 17:00 で切り替わる。設計の D1 と同じ） | `trading_day_start` | `first_touch`（§2.3.2）、`f_day_range_used`（§2.6）、`day_ids`（§2.3.5）、`daily_bars_ny`（§2.3.1）、`n_rollovers`（§2.7） |
| 取引週（NY 日曜 17:00） | `trading_week_start` | ROUND のプラセボ（§2.3.1） |

テスト（`tests/market/test_clock.py`。期待値は UTC。すべて `zoneinfo` で求めた値で、実装では直書きしない）:

- フィックスの窓の中心（`fix_window` がその時刻で該当の値を返し、±15 分の外では返さない）:

  | NY／ロンドンの日付 | `LONDON_FIX` の中心 | `NY_CUT` の中心 | 状況 |
  |---|---|---|---|
  | 2027-03-10 | 16:00 UTC | 15:00 UTC | 両方とも冬時間 |
  | 2027-03-20 | 16:00 UTC | **14:00 UTC** | 米国だけ夏時間（動くのは NY_CUT だけ。2 つの間隔は 2 時間） |
  | 2027-04-02 | 15:00 UTC | 14:00 UTC | 両方とも夏時間 |
  | 2026-10-28 | 16:00 UTC | 14:00 UTC | 欧州は冬時間に戻り、米国はまだ夏時間 |
  | 2026-11-05 | 16:00 UTC | 15:00 UTC | 両方とも冬時間 |

- `ny_date` と `trading_day_start`（2027-01-04 は月曜。NY 17:00 = 22:00 UTC）: `2027-01-04T21:59:00Z` → `ny_date == date(2027, 1, 4)`、`trading_day_start == 2027-01-03T22:00:00Z`。`2027-01-04T22:01:00Z` → `ny_date == date(2027, 1, 4)`（暦の日付は変わらない）、`trading_day_start == 2027-01-04T22:00:00Z`（取引日は変わる）。`trading_week_start` はどちらも `2027-01-03T22:00:00Z`。
- `is_rollover`・`session_label`・`is_week_edge` の境界が、夏時間の切り替え前後（米国 3 月第 2 日曜・11 月第 1 日曜、欧州 3 月・10 月の最終日曜）で現地時刻どおり。
- 感謝祭の日付（2026-11-26、2027-11-25）で `fixed_thin_day` が True、その前日・翌日は False。12/23 は False、12/24 と 1/2 は True、1/3 は False。

#### 2.5.3 因子（`research/factors.py` に追加。`events` は `calendar_asof` または出典つき履歴）

`cal` = その行のカレンダー状態。**`cal == "UNKNOWN"` の時、イベントに依存する列はすべて `None`**（「イベントなし」の 0 にしない）。

| 因子 | 型 | 定義 | グループ |
|---|---|---|---|
| `f_calendar_status` | C | `CalendarResult.asof_status`。研究表: `calendar_for_row(t_close_k, …)`（§2.5.1）— 保存分があればその `KNOWN`／`STALE`、履歴なら「4 つの S の種類すべての範囲が `t` を含む」時だけ `"KNOWN"`、それ以外 `"UNKNOWN"`（**「その週に行が 1 件ある」では KNOWN にしない**）。ライブ: `calendar_asof` の status | META |
| `f_calendar_age_h` | F | 保存分の経過時間。履歴由来は None | META |
| `f_ev_s_pre`、`f_ev_a_pre`、`f_ev_b_pre` | C | その区分の USD/EUR イベントで、`t_close_k` より後の最も近いものまでの分 `m`: `PRE_0_15`（`0 <= m < 15`）、`PRE_15_30`、`PRE_30_60`、`PRE_60_120`、`NONE`（120 以上、またはなし） | FUNDAMENTAL |
| `f_ev_s_post`、`f_ev_a_post`、`f_ev_b_post` | C | `t_close_k` 以前の最も近いものからの分: `POST_0_5`、`POST_5_15`、`POST_15_30`、`POST_30_60`、`POST_60_120`、`NONE` | FUNDAMENTAL |
| `f_ev_s_min_to`、`f_ev_s_min_since` | F | 上の分数そのもの（24 時間以内になければ None） | FUNDAMENTAL |
| `f_ev_s_clear` | B | `not event_s_block(t_close_k, events)`（§2.5.4 の関数。`g_event_s` と**同じ関数**を呼ぶ）。カレンダーが UNKNOWN なら None | FUNDAMENTAL |
| `f_post_event_regime` | B | 区分 S または A の発表から 0〜60 分 | FUNDAMENTAL |
| `f_post_event_clear` | B | `not f_post_event_regime` | FUNDAMENTAL |
| `f_top_tier_today` | B | `ny_date(t_close_k)` と同じ暦の日付（`ny_date(ev.ts_utc)`）に区分 S のイベントがある | FUNDAMENTAL |
| `f_days_to_next_s` | F | 次の区分 S までの日数。保存分・履歴の範囲に次がなければ None | FUNDAMENTAL |
| `f_holiday_thin` | B | **カレンダーが UNKNOWN（または履歴で `HOLIDAY` の範囲が `t` を含まない）なら必ず None**（`fixed_thin_day` でも None。暦だけで分かる部分は下の `f_fixed_thin_day` に分ける）。それ以外: `fixed_thin_day(t)` が True、または `ny_date(t_close_k)` と同じ暦の日付に USD/EUR の `HOLIDAY` 行がある → 1、どちらでもない → 0（祝日の行は時刻が仮なので終日扱い） | FUNDAMENTAL |
| `f_holiday_clear` | B | `not f_holiday_thin`（None は None） | FUNDAMENTAL |
| `f_fixed_thin_day` | B | `fixed_thin_day(t_close_k)`（12/24〜1/2 と米感謝祭。**カレンダーを使わない**ので常に 0 か 1）。投票には使わない | TIME |
| `f_hour_utc` | C | 0〜23（内訳の軸。検定はしない） | TIME |
| `f_fix_window` | C | `fix_window(t_close_k)` | TIME |
| `f_month_end` | B | `is_month_end` | TIME |
| `f_rollover` | B | `is_rollover` | TIME |
| `f_week_edge` | B | `is_week_edge` | TIME |
| `f_time_liquid` | B | `session_label ∈ {LONDON, NY, OVERLAP}` かつ `not is_rollover` かつ `fix_window == "NONE"` | TIME |
| `f_spread_model_pips` | F | `spread_pips(t_close_k, cost, events)`（設計 §5.3。モデル値であって実測ではない） | COST |
| `f_spread_owner_pips` | F | `owner_log.csv` に同じ `trigger_id` の `spread_pips` があればその値。なければ None | COST |
| `f_brief_bias`、`f_brief_risk` | C | §2.11。フォワード分だけ。それ以外 None | FUNDAMENTAL |
| `f_brief_aligned` | B | §2.11 | FUNDAMENTAL |

- 設計の `f_event_clear60`・`f_event_clear30`（HIGH の前後 60/30 分）は定義をそのまま残す（値を持つ条件だけ §2.5.1 の `ALL_HIGH_MEDIUM` の範囲に従う）。
- こうする理由: 過去カレンダーが無い間、`f_holiday_clear` だけが「年末年始と感謝祭の行で 0、他は None」になると、FUNDAMENTAL グループが判定できる行がちょうど祝日の行だけになり、グループ数の表が祝日だけの表になる。
- `NEWS_SURPRISE`（結果 − 予想の符号）は因子表に入れない。司令塔メモの `last_surprise` に事後入力し、報告の事後分析表だけが読む（研究 §4b.4-10）。
- 報告は必ず「指標の内（`f_ev_s_clear == 0` または `f_post_event_regime == 1`）」「外」「不明（None）」の 3 つに分けた表を出す。「不明」を「外」に混ぜない。

#### 2.5.4 2 つの固定ゲート（設計 §5.5 への追加。既存の 7 関門は 1 つも変えない）

```python
GateKey = Literal["g_htf", "g_event", "g_crisis", "g_convergence", "g_rr", "g_data", "g_fund",
                  "g_event_s", "g_calendar"]                       # 末尾の 2 つが追加
FIXED_GATES: tuple[str, ...] = ("g_event_s", "g_calendar")

# 設計 §5.5 の GateResult.source に値を 1 つ足す（既存の 2 つの値と、既存 7 関門の source は変えない）
#   source: Literal["doctrine", "owner", "fixed"]
#   g_event_s と g_calendar は source="fixed"。画面の表示は「固定ゲート（取引しない時間帯）」。
#   「ドクトリン由来・未検証」の表示は source="doctrine" の関門にだけ付ける（固定ゲートには付けない）

S_BLOCK_PRE_MIN: int = 30; S_BLOCK_POST_MIN: int = 60; S_BLOCK_POST_LONG_MIN: int = 120     # [提案]
LONG_POST_WORDS: tuple[str, ...] = ("fomc", "federal funds rate", "main refinancing rate",
                                    "monetary policy statement", "press conference")          # FOMC・ECB。has() で当てる（§2.5.1）
def event_s_block(t_utc: int, events: Sequence[Event]) -> bool
    # 区分 S の各イベント ev について m = (t_utc − ev.ts_utc) / 60（分。負 = 発表前）。
    # W = S_BLOCK_POST_LONG_MIN（ev.name が LONG_POST_WORDS のどれかに当たる時）/ S_BLOCK_POST_MIN（それ以外）
    # −S_BLOCK_PRE_MIN < m < W を満たす ev が 1 つでもあれば True
    # 境界は両側とも「含まない」: ちょうど 30 分前（m == −30）は False、ちょうど 60 分後（m == 60）は False、FOMC のちょうど 120 分後は False
    # カレンダーが UNKNOWN の時はこの関数を呼ばず、関門は UNKNOWN・因子は None
```

| 関門 | 規則 | ライブでの上限 | 研究表の列 |
|---|---|---|---|
| `g_event_s` | `event_s_block(t_close_k, events)` が True → BLOCK、False → PASS。区分 S のイベントの **30 分前〜60 分後**（FOMC・ECB は 120 分後まで。境界の時刻そのものは PASS）**[提案。研究 §4b.4 の出発点・慣習で根拠なし]**。`asof_status == "UNKNOWN"` → UNKNOWN | `WAIT_EVENT_CLEAR`（UNKNOWN の時は `UNKNOWN`） | PASS=1 / BLOCK=0 / UNKNOWN=None |
| `g_calendar` | `CalendarResult.asof_status` が `UNKNOWN`（取得失敗・空・対象週の外・履歴未適用・履歴の範囲が 4 種類そろわない）→ BLOCK。`STALE` は PASS だが理由文に経過時間を出す | `UNKNOWN`（「カレンダー不明のため出しません」） | KNOWN/STALE=1 / UNKNOWN=0 |

- 「固定」の意味: (1) 最初からライブで上限をかける関門はこの 2 つを**必ず含む**。(2) 設計 Q10（効果がなかった関門を外すか）の対象にしても、この 2 つは owner の明示の決定なしに外さない。(3) 画面の表示は「固定ゲート（取引しない時間帯）」。設計の他の関門の表示「ドクトリン由来・未検証」は変えない。
- **研究表では行を消さない**（設計 §2.1）。固定ゲートも列です。報告は主要な表を「全行」と「固定ゲートの外側（`g_event_s == 1` かつ `g_calendar == 1`）」の 2 通りで並べる。過去のカレンダーが未整備の間は外側が 0 件になるので、その時は「固定ゲートの外側: 0 件（過去カレンダー未整備。過去検証では未適用）」と印字する。
- 設計の `g_event`（HIGH の前後 60 分）は残す。`g_event_s` と重なるが、定義が違うので両方を列に持ち、どちらが効くかは測る。
- それ以外の時間帯（区分 A・B、ロールオーバー、フィックス、祝日）は**ゲートにしない**。因子として記録し、表に判断させる（研究 §4b.4）。
- テスト: 区分 S の 29 分前で BLOCK・**ちょうど 30 分前で PASS**・31 分前で PASS、発表の瞬間（`m == 0`）で BLOCK、59 分後で BLOCK・**ちょうど 60 分後で PASS**・61 分後で PASS（FOMC・ECB 以外の S）、FOMC の 119 分後で BLOCK・**ちょうど 120 分後で PASS**、`g_event_s`・`g_calendar` の `source == "fixed"` で既存 7 関門の `source` が変わらない、カレンダー UNKNOWN で `g_event_s` が UNKNOWN かつ `g_calendar` が BLOCK、どちらが BLOCK でも研究表の行が残る、`derive_status` が `g_calendar` BLOCK で `UNKNOWN` を返す、`f_ev_s_clear` と `g_event_s` が同じ関数を呼んでいる。

### 2.6 ボラティリティ・トレンド/レンジのラベル（`research/regime.py`）

```python
def vol_rank(view: TFView, k: int, days: int = 20, min_obs: int = 10) -> float | None
def regime_factors(view: AsOfView, trg: Trigger, cost: CostModel, events: EventSet | None) -> dict[str, int | float | str | None]
```

| 因子 | 型 | 定義 |
|---|---|---|
| `f_vol_rank` | F | `atr14_X[k]` の順位（0〜1）。比較相手は「`bars.t[k] − d × 86400`（`d = 1..40`）と同じ始値時刻の実足」のうち新しい方から最大 20 本の `atr14`。10 本未満なら None。順位 = 比較相手のうち `<= atr14_X[k]` の割合（夏時間の切り替え直後は 1 時間ずれた時刻と比べることになる。そのまま） |
| `f_vol_regime` | C | `LOW`（< 0.20）／`MID`（0.20〜0.80）／`HIGH`（0.80 超〜0.95）／`EXTREME`（0.95 超）**[提案]** |
| `f_vol_mid` | B | `f_vol_regime ∈ {MID, HIGH}` |
| `f_er20` | F | `indx.er20[k]` |
| `f_tr_regime` | C | `TREND`（`f_er20 >= 0.30`）／`RANGE`（それ未満）**[提案]** |
| `f_day_range_used` | F | （`trading_day_start(t_close_k)`（§2.5.2。NY 17:00 区切りの取引日）以降に始値時刻が来る実足から足 `k` までの最高値 − 最安値）÷（直近 20 本の完成 D1 の `h − l` の平均）。D1 が 20 本なければ None |
| `f_rv_ratio` | F | `mean(TR[k−11..k]) / mean(TR[k−95..k])` |
| `f_vol_contracting` | B | `f_rv_ratio < 0.7` |
| `f_atr_ge_5x_spread` | B | `atr14_X[k] / pip >= 5 × f_spread_model_pips`（研究 §4c.5 のゲート案を因子として記録。ゲートにはしない） |

グループはすべて VOLATILITY（`f_tr_regime`・`f_er20` も VOLATILITY に置く。TREND の投票と二重に数えないため）。報告の内訳（設計 §5.6.5 本体）に `f_vol_regime` × `f_tr_regime`（8 マス）と `f_hour_utc`（24 マス）を足す。n < 30 のマスは表示しない（設計の規則）。

### 2.7 コストモデルへの追加（設計 §5.3 の `CostModel` の**末尾**にフィールドを足す）

```python
@dataclass(frozen=True)
class CostModel:
    spread_day_pips: float = 0.6
    spread_night_pips: float = 1.0
    spread_rollover_pips: float = 2.5
    slip_entry_pips: float = 0.2
    slip_stop_pips: float = 0.5
    multiplier: float = 1.0
    # ---- 追補で追加（既定値は「設計と同じ動き」になる値）----
    spread_hourly_pips: tuple[float, ...] | None = None   # UTC 0〜23 時の 24 個。None なら day/night を使う
    entry_delay_min: int = 0                              # 手動発注の遅れ（分）
    slip_manual_pips: float = 0.0                         # 手動発注の追加の滑り
    swap_long_pips_per_night: float | None = None         # 買い持ちで NY 17:00 を 1 回またぐごとの損益（pips。受け取りは正）。None = 計上しない
    swap_short_pips_per_night: float | None = None        # 売り持ちの同じ値。既定値は用意しない（実測がないため。値を作らない）

ZERO_COST = CostModel(0.0, 0.0, 0.0, 0.0, 0.0, 1.0)       # 設計のまま（追加フィールドは既定値）
COST_AUTO = CostModel()                                   # 設計の既定
COST_MANUAL = dataclasses.replace(CostModel(), entry_delay_min=1, slip_manual_pips=0.3)   # [提案・未確認]
```

`spread_pips` の優先順位（設計の (1)(2)(3) に (1.5) を挟むだけ）:

1. 出典つきイベントの前後 5 分、NY 16:55〜18:05、NY 日曜 17:00〜19:00 → `rollover`（設計どおり）。
2. `spread_hourly_pips is not None` → `spread_hourly_pips[UTC の時]`。
3. UTC 7〜20 時 → `day`、それ以外 → `night`（設計どおり）。

約定規則への追加（設計 §5.3 の 1 と 2 だけ変わる。他は設計どおり）:

- ENTRY の 1 分足 = `t >= trigger.t_close_k + 60 × entry_delay_min` の最初の実 1 分足。`t_close_k + 60 × entry_delay_min` から 10 分以内になければ `NO_DATA`。
- `se = (slip_entry_pips + slip_manual_pips) × multiplier × pip`。
- **同じ 1 分足で損切りと利確の両方に届いたら `STOP`**（設計 §5.3-5。項目 2 の要求は既に満たされている）。
- スワップ: `swap_*_pips_per_night` が None でない時だけ、`pips` に `n_rollovers × その値` を足し、`r` も同じ分だけ動かす。None（既定）なら何も足さない。

`SimResult`（設計 §5.3）の**末尾**に足すフィールド（すべて既定値つき。設計の既存フィールドの順番と意味は変えない）:

```python
    spread_entry_pips: float | None = None   # spread_pips(entry_t, cost, events)。ENTRY が無い結果（NO_DATA など）は None
    mfe_pips: float | None = None            # mfe_r × risk_pips（設計の mfe_r が None なら None）
    mae_pips: float | None = None            # mae_r × risk_pips
    hold_min: float | None = None            # (exit_t − entry_t) / 60。どちらかが None なら None
    cost_scenario: str = "AUTO"              # "MANUAL"（cost.entry_delay_min > 0 または cost.slip_manual_pips > 0 の時）／"AUTO"（それ以外）。simulate が cost から決める。引数は増やさない
    n_rollovers: int = 0                     # entry_t < T <= exit_t を満たす「America/New_York 17:00」の時刻 T ごとに、
                                             # T の NY の曜日が水曜なら 3、それ以外は 1 を足した合計（水曜は 3 日分のスワップが付く慣行）。ENTRY が無ければ 0
    stop_inside_spread: bool = False         # §2.8。損切りが最初からスプレッドの内側にあった
```

テストの数値例（`sim_examples_addendum.json` に 1 フィールド 1 例。pip = 0.0001、`COST_AUTO`、UTC 12 時台 = `day`）: `spread_entry_pips == 0.6`。`risk_pips = 10.0`、`mfe_r = 0.5`、`mae_r = −0.3` の時 `mfe_pips == 5.0`、`mae_pips == −3.0`。`entry_t = 1_800_000_000`、`exit_t = 1_800_000_900` の時 `hold_min == 15.0`。`COST_AUTO` で `cost_scenario == "AUTO"`、`COST_MANUAL` で `"MANUAL"`、`dataclasses.replace(CostModel(), slip_manual_pips=0.1)` でも `"MANUAL"`。**ENTRY が水曜 16:50（NY）、決済が同じ日の 17:10（NY）の時 `n_rollovers == 3`**。火曜 16:50 → 17:10 は 1。月曜 10:00 → 月曜 15:00 は 0。火曜 16:50 → 木曜 17:10 は 1 + 3 + 1 = 5。

**import の向き（循環させない）**: `research/costs.py` は `research/sim.py` から `CostModel` と `spread_pips` を import する。`research/sim.py` は `research/costs.py` を **import しない**。`EventSet` は設計どおり `market/events.py`。フェーズ5 で作る順番: (1) `sim.py` の `CostModel` に末尾フィールド → (2) `costs.py` → (3) `exits.py` → (4) `simulate` の変更（出口・遅れ・末尾フィールド）。`costs.py` のうち他に何も要らない純関数は `breakeven_win_rate_fixed` と `breakeven_win_rate_net` の 2 つだけ。

```python
# src/fx_monitor/research/costs.py
def breakeven_win_rate_fixed(target_pips: float, stop_pips: float, cost_pips: float) -> float
    # p = (L + c) / (W + L)。W・L は**コストを入れる前の値幅**で、コストを勝ちからも負けからも引く数え方（研究 §3.3）。
    # 研究の表を再現するための関数。**シミュレータの表の横には出さない**（§2.8 の数え方と違い、並べるとコストを二重に数える）
def breakeven_win_rate_net(target_pips: float, stop_pips: float, slip_stop_pips: float) -> float
    # p = (L + ss) / (W + L + ss)。§2.8 の数え方（利確・損切りを約定価格から測る = 入場のコストは W・L に入っている）での、
    # 「毎回ちょうど利確か損切りで終わる」時の損益分岐勝率。勝ち = +W、負け = −(L + ss)
def round_trip_cost_pips(cost: CostModel, t_utc: int, events: EventSet | None) -> float
    # spread_pips + (slip_entry + slip_manual + slip_stop) × multiplier
def load_hourly_spread(path: Path = Path("owner_inputs/spread_by_hour.json")) -> tuple[float, ...] | None
    # 形式 {"hours": {"0": {"median_pips": x, "n": 25}, ...}}。24 時間すべてに n >= 20 がある時だけ返す。足りなければ None
def spread_table_from_owner_log(path: Path = Path("owner_inputs/owner_log.csv")) -> dict[int, tuple[float, int]]
```

- 時間別の既定の表は**用意しない**（実測がないため。研究の数字は広告値と 1 社 1 週の実績だけ）。owner の記録が 24 時間 × 20 件たまるまでは設計の day/night/rollover のまま動き、能力宣言の「スプレッド: 仮定 x pips」の表示もそのまま。
- 報告するコストの場面: `AUTO ×1.0`、`AUTO ×1.5`、`AUTO ×2.0`（設計）＋ `MANUAL ×1.0`（追加）。`SimResult.cost_scenario`（上）と設計の `cost_multiplier` の組で場面を区別する。出口の横並び表が使う場面は `N_EXIT_COST_SCENARIOS = 2`（`AUTO ×1.0` と `MANUAL ×1.0`。`research/exits.py` の定数）。
- スワップ（翌日持ち越しの金利調整）は**計上していない**。値を作らないので既定は None。保有が長い出口ほど NY 17:00 をまたぎやすく、またぐ回数は出口ごとに違うので、計上しないままの出口の比較は長い保有に有利に偏る。そこで `Stats` に `share_cross_rollover`（`n_rollovers >= 1` の取引の割合）と `mean_rollovers` を足し、出口の横並び表に **「スワップ: 未計上（NY17時をまたいだ取引 x%）」** を必ず印字する（`swap_*` を入れた実行では「スワップ: 計上（買い a・売り b pips／回。owner 入力）」）。
- テスト: `breakeven_win_rate_fixed` の既知の答え（研究 §3.3 の表）— `(2, 2, 0.4) = 0.600`、`(3, 3, 0.8) = 0.6333…`、`(10, 10, 0.2) = 0.510`、`(6, 3, 0.4) = 0.3777…`。`breakeven_win_rate_net` — `(3, 3, 0.5) = 0.538461…`（= 3.5/6.5）、`(6, 3, 0.5) = 0.368421…`（= 3.5/9.5）、`(2, 2, 0.5) = 0.555555…`（= 2.5/4.5）。スワップが None の時 `pips` が設計の数値例と同じ、`swap_long_pips_per_night = −0.5`・`n_rollovers = 3` の LONG で `pips` が 1.5 小さい。設計の数値例 4 つが `COST_AUTO` でそのまま通る。`entry_delay_min=1` で ENTRY が 1 本後の 1 分足の始値になる。`spread_hourly_pips` があってもロールオーバーが優先される。`load_hourly_spread` は 1 時間でも n < 20 なら None。

### 2.8 短期保有の出口グリッド（`research/exits.py`。設計の 3 出口は残し、横に並べる）

```python
@dataclass(frozen=True)
class ExitSpec:
    id: str
    target_mode: Literal["R", "PIPS", "ATR", "STRUCT"]; target_value: float | None
    stop_mode: Literal["TRIGGER", "PIPS", "ATR"];       stop_value: float | None
    time_stop_bars: int | None        # None = 設計の時間切れ（M5 は 96 本、M15・H1 は 48 本）
    family: Literal["DESIGN", "PIPS", "ATR", "TIME"]

EXIT_SPECS: dict[str, ExitSpec]
def exit_spec(exit_rule: str) -> ExitSpec          # 無い ID は KeyError
```

| ID | 利確 | 損切り | 時間切れ | family | ねらい |
|---|---|---|---|---|---|
| `X_RR1` | 1.0R | トリガの STOP | 設計 | DESIGN | 設計（主軸。Q1 の推奨） |
| `X_RR2` | 2.0R | トリガの STOP | 設計 | DESIGN | 設計 |
| `X_STRUCT` | 反対側の対象 | トリガの STOP | 設計 | DESIGN | 設計 |
| `X_P2_2` | 2 pips | 2 pips | 設計 | PIPS | 「すぐ入ってすぐ抜ける」の最小形 |
| `X_P3_3` | 3 pips | 3 pips | 設計 | PIPS | |
| `X_P5_5` | 5 pips | 5 pips | 設計 | PIPS | |
| `X_P10_10` | 10 pips | 10 pips | 設計 | PIPS | 大きめの目標との比較 |
| `X_P6_3` | 6 pips | 3 pips | 設計 | PIPS | 利確を遠く |
| `X_A05_05` | 0.5×ATR | 0.5×ATR | 設計 | ATR | ATR 連動の小さい形 |
| `X_A10_10` | 1.0×ATR | 1.0×ATR | 設計 | ATR | |
| `X_A10_05` | 1.0×ATR | 0.5×ATR | 設計 | ATR | |
| `X_A20_10` | 2.0×ATR | 1.0×ATR | 設計 | ATR | 大きめの目標 |
| `X_RR1_T6`、`X_RR1_T12`、`X_RR1_T24` | 1.0R | トリガの STOP | 6 / 12 / 24 本 | TIME | 早く切り上げると何が変わるか |
| `X_A10_10_T6`、`_T12`、`_T24` | 1.0×ATR | 1.0×ATR | 6 / 12 / 24 本 | TIME | 同上 |

シミュレータの規則（設計 §5.3 への追加。LONG で記述。`ATR` = `trigger.atr_pips × pip`）:

- `stop_mode == "TRIGGER"`: 設計どおり `stop = trigger.stop`。
- `stop_mode == "PIPS"`: `stop = entry_fill − stop_value × pip`。`"ATR"`: `stop = entry_fill − stop_value × ATR`。（SHORT は `+`）
- `target_mode == "R"`: 設計どおり。`"PIPS"`: `target = entry_fill + target_value × pip`。`"ATR"`: `target = entry_fill + target_value × ATR`。
- `risk = entry_fill − stop`、`r`・`pips` の定義は設計どおり（コストは約定価格に入っているので、`X_P2_2` の勝ちは +2.0 pips、負けは −2.0 pips − 損切りの滑り）。
- **コストの数え方（この追補のシミュレータはこれ 1 つ）**: PIPS／ATR の利確・損切りは**約定価格 `entry_fill` から測る**。つまり目標 `W`・損切り `L` は**入場コストを払った後の正味**の値幅。チャート（bid）の上では、ENTRY の足の始値から **利確まで `W + sp + se`**、**損切りまで `L − sp − se`** 動く必要がある（`COST_AUTO` の `X_P3_3`: bid が +3.8 pips で利確、−2.2 pips で損切り。`X_P6_3`: +6.8／−2.2）。研究 §3.3 の式 `p = (L + c)/(W + L)` は「`W`・`L` はコスト前、コストを両方から引く」という**別の数え方**で、同じ「3 pips・3 pips」でも意味が違う。2 つを同じ表に並べない。
- **報告の損益分岐勝率は、常に設計の実現値 `1 / (1 + realised_rr)`**（設計 §5.6.5）。シミュレータの表に `breakeven_win_rate_fixed` を出さない。目安として式で出す時は `breakeven_win_rate_net` だけを使う（`COST_AUTO`: `X_P2_2` 55.6%、`X_P3_3` 53.8%、`X_P6_3` 36.8%。時間切れ・週末決済があるので実現値とは一致しない）。
- **損切りがスプレッドの内側**: PIPS／ATR の損切りで `entry_fill − stop <= sp + se`（LONG。SHORT は鏡写し。= 損切りの価格が ENTRY の足の bid の始値以上）の時、ENTRY の足で必ず損切りになる。行は消さず、`outcome = STOP`、`stop_inside_spread = True` で記録する（`exit_fill = min(stop, o) − ss`。設計の式どおり）。例: `X_P2_2` はロールオーバーのスプレッド 2.5 pips、または夜 1.0 pips × 倍率 2.0 でこうなる（ロールオーバーなら `pips = −(2.5 + 0.2 + 0.5) = −3.2`、`r = −1.6`）。出口の横並び表に `stop_inside_spread` の率を印字する。
- `time_stop_bars` があれば、時間切れ時刻 = `trigger.t_close_k + time_stop_bars × その時間足の秒数`。週末決済・`NO_ENTRY` などは設計どおり。
- 関門 `g_rr` は DESIGN family の出口でだけ計算する。他は None。
- `overlap` は設計どおり出口ごと。

数値例（`tests/research/fixtures/sim_examples_addendum.json`。pip = 0.0001、`COST_AUTO`: sp=0.6、se=0.2、ss=0.5）:

| 例 | 入力 | 期待値 |
|---|---|---|
| LONG `X_P3_3` 利確 | `o=1.10000`、後続足の bid 高値 1.10040 | `entry_fill=1.10008`、`stop=1.09978`、`target=1.10038`、`risk_pips=3.0`、`outcome=TARGET`、`pips=+3.0`、`r=+1.0` |
| LONG `X_P3_3` 損切り | 同上で後続足の bid 安値 1.09970（始値 1.10000） | `exit_fill=1.09973`、`pips=−3.5`、`r=−1.1666666667` |
| LONG `X_A10_05` 利確 | `o=1.10000`、`atr_pips=4.0`、後続足の bid 高値 1.10050 | `stop=1.09988`、`target=1.10048`、`risk_pips=2.0`、`pips=+4.0`、`r=+2.0` |
| LONG `X_RR1_T6` 時間切れ | M5、ENTRY の 1 分足の `o=1.10000`、`trigger.stop=1.09908`、時間切れまでの 6 本（30 分）の間 bid の高値は常に `< 1.10108`・安値は常に `> 1.09908`、時間切れの 1 分足の終値（bid）`1.10020` | `entry_fill=1.10008`、`risk_pips=10.0`、`target=1.10108`、`outcome=TIMEOUT`、`exit_fill=1.10020`、`pips=+1.2`、`r=+0.12` |
| LONG `X_P2_2` 損切りがスプレッドの内側 | `COST_AUTO`、ENTRY の 1 分足が NY 17:00 台（`spread_pips = 2.5`）、`o=1.10000`、その足の bid の安値 `1.09990` | `entry_fill=1.10027`、`stop=1.10007`、`stop_inside_spread=True`、`outcome=STOP`、`exit_fill=1.09995`、`pips=−3.2`、`r=−1.6` |

扱いの決まり:

- **主構成は変えない**（設計 §5.6.3: `T1_BREAK_RETEST` × 主軸の出口）。出口グリッドの結果はすべて「探索」と表示し、規則づくり（H4）には使えない。設計 §5.2 の規則どおり、増やした構成は登録簿に数える（出口 18 × トリガ 5 × 時間足 3 × コスト場面 2 = 540。§2.4.4 の H6）。出口の横並び表は探索の表なので p 値を出さず、表の上に比較の数の注意書きを印字する（§2.4.4 の決まり 2〜4）。
- 報告には「出口の横並び表」を必ず出す: 行 = 出口 ID、列 = 件数・週数・勝率・**損益分岐勝率**・勝率の差（点）・期待値（R と pips、ぶれ幅つき）・時間切れの割合・保有時間の中央値（分）・時間帯一致ランダムの期待値。コスト場面 `AUTO ×1.0` と `MANUAL ×1.0` を並べる。
- 「狭い利確・広い損切りで作った高い勝率」を避けるため、利確 < 損切りの出口は入れない。
- **出口の一覧は最初の研究実行より前に固定する**: フェーズ5 で `research_state/prereg/exits_v1.json`（`EXIT_SPECS` の ID の一覧と各フィールド）を書いてコミットする。`fx-monitor-build` はこのファイルにある ID だけを計算する。
  - フェーズ5 の処理時間の確認（設計 §8.8 の関門）が**通らなかった時だけ**、実装者は `exits_v1.json` から family `TIME` の 6 つを外す。それでも通らなければ family `ATR` の 4 つも外す。`PIPS` と `DESIGN` は外さない。外したら `docs/DECISIONS.md` に「いつ・どの family を・測った処理時間はいくつで」を書き、報告に「外した出口: …」と印字する。
  - **登録簿に行が 1 つでもできた後は、`exits_v1.json` を二度と変えない**（結果を見てから出口を減らす・増やすことを機械的に禁じる）。増やしたい時は `exits_v2.json` を新しい登録として足す。
  - テスト `test_exits_prereg_before_results`（主張 `EXITS_PREREG_BEFORE_RESULTS`。設計の `PREREG_BEFORE_RESULTS` と同じ調べ方）: `git log --format=%ct -1 -- research_state/prereg/exits_v1.json` が登録簿の最初の行の時刻より前。登録簿が空なら `NOT_CHECKED`。`test_build_uses_only_prereg_exits`: `exits_v1.json` に無い ID の結果が因子表に無い。
- トリガ時間足は設計どおり M5 / M15 / H1。**M1 のトリガは今回足さない**（§5 の未解決 1）。

### 2.9 時間帯・方向を合わせたランダム入場（`research/baseline.py`）

設計 §5.6.3 H0 の「腕なし」(i)(ii) に、(iii) を足します。

```python
@dataclass(frozen=True)
class BaselineStats:
    n_real: int; n_matched: int; n_seeds: int
    win_rate_mean: float; win_rate_lo: float; win_rate_hi: float     # seed 間の平均と 2.5% / 97.5% 点
    exp_r_mean: float; exp_r_lo: float; exp_r_hi: float
    exp_pips_mean: float
    diff_exp_r: float; diff_exp_r_lo: float; diff_exp_r_hi: float    # 本物 − 基準（seed 間の 2.5% / 97.5% 点）。全構成で出す
    p_real_ge: float | None = None                                   # (1 + #{seed: 基準の exp_r >= 本物の exp_r}) / (n_seeds + 1)
                                                                     # **主構成でだけ**計算（§2.4.4 H0(iii)）。それ以外は None で、報告にも出さない

def matched_random_triggers(real: Sequence[Trigger], view_bars: BarArray, atr14: np.ndarray, pip: float, splits: Splits,
                            seed: int, *, max_days: int = 28, exclude_radius: int = 3,
                            struct_targets: Mapping[str, float | None] | None = None) -> tuple[list[Trigger], dict[str, float | None]]
    # 返り値 = (合成したトリガ, {合成トリガの id: X_STRUCT 用の struct_target または None})
    # struct_targets = {本物のトリガの id: その struct_target（設計 simulate の引数と同じ値。無ければ None）}
def baseline_stats(real_rows: Sequence[SimResult], baseline_rows_by_seed: Mapping[int, Sequence[SimResult]]) -> BaselineStats
```

```
rng = np.random.default_rng(seed)
対象 = dup_of is None のトリガ（id 昇順）。同じ (kind, tf) の本物のトリガ足の集合を K とする
各トリガ T について候補の足 k' を集める:
    実足（n_src > 0）で、k'+1 も実足
    session_label(bars.t_close[k']) == session_label(T.t_close_k)                         # 同じセッション（§2.5.2。現地時計）
    かつ Europe/London の現地時刻の「時」が T.t_close_k と同じ（zoneinfo）               # 同じ時間帯
        # ※ UTC の「時」ではそろえない。±28 日は夏時間の切り替えをまたぐので、UTC 13 時は NY の 8 時にも 9 時にもなり、
        #   NY の寄り付きやフィックスの前後という、まさに外したい違いが基準に混ざる。
        #   米国だけ夏時間の 2〜3 週間（3 月・10〜11 月）は、ロンドンの時が同じでも NY の時が 1 時間ずれる。
        #   その時は 1 つ目の条件（同じ session_label）が食い違う足を外す
    |bars.t_close[k'] − T.t_close_k| <= max_days × 86400     # 同じ頃のボラ
    split_of(bars.t_close[k']) == split_of(T.t_close_k)      # 分割をまたがない（ロックボックスを守る）
    K のどの足からも exclude_radius 本より離れている
    atr14[k'] が NaN でない、週の最初/最後の 2 時間でない
候補が空 → その T は数えない（件数を報告）。あれば rng.choice で 1 つ選ぶ
合成するトリガ: id = f"RB{seed}-{T.id}"、kind = T.kind、tf = T.tf、side = T.side（同じ方向）、k = k'、
    stop = c[k'] ∓ (|c[T.k] − T.stop| / atr14[T.k]) × atr14[k']   （LONG は −、SHORT は +。同じ ATR 比の損切り）
    atr_pips = atr14[k'] / pip、object_id = "RANDOM"、object_kind = "RANDOM"、timeout_t は T と同じ本数、dup_of = None
X_STRUCT 用の目標（合成トリガには「反対側の対象」が無いので、本物の目標までの距離を ATR 比で写す）:
    S = struct_targets[T.id]
    S が None（本物が NO_TARGET）→ 合成側も None。その組は X_STRUCT の基準に数えない（本物側もその比較から外し、件数を報告）
    それ以外 → struct_target' = c[k'] ± (|S − c[T.k]| / atr14[T.k]) × atr14[k']    （LONG は +、SHORT は −）
    simulate(合成トリガ, "X_STRUCT", ..., struct_target=struct_target') で通す。他の出口は struct_target を使わない
```

- X_STRUCT で数えられた組が 0 の時、`Stats.baseline_hour_dir = None`、`baseline_missing_reason_ja = "反対側の対象が無いトリガだけのため、ランダム入場と比べられません"`。

- seed 0〜199 の 200 回。合成したトリガは本物と**同じ** `simulate`・同じ出口・同じコストに通す。
- 報告: 本物の勝率・期待値の**すぐ横**に、(iii) の勝率・期待値（平均と幅）、差（本物 − 基準）とそのぶれ幅を並べる。これがない勝率は表示しない（§2.10）。`p_real_ge` を並べるのは主構成の行だけ（§2.4.4）。
- テスト: 合成したトリガの `session_label`・ロンドンの現地の時・`side` が元と一致（**2027-03-14 をまたぐ窓**（2027-02-20〜2027-04-10 の合成データ）で、元が 3 月 20 日 13:30 UTC のトリガに対し、選ばれる候補がすべて同じ `session_label` であること、UTC の時だけが同じで `session_label` が違う足が選ばれないこと）、`X_STRUCT` の合成側の目標が上の式どおり（`atr14` が 2 倍の足では距離も 2 倍）、本物が NO_TARGET の組が数えられない、本物のトリガ足の ±3 本に入らない、別の分割の足を選ばない、同じ seed で同じ結果、候補なしの件数が報告される、無作為データ（`synth.random_walk_m1`）では本物と基準の期待値の差が 0 の近く（`|差| <= 0.04R`、設計 §5.7 の総量検査と同じ基準）。

### 2.10 報告への追加（設計 §5.6.5 に足す）

`Stats`（設計 付録A）の**末尾**に足すフィールド: `win_margin_pt: float`（`(win_rate − breakeven_win_rate) × 100`）、`median_hold_min: float`（`SimResult.hold_min` の中央値）、`mean_mfe_pips: float`、`mean_mae_pips: float`（`SimResult.mfe_pips`・`mae_pips` の平均。None の行は除く）、`share_cross_rollover: float`、`mean_rollovers: float`、`share_stop_inside_spread: float`、`baseline_hour_dir: BaselineStats | None`、`baseline_missing_reason_ja: str | None`。`breakeven_win_rate` は設計どおり `1 / (1 + realised_rr)`（§2.8）。

`report.assert_complete` が要求するキーに足すもの（キー `win_rate` を持つ辞書すべて）: `exp_pips`、`win_margin_pt`、`baseline_hour_dir`（None の時は `baseline_missing_reason_ja` が必須）。キーが `lv_` で始まる因子の辞書は §2.3.3-3 のキーも必須。`"exploratory": true` の表は `n_comparisons` が必須、p 値のキーを持つ辞書は `registry_id` が必須（§2.4.4）。

**HTML の印（テストが機械的に読めるようにする）**: 統計の値を入れる `<td>` には必ず属性 `data-k` を付ける。値は `"n"`、`"win_rate"`、`"breakeven_win_rate"`、`"win_ci"`、`"exp_r"`、`"exp_pips"`（他の列は任意の名前でよいが、この 6 つの名前は他の意味に使わない）。例: `<td data-k="win_rate">54.1%</td>`。

必ず出す表（全部、件数 `n`・週数・勝率・**損益分岐勝率**・勝率の差・期待値 R と pips・それぞれのぶれ幅つき。n < 30 は非表示、n < 100 は「参考（件数不足）」、支持の判定は設計どおり 300 件以上）:

| 表 | 行 | 備考 |
|---|---|---|
| グループ数の表 1（**登録する統計量**） | `c_groups_tech` = 0, 1, …, 8。`c_groups_tech_known == 8` の行で集計 | 集計に入らなかった件数と率を印字。横に `c_groups_levelonly` 対 `c_groups_placebo`。傾きの検定はこの表だけ（§2.4.4 H1） |
| グループ数の表 1b（参考） | `c_groups_tech` = 0〜8。**全行**（None のグループは「不成立」と同じ扱い） | 横に `c_groups_tech_known` の分布。検定しない |
| グループ数の表 2（参考） | `c_groups_tech` × `grp_FUNDAMENTAL`（成立／不成立／判定不能） | FUNDAMENTAL を別の軸にした表。「判定不能」の列を必ず出す |
| グループ数の表 3（参考） | `c_groups` = 0, 1, …, 9。**全行**（None のグループは「不成立」と同じ扱い） | 横に `c_groups_known` の分布。検定しない |
| グループ数の表 4（参考） | `c_groups` = 0〜9。`grp_FUNDAMENTAL is not None` の行だけ | その n を印字。さらに `c_groups_known == 9` の行だけの版も出す。**0 件でも表を出し**、「全グループ判定可能な行: 0 件（過去カレンダー未整備）」と印字する |
| グループ別の表 | `grp_*` ごとに 成立／不成立／判定不能 | 9 グループ |
| 出口の横並び表（探索） | §2.8 | `AUTO` と `MANUAL`。p 値なし。`n_comparisons`、スワップ未計上の文、`stop_inside_spread` の率 |
| 水準の表（family 単位） | family ごとに `near_behind`／`near_ahead` | 本物とプラセボを同じ行に。`placebo_p`（H2p。主構成だけ） |
| 水準の表（`level_type` 単位・探索） | `level_type` ごとに `near_behind`／`near_ahead` | 本物・プラセボ平均・差・rep 間の幅。**p 値なし**。`n_comparisons` |
| 重なった水準の表 | `lv_any_behind_count` = 0, 1, 2, 3+（出どころの種類の数） | 横に `lvp_any_behind_count`（rep 0）と rep 全体の平均。`lv_FIBR_separable == 0` の率 |
| ファンダの表 | 指標の内／外／不明、区分別の前後の区間、`f_holiday_thin`、`f_top_tier_today` | 「不明」を必ず別の行に |
| 固定ゲートの表 | 全行／固定ゲートの外側 | §2.5.4 |
| 環境の表 | `f_vol_regime` × `f_tr_regime`、`f_hour_utc` | §2.6 |
| 骨格の出どころの表 | `f_obj_src`（LEGACY／FRACTAL／WAVE／…） | 波由来とフラクタル由来を横に |

先頭の固定欄（設計）に 1 行足す: 「比べた相手: 同じ時間帯・同じ方向のランダム入場は 勝率 {b}%・1 回あたり {e} pips。本物との差は {d} pips（たまたまの可能性 {p}%）」。先頭の欄は主構成なので `{p}` = `p_real_ge` を出してよい。

「除外」という言葉の決まり: この節の表で「〜の行で集計」「〜の行だけ」と書いたものは、**その表の集計の対象**を言っているだけで、因子表（研究表）から行を消すことではない。どの表も、集計に入れなかった件数を印字する。

テスト: `test_report_has_breakeven_next_to_every_win_rate`（標準ライブラリの `html.parser.HTMLParser` で報告の HTML を読み、`<tr>` ごとに中の `<td>` の `data-k` の集合を作る。**`"win_rate"` を含む `<tr>` は必ず `"breakeven_win_rate"`・`"n"`・`"win_ci"`・`"exp_r"`・`"exp_pips"` の 5 つも含む**。`data-k="win_rate"` の `<td>` が 1 つも無い報告は失敗にする）、`test_no_unregistered_p_values`（報告の JSON を再帰的に走査し、p 値のキーを持つ辞書がすべて `registry_id` を持ち、その id が登録簿にある。`"exploratory": true` の表に p 値のキーが無く `n_comparisons` がある）、`test_group_tables_present_even_when_empty`（過去カレンダーなしの合成データで、表 4 が 0 件の文つきで出て、表 1 に件数がある）、`test_assert_complete_addendum_keys`、`test_group_count_table_present`、`test_unknown_calendar_rows_reported_separately`。

### 2.11 司令塔ブリーフィングのファイル形式（`market/briefing.py`、`tools/briefing.py`）

- 置き場: `research_state/briefings/<YYYY-MM-DD>.json`（1 日 1 ファイル。コミット対象）。**`owner_inputs/` には置かない**（owner の入力ではないため）。書くのは司令塔（LLM）で、リアルタイムの判定ループの外（日次・週次）。コードは読むだけ。
- 画面での呼び名は「司令塔メモ（owner未確認）」。設計の `g_fund`・手順 1・4 の「未供給」は、司令塔メモがあっても**変わらない**（owner が `owner_inputs/fundamentals.json` に入れた時だけ変わる）。

```python
# src/fx_monitor/market/briefing.py   （pydantic）
UNKNOWN = "UNKNOWN"
BRIEF_FIELDS: tuple[str, ...] = (
    "fed_rate", "fed_last_decision_date", "fed_next_meeting",
    "ecb_rate", "ecb_last_decision_date", "ecb_next_meeting",
    "us_cpi", "us_core_pce", "us_nfp", "ea_hicp",
    "us_2y", "ea_aaa_2y", "spread_2y", "vix", "brent", "eurusd_ref",
    "events_this_week", "holidays_this_week")

class BriefField(BaseModel):
    value: float | str | list[str] | None      # 取得していなければ "UNKNOWN"
    as_of: str | None                          # 値の基準日 "YYYY-MM-DD"
    source_url: str | None
    fetched_today: bool                        # このファイルを書いたセッションで実際に取得したか

class BriefLabel(BaseModel):
    value: str                                 # 下の許可値のいずれか
    confidence: Literal["LOW", "MID", "HIGH", "UNKNOWN"]
    basis_fields: list[str]                    # BRIEF_FIELDS の部分集合。空は不可（value が UNKNOWN の時を除く）
    note_ja: str

class SurpriseEntry(BaseModel):                # 事後分析専用。因子表に入れない
    event_title: str; event_utc: str; sign: Literal[-1, 0, 1]; source_url: str; entered_at_utc: str

class Briefing(BaseModel):
    schema_version: Literal["briefing_v1"]
    written_at_utc: str                        # ISO。これより前のトリガには使えない
    author: str                                # 例 "command_tower"
    fields: dict[str, BriefField]              # キーは BRIEF_FIELDS と完全一致
    policy_divergence_bias: BriefLabel         # value ∈ {"USD", "EUR", "NEUTRAL", "UNKNOWN"}
    risk_regime: BriefLabel                    # value ∈ {"ON", "OFF", "NEUTRAL", "UNKNOWN"}
    last_surprise: list[SurpriseEntry] = []

def normalise_briefing(b: Briefing) -> Briefing
def load_briefing_asof(t_utc: int, root: Path = Path("research_state/briefings"), max_age_days: int = 7) -> Briefing | None
def brief_factors(b: Briefing | None, side: Literal["LONG", "SHORT"]) -> dict[str, int | str | None]
```

`normalise_briefing` の規則（「不明」に落とす側にしか働かない）:

1. `fetched_today is False`、または `source_url` が空、または `as_of` が無い欄 → `value = "UNKNOWN"`。**記憶から埋めた値は残さない。**
2. ラベルの `basis_fields` のどれかが `"UNKNOWN"`、または `basis_fields` の `as_of` の最も古い日が `written_at_utc` の 7 日より前 → そのラベルの `value = "UNKNOWN"`、`confidence = "UNKNOWN"`。
3. `load_briefing_asof`: `written_at_utc <= t_utc` のファイルのうち最新。`t_utc − written_at_utc > 7 日` なら None（失効）。
4. `brief_factors`: `b is None` → 全部 None。`f_brief_bias = policy_divergence_bias.value`、`f_brief_risk = risk_regime.value`（`"UNKNOWN"` は None）。`f_brief_aligned` = bias が `"EUR"` で LONG、または `"USD"` で SHORT → 1。逆 → 0。`NEUTRAL`／`UNKNOWN` → None。
5. `last_surprise` はどの因子にも使わない。報告の事後分析表だけが読む。

- 根拠として数える行（設計 §5.8 と同じ考え方）: 司令塔メモの SHA-256 が、トリガより前にフォワード記録の連鎖 `research_state/forward/briefings.jsonl`（設計 §5.9 と同じ行形式 `{seq, prev_sha256, payload}`、`payload = {"date", "sha256", "written_at_utc"}`）に入っている行だけ。過去の履歴には当てはめない（後知恵になるため）。報告に「司令塔メモの因子: フォワード分のみ n 件」と印字。
- 道具: `fx-monitor-briefing --template > <path>`（全欄 `"UNKNOWN"`・`fetched_today: false` の雛形を出す）、`fx-monitor-briefing --check <path>`（検査し、不明に落ちた欄を日本語で一覧）、`fx-monitor-briefing --commit <path>`（正規化して保存し、連鎖に追記）。
- テスト: `source_url` なしの欄が UNKNOWN になる、`fetched_today=false` が UNKNOWN になる、基準日が 8 日前のラベルが UNKNOWN になる、8 日前のメモが `load_briefing_asof` で None、`written_at_utc` より前のトリガに使われない、`brief_factors` の 3×2 通り、雛形が `Briefing.model_validate` を通る。
- 無料・キーなしの出典の候補（研究 §4b.6。**取得できるかは毎回その場で確かめる**。取れなければ UNKNOWN）: FRB・ECB のプレスリリース、ECB の参考レート、米財務省の日次利回り、CBOE の VIX 履歴。出典の URL は `src/` に直書きせず、雛形の `note_ja` と `docs/OWNER_DATA_GUIDE.md` に書く。

### 2.12 資金管理の表示と owner の記録（設計 §5.10・§5.9 への追加）

- `research/risk_info.py` の表示文に足す行（**表示のみ**。数値は [提案]、owner の決定で確定）: 「週 −5R でその週は休む」「同じ日に 3 連敗したらその日は休む」「負けた後は枚数を増やさない（減らすだけ）」「1,000 回のうち最長の連敗の目安: 勝率 55% で約 8 回、60% で約 7 回」。設計の「1 日 −2R、1 か月 −6R」はそのまま。
- `owner_inputs/owner_log.csv` の列（設計の列の**後ろ**に足す）: `t_utc,trigger_id,would_take,spread_pips,note,action,planned_entry,actual_entry,planned_stop,actual_exit`。`action ∈ {TAKEN, SKIPPED, MODIFIED, ""}`。古い 5 列だけのファイルも読める（足りない列は空）。
- 報告に「owner の記録」表: `action` ごとの件数と、`actual_entry − planned_entry`（pips）の中央値。記録が 0 件なら「owner の記録: まだありません」。

---

## 3. フェーズ計画への追加（設計 §14 の順番は変えない）

記号: **[7日+合成]** = `data/ohlc/experiment_7day.json` と `tests/helpers/synth.py` だけで作ってテストできる ／ **[実M1待ち]** = owner が入れた実 1 分足の履歴が要る（それまで台帳は `NOT_CHECKED`）。

各フェーズの終わりの条件は設計 §14 のまま（素の `pytest`、通過数が減らない、既存テスト不変、台帳に FAIL なし、safety_lint 4 本）。

| フェーズ | 追補で足すファイル・関数 | 追補で足すテスト・主張 | データ |
|---|---|---|---|
| **0 土台** | `docs/DECISIONS.md` に: §0 の「owner の委任による既定採用」、§1 の 27 項目の採否、§5 の未解決、未採用の因子の一覧、COT の 1 行。`research_state/calendar_archive/`・`research_state/briefings/`・`research_state/prereg/` の雛形（`.gitkeep`）。`research_state/history_events_coverage.json`（中身は `[]`）。**`pyproject.toml` の script はフェーズ0 では足さない**（指す先のモジュールがまだ無いため。各モジュールを作るフェーズ4a で 1 行ずつ足す） | `test_safety_lint_patterns_absent_in_src`（§4-5）。`test_committed_state_paths_not_gitignored`（設計）に新しい 2 つのパスを足す | [7日+合成] |
| **1 as-of の核** | `structure/waves.py`（§2.1 全部）、`structure/indicators_extra.py`（§2.4.1）、`market/clock.py`（§2.5.2）、`structure/level_sets.py` のうち `daily_bars_ny`・`daily_bars_utc`。`TFView` に `wave`・`indx` を追加。`tests/structure/__init__.py`・`tests/structure/fixtures/__init__.py`・`tests/structure/fixtures/wave_reference.py`・`tests/market/__init__.py` | §2.1.7 の全テスト（コールドスタートを除く）、`test_indicators_extra_truncation`（1,300 本の切り出しと全履歴を、最後の 100 本で比べる。窓だけで決まる 8 系列 `stoch_k, stoch_d, tenkan, kijun, span_a, span_b, er20, bb_width` は `np.array_equal(a, b, equal_nan=True)`（完全一致）。`macd_hist` だけ `np.allclose(a, b, rtol=1e-6, atol=0.0, equal_nan=True)`）、`test_ichimoku_span_uses_26_bars_ago`、§2.5.2 のテスト、`test_daily_bars_ny_dst`（夏時間の切り替えをまたぐ）。主張 `WAVE_TRUNCATION`・`WAVE_NO_REPAINT`・`WAVE_REFERENCE_MATCH` | [7日+合成] |
| **2 構造エンジン** | 生成器の `pivot_source` 引数（§2.2）、`attrs["pivot_source"]`、波由来の別枠。`structure/level_sets.py` の残り（§2.3.1）、`structure/floor_pivots.py`。`FibLeg.anchor`。`Params` の `alt_r45_*` | `test_wave_source_never_reduces_menu`、`test_alt_params_unused`、フロア・ピボットの数値例、`test_placebo_deterministic`、`test_placebo_excludes_real_ratios`、`test_placebo_preserves_coincidences`、`test_levels_asof_no_future`（`valid_from_t > t` の水準が返らない）、`test_fib_levels_need_confirmed_impulse_leg`、メニューの切り詰め不変（設計）に水準とプラセボを含める、コールドスタート同等に波を含める（主張 `WAVE_COLDSTART`） | [7日+合成]。前週高安は 7 日ファイルではほぼ `None`（合成データで確認） |
| **3 見える成果** | `RenderOverlay` の描く対象に波の骨格（`kind` = `"WAVE_S"`/`"WAVE_M"`/`"WAVE_L"`、仮の先端は破線で「仮」）。`tools/anchors.py` に `--skeleton {legacy,wave,both}`（既定 `legacy`）。比較ページ: 既存 6 場面で「従来の骨格」「波（小・中・大）」を並べ、確定が何本遅れたかを印で示す。任意でフロア・ピボット・前日高安・キリ番の層（既定はオフ） | 副ファイルに波の対象が `skeleton` パネルで出る、既定（`legacy`）のページが波なしの時と同じ、仮の先端に「仮」の文字。**owner の主張** `WAVE_VISUAL`:「自分の目で見る波に近いのは小・中・大のどれか」（研究の owner への質問 7）。owner の返事があるまで `ks` は既定のまま、台帳は `NOT_CHECKED` | [7日+合成] |
| **4a 過去データ（実装者）** | `market/calendar_archive.py`、`tools/calendar_snapshot.py`、`market/briefing.py`、`tools/briefing.py`（§2.5.1、§2.11）。`quality.py` に価格刻みの報告。`tools/wave_study.py`（研究 §4.2 の列 — 100 本あたりの波の数、交互率、はみ出し率、脚の中央値、確定の遅れ、戻され幅 — を段ごとに計算して `reports/wave_study/<git_sha>.json` に書く。**式は `docs/research_assets/wave_study/run_study.py` の `skel_metrics`（骨格の指標）と `lag_metrics`（確定の遅れ）を移す**。入力は `compute_waves` の結果から作った段ごとのイベント列 `(conf, i, kind, price)`。`ks` の候補 (1,2,4) と (1.5,3,6) を並べる）。このフェーズで `pyproject.toml` の `[project.scripts]` に 3 行を足す: `fx-monitor-calendar-snapshot = "fx_monitor.tools.calendar_snapshot:main"`、`fx-monitor-briefing = "fx_monitor.tools.briefing:main"`、`fx-monitor-wave-study = "fx_monitor.tools.wave_study:main"`。`market/events.py` の `CalendarResult` に末尾フィールド 2 つ、`calendar_for_row`・`load_coverage`（§2.5.1） | §2.5.1 と §2.11 のテスト。`test_wave_study_runs_on_7day`（7 日ファイルで交互率 1.00 が出る） | [7日+合成] |
| **4b 過去データ（owner）** | 取り込み後に `fx-monitor-wave-study` を実 M1 → M5/M15/H1 で実行し、`tick_pips` と `ks` の採用値を `DECISIONS.md` に書く（結果を見て変えるのは**この 1 回だけ**。最初の研究実行より前に凍結し `config_hash` に入れる）。カレンダーの週次保存を始める（owner かスケジュール実行。履歴は今日からしかたまらない） | 主張 `WAVE_REMEASURED`、`CALENDAR_ARCHIVE_STARTED` | **[実M1待ち]** |
| **5 トリガ・関門・シミュレータ** | この順で作る: (1) `sim.py` の `CostModel` に末尾 5 フィールド、`SimResult` に末尾 7 フィールド → (2) `research/costs.py`（`sim.py` を import する側。逆向きは禁止）→ (3) `research/exits.py` と `research_state/prereg/exits_v1.json` → (4) `simulate` の出口・遅れ・末尾フィールド対応（§2.7、§2.8）→ (5) `research/baseline.py`（§2.9）→ (6) 関門 `g_event_s`・`g_calendar`、`event_s_block`、`GateResult.source` の値 `"fixed"`（§2.5.4）。処理時間の確認（設計 §8.8）が通らない時の出口の外し方は §2.8 の決まりだけに従う | §2.7・§2.8・§2.9・§2.5.4 のテスト。`test_sim_does_not_import_costs`（`research/sim.py` のソースに `costs` の import が無い）。主張 `EXITS_PREREG_BEFORE_RESULTS`。設計の数値例 4 つが変わらず通る。`fx-monitor-build --null` に (iii) の基準を含める | [7日+合成]（合成 M1 で全部作れる） |
| **6 因子表・統計・報告** | `research/level_factors.py`、`research/factor_groups.py`、`research/regime.py`、`research/level_study.py`、`factors.py` への §2.4.2・§2.5.3 の列、`Stats` の追加フィールド、報告の表（§2.10）、`risk_info.py` の追加行、`research_state/prereg/factors_v2_addendum.json`・`placebo_v1.json`（seed・回数・τ・`ORIGIN`・`FIB_PLACEBO_MAX_DRAWS`）。`exits_v1.json` はフェーズ5 で作成済み（ここでは変えない）。`placebo_near.npz` の書き出し（§2.3.3-3） | §2.3.3・§2.4.3・§2.10 のテスト、因子の切り詰め不変（設計）に新しい全列を含める、仕込み検出（設計）を `grp_*` でも 1 回（`grp_TREND` に効果を仕込むと `c_groups_tech` の傾きが正）、`test_level_study_synthetic`（合成 M1 で、価格が必ず反発するように仕込んだ水準の `placebo_p < 0.05`、仕込まない水準は 50 回中 40 回以上で `placebo_p >= 0.05`） | コードとテストは [7日+合成]。**数字が意味を持つのは [実M1待ち]** |
| **7 最初の本番の研究** | H1 に `c_groups_tech`（登録）と `c_groups`（参考）、H0(iii)、H2 の族に追補の列、H2p、H5（水準タッチ）、H6（出口の横並び・探索・p 値なし）。報告に §2.10 の表 | — | **[実M1待ち]**。イベント・祝日の列は、履歴が `SOURCED_HISTORY` になり、かつ範囲の申告（`history_events_coverage.json`）がそろうまで None（その間 `grp_FUNDAMENTAL` は None で、登録する統計量 `c_groups_tech` には影響しない）、司令塔メモの列はフォワード分だけ |
| **8 判定レイヤ** | パックの `code_factors` に追補の因子、`gates` に固定ゲート 2 つ。手順 13 の文に「別の基準（波）: …」を 1 文足す（判定規則は変えない）。手順 29 の文にカレンダーの状態（取得済み／保存分 n 時間前／不明）。付録D に表示名を追加（`g_event_s`→最重要指標、`g_calendar`→カレンダー、`WAVE`→波（確定のみ）、`PLACEBO`→比較用のでたらめ水準、区分 S/A/B→最重要／重要／通常）。司令塔メモは「司令塔メモ（owner未確認）」として 1 行 | カレンダー不明で状態が「判断不能」、区分 S の時間帯で「指標通過待ち」、生の ID・列挙値が出ない（設計のテスト）に新しい値を含める、司令塔メモがあっても `fund_unconfirmed` が変わらない | [7日+合成] |
| **9 フォワード** | `owner_log.csv` の追加列、`research_state/forward/briefings.jsonl` の連鎖、`load_hourly_spread` の反映、司令塔メモ因子の根拠条件 | 連鎖の改ざん検出に briefings を含める、古い 5 列の `owner_log.csv` が読める、連鎖に入っていないメモの因子が None | フォワード（今日からたまる） |

実 M1 が無い間に言えること・言えないこと（設計 §7.1.1 に追加）: 波・水準・プラセボ・出口・基準の**コードが決まりどおり動くか**は合成データと 7 日ファイルで検査できます。**勝率・期待値・「どの段が良いか」・「水準に効果があるか」は何も言えません。** 研究 §4 の数値（k=1.5/3/6 など）も 7 日・粗いデータの暫定値です。

---

## 4. 実装者への注意（落とし穴）

1. **先読み（最重要）**
   - 波のピボットは「足 `i`」ではなく「`conf[level] <= k`」で引く。`ws.pivots` を直接回して `i <= k` で絞るのは**誤り**（確定前のピボットを使ってしまう）。必ず `wave_pivots_asof`／`wave_legs_asof` を通す。
   - **`ws.pivots` の `conf` には未来が入っている**（後で中・大の段に昇格した足の番号）。`wave_pivots_asof` は `conf` を `asof_i` で隠した写しを返す（§2.1.2）。「このピボットは後で大きな波の頂点になる」を因子にしてはいけない。`p.conf[1] is not None` のような判定は、隠した写しに対してだけ行う。
   - 水準の `valid_to_t`（次の水準に置き換わる時刻）は未来の情報なので持たない。有効かどうかは毎足 `levels_asof` で作り直して決める（§2.3.1）。
   - カレンダーは「その時点で持っていた 1 つの保存分」だけ。同じ週の後の保存分を混ぜない（§2.5.1 `calendar_for_row`）。
   - `impulse` は確定の足の時点の `dir` だけで決め、後から計算し直さない。
   - 水準は `valid_from_t <= t_close_k` のものだけ。前日高安・フロア・ピボットは「完成した」日足からだけ作る（`completed_upto` 経由）。当日の足を混ぜない。
   - 一目の雲は 26 本前に計算した値。`span_a[k]` に足 `k` の転換線・基準線を使わない。
   - カレンダーの保存分は `fetched_at_utc <= t` のものだけ。司令塔メモは `written_at_utc <= t` のものだけ。
   - ランダム基準は分割をまたがない。プラセボの乱数はデータの長さに依存させない（`placebo_rng` のキーだけ）。
   - 新しい列・関数を足したら、必ず設計 §5.7 の切り詰め不変と未来差し替えのテスト対象に加える。
2. **時刻**
   - 保存は全部 UTC の epoch 秒。現地時刻は `zoneinfo`（`America/New_York`、`Europe/London`、`Asia/Tokyo`）で変換する。`+9 時間`、`−5 時間` のような固定の足し算を書かない（HistData の取り込みの「EST 固定 +5 時間」だけが例外。設計 §7.2）。
   - 発表時刻・フィックスの時刻を UTC で直書きしない。日足は NY 17:00 区切り。M5/M15/H1 は UTC の時計。
   - 「同じ時刻の 20 日前」は夏時間の切り替えでずれる。ずれたまま使う、と §2.6 に書いた通りにする（勝手に補正しない）。
   - 既存 `live/market_pack_v2.py: _classify_session` は UTC の時だけで決める粗い分類で、設計の `f_session`（現地時計）とは別物。混ぜない・直さない。
3. **index の空間**
   - 足の index は「その時間足の `BarArray`」の中だけで意味を持つ。M5 の `k` を H1 の配列に使わない。時間足をまたぐ時は必ず時刻（`t_close`）で対応させ、上位足は `completed_upto` で読む。
   - `BarArray.t` は始値時刻、`t_close` は終値時刻。トリガの「時点」は `t_close[k]`。
   - 表示窓の中の相対番号（0〜59）と全系列の index を混ぜない（設計 §9.9）。
   - 合成足（`n_src == 0`）も index を持つ。波は飛ばすが index は詰めない。
   - 波の `kind` は `"H"`/`"L"`、既存 `live/pivots_v2.py` は別の型・別の表記。変換は `as_design_pivots` だけで行う。
4. **既存のものを変えない**
   - 既存テスト・既存の `live/`・`corpus/`・`offline/`・`ai/`・`postmortem/`・`docs/SPEC.md` を編集しない（設計 §15 の例外だけ）。`offline/forex_factory_calendar.py` の不具合（HTML 応答）も**包む側で**直す。
   - 「置き換える」「やめる」と研究に書いてあっても、この追補の §1.1 のとおり追加で実装する。owner の線（`OwnerLineRule`、`LEGACY60`）の数字と並び順に触らない。
   - 研究表から行を消さない。関門もゲートも列。`if gate_blocked: continue` を研究のコードに書かない。
   - 新しいテスト用フォルダ（`tests/structure/` など）には、既存の `tests/live/` と同じく `__init__.py` を置く（同名のテストファイルの衝突を避ける）。
   - 依存を足さない（numpy・pydantic・標準ライブラリのまま。pandas・scipy・hypothesis を import しない）。
5. **`src/` に書いてはいけない文字列（`.github/workflows/safety_lint.yml`、`grep -rn -E` の部分一致。コメント・docstring・日本語文の中でも当たる）**
   - `src/` 全体: `(oanda|paper_broker|paper_trade|live_order|place_order|broker_api|execute_trade|oanda_open_order|order_book_api)`
   - `src/fx_monitor/live/`・`tools/`・`corpus/`: `(send_to_(discord|line|slack|webhook)|dispatch_notification|notify\.dispatch)`
   - `src/fx_monitor/live/`: `(pattern_kind|wave_derived_lines_draft|structural_lines_draft|trendline_context_draft|royal_road_procedure_checklist_draft)`
   - `src/` 全体: `(from_ai_to_ready|ai_decides_ready|ai_triggers_notification)`
   - 部分一致なので、たとえば「re」＋ **1 番目のパターン（`src/` 全体）の 5 番目の選択肢**、のように**前後に文字が付いた名前も当たる**（2 番目のパターンは通知の語の一覧で、これとは別）。機械的な決まり: **`src/` の中で、名前（ファイル・関数・変数・引数・辞書のキー・コメントの英単語）を `_order`・`_trade` で終わらせない。`broker` を含めない。** 「並べ替え」には `sort_key`・`rank`・`sequence`、「入場」には `entry`・`fill`、「実行」には `run`・`simulate` を使う。業者名（研究 §5.3 に出てくる会社名）を `src/` に書かない。出典 URL に業者名が入る場合は `docs/` か `research_state/` に置く。
   - この追補が足す名前（`waves`、`level_sets`、`floor_pivots`、`calendar_archive`、`briefing`、`costs`、`exits`、`baseline`、`level_factors`、`factor_groups`、`regime`、`level_study`、`entry_delay_min`、`slip_manual_pips`、`owner_log` の `action`、第 2 版で足した `same_bar_cand`、`from_close`、`placebo_near_matrix`、`placebo_summary`、`level_spans`、`cover_week`、`calendar_for_row`、`to_design_events`、`event_s_block`、`trading_day_start`、`trading_week_start`、`n_rollovers`、`stop_inside_spread`、`swap_long_pips_per_night`、`breakeven_win_rate_net`、`c_groups_tech`、`registry_id`、`n_comparisons`）は上のどれにも当たらないことを、この文書を書いた時点で目で確認しました。**grep は実行していません。** 実装者はコミット前に必ず 4 本の grep を実行してください。
   - 波に関するコード・フィールドを `src/fx_monitor/live/` と `MarketAnalysisPackV2` に置かない（既存テストが `pattern_kind`・`neckline_price`・`possible_double_top`・`*_draft` を禁止している。波は `structure/` と `JudgementPackV3` だけ）。
   - テスト `test_safety_lint_patterns_absent_in_src` は、ワークフローの YAML から `grep -rn -E "..."` の正規表現を**読み取って** `src/` を検査する。テストのソースに禁止語を書かない（設計 §6.1）。
6. **言葉**
   - 「確認済み」「検証済み」「動作する」「完了」を、台帳の PASS の引用以外で書かない（設計 §10.3）。報告は台帳の行をそのまま引用する。
   - プラセボと本物を取り違えない: 列名は `lv_`（本物）と `lvp_`（プラセボ）。owner 向けの画面では「比較用のでたらめ水準」と表示する。
   - 「仮」の先端を使った値には、列名に `_prov`、画面に「仮」を必ず付ける。
   - 研究の数字（k=1.5/3/6、区分 S/A/B、立入禁止の時間幅、0.25×ATR など）は「出発点・未検証」。画面と報告で「[提案]」「暫定」を落とさない。
7. **数え間違い**
   - `c_groups` は因子の数ではなくグループの数。同じグループの列をいくつ足しても 1。
   - 損益分岐勝率は出口ごとに違う。`COST_AUTO` での `X_P6_3` の損益分岐は約 36.8%（= 3.5/9.5。勝ち +6.0、負け −3.5 pips）。優位性が何もなければ、期待される勝率は約 (3 − 0.8)/9 = 24% 前後（bid が +6.8 動く前に −2.2 動く方が先に来やすい）。高い勝率・低い勝率を単独で比べず、必ず同じ行の損益分岐勝率と比べる。
   - コストの数え方は 2 つある（§2.8）。シミュレータの表には実現値の損益分岐（`1/(1+realised_rr)`）だけ。研究 §3.3 の式（`breakeven_win_rate_fixed`）を横に並べるとコストを二重に数える。
   - 検定を足したら登録簿に数える（§2.4.4）。出口グリッドは「探索」で 540 個の比較。p 値は登録した検定にだけ出す。主構成は設計のまま。
   - 「重なり」は family の数ではなく出どころの種類の数（§2.3.2）。同じ日足から作る水準は式でつながっているので 1 と数える。

---

## 5. 未解決（owner の決定、または実データでの測定が要るもの）

実装者は下を `docs/DECISIONS.md` の「未確認事項」に写し、既定で進めます。

| # | 内容 | この追補の既定 | 決めるのに必要なもの |
|---|---|---|---|
| 1 | 研究の対象は M1〜M5 だが、設計のトリガ時間足は M5/M15/H1。M1 のトリガを足すか | 足さない（M5 が最短。出口グリッドで短い保有を測る） | 実 M1 での処理時間（設計 §8.8 の関門）とコスト比の測定。足す時は登録簿に登録 |
| 2 | 研究はアラートアプリ（MT5、Windows PC、通知）を推奨。リポジトリは通知・連動を「永久禁止」とし CI が検査 | 方針は変えない。アラート・通知・MT5 連携は実装しない | owner の決定（研究の owner への質問 1・2・8） |
| 3 | カレンダーの週次保存をコミットしてよいか（配信元の規約は未読） | `research_state/calendar_archive/` に保存（コミット対象）。`DECISIONS.md` に規約未確認と明記 | owner の決定。公開リポジトリなら無視リストへ |
| 4 | 波の Wilder ATR と波の状態は全履歴に依存する。設計の「コールドスタート同等」を満たすかは未測定 | テストに含め、不一致なら `REPLAY_BARS` を増やす。テストは緩めない | 実装後の測定 |
| 5 | 波の既定値（k=1.5/3/6、下限、ギャップ規則）は 7 日・1.37 pips 刻みの M5 だけの暫定値。下限とギャップ規則は研究でも未実装 | 既定のまま作り、フェーズ4b で 1 回だけ測り直して凍結 | 実 M1 |
| 6 | 区分 S/A/B の語の表は、配信の実際の表記と照合できていない（手元の 1 週間分で当たる title を見たのは 6 つだけで、区分 S の語は 0）。時間幅（30 分前〜60 分後）も慣習 | §2.5.1・§2.5.4 の表。当たらない語は台帳に `NOT_CHECKED` | 保存分の蓄積と owner の確認 |
| 7 | 司令塔（LLM）がバイアスを記入する（研究）対「AI はスタンスを作らない」（設計） | 別ファイル・別の因子・`g_fund` は通さない・フォワード分だけ | owner が「司令塔メモを owner 入力として扱う」と決めれば統合できる |
| 8 | グループの投票規則（過半数）と投票する列の選び方は設計者の案 | §2.4.3 の表で事前登録 | owner の確認（任意）。結果を見てからは変えない |
| 9 | 研究 §4.5 のパターンのしきい値と設計 §8.6 のしきい値が違う | 設計の値を使う。研究の値は `alt_r45_*` として名前だけ | 線スコア（設計 §12）と owner の ○× |
| 10 | 「owner の質問は推奨の既定で進める」の解釈（「AI の推奨」列か「答えるまでの既定」列か） | §0 のとおり「AI の推奨」列。owner の作業が要るものだけ「答えるまでの既定」。画面は owner未決定のまま | owner の一言 |
| 11 | 追補で因子と出口が増え、検定の族が大きくなる（設計の約 120 → 数百）。小さな効果は「支持」に届きにくくなる | 族は 1 つのまま。支持の条件は緩めない | — （意図した副作用。報告に族の大きさを印字） |
| 12 | スワップ（NY 17:00 の持ち越しの金利調整）の値が無い | 計上しない（`swap_*` は None）。またいだ取引の割合を印字 | owner の業者の実際の値（owner 入力）。値を推測で入れない |
| 13 | 同じ足で反転した後の候補を終値にする規則（`same_bar_cand="CLOSE"`）は、研究の測定（`"EXTREME"` 相当）と違う。波の数・脚の長さが変わる | 既定は `"CLOSE"`。フェーズ4b の測り直しで両方を並べて `DECISIONS.md` に書く | 実 M1 |
| 14 | 履歴カレンダーの範囲の申告（`history_events_coverage.json`）は owner の出典が要る。そろうまで過去の行の区分 S の列・固定ゲートは「不明」 | 空で始める。4 種類そろうまで UNKNOWN | owner が公式の日程ページを開いて出典を渡す |
| 15 | 水準タッチ研究の層（4 時間 × 側の 12 層）で条件が十分そろうかは未確認。前日高安のプラセボ（ずらした高安）は、位置の違いが残る | 12 層で進め、層をそろえない値も並べる | 実 M1 での到達時刻の分布 |

---

## 6. 指摘→対応（第 2 版。設計レビューの 39 件 = blocker 2・major 18・minor 19）

重大度: B = blocker、M = major、m = minor。対応: **採用** = 指摘の直し方のとおり本文を直した ／ **採用（統合）** = 同じ箇所への 2 件の指摘を 1 つの仕様にまとめた（食い違う部分はどちらを採ったかを書く） ／ **一部不採用** = 理由つきで指摘の一部を採らなかった。全部を退けた指摘はありません。

| # | 重大度 | 指摘（要約） | 対応 | 直した場所／採らなかった部分と理由 |
|---|---|---|---|---|
| 1 | M | 同じ足での反転後の候補が、実際には前に付いたかもしれない極値になる | 採用 | §2.1.1 `same_bar_cand`（既定 `"CLOSE"`）・`from_close`、§2.1.4、§2.1.7 `test_wave_same_bar_close_candidate`。参照一致テストは `"EXTREME"` |
| 2 | M | `test_wave_no_repaint` が昇格で必ず落ちる | 採用（統合。#19 と同じ箇所） | §2.1.7。段ごとの集合 `S_j(a)` を `wave_pivots_asof` から作る形に統一 |
| 3 | M | `c_groups_known < 9` の除外で H1 の表が祝日の行だけになる | 採用（統合。#26 と同じ箇所） | §2.4.3・§2.4.4・§2.10・§2.5.3。登録する統計量は `c_groups_tech`、`f_holiday_thin` は UNKNOWN で None、`f_fixed_thin_day` を TIME に追加。列名は `c_groups_tech` に統一（#26 の `c_groups_ex_fund` は同じものなので別名を作らない） |
| 4 | M | コストの数え方が 2 つ混ざり、`X_P6_3` の説明が誤り | 採用 | §2.7 `breakeven_win_rate_net`、§2.8「コストの数え方」「損切りがスプレッドの内側」、`SimResult.stop_inside_spread`、§4-7 |
| 5 | M | 保存分を ISO 週で引くと対象週がずれる | 採用（統合。#24 と同じ箇所） | §2.5.1 `cover_week`・`Snapshot.cover_from_utc/cover_to_utc`・ファイル名・`calendar_asof`。**一部不採用**: 週の決め方は「最も早いイベント」ではなく #24 の「イベント時刻の中央値」を採った（前週の端の 1 件が紛れた時に週がずれないため）。フィールド名は #24 の `cover_from_utc`／`cover_to_utc` に統一 |
| 6 | M | NFP だけの履歴で、他の S の発表が「イベントなし」に見える | 採用 | §2.5.1「履歴の範囲」（`history_events_coverage.json`、NFP の行の表記）、§2.5.3、§2.5.4、`test_nfp_only_history_is_unknown`。祝日用に `HOLIDAY` の範囲も足した |
| 7 | M | プラセボが本物の機械的な重なりを壊し、比較が公平でない | 採用 | §2.3.1（DAY 共有のずらし、`ORIGIN`、`PP_FIB_DUP`、`pb_ppcoef_*` を因子列から外す）、§2.3.2（出どころで数える）、`test_placebo_preserves_coincidences`。`pp_fib_R3/S3` は「Level にしない」を選んだ |
| 8 | M | FIB プラセボの除外が比率単位、`first_touch` が通過済みの水準を初接触と数える | 採用 | §2.3.1（ATR 距離の条件、200 回で打ち切り、`lv_{F}_separable`）、§2.3.2（`first_touch` の開始、`crossed_before_valid`）、§2.3.3-6 |
| 9 | M | 検定の数え漏れ（H6 の数、`p_real_ge`、`level_type` ごとの `placebo_p`） | 採用 | §2.4.4（H6 = 540、H0(iii)、H2p、p 値の決まり 1〜4）、§2.8、§2.9、§2.10（`n_comparisons`、`registry_id`） |
| 10 | m | 段 j の立ち上げで idx が同じ時の扱い | 採用 | §2.1.4（同じなら L。`pool` の `>` の注記） |
| 11 | m | 「合成足は極値にならない」は誤り | 採用 | §2.1.3 `l_real`／`h_real`、§2.1.4、`test_wave_extrema_skip_synthetic` |
| 12 | m | `fetch_weekly_calendar_safe` が `AttributeError` などを通す | 採用（統合。#30 と同じ箇所） | §2.5.1（`Exception` を捕捉、`"FAILED: empty"`、テスト a〜e、`urlopen` を差し替えた 2 例） |
| 13 | m | 「1 時間ずれる」のテスト文があいまい | 採用 | §2.5.2 の表（5 つの日付の期待値） |
| 14 | m | ランダム入場の時刻合わせが夏時間をまたぐ。`X_STRUCT` が未定義 | 採用 | §2.9（`session_label` とロンドンの現地の時、`X_STRUCT` 用の目標、欠けた時の文） |
| 15 | m | 水準タッチの比較で条件がそろっていない。ROUND プラセボの週の境 | 採用 | §2.3.5 `placebo_test`（12 層）、§2.3.1 ROUND（取引週、`valid_from_t`／`valid_to_t`）。`valid_to_t` は比較の組から外した |
| 16 | m | family ごとに 1 本だけ選ぶので `near_behind` と `near_ahead` が排他 | 採用 | §2.3.2（`Lv_b`・`Lv_a`、`dist_behind_atr`・`dist_ahead_atr`） |
| 17 | m | 保存分を 1 つの履歴に混ぜると先読みと二重計上 | 採用 | §2.5.1 `calendar_for_row`（混ぜない。保存分が勝つ）、テスト |
| 18 | m | スワップが無い | 採用 | §2.7（`swap_*`、`n_rollovers`、`Stats` の 2 項目、印字文）、§5-12 |
| 19 | B | as-of の読み出しが未来の `conf` を返す | 採用 | §2.1.1・§2.1.2（`wave_pivots_asof` が隠した写しを返す、`wave_json` の中身）、§2.1.7 `test_wave_asof_masks_future_conf`、§4-1 |
| 20 | B | 波由来のトリガが既存の代表を入れ替える | 採用 | §2.2（並び順 `(is_wave_only, −menu_score, object_id)`、`test_wave_source_never_changes_representative`、主構成の表を 2 通り） |
| 21 | M | `compute_waves` に `pip` が無い、`thr` を持っていない、初期値が未記載 | 採用 | §2.1.1（`thr`、初期値、`warmup`）、§2.1.2（引数 `pip`）、§2.1.3、§2.4.2 |
| 22 | M | `PlaceboContext` が未定義、`round_levels`・`fib_levels` の引数不足、`valid_to_t` が未来の情報 | 採用（統合。#15 と同じ箇所） | §2.3.1。**一部不採用**: ROUND プラセボのキーは「`asof_t` の ISO 年週」ではなく #15 の取引週（日曜 17:00 NY）を採った（ISO 週の境は月曜 0 時 UTC で、週の途中でずらし量が変わるため）。`valid_to_t` は「常に None」に 1 つだけ例外を置いた（ROUND プラセボ。暦だけで決まり未来の価格を使わない） |
| 23 | M | rep 1 以降のプラセボ成績の計算の道筋が無い | 採用 | §2.3.2 `placebo_near_matrix`・`placebo_summary`、§2.3.3-3（保存先・定義・件数不足の rep）。`placebo_p` を出す行は #9 に合わせて family 単位 × 主構成に限った |
| 24 | M | 保存分の対象週が ISO 週 | 採用（統合。#5 と同じ箇所） | §2.5.1（#5 の行を参照） |
| 25 | M | 設計の `CalendarResult`・`Event` とのつなぎが無い。健全性検査が通らなくなる | 採用（統合。#6・#17 と同じ箇所） | §2.5.1（末尾フィールド、対応表、`to_design_events`、USD/EUR だけ、検査は S と HIGH の行だけ）。**一部不採用 2 点**: (a) 「その週に行が 1 件あれば KNOWN」は採らず、#6 の範囲の申告を採った（行が無いこととイベントが無いことを区別できないため）。(b) `load_history_events` に `archive_root` を足す案は採らなかった（#17 のとおり保存分を履歴に取り込まないので、引数が要らない） |
| 26 | M | グループ数の表が空になる。行の除外があいまい | 採用（統合。#3 と同じ箇所） | §2.10 の表 1〜4 と「除外という言葉の決まり」。**一部不採用**: 「None のグループを不成立に数えた全行の表」を登録する統計量にはせず、参考の表（1b・3）にした。登録するのは #3 の `c_groups_tech`（8 グループがそろった行）。理由: 「判定不能」を「不成立」に混ぜた値を検定にかけると、この文書の他の決まり（不明を外に混ぜない）と食い違う。因子表の行は 1 つも消さない |
| 27 | M | `spread_entry_pips` などの定義と持ち主が無い | 採用 | §2.7（`SimResult` の末尾フィールドと数値例） |
| 28 | M | 「NY の日」が 2 つの意味で使われている | 採用 | §2.5.2（`ny_date`・`trading_day_start`・使い分けの表・テスト）、§2.3.2、§2.6 |
| 29 | M | 参照一致テストの細部（同じ idx、`kind` の表記、写すファイル） | 採用 | §2.1.4、§2.1.7（手順 1〜6）。`hierarchical` が `PIP` を読むので、3 関数に加えて定数 `PIP` も写す、とした |
| 30 | m | `fetch_weekly_calendar_safe` の捕捉範囲、`save_snapshot` の空の時 | 採用 | §2.5.1（#12 の行を参照。`save_snapshot([])` は `ValueError`） |
| 31 | m | 区分の規則 6 のかっこ、部分一致、実在 title の記述、テストの組 | 採用 | §2.5.1（`has()`、規則 6、6 つの title、テストの組）。加えて規則 2 に `adp` の除外を足した（民間の雇用統計が区分 S に当たるのを防ぐ。表記は未確認） |
| 32 | m | `GateResult.source` の値、120 分の境界 | 採用 | §2.5.4（`"fixed"`、`event_s_block`）。**一部不採用**: 窓は指摘の式 `−30 <= m < 60` ではなく `−30 < m < 60` にした。指摘が同時に求める「ちょうど 30 分前は PASS」と、既存の区間 `PRE_30_60`（30 分を含む）に合うのは後者のため |
| 33 | m | 時間切れの数値例の入力不足、`matched_random_triggers` に `pip` が無い | 採用 | §2.8 の数値例、§2.9 の引数 |
| 34 | m | 処理時間で出口を外す規則が裁量 | 採用 | §2.8（`exits_v1.json` をフェーズ5 で固定、外せるのは最初の実行前だけ、テスト）、§3 フェーズ5・6 |
| 35 | m | `costs.py` の「依存がない」は誤り。循環 import | 採用 | §1 項目 2、§2.7（import の向きと順番）、§3 フェーズ5 |
| 36 | m | `macd_hist` は窓だけで決まらない | 採用 | §2.4.1、§3 フェーズ1 のテスト |
| 37 | m | 損益分岐のテストが機械的に書けない | 採用 | §2.10（`data-k` 属性、テスト） |
| 38 | m | 禁止語の手がかりが違うパターンを指す。`owner_log` の列数 | 採用 | §4-5、§1 項目 23 |
| 39 | m | `lvp_*`・`grp_*` のグループ、script の指す先、`wave_study` の式 | 採用 | §2.4.3、§2.5.1、§3 フェーズ0・4a |

番号は受け取った指摘の並び順です。「一部不採用」は 5 件（#5、#22、#25、#26、#32）で、どれも同じ箇所への 2 つの指摘が食い違った時にどちらかを採ったもの、または指摘の式が指摘自身の求めるテストと合わなかったものです。

> 追補 (2026-12-22, owner の方針変更): 「発注・ブローカー・通知のコードは永久禁止」は取り下げられた。隔離した src/fx_monitor/execution/ の中だけが例外で、
> 既定は dry-run・模擬・ネットワークなし。本物のお金の発注経路は無い。この層 (この文書の対象) の決まりは変わらない。詳細: docs/CYCLE2_PLAN.md §4、docs/DECISIONS.md C2-25。
