# CYCLE1_PLAN — 第 1 周の拘束力のある実装計画（機械的な指定）

> **これは計画です。ここに書いたコードは 1 行も実装されていません。** 数値の既定値は設計（`docs/DESIGN_v2.md`、以下「設計」）と追補（`docs/DESIGN_v2_addendum.md`、以下「追補」）から取り、出所の節を書きました。設計が黙っている所・このデータでは実行できない所は、この計画が決めて **[C1決定]** と印を付け、`docs/DECISIONS.md` に同じ番号（C1-xx）で記録しています。
> **優先順位**: この計画 ＞ 追補 ＞ 設計。食い違ったらこの計画に従い、勝手に設計側へ戻さない。
> **すべての結果は暫定です。** 使えるデータは yfinance の 5 分足 約 12 週と 1 時間足 約 2.8 年だけで、価格が約 1.2 pips 刻み、bid/ask なし、1 分足なしです（§0.3）。
> 作成日: 2026-12-22 ／ ブランチ: `claude/initial-scaffold-setup-naMYM` ／ 実装担当: 段階ごとに別の実装者（この文書だけを読んで作業する前提）

---

## 0. 全段階に共通の決まり

### 0.1 目的と原則（ownerの方針）

- 目標: 「勝率が高い方法を見つけて地味にお金を増やす」。関心は短時間の保有。
- **どの技術要素も「手法」ではなく「確率を上げる要素（因子）」**。機械的な **トリガ** が「いつ・どちら向きに・どこで切るか」だけを決め、それ以外は全部、トリガ 1 件 = 1 行の表の **列** に記録する。**行は絶対に消さない**（`if ...: continue` で候補を捨てるコードを研究側に書かない）。
- 見るのは勝率 **と** コスト後の期待値・件数・ぶれ幅。勝率だけの数字は 1 つも出さない。
- 計算はすべて **因果的**: トリガ足 `k` の終値が確定した時点で分かっている情報だけを使い、入るのは次の足の始値。
- LLM は実時間ループの外の司令塔。コードは発注しない・通知しない・ネットワークに触れない・API キーを要らない。

### 0.2 絶対の禁止事項（全段階）

1. **追加のみ**。既存モジュール・既存テスト・`docs/SPEC.md` を編集・削除しない。新しいコードは新しいファイルに置く。例外は段階 4 の `pyproject.toml` への 2 行追加だけ。
2. `.github/workflows/safety_lint.yml` の 4 本の `grep -rn -E` に当たる文字列を `src/` に書かない（コメント・docstring・日本語文の中でも当たる）。機械的な決まり: **`src/` の名前（ファイル・関数・変数・引数・辞書キー・コメントの英単語）を `_order`・`_trade` で終わらせない。`broker` を含めない。業者名を書かない。**「並べ替え」は `rank`/`sort_key`、「入場」は `entry`/`fill`、「実行」は `run`/`simulate`、「パーフェクトオーダー」は `ma_po`。各段階の終わりに §0.9 の lint コマンドを必ず実行する。
3. ネットワークに触れるコード・テストを書かない（`urllib`・`requests`・`yfinance` を新規コードで import しない）。
4. 決定的に: 乱数は必ず固定 seed の `np.random.default_rng(seed)`。`time.time()`・`datetime.now()`・`random` モジュール・環境依存の順序（`set` の反復順、`dict` に入れた順に依存する出力）を使わない。出力は必ずキーで並べ替える。
5. 依存を足さない。**`src/` の新規コードが import してよいのは 標準ライブラリ・numpy・pydantic（既存関数を呼ぶ所だけ）・`fx_monitor` 内だけ**。pandas・scipy・hypothesis を import しない（テストでも使わない）。
6. 成果物を `/tmp` に置かない。テストの一時ファイルは pytest の `tmp_path`。
7. 証拠なしに成功を主張しない。報告には実行したコマンドと実際の出力の末尾をそのまま貼る。失敗・未実施は「失敗」「未実施」と書く。「確認済み」「検証済み」「保証」という語を成果物（報告・ページ）に書かない。
8. 既存テストの通過数を減らさない。基準は **`python3 -m pytest -p no:warnings 2>&1 | tail -1` → `207 passed`**（2026-12-22 実測。`pyproject.toml` の `addopts = "-q"` があるので、コマンド側にも `-q` を付けると要約行が消える。件数を見る時は `-q` を付けない）。
9. コミットは段階の最後に 1 回。`git add <個別のパス>`（`git add -A` 禁止）。他のブランチを作らない。push しない。コミット文の末尾に指定の 2 行のトレーラを付ける（タスク指示に書かれたもの。コードやコミット本文にモデル名を書かない）。

> 追補 (2026-12-22, owner の方針変更): 「発注・ブローカー・通知のコードは永久禁止」は取り下げられた。隔離した src/fx_monitor/execution/ の中だけが例外で、
> 既定は dry-run・模擬・ネットワークなし。本物のお金の発注経路は無い。この層 (この文書の対象) の決まりは変わらない。詳細: docs/CYCLE2_PLAN.md §4、docs/DECISIONS.md C2-25。

### 0.3 データ（第 1 周で使えるものは これだけ）

| ファイル | 中身 | 実測（2026-12-22） |
|---|---|---|
| `data/ohlc/yf_eurusd_m5_60d_20261222.csv` | M5 16,948 本。列 `t_utc,open,high,low,close`。`t_utc` は `2026-09-29 23:00:00+00:00` の形（足の**始値時刻**） | 期間 2026-09-29 23:00 〜 2026-12-22 15:45 UTC。時刻の重複・逆順 0、OHLC の矛盾 0。足の間隔: 300 秒 16,933、1,200 秒 2（2026-10-15 06:10→06:30、2026-11-23 00:15→00:35）、週末 12。値幅の中央値 1.26 pips、高値=安値 11.1%、ヒゲなし 61.2%。価格の刻みの中央値 1.21 pips（最小 1.13）。ATR14 の中央値 2.25 pips（5%点 1.26、95%点 4.31） |
| `data/ohlc/yf_eurusd_h1_730d_20261222.csv` | H1 17,256 本。同じ列 | 期間 2024-03-06 00:00 〜 2026-12-22 15:00 UTC。重複・矛盾 0。週末 146、日中の欠落 11（最大 14 時間、祝日）。ATR14 の中央値 約 10 pips |
| `data/ohlc/experiment_7day.json` | 旧 M5 1,357 本（`[{"t","o","h","l","c","v"}]`） | 波の参照実装との一致テスト専用 |

- 週の形（実測）: 週の最初の足は **ロンドン月曜 00:00**（= NY 日曜 19:00 か 20:00）、最後の足は **NY 金曜 17:25 始値**。NY 土曜の足は無い。
- M15 は M5 から、H4・D1・W1 は H1 から作る。M5 から作った H1 は使わない（H1 は H1 ファイル）。
- **設計に織り込む結果（必須）**: (a) 1 分足が無いので ENTRY は「トリガ足の次の M5 足の始値」。シミュレーションは M5 足を 1 本ずつ進める。(b) 同じ M5 足の中に損切りと利確の両方があれば **損切り**（悲観側）。(c) 損切り幅か利確幅が **5.0 pips 未満** の取引は評価しない（結果 `UNEVALUABLE`、表示は「評価不能」）。(d) すべての出力に「暫定」と書く。
- `data/` は `.gitignore` にあるが上の 3 ファイルは追跡済み。テストはリポジトリのルートからの相対パス（`Path(__file__).resolve().parents[n] / "data/ohlc/..."`）で読む。

### 0.4 時刻と index の決まり（正典）

1. 時刻はすべて **UTC の epoch 秒（int）**。`BarArray.t[i]` = 足 `i` の **始値時刻**、`BarArray.t_close[i]` = 終値時刻（M5 なら `t + 300`）。
2. **足は終値が確定してからしか使えない**: 「時刻 `T` で使える足」= `t_close[i] <= T` の足。
3. index は「その時間足の `BarArray`」の中だけで意味を持つ。M5 の `k` を M15・H1 の配列に使わない。時間足をまたぐ時は必ず時刻で対応させ、`completed_upto(bars_htf, asof_t)` 経由で読む。
4. トリガの「時点」は `asof_t = t_close[k]`（トリガ時間足 `X` の足 `k`）。ENTRY は `t >= asof_t` の最初の M5 足の始値。
5. 現地時刻は `zoneinfo`（`America/New_York`、`Europe/London`、`Asia/Tokyo`）で変換する。`+9 時間` のような固定の足し算を書かない。日足は NY 17:00 区切り、M5/M15/H1 は UTC の時計。
6. `pip = 0.0001`（`symbol_meta("EURUSD").pip`）。`10000` を直書きしない。
7. 価格の比較で誤差が問題になる所（しきい値ちょうど）は、この計画の式の不等号（`>=`・`>`）をそのまま使う。丸めを足さない。

### 0.5 as-of 規則（すべての関数が守る）

> **`f(全データ, k)` と `f(全データを足 k で切ったもの, k)` は完全に同じ値を返す。**

- 関数は `(…, tf, k)` を受け取り、`tf` の `index <= k` と、他の時間足の `t_close <= t_close_tf[k]` の足だけを読む。
- 系列（ATR・指標・波）は「最初の足から左→右に 1 回」計算する。足 `j` の値は足 `0..j` だけで決まること（前から順に決まる計算だけを使う。全体の平均・全体の最大・後ろ向きの平滑を使わない）。
- 切り詰めは必ず **index 0 から**（`bars.slice(0, k + 1)`）。途中から切らない。
- 波のピボットは `conf[level] <= k` のものだけ。`ws.pivots` を直接回して `i <= k` で絞るのは誤り（追補 §4-1）。必ず `wave_pivots_asof`・`wave_legs_asof`・`last_confirmed_pivots` を通す。
- 水準は `valid_from_t <= asof_t` のものだけ。日足・週足由来の水準は **完成した** 足だけから作る。
- `None` は「不明（UNKNOWN）」。**絶対に 0 や False に置き換えない。**
- 新しい関数・列を足したら、その段階の切り詰め不変テストの対象に必ず入れる。

### 0.6 パッケージ構成（第 1 周で作るもの全部）

```
src/fx_monitor/market/      symbol.py clock.py bars.py events.py                       （段階 1・2）
src/fx_monitor/structure/   waves.py asof.py indicators_series.py candles.py
                            floor_pivots.py level_sets.py                               （段階 1・2）
src/fx_monitor/research/    costs.py context.py factor_registry.py owner_line.py bar_factors.py
                            level_factors.py factor_groups.py factors.py                （段階 2）
                            params.py level_objects.py triggers.py exits.py sim.py baseline.py   （段階 3）
                            splits.py stats.py table.py analysis.py report.py           （段階 4）
src/fx_monitor/tools/       research_build.py research_report.py                        （段階 4）
research_state/c1/          prereg/*.json（事前登録）、出力（段階 4）
tests/helpers/ tests/market/ tests/structure/ tests/research/                           （各段階）
```

新しいテスト用フォルダには必ず空の `__init__.py` を置く（`tests/helpers/`、`tests/market/`、`tests/structure/`、`tests/structure/fixtures/`、`tests/research/`）。既存の `tests/tools/` には `__init__.py` が既にある。

### 0.7 第 1 周で **作らない** もの（延期。作ったら不合格）

判定レイヤ・LLM パック v3、レンダラの変更、注釈 UI、斜めの線・チャネル・波形をトリガ対象にすること、状態機械の斜め線対応、昇格の段階・フォワード記録・ロックボックス、HistData の取り込み、合成足（`fill_grid`）、フラクタル・ピボット（`structure/pivots.py`）とフラクタル由来の `dow_state`、関門 `g_*`、`X_STRUCT`、手動発注コスト・スワップ、司令塔ブリーフィング、カレンダーの週次保存、能力宣言・主張台帳、水準タッチ研究、一目・ストキャスティクス、プラセボの rep 1 以降、HTML の報告。

### 0.8 段階の一覧

| 段階 | 内容 | 新規ファイル数（src / tests / その他） |
|---|---|---|
| 1 | データ・時計・上位足・ATR・波 | 7 / 11 / 0 |
| 2 | 指標・水準・プラセボ・因子・グループ | 14 / 13 / 2 |
| 3 | 水準の状態機械・トリガ・出口・シミュレータ・ランダム基準 | 6 / 8 / 2 |
| 4 | 分割・統計・因子表・分析・報告・CLI | 7 / 7 / 事前登録 2 ＋ 出力 |

各段階の実装者は、**前の段階のファイルを編集しない**（不具合を見つけたら、直さずに報告に書く。例外: その段階の「前段階への追記」として明記したものだけ）。

### 0.9 各段階の終わりに必ず実行するコマンド（共通の完了条件）

```bash
cd /home/user/fx-royal-road-monitor
python3 -m pytest -p no:warnings 2>&1 | tail -1          # 「N passed」。N は 207 ＋ その段階までの新規テスト数。failed / error が 0
git status --short                                        # 既存ファイルの変更が無い（段階 4 の pyproject.toml を除く）
git diff --stat HEAD -- tests/ | tail -1                  # 既存テストファイルに差分が無いこと（新規ファイルは git status に ?? で出る）
! grep -rn -E "(oanda|paper_broker|paper_trade|live_order|place_order|broker_api|execute_trade|oanda_open_order|order_book_api)" src/
! grep -rn -E "(send_to_(discord|line|slack|webhook)|dispatch_notification|notify\.dispatch)" src/fx_monitor/live/ src/fx_monitor/tools/ src/fx_monitor/corpus/
! grep -rn -E "(pattern_kind|wave_derived_lines_draft|structural_lines_draft|trendline_context_draft|royal_road_procedure_checklist_draft)" src/fx_monitor/live/
! grep -rn -E "(from_ai_to_ready|ai_decides_ready|ai_triggers_notification)" src/
! grep -rn -E "^\s*(import|from)\s+(pandas|scipy|requests|yfinance|urllib|hypothesis)" src/fx_monitor/market src/fx_monitor/structure src/fx_monitor/research src/fx_monitor/tools/research_build.py src/fx_monitor/tools/research_report.py
```

`!` 付きの行は「何も出力されず終了コード 0」が合格。報告には各コマンドの実際の出力（末尾）を貼る。

---

## 1. 段階 1 — データ・時計・上位足・ATR・波

### 1.1 作るファイル

```
src/fx_monitor/market/__init__.py            （空）
src/fx_monitor/market/symbol.py
src/fx_monitor/market/clock.py
src/fx_monitor/market/bars.py
src/fx_monitor/structure/__init__.py         （空）
src/fx_monitor/structure/waves.py
src/fx_monitor/structure/asof.py
tests/helpers/__init__.py                    （空）
tests/helpers/synth.py
tests/market/__init__.py                     （空）
tests/market/test_clock.py
tests/market/test_bars.py
tests/structure/__init__.py                  （空）
tests/structure/fixtures/__init__.py         （空）
tests/structure/fixtures/wave_reference.py
tests/structure/test_waves.py
tests/structure/test_asof.py
tests/test_safety_lint_c1.py
```

### 1.2 `market/symbol.py`

```python
@dataclass(frozen=True)
class SymbolMeta:
    symbol: str
    pip: float

def symbol_meta(symbol: str = "EURUSD") -> SymbolMeta
    # "EURUSD" → SymbolMeta("EURUSD", 0.0001)。それ以外は KeyError。
```

### 1.3 `market/clock.py`（追補 §2.5.2。時刻の直書き禁止）

```python
NY = ZoneInfo("America/New_York"); LONDON = ZoneInfo("Europe/London"); TOKYO = ZoneInfo("Asia/Tokyo"); UTC = timezone.utc

def local_dt(t_utc: int, tz: ZoneInfo) -> datetime          # datetime.fromtimestamp(t_utc, tz)
def ny_date(t_utc: int) -> date                             # NY の暦の日付（0〜24 時）
def trading_day_start(t_utc: int) -> int
    # t 以前で最も近い「NY 17:00:00」の epoch 秒（t がちょうど 17:00 ならその時刻）。
    # d = local_dt(t, NY); c = datetime(d.year, d.month, d.day, 17, tzinfo=NY)
    # c > d なら c = datetime.combine(d.date() - timedelta(days=1), time(17), tzinfo=NY)。return int(c.timestamp())
def next_ny_17(start_utc: int) -> int
    # start（NY 17:00 の時刻）の NY 暦日 + 1 日の 17:00（NY）を epoch 秒で。24*3600 を足さない（夏時間の切替日は 23/25 時間）
def trading_week_start(t_utc: int) -> int
    # t 以前で最も近い「NY 日曜 17:00」。s = trading_day_start(t) から、NY の曜日が日曜になるまで暦日を 1 日ずつ戻す
def friday_cutoff(t_utc: int) -> int
    # その取引週の強制決済時刻 = trading_week_start(t) の NY 暦日 + 5 日 の 16:55（NY）       （設計 §5.2）
def session_label(t_utc: int) -> Literal["OVERLAP", "LONDON", "NY", "TOKYO", "OFF"]
    # 現地時計（半開区間 [開始, 終了)）: LONDON = ロンドン 08:00〜16:30、NY = NY 08:00〜17:00、TOKYO = 東京 09:00〜15:00。
    # ロンドンと NY の両方 → OVERLAP。優先 OVERLAP > LONDON > NY > TOKYO > OFF          （設計 付録C f_session）
def fix_window(t_utc: int) -> Literal["LONDON_FIX", "NY_CUT", "TOKYO_FIX", "NONE"]
    # ロンドン 16:00 ±15 分 / NY 10:00 ±15 分 / 東京 09:55 ±10 分（両端を含む）。重なったらこの順で先勝ち
def is_rollover(t_utc: int) -> bool          # NY 16:45 <= 時刻 < 18:15
def is_week_edge(t_utc: int) -> bool
    # NY 時計で: 日曜 17:00〜19:00、金曜 15:00〜17:00（設計 §5.2）。
    # [C1決定 C1-26] 市場が閉じている時間（金曜 17:00 以降・土曜・日曜 17:00 より前）も True にする
def week_open_hours(t_utc: int, hours: int = 6) -> bool     # t − trading_week_start(t) < hours*3600        [C1-26]
def week_close_hours(t_utc: int, hours: int = 6) -> bool    # 0 <= (friday_cutoff(t) + 300) − t <= hours*3600 （金曜 17:00 NY までの残り）[C1-26]
def is_month_end(t_utc: int) -> bool         # ny_date が、その月の最後の 2 営業日（月〜金。祝日は見ない）
def fixed_thin_day(t_utc: int) -> bool       # ny_date が 12/24〜1/2、または米感謝祭（11 月の第 4 木曜。規則で計算）
def d1_bucket(t_utc: int) -> tuple[int, int]
    # 日足のバケツ (start, end)。s = trading_day_start(t)。s の NY の曜日が金曜なら s = その暦日 + 2 日の 17:00（NY）、
    # 土曜なら + 1 日の 17:00（NY）。つまり金曜 17:00 以降と日曜の足は「日曜 17:00 始まりの日」（= 月曜の日足）に入る。 [C1-05]
    # end = next_ny_17(s)
def h4_bucket(t_utc: int) -> tuple[int, int]
    # s = trading_day_start(t); e_day = next_ny_17(s); j = min((t − s) // 14400, 5)
    # start = s + j*14400; end = e_day if j == 5 else min(s + (j+1)*14400, e_day)        （NY 17:00 起点の 4 時間。設計 §7.2）
def w1_bucket(t_utc: int) -> tuple[int, int]
    # s = trading_week_start(t); end = s の NY 暦日 + 7 日の 17:00（NY）
```

### 1.4 `market/bars.py`（設計 §7.2 の縮小版）

```python
TF_SECONDS: dict[str, int] = {"M5": 300, "M15": 900, "H1": 3600, "H4": 14400, "D1": 86400, "W1": 604800}
MIN_SRC: dict[tuple[str, str], int] = {("M5", "M15"): 2, ("M5", "H1"): 6, ("H1", "H4"): 2, ("H1", "D1"): 12, ("H1", "W1"): 60}
    # 上位足 1 本に必要な元の足の最小本数（期待本数の約 50%。設計 §7.2「完成 = 期待本数の 50% 以上」）[C1-05]

@dataclass(frozen=True)
class BarArray:
    tf: str
    t: np.ndarray        # int64 始値時刻（UTC epoch 秒）。上位足ではバケツの開始時刻
    t_close: np.ndarray  # int64 終値時刻。上位足ではバケツの終了時刻
    o: np.ndarray; h: np.ndarray; l: np.ndarray; c: np.ndarray   # float64
    n_src: np.ndarray    # int32 元になった足の本数。読み込んだ足は 1。第 1 周に合成足（0）は無い [C1-02]
    def __len__(self) -> int
    def slice(self, start: int, stop: int) -> "BarArray"         # 各配列の [start:stop] の**コピー**

def load_ohlc_csv(path: Path, tf: Literal["M5", "H1"]) -> BarArray
    # csv.DictReader。t = int(datetime.fromisoformat(row["t_utc"]).timestamp())、t_close = t + TF_SECONDS[tf]、n_src = 1。
    # 読んだ後に check_bars を呼ぶ
def load_legacy_m5_json(path: Path) -> BarArray          # experiment_7day.json 用（キー t,o,h,l,c）。tf="M5"、n_src=1
def check_bars(bars: BarArray) -> None
    # 次のどれかで ValueError（日本語のメッセージ）: 本数 0、t が厳密に増加していない、t % TF_SECONDS != 0（M5・M15・H1 だけ）、
    # l <= min(o,c) かつ max(o,c) <= h の違反、NaN。
def bucket_bounds(t_utc: int, tf: str) -> tuple[int, int]
    # M15・H1: (t − t % sec, その + sec)。H4/D1/W1: clock.h4_bucket / d1_bucket / w1_bucket
def resample(bars: BarArray, tf_to: str) -> BarArray
    # 許す組は MIN_SRC のキーだけ（他は ValueError）。足ごとに bucket_bounds(bars.t[i], tf_to) を求め、end が同じで連続する足を 1 本にまとめる:
    #   t = start、t_close = end、o = 最初の o、h = max、l = min、c = 最後の c、n_src = n_src の合計。
    # n_src の合計 < MIN_SRC の上位足は **捨てる**（配列に入れない）。結果の t_close は厳密に増加する。
def completed_upto(bars: BarArray, asof_t: int) -> int
    # t_close <= asof_t の足の本数 = int(np.searchsorted(bars.t_close, asof_t, side="right"))。
    # **上位足を読む唯一の方法**。最後に完成した足の index は「返り値 − 1」（0 なら完成した足なし）
def quality_summary(bars: BarArray, pip: float) -> dict[str, float]
    # キー: n, share_h_eq_l, share_wickless（h == max(o,c) かつ l == min(o,c)）, median_range_pips,
    #       tick_pips_median（o,h,l,c の全ての異なる価格を昇順に並べた隣同士の差の中央値 / pip）, n_gaps_gt_30min
```

**完成の定義**: 上位足が「時刻 `T` で完成」= `t_close <= T`（かつ `resample` で捨てられていない）。切り詰めたデータでは最後のバケツが薄くなって捨てられることがあるが、そのバケツは `t_close > T` なので、どちらのデータでも読まれない。

### 1.5 `structure/waves.py`（追補 §2.1 をそのまま。違いは下の「第 1 周の縮小」だけ）

型 `WaveParams`・`WavePivot`・`WaveLeg`・`ProvisionalTip`・`WaveSeries`、定数 `WAVE_LEVELS = ("S","M","L")` は **追補 §2.1.1 のコードブロックをそのまま写す**（フィールド名・順番・既定値を変えない）。追加・変更は次だけ:

```python
C1_TICK_PIPS: float = 1.2                                  # 実測の価格刻み（中央値 1.21 pips）[C1-04]
C1_WAVE_PARAMS = WaveParams(tick_pips=C1_TICK_PIPS)        # ks=(1.5, 3.0, 6.0)、下限 = (2×1.2 + 0.6) = 3.0 pips

# WaveSeries に as-of 読み出しを速くするための 2 フィールドを **末尾に** 足す:
#   by_level: tuple[tuple[WavePivot, ...], tuple[WavePivot, ...], tuple[WavePivot, ...]]   段 j のピボットを conf[j] 昇順（同じ足の中は確定した順）
#   conf_by_level: tuple[np.ndarray, np.ndarray, np.ndarray]                               上と同じ並びの conf[j]（int64）。bisect 用

def gap_flags(bars: BarArray, max_gap_s: int = 1800) -> np.ndarray
    # gap[0] = True。gap[t] = (bars.t[t] − bars.t_close[t−1] > max_gap_s)
def wilder_atr14(bars: BarArray, gap: np.ndarray, period: int = 14, valid_from: int = 70) -> np.ndarray
    # 追補 §2.1.3。r = 足の通し番号（1 始まり）。tr = h−l（gap の足）/ max(h−l, |h−pc|, |l−pc|)（それ以外）。
    # r < period: 合計に足すだけ。r == period: a = 最初の period 本の単純平均。r > period: a = (a*(period−1) + tr)/period。
    # 出力は r < valid_from の間 NaN（index 0..68 が NaN、index 69 から値）。単位は価格。
def compute_waves(bars: BarArray, pip: float, params: WaveParams = WaveParams(), *, atr_override: np.ndarray | None = None) -> WaveSeries
def wave_pivots_asof(ws: WaveSeries, asof_i: int, level: int, lo_i: int = 0) -> list[WavePivot]
    # n = bisect_right(ws.conf_by_level[level], asof_i)。ws.by_level[level][:n] のうち i >= lo_i のものを、
    # conf を asof_i で隠した写し（追補 §2.1.2 の dataclasses.replace）にして、(i, kind で "H" が先) の昇順で返す
def last_confirmed_pivots(ws: WaveSeries, asof_i: int, level: int, kind: Literal["H", "L"], n: int, *, skip_warmup: bool = True) -> list[WavePivot]
    # 段 level として asof_i までに確定した kind のピボットのうち、**確定が新しい順** に最大 n 個（conf を隠した写し）。
    # ws.by_level[level] を bisect の位置から後ろ向きに走査する（全件を作らない）。第 1 周の因子・水準は主にこれを使う
def wave_legs_asof(ws: WaveSeries, asof_i: int, level: int) -> list[WaveLeg]          # confirmed_at <= asof_i。bisect で切る
def provisional_tip(ws: WaveSeries, asof_i: int, level: int) -> ProvisionalTip | None
    # ws.dir[level, asof_i] == 0 または ws.tip_i[level, asof_i] < 0 → None。
    # kind = "H"（dir == +1）/ "L"（−1）。price: 段 0 は compute_waves が足ごとに記録した候補の価格（下の tip_price）、段 1・2 は候補ピボットの price
def last_impulse_leg(ws: WaveSeries, asof_i: int, level: int) -> WaveLeg | None      # 追補 §2.1.2
def wave_dow_state(ws: WaveSeries, bars: BarArray, asof_i: int, level: int) -> tuple[Literal["UP", "DOWN", "MIXED", "UNKNOWN"], bool]   # 追補 §2.1.5
def wave_json(ws: WaveSeries, asof_i: int) -> str                                     # 追補 §2.1.2（キー順固定・浮動小数 %.10g）
```

`provisional_tip` の価格のために、`WaveSeries` の末尾にもう 1 つ `tip_price: np.ndarray`（float64、形 (3, n)、なければ NaN）を足す。

**アルゴリズム**: 前処理は追補 §2.1.3、本体は追補 §2.1.4 の擬似コード、脚・推進/調整・波のダウは追補 §2.1.5 を **1 行ずつそのまま** 実装する。既定値: `ks=(1.5, 3.0, 6.0)`、`atr_period=14`、`atr_valid_from=70`、`spread_floor_pips=0.6`、`use_floor=True`、`use_gap_rule=True`、`max_gap_s=1800`、`warmup_bars=300`、`same_bar_cand="CLOSE"`、波のダウのしきい値 `0.25×ATR`。

**第 1 周の縮小 [C1-02]**: 合成足（`n_src == 0`）は存在しない。`compute_waves` は冒頭で `if (bars.n_src <= 0).any(): raise ValueError(...)`。追補の擬似コードの「実足でない → …continue」の行と `l_real`/`h_real` は、`real` が全部 True の時と同じ動きになるように実装する（= 素の `l`/`h` を使ってよい）。追補のテスト `test_wave_extrema_skip_synthetic`・`test_wave_synthetic_bars_skipped`・`test_as_design_pivots_scales`・コールドスタート同等は **作らない**。`as_design_pivots` も作らない。

実装上の注意（追補 §2.1.4 から落としやすい点）:

- `確定(j, …)` は一度書いた `conf[j]`・`price`・`kind`・`retest_count` を二度と変えない。ピボットのキーは `(i, kind)`。
- ギャップ足（`gap[t]`）では候補の更新はするが、どの段も確定させない。
- 段 0 の立ち上げは厳密な不等号（同値は最初の足を残す）。同値の再接触は `retest += 1`。
- `impulse` は脚の `confirmed_at` の足の `dir` だけで決め、後から計算し直さない。
- 処理中は可変の作業用オブジェクトを使ってよいが、返す `WavePivot` は frozen。

### 1.6 `structure/asof.py`

```python
WAVE_TFS: tuple[str, ...] = ("M5", "M15", "H1")
ALL_TFS: tuple[str, ...] = ("M5", "M15", "H1", "H4", "D1", "W1")

@dataclass(frozen=True)
class TFData:
    tf: str
    bars: BarArray
    gap: np.ndarray            # gap_flags(bars)
    atr: np.ndarray            # wilder_atr14(bars, gap)。価格の単位。無効は NaN。**第 1 周の ATR はこの 1 系列だけ** [C1-03]
    waves: WaveSeries | None   # WAVE_TFS だけ。他は None

@dataclass(frozen=True)
class BarStore:
    symbol: str
    pip: float
    tfs: dict[str, TFData]
    def asof_index(self, tf: str, asof_t: int) -> int | None
        # n = completed_upto(self.tfs[tf].bars, asof_t); return n − 1 if n > 0 else None

def build_store(m5: BarArray, h1: BarArray, *, symbol: str = "EURUSD", wave_params: WaveParams = C1_WAVE_PARAMS) -> BarStore
    # M15 = resample(m5, "M15")、H4/D1/W1 = resample(h1, ...)。全時間足で gap・atr、WAVE_TFS で compute_waves（全系列で 1 回）
def truncate_inputs(m5: BarArray, h1: BarArray, i: int) -> tuple[BarArray, BarArray]
    # (m5.slice(0, i + 1), h1.slice(0, completed_upto(h1, m5.t_close[i])))。切り詰め不変テスト用
```

### 1.7 `tests/helpers/synth.py`

```python
def make_m5(n: int, seed: int, *, start_t: int = 1_790_726_400, sigma_pips: float = 2.0, tick_pips: float = 0.1,
            weekend_gaps: bool = True, p0: float = 1.1000) -> BarArray
    # rng = np.random.default_rng(seed)。足ごとに 4 歩のランダムウォーク（各歩 N(0, sigma_pips/2) pips）で o,h,l,c を作り、
    # tick_pips に丸める（round(x / (tick_pips*pip)) * tick_pips*pip）。t は start_t から 300 秒ごと。
    # weekend_gaps=True の時、clock.is_week_edge で「市場が閉じている時間」（金曜 17:00 NY〜日曜 17:00 NY）に当たる時刻は飛ばす。
    # start_t = 2026-09-30T00:00:00Z（水曜）。n_src=1。check_bars を通ること
def make_h1_from_m5(m5: BarArray) -> BarArray          # resample(m5, "H1")（テスト専用の H1）
def bars_from_ohlc(rows: Sequence[tuple[float, float, float, float]], *, tf: str = "M5", start_t: int = 1_790_726_400,
                   gaps_after: Mapping[int, int] | None = None) -> BarArray
    # 手作りの台本用。rows[i] = (o,h,l,c)。gaps_after = {足 index: その足の後に空ける秒数}
def flat_bars(closes: Sequence[float], **kw) -> BarArray   # o=h=l=c=closes[i] の足
```

### 1.8 テスト（段階 1。全部で 37 本前後。名前と内容は固定）

`tests/test_safety_lint_c1.py`

| テスト | 内容 |
|---|---|
| `test_safety_lint_patterns_absent_in_src` | `.github/workflows/safety_lint.yml` を文字列として読み、`grep -rn -E "(...)"`（改行継続を含む）の正規表現と対象ディレクトリを取り出し、`src/` の全 `.py`/`.json` を `re.search` で検査。当たりが 0。**テストのソースに禁止語を書かない** |
| `test_new_packages_have_no_forbidden_imports` | `src/fx_monitor/market`・`structure`・`research`（あれば）の `.py` に `^\s*(import|from)\s+(pandas|scipy|requests|yfinance|urllib|hypothesis)` が無い |

`tests/market/test_clock.py`（期待値はすべて `zoneinfo` で求めた UTC。追補 §2.5.2 の表）

| テスト | 内容 |
|---|---|
| `test_trading_day_start_and_ny_date` | `2027-01-04T21:59:00Z` → `ny_date == date(2027,1,4)`、`trading_day_start == 2027-01-03T22:00:00Z`。`2027-01-04T22:01:00Z` → `ny_date == date(2027,1,4)`、`trading_day_start == 2027-01-04T22:00:00Z`。ちょうど `22:00:00Z` → その時刻。`trading_week_start` は 3 つとも `2027-01-03T22:00:00Z` |
| `test_fix_window_dst_table` | 中心が `LONDON_FIX`/`NY_CUT`: 2027-03-10 → 16:00/15:00 UTC、2027-03-20 → 16:00/14:00、2027-04-02 → 15:00/14:00、2026-10-28 → 16:00/14:00、2026-11-05 → 16:00/15:00。中心 ±15 分ちょうどは該当、±16 分は `NONE`（他の窓に当たらない時刻で） |
| `test_session_label_examples` | `2026-11-05T13:30:00Z` → `OVERLAP`（ロンドン 13:30・NY 08:30）、`2026-11-05T09:00:00Z` → `LONDON`、`2026-11-05T18:00:00Z` → `NY`、`2026-11-05T02:00:00Z` → `TOKYO`（東京 11:00）、`2026-11-05T23:00:00Z` → `OFF`。米国だけ夏時間の `2026-10-28T12:30:00Z` → `OVERLAP`（NY 08:30 EDT） |
| `test_week_edge_and_cutoff` | `2026-11-06`（金）: NY 14:59 → False、15:00 → True、16:59 → True、17:30 → True（閉場）。`2026-11-08`（日）NY 18:59 → True、19:00 → False。`friday_cutoff(2026-11-04T12:00:00Z) == 2026-11-06T21:55:00Z`（NY 16:55 EST）。`friday_cutoff(2026-10-21T12:00:00Z) == 2026-10-23T20:55:00Z`（EDT） |
| `test_rollover_month_end_thin_day` | `is_rollover`: NY 16:44 False／16:45 True／18:14 True／18:15 False。`is_month_end`: 2026-11-27（金）True、2026-11-30（月）True、2026-11-26 False。`fixed_thin_day`: 2026-11-26 True、2026-11-25 False、2026-11-27 False、12/23 False、12/24 True、1/2 True、1/3 False |
| `test_d1_bucket_weekend_merge` | 金曜 `2026-11-06T22:10:00Z`（NY 17:10）と日曜 `2026-11-09T00:30:00Z` と月曜 `2026-11-09T15:00:00Z` が同じバケツ `(2026-11-08T22:00:00Z, 2026-11-09T22:00:00Z)`。火曜 `2026-11-10T10:00:00Z` は `(2026-11-09T22:00:00Z, 2026-11-10T22:00:00Z)` |
| `test_d1_bucket_dst_length` | 米国の夏時間終了日をまたぐバケツ: `d1_bucket(2026-11-02T10:00:00Z) == (2026-11-01T22:00:00Z, 2026-11-02T22:00:00Z)`、その前の営業日 `d1_bucket(2026-10-30T10:00:00Z) == (2026-10-29T21:00:00Z, 2026-10-30T21:00:00Z)` |
| `test_h4_bucket` | `h4_bucket(2026-11-10T23:30:00Z) == (2026-11-10T22:00:00Z, 2026-11-11T02:00:00Z)`、`h4_bucket(2026-11-10T21:59:00Z) == (2026-11-10T18:00:00Z, 2026-11-10T22:00:00Z)`。同じ取引日の 6 つのバケツが重ならず、最後の end が `next_ny_17` |
| `test_w1_bucket` | `w1_bucket(2026-11-11T12:00:00Z) == (2026-11-08T22:00:00Z, 2026-11-15T22:00:00Z)` |

`tests/market/test_bars.py`

| テスト | 内容 |
|---|---|
| `test_load_m5_csv_real` | 本数 16,948、`t[0] == 1790722800`、`t[-1] == 1797954300`、`t_close − t` が全部 300、`n_src` が全部 1 |
| `test_load_h1_csv_real` | 本数 17,256、`t[0]` が `2024-03-06T00:00:00Z`、`t_close − t` が全部 3600 |
| `test_check_bars_rejects` | 時刻の重複、逆順、`h < max(o,c)`、NaN、空 → それぞれ `ValueError` |
| `test_slice_is_copy` | `slice` の結果を書き換えても元が変わらない |
| `test_resample_m15_hand` | 手作り 6 本（`t = 0,300,600,900,1200,1500` を基準時刻に足したもの）: 高値 `[1,2,3,4,5,6]`×pip 相当など具体値で、M15 が 2 本、1 本目 `o` = 足 0 の `o`、`h` = 足 0〜2 の最大、`c` = 足 2 の `c`、`n_src == 3`、`t_close == t + 900` |
| `test_resample_drops_thin_bucket` | M5 1 本だけのバケツ（前後が欠落）は M15 に現れない |
| `test_resample_d1_real_h1` | 実 H1 → D1: `t_close` が厳密に増加、全ての D1 で `local_dt(t, NY).hour == 17` かつ `local_dt(t_close, NY).hour == 17`、NY の曜日が金曜・土曜始まりの D1 が無い、`n_src >= 12` |
| `test_completed_upto_never_returns_unfinished` | 実 M5 と M15 で、乱数（seed 0）で選んだ 500 個の `k` について `n = completed_upto(m15, m5.t_close[k])` → `n == 0` または `m15.t_close[n−1] <= m5.t_close[k]`、かつ `n == len(m15)` または `m15.t_close[n] > m5.t_close[k]`。H1→H4・D1 でも同じ（asof は M5 の `t_close`） |
| `test_resample_truncation_invariant` | 乱数 200 個の `i`: `full = resample(m5, "M15")`、`cut = resample(m5.slice(0, i+1), "M15")`、`n = completed_upto(full, m5.t_close[i])` として、`completed_upto(cut, m5.t_close[i]) == n` かつ両者の先頭 `n` 本の全配列が一致。H1→H4・D1・W1 でも同じ（`truncate_inputs` を使う） |
| `test_quality_summary_real_m5` | `0.10 < share_h_eq_l < 0.12`、`0.60 < share_wickless < 0.63`、`1.1 < tick_pips_median < 1.3`、`n_gaps_gt_30min == 12` |

`tests/structure/test_waves.py`（追補 §2.1.7 から。`pip = 1e-4`）

| テスト | 内容 |
|---|---|
| `test_wave_known_answer` | **手計算の台本**。`flat_bars([1.1000,1.1005,1.1010,1.1015,1.1020,1.1014,1.1008,1.1014,1.1020,1.1030,1.1024])`、`params = WaveParams(ks=(1.0,2.0,4.0), use_floor=False, warmup_bars=0)`、`atr_override = np.full(11, 4.5e-4)`（しきい値 4.5 / 9 / 18 pips）。期待: 段 0 の確定列 `(conf, i, kind, price)` = `[(1,0,"L",1.1000),(5,4,"H",1.1020),(7,6,"L",1.1008),(10,9,"H",1.1030)]`。段 1 = `[(5,0,"L",1.1000),(6,4,"H",1.1020),(8,6,"L",1.1008)]`。段 2 = `[(6,0,"L",1.1000)]`。`ws.dir[:, 10]` = `[−1, +1, +1]`、`ws.tip_i[0, 10] == 10`、`ws.tip_i[1, 10] == 9`。`wave_pivots_asof(ws, 5, 1)` は `i == 0` の 1 個だけで、その `conf == (1, 5, None)`（段 2 の 6 は隠れる） |
| `test_wave_truncation_invariant` | `rng = np.random.default_rng(0)`。(a) `make_m5(3000, seed)`（seed 0,1,2）それぞれ `range(400, n−1)` から 30 個、(b) 実 M5 の `slice(0, 6000)` から 40 個、(c) 実 H1 の `slice(0, 4000)` から 20 個の `i` で、`wave_json(compute_waves(full, pip, C1_WAVE_PARAMS), i) == wave_json(compute_waves(full.slice(0, i+1), pip, C1_WAVE_PARAMS), i)`（合計 150 個） |
| `test_wave_no_repaint` | 追補の定義どおり段ごと。`ws` を 1 回だけ計算し、`a = 400..n−1` の全部で `S_j(a−1) ⊆ S_j(a)`、増えた要素は全部 `conf[j] == a`。データ: `make_m5(3000, 0)` と実 M5 の `slice(0, 6000)` |
| `test_wave_asof_masks_future_conf` | 200 個の `asof_i` × 段 0,1,2: 返るピボットの `conf` の各要素が `None` か `<= asof_i`、脚が全部 `confirmed_at <= asof_i`、`json.loads(wave_json(...))` の中の `conf`・`confirmed_at` も同じ |
| `test_wave_future_swap` | `make_m5(2000, 0)` の足 1200 より後を `make_m5(2000, 9)` の値動き（足 1200 の終値につなげて平行移動）に差し替えても `wave_json(…, 1200)` が同じ |
| `test_wave_alternation` | 各段で確定ピボットを `conf[j]` 順（`ws.by_level[j]`）に並べると `"H"` と `"L"` が必ず交互。合成 seed 0〜4 と実 M5 全部・実 H1 全部 |
| `test_wave_nesting` | 全ピボットで `conf[1] is not None` ⇒ `conf[0] is not None and conf[0] <= conf[1]`。段 2 も同様 |
| `test_wave_confirmed_at_not_before_pivot` | 全ピボットで `conf[0] >= i` |
| `test_wave_tie_first_bar` | 上昇中に高値が同値の足を 3 本並べ、その後しきい値以上下げる台本（`atr_override` 定数）で、ピボットは最初の足、`retest_count == 2` |
| `test_wave_gap_bar_never_confirms` | `bars_from_ohlc(..., gaps_after={j: 2400})` で 40 分の空白の直後に大きく窓を開ける台本: ギャップ足の index が どのピボットの `conf` にも現れない。確定は次の足。その脚の `spans_gap is True` |
| `test_wave_floor` | `atr_override = np.full(n, 1e-9)`、`WaveParams(tick_pips=1.2)`（下限 3.0 pips）で `make_m5(2000, 0)`: 段 0 の全ての脚が `abs(p1 − p0) >= 3.0e-4 − 1e-12` |
| `test_wave_same_bar_close_candidate` | 追補の台本（下降中に `o=h=1.1050, l=1.1000, c=1.1010`、しきい値 5 pips 未満になる `atr_override`）: 既定 `"CLOSE"` で `(t,"L",1.1000)` が確定、`provisional_tip(ws, t, 0).price == 1.1010`。足 `t` に `price == 1.1050` の `"H"` ができない。`"EXTREME"` では違う結果になる |
| `test_wave_matches_study_reference` | 追補 §2.1.7 の手順 (1)〜(6) そのまま。`tests/structure/fixtures/wave_reference.py` に `docs/research_assets/wave_study/algos.py` から `import numpy as np`・`PIP = 1e-4`・`wilder_atr`・`zigzag`・`hierarchical` **だけ** を 1 文字も変えずに写す。データ 2 つ: `experiment_7day.json` 全部と、実 M5 の `slice(0, 5000)`。`WaveParams(use_floor=False, use_gap_rule=False, same_bar_cand="EXTREME", warmup_bars=0)`、`atr_override = wilder_atr(h, l, c)`。段ごとの `(conf, i, kind, price)` の列が参照と **リストとして完全一致**（`+1 → "H"`、`−1 → "L"`。`price` は `==`）。合わない時は実装を直す。参照側もテストも緩めない |
| `test_wilder_atr_matches_live_atr` | ギャップのない `make_m5(200, 0, weekend_gaps=False)` で `wilder_atr14(bars, gap)[-1]` と既存 `fx_monitor.live.atr.atr(candles)`（同じ足を `Candle` に変換）の差が `1e-12` 以内。`np.isnan(out[:69]).all()` かつ `not np.isnan(out[69])` |
| `test_wilder_atr_gap_bar_uses_range_only` | 週末の後の最初の足で、前の終値から 50 pips 離れて始まる台本: その足の TR が `h − l` として扱われる（ATR の再計算値と一致） |
| `test_compute_waves_rejects_synthetic` | `n_src` に 0 を入れた `BarArray` で `ValueError` |
| `test_real_data_wave_counts_reported` | 実 M5 全部で `compute_waves` が例外なく終わり、各段のピボット数が `段 0 > 段 1 > 段 2 > 0`。数は `print` するだけ（しきい値で合否を付けない） |

`tests/structure/test_asof.py`

| テスト | 内容 |
|---|---|
| `test_build_store_real` | 実データで `build_store`。`set(store.tfs) == set(ALL_TFS)`、`WAVE_TFS` の `waves` が非 None、他は None。全時間足で `len(atr) == len(bars)` |
| `test_asof_index_none_before_first_close` | `store.asof_index("D1", h1.t[0])` が None |
| `test_store_truncation_invariant` | 乱数 20 個の `i`（実 M5 の `1500..6000`）: `truncate_inputs` → `build_store` し、全時間足で `asof_index(tf, m5.t_close[i])` が一致、その index までの `bars` の全配列と `atr` が `np.array_equal(..., equal_nan=True)` |

### 1.9 段階 1 の完了条件

```bash
python3 -m pytest tests/market tests/structure tests/test_safety_lint_c1.py -p no:warnings 2>&1 | tail -1   # 全部 passed
python3 -c "
from pathlib import Path
from fx_monitor.market.bars import load_ohlc_csv, quality_summary
from fx_monitor.structure.asof import build_store
m5 = load_ohlc_csv(Path('data/ohlc/yf_eurusd_m5_60d_20261222.csv'), 'M5'); h1 = load_ohlc_csv(Path('data/ohlc/yf_eurusd_h1_730d_20261222.csv'), 'H1')
s = build_store(m5, h1)
print({tf: len(d.bars) for tf, d in s.tfs.items()})
print({tf: [len(x) for x in s.tfs[tf].waves.by_level] for tf in ('M5','M15','H1')})
print(quality_summary(m5, 1e-4))"
```

加えて §0.9 の共通コマンド。段階 1 のテストは全体で 60 秒以内（超えたら切り詰めテストの個数ではなく実装の速さを直す）。報告に上の出力をそのまま貼る。

### 1.10 段階 1 でやってはいけないこと

- 既存の `live/atr.py`・`live/pivots_v2.py` を編集する、またはそこへ波のコードを置く。
- 参照実装 `algos.py` を import する（絶対パスを含む。写すのは 3 関数だけ）。
- 波のテストが通らない時に、許容誤差を足す・比較対象を減らす・`same_bar_cand` の既定を変える。
- `completed_upto` を通さずに上位足を読む補助関数を作る。
- `tick_pips` をデータから自動推定して設定する（報告するだけ。採用値は定数 `C1_TICK_PIPS`）。

---

## 2. 段階 2 — 因子（指標・水準・プラセボ・グループ）

**前提**: 段階 1 のファイルは編集しない。段階 2 はトリガをまだ持たないので、因子はすべて「`(時間足 tf, 足 k, 売買方向 side)` を与えると値を返す」関数として作る。トリガ対象に依存する列（`t_*`）は段階 3・4 が足す。

### 2.1 作るファイル

```
src/fx_monitor/structure/indicators_series.py
src/fx_monitor/structure/candles.py
src/fx_monitor/structure/floor_pivots.py
src/fx_monitor/structure/level_sets.py
src/fx_monitor/market/events.py
src/fx_monitor/research/__init__.py              （空）
src/fx_monitor/research/costs.py
src/fx_monitor/research/context.py
src/fx_monitor/research/factor_registry.py
src/fx_monitor/research/owner_line.py
src/fx_monitor/research/bar_factors.py
src/fx_monitor/research/level_factors.py
src/fx_monitor/research/factor_groups.py
src/fx_monitor/research/factors.py
research_state/c1/prereg/factors_c1.json         （factor_registry.registry_json() の出力そのもの）
research_state/c1/prereg/cost_c1.json            （costs.cost_table_json() の出力そのもの）
tests/helpers/realdata.py
tests/structure/test_indicators_series.py
tests/structure/test_candles.py
tests/structure/test_floor_pivots.py
tests/structure/test_level_sets.py
tests/market/test_events.py
tests/research/__init__.py                       （空）
tests/research/test_costs.py
tests/research/test_owner_line.py
tests/research/test_bar_factors.py
tests/research/test_level_factors.py
tests/research/test_factor_groups.py
tests/research/test_factors_truncation.py
```

### 2.2 因子の値の形と列名の決まり（全段階で共通）

因子 1 つは **値・方向・グループ** の 3 つ組で返す:

```python
# research/factor_registry.py
Direction = Literal["LONG", "SHORT", "BOTH", "NEUTRAL"]     # None = 不明（UNKNOWN）
@dataclass(frozen=True)
class FactorValue:
    value: float | int | str | None      # 生の値（方向に依らない）。無ければ None
    direction: Direction | None          # この因子が「どちら向きの取引に有利と言っているか」
    group: str
```

- `LONG`／`SHORT` = その向きに有利。`BOTH` = 向きに関係なく成立（時間・ボラ・イベントなど方向のない因子の「成立」）。`NEUTRAL` = 分かっているが、どちらにも有利でない（方向のない因子の「不成立」もこれ）。`None` = 計算できない・データが無い。
- 取引の向き `side` に対する **整列**: `align(direction, side) = None（direction が None）／1（direction == side または "BOTH"）／0（それ以外）`。

**列名の決まり**:

| 接頭辞 | 意味 | 値 |
|---|---|---|
| `f_<name>` | 整列後の二値（「取引の向きに有利」が 1） | 1 / 0 / None |
| `d_<name>` | 方向つき因子の方向そのもの（逆向きと中立を区別するため） | `"LONG"`/`"SHORT"`/`"NEUTRAL"`/None |
| `x_<name>` | 生の数値・カテゴリ | float / int / str / None |
| `lv_<F>_*`、`lvp_<F>_*` | 水準因子（本物／プラセボ rep 0）。`F` は水準の family | §2.9 |
| `grp_<GROUP>`、`c_groups*` | グループの成立とその数 | §2.10 |
| `t_*` | トリガ対象の属性（段階 3） | §3.6 |

`FactorDef`（登録簿の 1 行）:

```python
@dataclass(frozen=True)
class FactorDef:
    name: str                            # 語幹。例 "ma_side_h4"
    columns: tuple[str, ...]             # この因子が出す列名（順番固定）
    group: str                           # §2.10 の Group
    kind: Literal["DIR", "FLAG", "RAW", "CAT"]   # DIR = 方向つき、FLAG = 方向なしの成立/不成立、RAW = 数値、CAT = カテゴリ
    voter: bool                          # グループの投票に使うか
    test: bool                           # 仮説 H5（因子ごとの上乗せ）の検定族に入れるか
    scope: Literal["BAR", "LEVEL", "GROUP", "TRIGGER"]
    name_ja: str
    formula: str                         # 下の表の定義を 1 行で
    source: str                          # "design:付録C" / "addendum:§2.4.2" / "C1" など

REGISTRY: tuple[FactorDef, ...]          # §2.8・§2.9・§2.10・§3.6 の全因子。並びはこの計画の表の順
def factor_columns(scope: Sequence[str] = ("BAR", "LEVEL", "GROUP")) -> list[str]     # 列名を登録順に
def registry_json() -> str               # json.dumps([asdict(fd) ...], ensure_ascii=False, indent=1, sort_keys=True) + "\n"
```

列の出し方: `DIR` → `("f_<name>", "d_<name>")`、`FLAG` → `("f_<name>",)`、`RAW`・`CAT` → `("x_<name>",)`。水準・グループ・トリガの列は表に書いた列名そのまま。

### 2.3 `structure/indicators_series.py`（設計 §8.1.2）

```python
@dataclass(frozen=True)
class IndicatorSeries:
    sma20: np.ndarray; sma75: np.ndarray; ema200: np.ndarray
    bb_mid: np.ndarray; bb_up: np.ndarray; bb_lo: np.ndarray; bb_width: np.ndarray
    rsi14: np.ndarray; macd: np.ndarray; macd_signal: np.ndarray; macd_hist: np.ndarray
    er20: np.ndarray; tr: np.ndarray                  # すべて float64、無効は NaN

def sma(x: np.ndarray, n: int) -> np.ndarray          # sma[j] = mean(x[j−n+1..j])。j < n−1 は NaN
def ema(x: np.ndarray, n: int, *, warm_mult: int = 5) -> np.ndarray
    # 種 = 最初の n 本の単純平均（index n−1）。以後 e = e + (2/(n+1))×(x[j] − e)。出力は index < warm_mult×n − 1 の間 NaN
def rsi_wilder(c: np.ndarray, n: int = 14, *, valid_from: int = 70) -> np.ndarray
    # 変化 d[i] = c[i] − c[i−1]（i >= 1）。index n で avg_gain/avg_loss = 最初の n 個の変化の単純平均、以後 Wilder 平滑。
    # rsi = 100 − 100/(1 + avg_gain/avg_loss)。avg_loss == 0 なら 100.0。出力は index < max(n, valid_from) の間 NaN
def true_range(bars: BarArray, gap: np.ndarray) -> np.ndarray    # 段階 1 の wilder_atr14 と同じ TR（gap の足は h−l）
def compute_indicators(bars: BarArray, gap: np.ndarray) -> IndicatorSeries
```

- `bb`: 期間 20・±2σ。σ は **母標準偏差**（`ddof=0`）。窓ごとに計算（`np.lib.stride_tricks.sliding_window_view`）。`bb_width = (bb_up − bb_lo) / bb_mid`。
- `macd = ema(c,12,warm_mult=1) − ema(c,26,warm_mult=1)`（index 25 から）。`macd_signal` = その MACD の EMA9（種 = index 25..33 の単純平均）。`macd`・`macd_signal`・`macd_hist` は **index < 129（= 5×26 − 1）の間 NaN**。
- `er20[j] = |c[j] − c[j−20]| / Σ_{i=j−19..j} |c[i] − c[i−1]|`。分母 0 は NaN。`j < 20` は NaN。
- 前から順に決まる計算だけなので、切り詰めても同じ値（**完全一致**。テストあり）。`sma` は `np.cumsum` の差で作ってよい。

### 2.4 `structure/candles.py`（設計 §8.7.2。ヒゲの下限だけ追加 [C1-08]）

```python
MIN_WICK_PIPS: float = 1.2                 # 価格 1 刻み。ヒゲなし・高値=安値の足が多いデータで、形のない足をピンバーにしないため
def body_kind(o, h, l, c, j: int, atr_j: float, direction: Literal["UP", "DOWN"], *, body_atr: float = 1.0) -> bool
    # UP: c[j] − o[j] >= body_atr × atr_j。DOWN: o[j] − c[j] >= body_atr × atr_j。atr_j が NaN なら False
def is_pin(o, h, l, c, j: int, direction, pip: float, *, min_wick_pips: float = MIN_WICK_PIPS) -> bool
    # UP: w = min(o,c) − l;  w >= max(2×|c − o|, min_wick_pips×pip) かつ c >= l + (2/3)×(h − l)
    # DOWN: w = h − max(o,c); w >= max(2×|c − o|, min_wick_pips×pip) かつ c <= h − (2/3)×(h − l)
def is_engulf(o, h, l, c, j: int, direction) -> bool
    # j == 0 は False。UP: c[j] > o[j] かつ c[j−1] < o[j−1] かつ c[j] >= o[j−1] かつ o[j] <= c[j−1]。DOWN は鏡写し
def confirm_kind(o, h, l, c, j: int, atr_j: float, direction, pip: float) -> Literal["BODY", "PIN", "ENGULF", "NONE"]
    # body_kind → is_pin → is_engulf の順で最初に当たったもの
```

### 2.5 `structure/floor_pivots.py` と `structure/level_sets.py`（追補 §2.3.1）

`floor_pivot_levels(h, l, c) -> dict[str, float]` は追補 §2.3.1 の式とキーそのまま（Traditional `P,R1..R3,S1..S3`、Fibonacci `R1..R3,S1..S3`、Camarilla `R1..R4,S1..S4`）。

```python
# structure/level_sets.py
LevelFamily = Literal["ROUND", "PDHL", "PWHL", "PP_TRAD", "PP_FIB", "PP_CAM", "FIBR", "FIBE", "SW_LTF", "SW_HTF"]
FAMILIES: tuple[str, ...] = ("ROUND", "PDHL", "PWHL", "PP_TRAD", "PP_FIB", "PP_CAM", "FIBR", "FIBE", "SW_LTF", "SW_HTF")
ORIGIN: dict[str, str] = {"ROUND": "ROUND", "PDHL": "DAY", "PP_TRAD": "DAY", "PP_FIB": "DAY", "PP_CAM": "DAY",
                          "PWHL": "WEEK", "FIBR": "WAVE", "FIBE": "WAVE", "SW_LTF": "SWING_LTF", "SW_HTF": "SWING_HTF"}   # 出どころ 6 種
PP_FIB_DUP: dict[str, str] = {"pp_fib_R3": "pp_trad_R2", "pp_fib_S3": "pp_trad_S2"}     # Level にしない
PLACEBO_SEED: int = 20261222
LEVEL_TAU: float = 0.25                   # near の基準（ATR 倍）。追補 §2.3.1
FIB_PLACEBO_MAX_DRAWS: int = 200
FIBR_RATIOS = (0.236, 0.382, 0.5, 0.618, 0.786); FIBE_RATIOS = (1.272, 1.618, 2.0, 2.618)
ROUND_SPAN_PIPS: int = 150
N_SWING_M: int = 3; N_SWING_L: int = 2    # 波のスイング水準に使う「直近の確定ピボット」の数（種類ごと）[C1-21]
SWING_TF: dict[str, str] = {"SW_LTF": "M5", "SW_HTF": "H1"}

@dataclass(frozen=True)
class Level:
    price: float
    level_type: str            # 例 "round_00", "prev_day_high", "pp_trad_R1", "fibr_618", "sw_m5_m_high", "pb_round_50"
    family: str
    source: Literal["REAL", "PLACEBO"]
    rep: int                   # REAL は 0。PLACEBO も第 1 周は 0 だけ [C1-13]
    valid_from_t: int
    anchor_key: str

@dataclass(frozen=True)
class LevelSet:
    levels: tuple[Level, ...]            # 並び: (source で REAL が先, FAMILIES の順, level_type, price)
    fibr_separable: int | None           # 1 = プラセボが作れた / 0 = 作れず（その family は本物・プラセボとも levels に入れない）/ None = 脚が無い
    fibe_separable: int | None

def placebo_rng(family: str, anchor_key: str, rep: int) -> np.random.Generator
    # seed = int.from_bytes(hashlib.sha256(f"{PLACEBO_SEED}|{family}|{anchor_key}|{rep}".encode()).digest()[:8], "big")
def level_key(lv: Level) -> str          # f"{lv.source[0]}{lv.rep}|{lv.family}|{lv.level_type}|{lv.anchor_key}|{lv.price:.5f}"（水準の同一性）
def levels_asof(store: BarStore, tf: str, k: int, *, rep: int = 0) -> LevelSet
```

`levels_asof(store, tf, k)` の作り方（`X = tf`、`asof_t = bars_X.t_close[k]`、`c = c_X[k]`、`pip = store.pip`。**毎回この足で作り直す**。「次の水準に置き換わる時刻」は持たない）:

| family | 本物（その足で分かる情報だけ） | `valid_from_t` / `anchor_key` | プラセボ（rep ごと） |
|---|---|---|---|
| `ROUND` | 整数 pips で計算: `p = round(c/pip)`。50 の倍数 `g` のうち `|g − p| <= 150` のもの。価格 `round(g×pip, 5)`。`g % 100 == 0` → `round_00`、他 → `round_50` | `0` / `"ROUND"` | `w0 = trading_week_start(asof_t)`、`rng = placebo_rng("ROUND", str(w0), rep)`、`off = rng.uniform(8.0, 42.0)`（pips）。`g + off` のうち `|g + off − p| <= 150` のもの。`pb_round_00`/`pb_round_50`。`valid_from_t = w0`、`anchor_key = str(w0)` |
| `PDHL` | `d = store.asof_index("D1", asof_t)`。無ければなし。`prev_day_high = h_D1[d]`、`prev_day_low = l_D1[d]` | `t_close_D1[d]` / `str(t_D1[d])` | **DAY 共有のずらし**: `rng = placebo_rng("DAY", str(t_D1[d]), rep)`、`u = rng.uniform(0.15, 1.0)`、`s = rng.choice([-1, 1])`（この順に 2 回引く）、`shift = s×u×(h_D1[d] − l_D1[d])`。`pb_` + 元の型 |
| `PP_TRAD` | `floor_pivot_levels(h,l,c)` の `pp_trad_*` 7 本 | 同上 | 同じ `shift`（PDHL と **同じ値**） |
| `PP_FIB` | `pp_fib_R1,R2,S1,S2`（`PP_FIB_DUP` のキーは出さない） | 同上 | 同じ `shift` |
| `PP_CAM` | `pp_cam_R1..R4,S1..S4` | 同上 | 同じ `shift` |
| `PWHL` | `w = store.asof_index("W1", asof_t)`。`prev_week_high`/`prev_week_low` | `t_close_W1[w]` / `str(t_W1[w])` | `placebo_rng("WEEK", str(t_W1[w]), rep)` で同じ引き方（`h − l` は W1） |
| `SW_LTF`、`SW_HTF` | `W = SWING_TF[family]`、`ws = store.tfs[W].waves`、`j = store.asof_index(W, asof_t)`。種類 `kind ∈ ("H","L")` ごとに `last_confirmed_pivots(ws, j, 1, kind, N_SWING_M)` と `last_confirmed_pivots(ws, j, 2, kind, N_SWING_L)` の和集合（キー `(i, kind)` で重複を除く）。型 = `f"sw_{W.lower()}_{'l' if 隠した conf[2] が None でない else 'm'}_{'high' if kind=='H' else 'low'}"` | `bars_W.t_close[conf[1]]` / `f"{W}:{bars_W.t[p.i]}:{p.kind}"` | `rng = placebo_rng("SWING", anchor_key, rep)`、`u = rng.uniform(0.5, 1.5)`、`s = rng.choice([-1, 1])`、`shift = s×u×ws.thr[1][conf[1]]`（中の段のしきい値。価格の単位）。`pb_` + 元の型 [C1-21] |
| `FIBR` | `leg = last_impulse_leg(store.tfs[X].waves, k, 1)`（トリガ時間足の**中の段**。追補 §2.3.1）。無ければなし。上昇脚（`L = p0`、`H = p1`、`R = H − L`）: `H − r×R`。下降脚（`H = p0`、`L = p1`）: `L + r×R`。`fibr_236`…`fibr_786` | `bars_X.t_close[leg.confirmed_at]` / `f"{X}:{bars_X.t[leg.i0]}:{bars_X.t[leg.i1]}"` | `rng = placebo_rng("FIBR", anchor_key, rep)`。`r' = rng.uniform(0.15, 0.90)` を 1 つずつ引き、全ての本物の比率 `r` について `|r' − r|×R >= 2×LEVEL_TAU×atr_X[leg.confirmed_at]` のものだけ採る。5 個で終わり。200 回引いて足りなければ **作らない**。`pb_fibr_0..4`（小さい順） |
| `FIBE` | 同じ脚。上昇脚: `L + e×R`。下降脚: `H − e×R`。`fibe_1272, fibe_1618, fibe_2000, fibe_2618` | 同上 | `placebo_rng("FIBE", …)`、`e' = rng.uniform(1.10, 2.80)`、同じ採否、4 個 |

- `FIBR`（`FIBE`）のプラセボが作れなかった時は、その family の本物も `levels` に入れず `fibr_separable = 0`（追補 §2.3.1「分離できない脚」）。脚が無ければ `None`。**このデータでは中の段の脚が ATR の 3〜6 倍しかなく、分離できない足が多い見込み**。率を段階 4 の報告に印字する（直さない）。
- 大の段の脚の `_L` 版、`first_touch`、`crossed_before_valid`、`near_round`、`near_pdhl`、`band_share`、`cluster` の列は第 1 周では作らない [C1-22]。
- **速さ**: `levels_asof` は全足で呼ばれる（段階 3）。日足・週足由来は `d`・`w` をキーに、スイングは「段 1・段 2 の確定済み個数」をキーに、フィボは `anchor_key` をキーに `functools.lru_cache` 相当の辞書でキャッシュしてよい（キャッシュのキーに「データの長さ」を入れない）。

### 2.6 `market/events.py`（設計 §7.3・追補 §2.5.1 の縮小版 [C1-20]）

```python
Tier = Literal["S", "A", "B", "C", "HOLIDAY"]
@dataclass(frozen=True)
class Event:
    ts_utc: int; currency: str; impact: str; name: str; source: str; checked_by: str; tier: str
@dataclass(frozen=True)
class EventCalendar:
    status: Literal["SOURCED_HISTORY", "NOT_APPLIED"]
    events: tuple[Event, ...]            # USD / EUR の行だけ。ts_utc 昇順
    cover_start: int | None; cover_end: int | None      # 「この期間の重要イベントは全部入っている」という申告 [start, end)

NO_CALENDAR = EventCalendar("NOT_APPLIED", (), None, None)
def event_tier(title: str, currency: str, impact: str) -> Tier            # 追補 §2.5.1 の 7 規則をそのまま（単語境界つきの has()）
def load_history_events(path: Path = Path("owner_inputs/history_events.csv"),
                        coverage_path: Path = Path("owner_inputs/history_events_coverage.json")) -> EventCalendar
    # CSV の列: ts_utc,currency,impact,name,source,checked_by（ts_utc は ISO 8601）。
    # ファイルが無い・行が 0 → NO_CALENDAR。source が空の行が 1 つでもあれば ValueError（日本語）。
    # coverage_path の形: {"start_utc": "...Z", "end_utc": "...Z", "source": "..."}。無い・source が空 → status は NOT_APPLIED（events は読むが使われない）
def calendar_status(cal: EventCalendar, t_utc: int) -> Literal["KNOWN", "UNKNOWN"]
    # status == "SOURCED_HISTORY" かつ cover_start <= t < cover_end の時だけ "KNOWN"
def event_s_block(t_utc: int, events: Sequence[Event]) -> bool            # 追補 §2.5.4（30 分前〜60 分後、FOMC・ECB は 120 分後。境界は含まない）
```

**実装者は `owner_inputs/` に 1 行も書かない（日付を記憶から打ち込まない）。** 第 1 周の実データではファイルが無いので、イベント因子はすべて `None`・`x_calendar_status == "UNKNOWN"` になる。それが正しい結果です。

### 2.7 `research/costs.py`・`research/context.py`・`research/owner_line.py`

```python
# research/costs.py   （設計 §5.3・追補 §2.7。CostModel をここに置く [C1-11]。数字は全部 **仮定** で、実測ではない）
@dataclass(frozen=True)
class CostModel:
    spread_day_pips: float = 0.6         # UTC 07:00 <= 時 < 20:00      [設計の提案値]
    spread_night_pips: float = 1.0       # それ以外
    spread_rollover_pips: float = 2.5    # NY 16:55〜18:05、NY 日曜 17:00〜19:00、出典つきイベント（区分 S・A または HIGH）の前後 5 分
    slip_entry_pips: float = 0.2
    slip_stop_pips: float = 0.5
    multiplier: float = 1.0              # スプレッドとスリッページの両方に掛ける
ZERO_COST = CostModel(0.0, 0.0, 0.0, 0.0, 0.0, 1.0)
COST_AUTO = CostModel()
COST_X2 = dataclasses.replace(CostModel(), multiplier=2.0)
COST_TAGS: dict[str, CostModel] = {"x1": COST_AUTO, "zero": ZERO_COST, "x2": COST_X2}

def spread_pips(t_utc: int, cost: CostModel, events: Sequence[Event] | None = None) -> float
    # 優先順位: (1) rollover の条件 → rollover、(2) UTC の時が 7..19 → day、(3) それ以外 → night。全部 × multiplier
def spread_series(t: np.ndarray, cost: CostModel, events: Sequence[Event] | None = None) -> np.ndarray    # 足ごと（pips）
def round_trip_cost_pips(cost: CostModel, t_utc: int, events=None, *, stop_exit: bool) -> float
    # spread_pips + (slip_entry + (slip_stop if stop_exit else 0)) × multiplier
def breakeven_win_rate_net(target_pips: float, stop_pips: float, slip_stop_pips: float) -> float    # (L + ss)/(W + L + ss)。追補 §2.7
def cost_table_json(cost: CostModel = COST_AUTO) -> str
    # {"assumption": true, "note_ja": "仮定。ownerの口座の実測ではありません", "model": asdict(cost),
    #  "by_hour_utc": [{"hour": 0..23, "spread_pips": …, "round_trip_target_exit_pips": …, "round_trip_stop_exit_pips": …}], "rollover": {...}}
```

**既定のコスト表（仮定・倍率 1.0）**: UTC 7〜19 時 = スプレッド 0.6 pips（往復: 利確で終わる時 0.8、損切りで終わる時 1.3）。それ以外 = 1.0（1.2／1.7）。ロールオーバー等 = 2.5（2.7／3.2）。

```python
# research/context.py
IND_TFS: tuple[str, ...] = ("M5", "M15", "H1", "H4", "D1")
class ResearchContext:
    store: BarStore; pip: float
    ind: dict[str, IndicatorSeries]       # IND_TFS
    events: EventCalendar
    cost: CostModel
    cache: dict                            # (名前, tf, k, …) → 値。段階 2・3 の関数が使う
def build_context(store: BarStore, *, events: EventCalendar = NO_CALENDAR, cost: CostModel = COST_AUTO) -> ResearchContext
    # 既定ではファイルを読まない（テストの決定性のため）。CLI だけが load_history_events() を渡す
def htf_index(ctx: ResearchContext, tf: str, k: int, tf_h: str) -> int | None
    # ctx.store.asof_index(tf_h, ctx.store.tfs[tf].bars.t_close[k])

# research/owner_line.py   （ownerの線引き規則を、既存の関数を **そのまま呼んで** 因子にする。既存ファイルは編集しない）
OWNER_WINDOW: int = 60
@dataclass(frozen=True)
class OwnerLine:
    kind: Literal["HIGH", "LOW"]
    slope_pip_per_bar: float
    price_last: float            # 窓の最後の足（= 足 k）での線の価格 = intercept_price + slope_pip_per_bar×pip×59
    price_prev: float            # 1 本前（足 k−1）での価格 = intercept_price + slope_pip_per_bar×pip×58
    start_index: int; end_index: int; n_touches: int       # 窓の中の相対 index（0〜59）
@dataclass(frozen=True)
class OwnerLineState:
    res: OwnerLine | None        # kind="HIGH"（上の線）
    sup: OwnerLine | None        # kind="LOW"（下の線）
def owner_line_state(bars: BarArray, k: int, pip: float) -> OwnerLineState | None
```

`owner_line_state` の手順（`corpus/entry_validator.py` の F15 と `tools/check_prepare.py:71-73` と同じ呼び方）:

```
k < 59 → None
window = 足 k−59..k を fx_monitor.live.candle.Candle(t=datetime.fromtimestamp(t, UTC), o, h, l, c) にしたもの
atr_w  = fx_monitor.live.atr.atr(window, period=14)                       # 価格の単位
pivots = fx_monitor.live.pivots_v2.detect_multi_scale_pivots(window, atr_m5=atr_w)
for kind in ("HIGH", "LOW"):
    top = fx_monitor.live.structure_detector.detect_extreme_anchored_trendline(
              pivots, kind=kind, min_duration_bars=20, min_additional_touches=1.5,
              tolerance_pip=max(0.5, atr_w / pip * 0.6), top_k=1, direction_aware=True,
              swing_weight=1.0, micro_weight=0.7)
    top is None → その側は None。そうでなければ OwnerLine(kind, top.slope_pip_per_bar, …, top.start_index, top.end_index, top.touch_count)
```

窓の中の足しか読まないので先読みはない。1 回 約 0.7 ミリ秒（実測）。`ctx.cache[("owner_line", tf, k)]` に入れて同じ足で 2 回計算しない。

### 2.8 足の因子（`research/bar_factors.py`）

```python
def bar_factors(ctx: ResearchContext, tf: str, k: int) -> dict[str, FactorValue]
    # 方向に依らない計算。キーは下の表の name。ctx.cache[("bar", tf, k)] に入れる
```

記号: `X = tf`、`o,h,l,c` = `X` の足、`a = atr_X[k]`、`I = ctx.ind[X]`、`asof_t = t_close_X[k]`、`jH = htf_index(ctx, X, k, H)`（`H ∈ {H1, H4, D1}`。None なら、その因子は direction=None）、`IH = ctx.ind[H]`。**入力のどれかが NaN／足が足りない → direction = None、value = None。** `k − 5 < 0` のような範囲外も None。

| name | group | kind | voter | test | 定義（LONG / SHORT / それ以外は NEUTRAL。方向なしは 成立→BOTH、不成立→NEUTRAL） |
|---|---|---|---|---|---|
| `ma_side_x` | TREND | DIR | ○ | ○ | `c[k] > I.sma75[k]` / `<` |
| `ma_slope_x` | TREND | DIR | ○ | ○ | `I.sma20[k] − I.sma20[k−5] > 0` / `< 0` |
| `ma_po_x` | TREND | DIR | ○ | ○ | `sma20 > sma75 > ema200`（足 k）かつ `sma20[k] > sma20[k−5]` かつ `sma75[k] > sma75[k−5]` / 全部逆向き |
| `ema200_side_x` | TREND | DIR | — | ○ | `c[k] > I.ema200[k]` / `<` |
| `ma_side_h1`、`ma_side_h4`、`ma_side_d1` | TREND | DIR | ○ | ○ | `c[k] > IH.sma75[jH]` / `<`（現在値と、上位足の最後の完成足の SMA75） |
| `ma_slope_h1`、`ma_slope_h4`、`ma_slope_d1` | TREND | DIR | `_h4` だけ ○ | ○ | `IH.sma20[jH] − IH.sma20[jH−5] > 0` / `< 0` |
| `ma_po_h1`、`ma_po_h4` | TREND | DIR | — | ○ | `ma_po_x` と同じ式を上位足の `jH` で（D1 は EMA200 の準備 1,000 本に届かないので作らない [C1-24]） |
| `htf_ma_all` | TREND | DIR | — | ○ | `ma_side_h1`・`_h4`・`_d1` が 3 つとも LONG / 3 つとも SHORT。1 つでも None なら None（**上位足優先の見出し因子**。仮説 H6） |
| `bb_rev` | MEAN_REVERSION | DIR | ○ | ○ | `l[k] <= I.bb_lo[k] かつ c[k] > I.bb_lo[k]` / `h[k] >= I.bb_up[k] かつ c[k] < I.bb_up[k]`。両方成立は NEUTRAL |
| `rsi_extreme` | MEAN_REVERSION | DIR | ○ | ○ | `I.rsi14[k] <= 30` / `>= 70` |
| `ma_dev` | MEAN_REVERSION | DIR | ○ | ○ | `z = (c[k] − I.sma20[k]) / a`。`z <= −1.5` / `z >= 1.5`。value = `z` |
| `rsi_side` | MOMENTUM | DIR | ○ | ○ | `I.rsi14[k] > 50` / `< 50`。value = rsi |
| `macd_zero` | MOMENTUM | DIR | ○ | ○ | `I.macd[k] > 0` / `< 0` |
| `macd_sig` | MOMENTUM | DIR | — | ○ | `I.macd[k] > I.macd_signal[k]` / `<` |
| `macd_hist3` | MOMENTUM | DIR | ○ | ○ | `hist[k] > hist[k−1] > hist[k−2] > hist[k−3]` / 厳密に減少 |
| `bar_body` | MOMENTUM | DIR | ○ | ○ | `c[k] − o[k] >= 1.0×a` / `o[k] − c[k] >= 1.0×a` |
| `bar_pin` | PATTERN | DIR | ○ | ○ | `is_pin(..., "UP")` / `is_pin(..., "DOWN")`。両方は NEUTRAL |
| `bar_engulf` | PATTERN | DIR | ○ | ○ | `is_engulf(..., "UP")` / `"DOWN"` |
| `wave_dow_x_s`、`wave_dow_x_m`、`wave_dow_x_l` | STRUCTURE | DIR | `_m` だけ ○ | ○ | `wave_dow_state(waves_X, bars_X, k, 0/1/2)` の状態: UP / DOWN / MIXED→NEUTRAL / UNKNOWN→None |
| `wave_dow_h1_m`、`wave_dow_h1_l` | STRUCTURE | DIR | `_m` だけ ○ | ○ | 同じく H1 の波を `jH1` で、段 1/2 |
| `wave_break_x_m` | STRUCTURE | DIR | ○ | ○ | **最後の構造ブレイクの向き**。`PH`・`PL` = `last_confirmed_pivots(waves_X, k, 1, "H"/"L", 1)` の価格。`c[k] > PH` / `c[k] < PL`。どちらかが無ければ None |
| `wave_break_h1_m` | STRUCTURE | DIR | — | ○ | 同じく H1 の波（`jH1`）の `PH`・`PL` と現在値 `c[k]` |
| `wave_leg_x_m` | STRUCTURE | DIR | ○ | ○ | `wave_legs_asof(waves_X, k, 1)` の最後の脚: `impulse is True かつ up` / `impulse is True かつ not up`。`impulse is False` は NEUTRAL。脚なし・`impulse is None` は None |
| `otl_cross` | STRUCTURE | DIR | ○ | ○ | `s = owner_line_state(bars_X, k, pip)`（None なら None）。LONG: `s.res` があり `c[k] > s.res.price_last かつ c[k−1] <= s.res.price_prev`（**トリガ足が上の線を終値で上抜け**）。SHORT: `s.sup` があり `c[k] < s.sup.price_last かつ c[k−1] >= s.sup.price_prev`。両方・どちらでもない → NEUTRAL |
| `otl_slope` | STRUCTURE | DIR | ○ | ○ | ある線の傾きの符号: 全部 `> 0` → LONG、全部 `< 0` → SHORT、食い違い・0・線が 1 本も無い → NEUTRAL |
| `otl_side` | STRUCTURE | DIR | — | ○ | `s.res` があり `c[k] > s.res.price_last` → LONG ／ `s.sup` があり `c[k] < s.sup.price_last` → SHORT |
| `otl_exists` | STRUCTURE | CAT | — | — | `"NONE"`/`"HIGH"`/`"LOW"`/`"BOTH"`（窓が足りなければ None） |
| `otl_res_dist_atr`、`otl_sup_dist_atr` | STRUCTURE | RAW | — | — | `(c[k] − 線の price_last) / a`（符号つき。線が無ければ None） |
| `otl_res_slope`、`otl_sup_slope` | STRUCTURE | RAW | — | — | `slope_pip_per_bar`（線が無ければ None） |
| `vol_rank` | VOLATILITY | RAW | — | — | 追補 §2.6: `bars_X.t[k] − d×86400`（`d = 1..40`）と同じ始値時刻の足のうち新しい方から最大 20 本の `atr_X`。10 本未満なら None。値 = そのうち `<= a` の割合 |
| `vol_regime` | VOLATILITY | CAT | — | — | `vol_rank < 0.20` → `LOW`、`<= 0.80` → `MID`、`<= 0.95` → `HIGH`、それより上 → `EXTREME` |
| `vol_mid` | VOLATILITY | FLAG | ○ | ○ | `vol_regime ∈ {MID, HIGH}` |
| `atr_ge_5x_spread` | VOLATILITY | FLAG | ○ | ○ | `a / pip >= 5 × spread_pips(asof_t, ctx.cost, ctx.events.events)` |
| `shock_clear` | VOLATILITY | FLAG | ○ | ○ | `j = jH1`、`j >= 2`: `max(h_H1[j−2..j]) − min(l_H1[j−2..j]) < 3 × atr_H1[j]`（設計 §5.5 `shock` の否定） |
| `vol_contracting` | VOLATILITY | FLAG | — | ○ | `rv = mean(I.tr[k−11..k]) / mean(I.tr[k−95..k]) < 0.7`。`rv_ratio`（RAW）も出す |
| `squeeze` | VOLATILITY | FLAG | — | ○ | `I.bb_width[k] <=` `I.bb_width[k−299..k]` の 20% 点（`np.percentile`）。有効な幅が 300 本無ければ None |
| `tr_trend` | VOLATILITY | FLAG | — | ○ | `I.er20[k] >= 0.30`。`er20`（RAW）も出す |
| `time_liquid` | TIME | FLAG | ○ | ○ | `session_label(asof_t) ∈ {LONDON, NY, OVERLAP}` かつ `not is_rollover(asof_t)` かつ `fix_window(asof_t) == "NONE"` |
| `session`、`fix_window` | TIME | CAT | — | — | `session_label(asof_t)`、`fix_window(asof_t)` |
| `hour_utc`、`dow_ny` | TIME | CAT | — | — | UTC の時（0〜23）、`local_dt(asof_t, NY).weekday()`（月 = 0） |
| `month_end`、`rollover`、`week_open6h`、`week_close6h`、`thin_day` | TIME | FLAG | — | ○ | `is_month_end`、`is_rollover`、`week_open_hours(asof_t, 6)`、`week_close_hours(asof_t, 6)`、`fixed_thin_day`（常に 0 か 1） |
| `calendar_status` | META | CAT | — | — | `calendar_status(ctx.events, asof_t)`（`"KNOWN"`/`"UNKNOWN"`） |
| `ev_clear60` | FUNDAMENTAL | FLAG | ○ | ○ | カレンダーが UNKNOWN → None。区分 S・A または `impact == "HIGH"` のイベントで `|ts − asof_t| <= 3600` のものが無い |
| `ev_s_clear` | FUNDAMENTAL | FLAG | ○ | ○ | UNKNOWN → None。`not event_s_block(asof_t, events)` |
| `ev_post_clear` | FUNDAMENTAL | FLAG | ○ | ○ | UNKNOWN → None。区分 S・A のイベントで `0 <= asof_t − ts < 3600` のものが無い |
| `ev_tier_near` | FUNDAMENTAL | CAT | — | — | UNKNOWN → None。`|ts − asof_t| <= 3600` のイベントの最上位の区分（S > A > B）。無ければ `"NONE"` |
| `ev_min_to_next`、`ev_min_since` | FUNDAMENTAL | RAW | — | — | 次の（直前の）区分 S・A までの分。24 時間以内に無ければ None。UNKNOWN → None |
| `spread_model` | COST | RAW | — | — | `spread_pips(asof_t, ctx.cost, events)`（仮定のモデル値） |

（「RAW も出す」と書いた `rv_ratio`・`er20` は、それぞれ独立の `FactorDef`（group VOLATILITY、kind RAW）として登録する。`ma_dev`・`rsi_side` の value は `x_ma_dev`・`x_rsi14` という RAW の `FactorDef` として別に登録する。）

### 2.9 水準因子（`research/level_factors.py`。追補 §2.3.2 の縮小版）

```python
def level_factors(levels: Sequence[Level], c: float, a: float, side: Literal["LONG", "SHORT"]) -> dict[str, int | float | str | None]
    # levels = levels_asof(...).levels（本物とプラセボが混ざったまま渡す）。a が NaN なら全列 None
```

family `F`（`FAMILIES` の 10 種）と `P ∈ {"lv"（source REAL）, "lvp"（source PLACEBO）}` ごとに、同じ式で（**本物とプラセボで計算経路を分けない**）:

- `Lv` = `c` に最も近い水準。`Lv_b` = **背中側** で最も近い水準（LONG: `price <= c` の最大。SHORT: `price > c` の最小）。`Lv_a` = **進行方向側**（LONG: `price > c` の最小。SHORT: `price <= c` の最大）。同距離は価格が低い方。

| 列 | 定義 |
|---|---|
| `{P}_{F}_dist_atr` | `|c − Lv.price| / a`。その family の水準が無ければ、この family の全列 None |
| `{P}_{F}_type` | `Lv.level_type` |
| `{P}_{F}_dist_behind_atr`、`{P}_{F}_dist_ahead_atr` | `|c − Lv_b.price| / a`、`|c − Lv_a.price| / a`。その側に無ければ None |
| `{P}_{F}_near_behind` | `Lv_b` があり `dist_behind_atr <= LEVEL_TAU` → 1、それ以外 0（**背中を支える水準**） |
| `{P}_{F}_near_ahead` | `Lv_a` があり `dist_ahead_atr <= LEVEL_TAU` → 1、それ以外 0（**進行方向の壁**） |

全体の列: `{P}_any_behind_count`・`{P}_any_ahead_count` = `near_behind == 1`（`near_ahead == 1`）の family を `ORIGIN` で出どころに直した **種類の数**（0〜6。全 family が None なら None）。`lv_FIBR_separable`・`lv_FIBE_separable` = `LevelSet` の値（`factors.py` が足す）。`f_lv_confl`・`f_lvp_confl` = `any_behind_count >= 2` → 1、`0 か 1` → 0、None → None（**水準の重なり**。LEVEL グループの投票列 [C1-15]。トリガ対象そのものが水準なので、タッチ系のトリガでは 1 種は必ず近くにある。2 種以上を「重なり」と数える）。

登録簿では全部 group = LEVEL、scope = LEVEL。`test = ○` は `lv_{F}_near_behind`・`lv_{F}_near_ahead`（20 列）と `f_lv_confl` だけ。`lvp_*` は検定せず比較にだけ使う。

### 2.10 グループと `c_groups`（`research/factor_groups.py`。追補 §2.4.3）

```python
COUNTED_GROUPS: tuple[str, ...] = ("TREND", "MEAN_REVERSION", "MOMENTUM", "STRUCTURE", "PATTERN", "LEVEL", "TIME", "VOLATILITY", "FUNDAMENTAL")
FUND_GROUP = "FUNDAMENTAL"
TECH_GROUPS: tuple[str, ...] = tuple(g for g in COUNTED_GROUPS if g != FUND_GROUP)       # 8 個。COST と META は数えない
GROUP_VOTERS: dict[str, tuple[str, ...]]     # REGISTRY の voter=True の f_ 列から作る（手で二重に書かない）
def group_votes(row: Mapping[str, object], *, level_prefix: Literal["lv", "lvp"] = "lv") -> dict[str, int | None]
    # グループごと: vals = 投票する f_ 列の値のうち None でないもの。空 → None。mean(vals) >= 0.5 → 1。それ以外 → 0。
    # LEVEL の投票列は f_{level_prefix}_confl の 1 列だけ
def count_groups(votes: Mapping[str, int | None], groups: Sequence[str] = COUNTED_GROUPS) -> tuple[int, int]     # (成立数, 判定できた数)
```

投票する列（§2.8 の表の voter ○ と同じ。ここが正）:

| グループ | 投票する列 |
|---|---|
| TREND | `f_ma_side_x`、`f_ma_slope_x`、`f_ma_po_x`、`f_ma_side_h1`、`f_ma_side_h4`、`f_ma_side_d1`、`f_ma_slope_h4` |
| MEAN_REVERSION | `f_bb_rev`、`f_rsi_extreme`、`f_ma_dev` |
| MOMENTUM | `f_rsi_side`、`f_macd_zero`、`f_macd_hist3`、`f_bar_body` |
| STRUCTURE | `f_wave_dow_x_m`、`f_wave_dow_h1_m`、`f_wave_break_x_m`、`f_wave_leg_x_m`、`f_otl_cross`、`f_otl_slope` |
| PATTERN | `f_bar_pin`、`f_bar_engulf` |
| LEVEL | `f_lv_confl`（`level_prefix="lvp"` の時は `f_lvp_confl`） |
| TIME | `f_time_liquid` |
| VOLATILITY | `f_vol_mid`、`f_atr_ge_5x_spread`、`f_shock_clear` |
| FUNDAMENTAL | `f_ev_clear60`、`f_ev_s_clear`、`f_ev_post_clear` |

グループの列（scope = GROUP、group = META）: `grp_TREND` … `grp_FUNDAMENTAL`（1/0/None）、`c_groups`（9 グループのうち 1 の数）、`c_groups_known`（None でない数）、`c_groups_tech`（`TECH_GROUPS` のうち 1 の数。0〜8。**登録する統計量**）、`c_groups_tech_known`、`c_groups_placebo`（`level_prefix="lvp"` で数えた `c_groups_tech`）。過半数の規則と投票列は当てはめではなく固定で、結果を見てから変えない。

### 2.11 `research/factors.py`

```python
def align(direction: str | None, side: Literal["LONG", "SHORT"]) -> int | None
def compute_factors(ctx: ResearchContext, tf: str, k: int, side: Literal["LONG", "SHORT"]) -> dict[str, int | float | str | None]
    # 1. bf = bar_factors(ctx, tf, k) → DIR: f_ = align、d_ = direction（"BOTH" は出ない）。FLAG: f_ = align。RAW/CAT: x_ = value
    # 2. ls = levels_asof(ctx.store, tf, k)（ctx.cache[("levels", tf, k)]）→ level_factors(ls.levels, c, a, side) ＋ separable ＋ f_lv_confl / f_lvp_confl
    # 3. group_votes（lv と lvp）→ grp_*、c_groups*
    # 返す辞書のキーは factor_columns(("BAR","LEVEL","GROUP")) と **完全に同じ集合・同じ順**。値に NaN を入れない（NaN は None にする）
```

### 2.12 テスト（段階 2）

`tests/helpers/realdata.py`: `real_m5()`、`real_h1()`（`functools.lru_cache` で 1 回だけ読む）、`small_real() -> tuple[BarArray, BarArray]`（M5 = 実 M5 の `slice(0, 4000)`、H1 = 実 H1 のうち `t >= m5.t[0] − 150×86400` の足を **先頭から詰め直した** `BarArray`）、`small_ctx()`（`build_context(build_store(*small_real()))` をキャッシュ）。切り詰め不変テストの「全データ」はこの小さいデータ。

| ファイル | テスト | 内容（具体値） |
|---|---|---|
| `test_indicators_series.py` | `test_sma_hand` | `x = 1..30` → `sma(x,20)[19] == 10.5`、`[29] == 20.5`、`[18]` は NaN |
| | `test_ema_hand` | `ema([1,2,3,4,5,6], 3, warm_mult=1)` → `[nan, nan, 2.0, 3.0, 4.0, 5.0]`。定数 5.0 を 1,200 本 → `ema(x,200)[998]` は NaN、`[999] == 5.0` |
| | `test_bb_hand` | 終値 `1..30` の足で `bb_mid[19] == 10.5`、`bb_up[19] − bb_mid[19] == 2×sqrt(33.25)`（= 11.532562594670797、許容 1e-12） |
| | `test_rsi_hand` | 終値が「+2、−1」を交互に繰り返す 40 本、`rsi_wilder(c, 14, valid_from=14)[14] == 100 − 100/(1+2)`（= 66.666…、許容 1e-9）。単調増加 100 本で既定の `rsi14[69] == 100.0`、`[68]` は NaN |
| | `test_macd_warmup` | 定数の終値 200 本で `macd[128]` は NaN、`macd[129] == 0.0`、`macd_hist[129] == 0.0` |
| | `test_er20_hand` | 単調増加で `er20[20] == 1.0`、`[19]` は NaN。「+1、−1」の交互で `er20[20] == 0.0` |
| | `test_indicators_truncation_exact` | `small_real` の M5 で、全体と `slice(0, 2500)` の計算結果の先頭 2,500 本が全フィールドで `np.array_equal(..., equal_nan=True)` |
| `test_candles.py` | `test_pin_needs_wick` | `o=h=l=c`（高値=安値）の足は `is_pin` が UP・DOWN とも False。`o=1.1010,h=1.1011,l=1.1000,c=1.1011` は UP の pin（下ヒゲ 10 pips、実体 1 pip）。下ヒゲ 1.0 pip（< 1.2）の足は False |
| | `test_engulf_and_body` | 手作り 2 本で `is_engulf` の UP/DOWN。`body_kind`: `c−o = 10 pips`、`atr = 10 pips` → True、`atr = 10.1 pips` → False、`atr = NaN` → False |
| | `test_confirm_kind_priority` | BODY と ENGULF が両方成立する足で `"BODY"` |
| `test_floor_pivots.py` | `test_floor_pivot_example` | `H=1.1050, L=1.0950, C=1.1020` → 追補 §2.3.1 の数値例 21 個（`pp_trad_P=1.1006666667` … `pp_cam_S4=1.0965000000`）と許容 1e-9 で一致 |
| `test_level_sets.py` | `test_round_levels_hand` | `c = 1.10120` の足で本物の `ROUND` が 6 本: 価格 `1.0900, 1.0950, 1.1000, 1.1050, 1.1100, 1.1150`、型は `round_00`（1.0900・1.1000・1.1100）と `round_50` |
| | `test_round_placebo_weekly` | 同じ取引週の 2 つの足で `pb_round_*` のずらし量が同じ、次の週で違う。ずらし量は 8〜42 pips |
| | `test_day_placebo_shared_shift` | `small_ctx` の乱数 20 足で、`PDHL`・`PP_TRAD`・`PP_FIB`・`PP_CAM` のプラセボ − 本物（同じ型どうし）が **全部同じ値**（許容 1e-12）で、`0.15×(H−L) <= |shift| <= 1.0×(H−L)` |
| | `test_prev_day_levels_from_completed_d1_only` | 乱数 50 足で `prev_day_high == h_D1[d]`、`d = asof_index("D1", asof_t)`、かつ `t_close_D1[d] <= asof_t` |
| | `test_pp_fib_dup_not_emitted` | `pp_fib_R3`・`pp_fib_S3` という型の Level が無い。`PP_FIB` は 4 本 |
| | `test_swing_levels_confirmed_only` | 乱数 50 足で、`SW_LTF`・`SW_HTF` の全水準が `valid_from_t <= asof_t`。価格がその時間足の実際の高値/安値（`h[i]`/`l[i]`。`from_close` を除く）と一致 |
| | `test_fib_levels_hand` | 手作りの脚（上昇 `L=1.1000`、`H=1.1100`）: `fibr_618 == 1.10382`、`fibr_236 == 1.10764`、`fibe_1618 == 1.11618`、`fibe_1272 == 1.11272`（許容 1e-12）。下降脚（`H=1.1100`→`L=1.1000`）: `fibr_618 == 1.10618`、`fibe_1618 == 1.09382`。水準を作る内部関数 `fib_prices(p0, p1) -> dict[str, float]` を公開して直接テストする |
| | `test_fib_placebo_separation_or_none` | `small_ctx` の乱数 200 足: `fibr_separable == 1` なら `pb_fibr_*` が 5 本で、全ての本物から価格で `2×LEVEL_TAU×atr` 以上離れている。`== 0` なら `FIBR` の水準が本物・プラセボとも 0 本。3 通りの件数を `print` |
| | `test_levels_asof_no_future` | 乱数 200 足（M5 と M15）で全水準が `valid_from_t <= asof_t` |
| | `test_placebo_deterministic` | 同じ入力で 2 回呼ぶと `LevelSet` が `==`。`placebo_rng("DAY","123",0)` を 2 回作ると最初の `uniform` が同じ値 |
| | `test_levels_truncation_invariant` | `small_real` で乱数 25 個の `i`（`1500..3999`）: `truncate_inputs` → `build_store` し、M5 の `k = i` と、M15 の `k = asof_index("M15", m5.t_close[i])` で `levels_asof` が全データ版と `==` |
| `test_events.py` | `test_event_tier_table` | 追補 §2.5.1 の 12 例（`("Core PCE Price Index m/m","USD","HIGH") → A` … `("Uniform Something","USD","LOW") → C`） |
| | `test_event_s_block_boundaries` | 区分 S（FOMC・ECB 以外）: 29 分前 True、ちょうど 30 分前 False、0 分 True、59 分後 True、ちょうど 60 分後 False。FOMC: 119 分後 True、120 分後 False |
| | `test_no_file_is_not_applied` | 無いパス → `NO_CALENDAR`、`calendar_status(...) == "UNKNOWN"` |
| | `test_empty_source_rejected_and_coverage` | `tmp_path` の CSV: `source` が空の行 → `ValueError`。出典つき 2 行＋範囲ファイル → 範囲内 `"KNOWN"`、範囲外 `"UNKNOWN"`。範囲ファイルなし → `"UNKNOWN"`。USD/EUR 以外の行は捨てられる |
| `test_costs.py` | `test_spread_priority` | `COST_AUTO`: `2026-11-04T12:00:00Z` → 0.6、`2026-11-04T03:00:00Z` → 1.0、`2026-11-04T22:00:00Z`（NY 17:00）→ 2.5、`2026-11-08T23:30:00Z`（NY 日曜 18:30）→ 2.5、`COST_X2` の 12:00 → 1.2、`ZERO_COST` → 0.0 |
| | `test_round_trip_and_breakeven` | `round_trip_cost_pips(COST_AUTO, 12:00, stop_exit=False) == 0.8`、`stop_exit=True` → `1.3`。`breakeven_win_rate_net(5, 5, 0.5) == 5.5/10.5`、`(10, 10, 0.5) == 10.5/20.5`、`(3, 3, 0.5) == 3.5/6.5` |
| | `test_cost_prereg_file_matches` | `research_state/c1/prereg/cost_c1.json` の中身 `== cost_table_json()`。`"assumption": true` を含む |
| `test_owner_line.py` | `test_matches_direct_call` | `small_real` の M5 で乱数 50 足: `owner_line_state` の結果が、このテスト内で既存 3 関数を F15 の引数で直接呼んだ結果と一致（線の有無、`slope_pip_per_bar`、`price_last == intercept_price + slope×pip×59`） |
| | `test_window_too_short_is_none` | `k = 58` → None、`k = 59` → `OwnerLineState` |
| | `test_existing_modules_untouched` | `git diff --quiet HEAD -- src/fx_monitor/live src/fx_monitor/corpus` の終了コードが 0（`subprocess.run`。git が無い環境では skip） |
| `test_bar_factors.py` | `test_align` | `align("LONG","LONG") == 1`、`("SHORT","LONG") == 0`、`("NEUTRAL","LONG") == 0`、`("BOTH","SHORT") == 1`、`(None,"LONG") is None` |
| | `test_ma_factors_hand` | 手作りの `ResearchContext`（上昇一直線の合成データ 1,300 本: 終値が 1 本 1 pip ずつ上がる）で `ma_side_x`・`ma_slope_x`・`ma_po_x`・`ema200_side_x`・`rsi_side`・`macd_zero` が全部 LONG。同じデータを下降にすると SHORT |
| | `test_unknown_is_none_not_zero` | 足 `k = 30`（指標の準備不足）で `ma_po_x`・`ema200_side_x`・`macd_zero` の direction が None、`compute_factors` の該当 `f_` 列が None（0 でない） |
| | `test_time_factors_hand` | `asof_t = 2026-11-05T13:30:00Z` の足: `x_session == "OVERLAP"`、`x_hour_utc == 13`、`x_dow_ny == 3`、`f_time_liquid == 1`。`2026-11-05T15:00:00Z`（NY_CUT）では `f_time_liquid == 0` |
| | `test_event_factors_unknown_without_calendar` | `NO_CALENDAR` で `f_ev_clear60`・`f_ev_s_clear`・`f_ev_post_clear` が None、`x_calendar_status == "UNKNOWN"`、`grp_FUNDAMENTAL is None` |
| | `test_event_factors_with_calendar` | 手作りの `EventCalendar`（区分 S を足の 20 分後に 1 件、範囲つき）で `f_ev_clear60 == 0`、`f_ev_s_clear == 0`、`x_ev_tier_near == "S"`、`x_ev_min_to_next == 20.0`。3 時間離れた足では 1・1・`"NONE"` |
| | `test_wave_break_hand` | 手作りの波（段階 1 の台本を延長）で、最後の確定高値を終値が上抜けた足 → `wave_break_x_m` が LONG、間 → NEUTRAL |
| | `test_vol_rank_needs_10_days` | データの最初の 5 日の足で `x_vol_rank is None`。十分後ろの足で `0 <= x_vol_rank <= 1` |
| `test_level_factors.py` | `test_near_behind_and_ahead_independent` | LONG、`c = 1.1000`、`a = 0.0010`、`PDHL` の本物を `1.09976` と `1.10020` に置く → `lv_PDHL_near_behind == 1`、`near_ahead == 1`、`dist_behind_atr == 0.24`、`dist_ahead_atr == 0.20`、`dist_atr == 0.20`（許容 1e-9）。SHORT では背中が `1.10020`、進行方向が `1.09976` |
| | `test_any_behind_counts_origins` | 上に `PP_TRAD`（`1.09980`）を足しても `lv_any_behind_count == 1`（同じ DAY）。`ROUND` の `1.1000` を足すと 2、`f_lv_confl == 1` |
| | `test_missing_family_is_none` | 水準 0 本の family は全列 None。全 family が空なら `lv_any_behind_count is None`、`f_lv_confl is None` |
| | `test_every_lv_column_has_lvp_twin` | 列名の集合で、`lv_X` があれば `lvp_X` がある（`lv_FIBR_separable`・`lv_FIBE_separable` を除く） |
| | `test_real_and_placebo_same_path` | 本物だけの水準を `source="PLACEBO"` に付け替えて渡すと、`lvp_*` の値が元の `lv_*` と一致 |
| `test_factor_groups.py` | `test_group_vote_rule` | 手作り 6 行: 投票列が全部 None → None、`[1,0]` → 1、`[1,0,0]` → 0、`[0]` → 0、`[1, None]` → 1、`[None, 0, 1, 1]` → 1 |
| | `test_c_groups_counts_groups_not_factors` | TREND の投票列を全部 1 にしても `c_groups` は 1 しか増えない |
| | `test_c_groups_tech_ignores_fundamental` | FUNDAMENTAL の投票列を全部 None／全部 1 にしても `c_groups_tech` が同じ |
| | `test_registry_complete_and_unique` | `compute_factors` の返すキー集合 `== set(factor_columns())`。全列がちょうど 1 つの `FactorDef` に属する。`voter=True` は `f_` 列を持つ。`GROUP_VOTERS` が §2.10 の表と一致（表を期待値として直書き） |
| | `test_factor_prereg_file_matches` | `research_state/c1/prereg/factors_c1.json` `== registry_json()`（§3.6 の `t_*` 列の `FactorDef` も段階 2 で登録しておく。段階 3 以降は登録簿を編集しない） |
| `test_factors_truncation.py` | `test_factors_truncation_invariant` | `small_real` で `rng = default_rng(0)`、`i` を `1500..3999` から 25 個。全データの `ctx` と、`truncate_inputs(m5, h1, i)` から作った `ctx` で、M5 の `k = i` と M15 の `k = asof_index("M15", m5.t_close[i])`（None なら飛ばす）について、`side ∈ {LONG, SHORT}` の `compute_factors` の辞書が `==`（float も完全一致） |
| | `test_factors_no_nan_and_known_types` | 乱数 200 足で、値が全部 `None`／`int`／`float`（NaN・inf でない）／`str`。`f_` 列は `{0, 1, None}` |
| | `test_factors_future_swap` | `make_m5(3000, 0)` の足 2,000 より後を別 seed の値動きに差し替えても、足 2,000 の `compute_factors` が同じ |

### 2.13 段階 2 の完了条件

```bash
python3 -m pytest tests/structure tests/market tests/research -p no:warnings 2>&1 | tail -1
python3 -c "
from tests.helpers.realdata import real_m5, real_h1
from fx_monitor.structure.asof import build_store
from fx_monitor.research.context import build_context
from fx_monitor.research.factors import compute_factors
import time
ctx = build_context(build_store(real_m5(), real_h1())); t0 = time.time()
rows = [compute_factors(ctx, 'M5', k, 'LONG') for k in range(2000, 16000, 7)]
n = len(rows); cols = list(rows[0])
print('rows', n, 'cols', len(cols), 'sec', round(time.time() - t0, 1))
for c in cols:
    if c.startswith(('f_', 'grp_')):
        v = [r[c] for r in rows]; print(c, 'None率', round(sum(x is None for x in v) / n, 3), '1の率', round(sum(x == 1 for x in v) / n, 3))"
```

2 つ目の出力（列ごとの None 率・1 の率）を報告にそのまま貼る。**None 率が 1.0 の列は「このデータでは測れない因子」として報告に列挙する**（イベントの列は 1.0 が正しい。直さない）。2,000 行の計算が 60 秒以内。加えて §0.9。

### 2.14 段階 2 でやってはいけないこと

- `None` を 0 にする（`or 0`、`bool(x)`、`np.nan_to_num`）。「イベントなし」と「カレンダー不明」を混ぜる。
- 因子の計算に `k` より後の足・完成していない上位足・`valid_from_t > asof_t` の水準を使う。`ws.pivots` を直接読む。
- 既存の `live/`・`corpus/` を編集して owner の線の因子を作る。F15 の引数（20・1.5・0.6・0.7・`top_k=1`）を変える。
- プラセボの乱数をデータの長さ・呼び出し順に依存させる（`placebo_rng` のキー以外から乱数を作らない）。
- 投票列・過半数の規則・`LEVEL_TAU` を、実データの値を見てから変える。
- `owner_inputs/` にイベントの行を書く。

---

## 3. 段階 3 — 水準の状態機械・トリガ・出口・シミュレータ・ランダム基準

**前提**: 段階 1・2 のファイルは編集しない。トリガの対象は **水平の水準だけ**（§2.5 の `Level`。本物とプラセボの両方）。斜めの線・チャネル・波形は対象にしない（owner の線は因子 `otl_*` としてだけ入る）。トリガ時間足は `M5` と `M15`。

### 3.1 作るファイル

```
src/fx_monitor/research/params.py
src/fx_monitor/research/level_objects.py
src/fx_monitor/research/triggers.py
src/fx_monitor/research/exits.py
src/fx_monitor/research/sim.py
src/fx_monitor/research/baseline.py
research_state/c1/prereg/exits_c1.json           （exits.exits_json() の出力そのもの）
tests/research/fixtures/sim_examples_c1.json     （§3.8 の数値例。テストが読む）
tests/helpers/scripts.py
tests/research/test_level_objects.py
tests/research/test_triggers.py
tests/research/test_triggers_truncation.py
tests/research/test_exits.py
tests/research/test_sim.py
tests/research/test_baseline.py
tests/research/test_null_random_walk.py
```

### 3.2 `research/params.py`（定数。結果を見てから変えない）

```python
TRIGGER_TFS: tuple[str, ...] = ("M5", "M15")
TOL_MIN_PIPS: float = 0.6        # 設計 §8.3 は 0.5。価格の刻み 1.2 pips の半分に合わせる [C1-06]
TOL_ATR: float = 0.30            # 設計 §8.3 k_tol
THR_ATR: float = 0.3             # 設計 §8.3
TOUCH_GAP_BARS: int = 3          # 設計 §8.3 タッチイベント／§5.2 B1
REJECT_WAIT_BARS: int = 3        # 設計 §5.2 T3（j..j+3）
RETEST_WAIT_BARS: int = 36       # 設計 §8.7.1-6
CONFIRM_WAIT_BARS: int = 12
MAX_RETEST_EVENTS: int = 2
FAIL_ATR: float = 1.0
STOP_BUF_ATR: float = 0.5        # 設計 §5.2
TIMEOUT_BARS: dict[str, int] = {"M5": 96, "M15": 48}     # 設計 §5.2
MIN_EVAL_PIPS: float = 5.0       # これ未満の損切り幅・利確幅は評価しない [C1-01]
ENTRY_MAX_DELAY_S: int = 300     # トリガ足の終値から ENTRY の M5 足の始値までの最大の空き
MAX_GAP_S: int = 1800
FAMILY_RANK: tuple[str, ...] = ("PDHL", "PWHL", "SW_HTF", "SW_LTF", "ROUND", "PP_TRAD", "PP_FIB", "PP_CAM", "FIBR", "FIBE")   # 代表を選ぶ順 [C1-07]
BASELINE_SEEDS: int = 200; BASELINE_SEED0: int = 20261222; BASELINE_MAX_DAYS: int = 28; BASELINE_EXCLUDE_RADIUS: int = 3
```

### 3.3 `research/level_objects.py`（設計 §8.3・§8.7 を水平の水準用に書き直したもの）

```python
State = Literal["INTACT", "BROKEN", "RETESTING", "CONFIRMED", "FAILED", "EXPIRED"]
@dataclass
class LevelObject:                 # 作業用（可変）。外へ出すのは ObjEvent だけ
    level: Level; key: str; gen: int
    created_k: int; tol: float; side: Literal["SUP", "RES"]
    state: State = "INTACT"
    last_touch_k: int | None = None; touch_events: int = 0
    b1_k: int | None = None; t3_done: bool = False
    break_k: int | None = None; first_retest_k: int | None = None
    last_retest_k: int | None = None; retest_events: int = 0
    @property
    def object_id(self) -> str      # f"{self.key}#g{self.gen}"

@dataclass(frozen=True)
class ObjEvent:
    kind: str                       # 5 種のどれか
    side: Literal["LONG", "SHORT"]
    stop: float                     # チャート上の価格
    attrs: tuple[tuple[str, object], ...]   # §3.6 の t_* のうち対象の状態から決まるもの（キー昇順）

def new_object(level: Level, gen: int, k: int, c_k: float, atr_k: float, pip: float) -> LevelObject
    # tol = max(TOL_MIN_PIPS×pip, TOL_ATR×atr_k)。side = "SUP" if c_k >= level.price else "RES"
def step_object(obj: LevelObject, o, h, l, c, atr: np.ndarray, k: int, pip: float) -> list[ObjEvent]
def is_terminal(obj: LevelObject) -> bool       # state ∈ {CONFIRMED, FAILED, EXPIRED}

class LevelBook:
    def __init__(self, ctx: ResearchContext, tf: str) -> None
    def step(self, k: int) -> list[tuple[LevelObject, ObjEvent]]
        # 足 k を処理して、その足で起きたイベントを (FAMILY_RANK, object_id) の順で返す
```

**`step_object` の定義**（`L = obj.level.price`、`a = atr[k]`、`tol = obj.tol`、`thr = max(THR_ATR×a, tol)`、`buf = STOP_BUF_ATR×a`。**SUP（価格が上。触れたら LONG、下に抜けたら SHORT）で書く。RES は上下を鏡写し**: `l ↔ h`、`min ↔ max`、不等号の向き、`UP ↔ DOWN`、`LONG ↔ SHORT`）:

```
前提: k > obj.created_k、a が NaN でない（NaN の足は何もしないで [] を返す）。終端状態なら [] を返す。
break_bar = c[k] < L − thr
touch_bar = (|l[k] − L| <= tol) and (min(o[k], c[k]) >= L − tol) and (not break_bar)        # 設計 §8.3 の鏡写し
events = []

state == INTACT:
    if break_bar:
        state = BROKEN; break_k = k
        events += B2_BREAK(SHORT, stop = max(L, h[k]) + buf)
    else:
        if touch_bar:
            if last_touch_k is None or k − last_touch_k > TOUCH_GAP_BARS:     # 新しいタッチイベント
                touch_events += 1; b1_k = k; t3_done = False
                events += B1_TOUCH(LONG, stop = min(L, l[k]) − buf)
            last_touch_k = k
        if b1_k is not None and not t3_done and k − b1_k <= REJECT_WAIT_BARS:
            ck = confirm_kind(o, h, l, c, k, a, "UP", pip)
            if ck != "NONE":
                t3_done = True
                events += T3_REJECTION(LONG, stop = min(L, min(l[b1_k..k])) − buf, confirm_kind = ck)

state ∈ {BROKEN, RETESTING}（k > break_k）:
    (a) if c[k] > L + FAIL_ATR×a: state = FAILED; return events                      # 他より先（設計 §8.7.1-5）
    (b) if state == BROKEN and k == break_k + 1 and c[k] < c[break_k] and c[k] < L − thr:
            events += T2_BREAK_CONFIRM(SHORT, stop = max(L, h[break_k], h[k]) + buf)
    (c) retest_bar = h[k] >= L − tol
        if retest_bar:
            if last_retest_k is None or k − last_retest_k > TOUCH_GAP_BARS: retest_events += 1
            last_retest_k = k
            if state == BROKEN: state = RETESTING; first_retest_k = k
    (d) if retest_events > MAX_RETEST_EVENTS
           or (first_retest_k is None and k − break_k > RETEST_WAIT_BARS)
           or (first_retest_k is not None and k − first_retest_k > CONFIRM_WAIT_BARS): state = EXPIRED; return events
    (e) if state == RETESTING and c[k] < L:
            ck = confirm_kind(o, h, l, c, k, a, "DOWN", pip)
            if ck != "NONE":
                state = CONFIRMED
                events += T1_BREAK_RETEST(SHORT, stop = max(L, max(h[first_retest_k..k])) + buf, confirm_kind = ck)
return events
```

（設計 §8.7.1-2 の「離れ」は、水平の水準ではブレイク足自身が必ず満たすので持たない。ブレイク足と同じ足では T2・リテストを判定しない。）

**`LevelBook.step(k)` の定義**（`X = tf`、`a = atr_X[k]`）:

```
a が NaN → [] を返す（対象を作らない・進めない）
ls = levels_asof(ctx.store, X, k)                       # ctx.cache[("levels", X, k)] を共有
now = {level_key(lv): lv for lv in ls.levels}
1. 本に在って now に無いキー → 捨てる（水準が置き換わった）。イベントは出さない
2. 本に在る対象（created_k < k）を step_object で進め、イベントを集める
3. 終端状態になった対象 → 同じキーで new_object(level, gen + 1, k, c[k], a, pip) に置き換える（この足ではイベントなし）[C1-06]
4. now に在って本に無いキー → new_object(lv, 0, k, c[k], a, pip)（この足ではイベントなし）
返り値はイベントを (FAMILY_RANK.index(family), object_id) の昇順に並べたもの
```

本物とプラセボは同じ本の中で同じ規則で進む（キーの先頭 `R0|`／`P0|` で分かれる）。「3 回ブレイクで期限切れ」（設計 §8.3）は持たず、世代 `gen` を記録する [C1-06]。

### 3.4 `research/triggers.py`

```python
TriggerKind = Literal["B1_TOUCH", "T3_REJECTION", "B2_BREAK", "T2_BREAK_CONFIRM", "T1_BREAK_RETEST"]
KINDS: tuple[str, ...] = ("B1_TOUCH", "T3_REJECTION", "B2_BREAK", "T2_BREAK_CONFIRM", "T1_BREAK_RETEST")

@dataclass(frozen=True)
class Trigger:
    id: str                    # f"{kind}-{tf}-{t_close_k}-{side[0]}-{object_id}"
    kind: str; tf: str
    k: int; t_close_k: int
    side: Literal["LONG", "SHORT"]
    source: Literal["REAL", "PLACEBO", "RANDOM"]
    object_id: str; family: str; level_type: str; origin: str; level_price: float
    stop: float                # チャート上の価格
    atr_pips: float            # atr_X[k] / pip
    timeout_t: int             # t_close_k + TIMEOUT_BARS[tf] × TF_SECONDS[tf]（時計の時刻。先の足を見ない）[C1-09]
    dup_of: str | None
    attrs: tuple[tuple[str, object], ...]     # §3.6 の t_* 全部（キー昇順）

def find_triggers(ctx: ResearchContext, tf: str, *, k_from: int = 0, k_to: int | None = None) -> list[Trigger]
    # LevelBook を足 0 から k_to（既定は最後の足）まで 1 本ずつ進める。k >= k_from の足のイベントを Trigger にする。
    # 同じ足の重複: 同じ (source, kind, side, k) のトリガの集まりごとに、(FAMILY_RANK, object_id) が最小のものを代表にし、
    #   残りに dup_of = 代表の id。t_cluster_n = その集まりの件数、t_cluster_origins = 出どころ（ORIGIN）の種類数（全員に同じ値）。
    # 返り値の並び: (k, source で REAL が先, KINDS の順, side, FAMILY_RANK, object_id)
```

行は消さない（`dup_of` の付いた行も返す）。トリガは価格（ENTRY）を持たない。ENTRY はシミュレータが決める。

### 3.5 出口（`research/exits.py`。設計 §5.2・追補 §2.8）

```python
@dataclass(frozen=True)
class ExitSpec:
    exit_id: str
    stop_mode: Literal["TRIGGER", "PIPS", "ATR"]; stop_val: float | None        # PIPS: pips。ATR: トリガ足の ATR の倍数
    target_mode: Literal["RR", "PIPS", "ATR"]; target_val: float
    time_bars: int | None           # トリガ時間足の本数での時間切れ（None = トリガの timeout_t だけ）
    status: Literal["COMPUTED", "STATIC_UNEVALUABLE"]
    note_ja: str
EXITS: tuple[ExitSpec, ...]
PRIMARY_EXIT: str = "X_P10_10"
SIDE_EXITS: tuple[str, ...] = ("X_RR1", "X_P5_5")       # 主軸の隣に必ず並べる参考の出口
SENS_EXITS: tuple[str, ...] = ("X_P10_10", "X_RR1", "X_P5_5")   # コスト 0 と 2 倍も計算する出口
def exit_by_id(exit_id: str) -> ExitSpec
def exits_json() -> str
```

**出口の一覧（事前登録。これ以外を足さない）**。名前の読み方: `X_P{利確}_{損切り}` は pips 固定、`X_A{利確}_{損切り}` は ATR の倍数（`05` = 0.5）、`_T{n}` は `n` 本で時間切れ。

| exit_id | 損切り | 利確 | 時間切れ | 扱い |
|---|---|---|---|---|
| `X_RR1` | トリガの STOP | 1.0R | — | 計算。行ごとに、損切り幅 < 5 pips なら **評価不能** |
| `X_RR2` | トリガの STOP | 2.0R | — | 同上 |
| `X_P5_5` | 5 pips | 5 pips | — | 計算（**粗い**: 5 pips は価格の約 4 刻み。参考扱い） |
| `X_P10_10` | 10 pips | 10 pips | — | 計算。**主軸の出口** [C1-10]。全行が評価できる |
| `X_A05_05`／`X_A10_10`／`X_A10_05`／`X_A20_10` | 0.5／1.0／0.5／1.0 ATR | 0.5／1.0／1.0／2.0 ATR | — | 計算。行ごとに、損切り幅か利確幅 < 5 pips なら評価不能（M5 では大半が評価不能になる見込み。率を印字する） |
| `X_RR1_T6`／`_T12`／`_T24` | トリガの STOP | 1.0R | 6／12／24 本 | 同上 |
| `X_A10_10_T6`／`_T12`／`_T24` | 1.0 ATR | 1.0 ATR | 6／12／24 本 | 同上 |
| `X_P10_10_T12`／`X_P10_10_T24` | 10 pips | 10 pips | 12／24 本 | 計算（短い保有の比較用。追補の表に無い追加 [C1-10]） |
| `X_P2_2`、`X_P3_3`、`X_P6_3` | 2／3／3 pips | 2／3／6 pips | — | **静的に評価不能**（5 pips 未満）。計算しない。報告の表に「評価不能」として名前だけ載せる |

計算する出口は 16、静的に評価不能は 3。`X_STRUCT`（設計 §5.2）は作らない。

### 3.6 トリガ対象の属性（`t_*` 列。登録簿では scope = TRIGGER、group = META、test = False）

| 列 | 定義 |
|---|---|
| `t_family`、`t_level_type`、`t_origin`、`t_source` | 対象の水準の family／型／出どころ／`REAL`・`PLACEBO`・`RANDOM` |
| `t_obj_gen`、`t_obj_age_bars` | 世代 `gen`、`k − created_k` |
| `t_touch_events`、`t_touches3` | その世代のタッチイベントの数（ブレイク系はブレイク直前の値）、`>= 3` → 1 |
| `t_confirm_kind` | T3・T1: `BODY`／`PIN`／`ENGULF`。他は None |
| `t_break_body50` | B2・T2・T1: ブレイク足で `h > l` かつ `|c − o| >= 0.5×(h − l)` → 1、それ以外 0。B1・T3 は None |
| `t_retest_events` | T1: リテストイベントの数。他は None |
| `t_cluster_n`、`t_cluster_origins` | §3.4 |
| `t_stop_dist_pips`、`t_stop_dist_atr` | `|c[k] − stop| / pip`、`|c[k] − stop| / atr[k]` |
| `t_stop_ge_5x_cost` | `t_stop_dist_pips >= 5 × round_trip_cost_pips(ctx.cost, t_close_k, stop_exit=True)` → 1／0 |

### 3.7 シミュレータ（`research/sim.py`。設計 §5.3 を M5 足で動かす）

```python
Outcome = Literal["TARGET", "STOP", "TIMEOUT", "WEEKEND", "NO_ENTRY", "NO_DATA", "UNEVALUABLE"]
CLOSED: tuple[str, ...] = ("TARGET", "STOP", "TIMEOUT", "WEEKEND")       # 損益が確定した結果
@dataclass(frozen=True)
class SimResult:
    trigger_id: str; exit_id: str; cost_tag: str
    outcome: str; reason: str                 # reason: "" / "ENTRY_GAP" / "WEEK_EDGE" / "STOP_SIDE" / "STOP_LT_5" / "TARGET_LT_5" / "GAP" / "FRIDAY"
    entry_t: int | None; entry: float | None; stop: float | None; target: float | None
    exit_t: int | None; exit: float | None
    pips: float | None; r: float | None; risk_pips: float | None
    bars_held: int | None                     # ENTRY の足を 1 と数えた M5 の本数
    ambiguous: bool                           # 同じ足に損切りと利確の両方があった（結果は STOP）
    mfe_pips: float | None; mae_pips: float | None
    overlap: bool = False

def simulate(m5: BarArray, trig: Trigger, spec: ExitSpec, cost: CostModel, pip: float, *,
             events: Sequence[Event] | None = None, cost_tag: str = "x1") -> SimResult
def mark_overlap(results: Sequence[SimResult], trig_by_id: Mapping[str, Trigger]) -> list[SimResult]
```

**記号**: チャートの価格は bid とみなす。`sp(i) = spread_pips(m5.t[i], cost, events) × pip`、`se = cost.slip_entry_pips × cost.multiplier × pip`、`ss = cost.slip_stop_pips × cost.multiplier × pip`。LONG は ask で買い bid で売る。SHORT は bid で売り ask（= bid + スプレッド）で買い戻す。

```
1. ENTRY の足
   e = np.searchsorted(m5.t, trig.t_close_k, side="left")
   e >= len(m5) → NO_DATA
   m5.t[e] − trig.t_close_k > ENTRY_MAX_DELAY_S → NO_ENTRY("ENTRY_GAP")
   is_week_edge(m5.t[e]) → NO_ENTRY("WEEK_EDGE")
   o = m5.o[e]
2. 評価できるか（コストを入れないチャート上の幅で判定。コストの設定で変わらないように）
   stop_d = |o − trig.stop|（TRIGGER。LONG で trig.stop >= o、SHORT で trig.stop <= o なら NO_ENTRY("STOP_SIDE")）
          / spec.stop_val × pip（PIPS）/ spec.stop_val × trig.atr_pips × pip（ATR）
   tgt_d  = spec.target_val × stop_d（RR）/ spec.target_val × pip（PIPS）/ spec.target_val × trig.atr_pips × pip（ATR）
   stop_d / pip < MIN_EVAL_PIPS − 1e-9 → UNEVALUABLE("STOP_LT_5")；tgt_d / pip < MIN_EVAL_PIPS − 1e-9 → UNEVALUABLE("TARGET_LT_5")
3. 約定
   LONG:  entry = o + sp(e) + se;  stop = trig.stop（TRIGGER）/ entry − stop_d（PIPS・ATR）
          risk = entry − stop;     target = entry + spec.target_val × risk（RR）/ entry + tgt_d（PIPS・ATR）
   SHORT: entry = o − se;          stop = trig.stop（TRIGGER）/ entry + stop_d
          risk = stop − entry;     target = entry − spec.target_val × risk（RR）/ entry − tgt_d
   t_limit = trig.timeout_t; spec.time_bars があれば min(t_limit, trig.t_close_k + spec.time_bars × TF_SECONDS[trig.tf])
   cutoff = friday_cutoff(m5.t[e])
4. 足 i = e, e+1, … を順に（各足の中の判定の順番は固定）
   (a) i > e かつ m5.t[i] >= cutoff → WEEKEND("FRIDAY")。exit = o[i]（LONG）/ o[i] + sp(i)（SHORT）
   (b) i > e で始値が損切りを越えている（LONG: o[i] <= stop。SHORT: o[i] + sp(i) >= stop）
         → STOP。exit = o[i] − ss（LONG）/ o[i] + sp(i) + ss（SHORT）
   (c) hit_stop = l[i] <= stop（LONG）/ h[i] + sp(i) >= stop（SHORT）
       hit_tgt  = h[i] >= target（LONG）/ l[i] + sp(i) <= target（SHORT）
       hit_stop → STOP。exit = stop − ss（LONG）/ stop + ss（SHORT）。ambiguous = hit_tgt        # 同じ足なら損切りを先に
       hit_tgt だけ → TARGET。exit = target（始値が利確を越えていても target で約定。有利な滑りは数えない）
   (d) m5.t_close[i] >= t_limit → TIMEOUT。exit = c[i]（LONG）/ c[i] + sp(i)（SHORT）
   (e) i + 1 >= len(m5) → NO_DATA（損益なし）
       m5.t[i+1] − m5.t_close[i] > MAX_GAP_S → WEEKEND("GAP")。exit = c[i]（LONG）/ c[i] + sp(i)（SHORT）
5. 損益: pips = (exit − entry)/pip（LONG）/ (entry − exit)/pip（SHORT）。risk_pips = risk/pip。r = pips / risk_pips。
   mfe_pips・mae_pips = ENTRY から決済の足までの、bid の高値・安値で測った最大の含み益・含み損（pips、正の数。SHORT は sp を足した ask で）
   NO_ENTRY・NO_DATA・UNEVALUABLE は pips = r = None。entry などは決まった所までを入れ、残りは None
```

速くしてよい（`e` から時間切れまでを numpy のスライスで取り、最初に当たる足を探す）が、結果は上の逐次の定義と完全に同じであること（テスト `test_sim_fast_equals_reference` で、逐次版 `simulate_reference` と 2,000 件を比べる）。

`mark_overlap`: 同じ `(source, kind, tf, exit_id, cost_tag)` の中で、`dup_of is None` かつ `outcome ∈ CLOSED` の結果を `(entry_t, trigger_id)` の順に並べ、`busy_until`（直前に採用した取引の `exit_t`）より前に `entry_t` が来るものに `overlap = True`（採用しない）。採用したら `busy_until = exit_t`。それ以外の結果は `overlap = False` のまま。

**コストの設定**: 全部の出口を `x1`（`COST_AUTO`）で計算。`SENS_EXITS` だけ `zero` と `x2` でも計算する（感度）。手動発注・スワップは入れない [C1-11]。

### 3.8 数値例（`tests/research/fixtures/sim_examples_c1.json` に入れる。`pip = 1e-4`、`COST_AUTO`、時刻は UTC 12 時台の水曜、`sp = 0.6`、`se = 0.2`、`ss = 0.5` pips）

JSON の 1 件 = `{"name", "side", "exit_id", "trig": {"stop", "atr_pips", "tf"}, "bars": [[o,h,l,c], …]（ENTRY の足から）, "expect": {"outcome", "entry", "exit", "pips", "r", "ambiguous"}}`。テストはトリガ足 1 本（値は使わない）＋ `bars` で M5 を組み立てて `simulate` を呼ぶ。許容 1e-9。

| # | 設定 | 期待 |
|---|---|---|
| 1 | LONG `X_RR1`、STOP 1.09908、足 `[1.10000, 1.10110, 1.09990, 1.10100]` | entry 1.10008、risk 10.0、target 1.10108、`TARGET`、pips +10.0、r +1.0 |
| 2 | LONG `X_RR1`、STOP 1.09908、足 1 `[1.10000,1.10050,1.09950,1.09960]`、足 2 `[1.09950,1.09960,1.09900,1.09920]` | `STOP`、exit 1.09903、pips −10.5、r −1.05 |
| 3 | SHORT `X_RR1`、STOP 1.10098、足 1 `[1.10000,1.10020,1.09950,1.10010]`、足 2 `[1.10110,1.10130,1.10100,1.10120]` | entry 1.09998、risk 10.0、足 2 の始値で `STOP`（1.10110 + 0.6 pips >= 1.10098）、exit 1.10121、pips −12.3、r −1.23 |
| 4 | LONG `X_RR1`、STOP 1.09908、足 `[1.10000, 1.10120, 1.09900, 1.10050]` | `STOP`、`ambiguous = true`、exit 1.09903、r −1.05 |
| 5 | LONG `X_P5_5`、足 `[1.10000, 1.10060, 1.09990, 1.10050]` | entry 1.10008、stop 1.09958、target 1.10058、`TARGET`、pips +5.0、r +1.0 |
| 6 | LONG `X_P5_5`、足 `[1.10000, 1.10010, 1.09950, 1.09960]` | `STOP`、exit 1.09953、pips −5.5、r −1.1 |
| 7 | LONG `X_A10_05`、`atr_pips = 12`、足 `[1.10000, 1.10130, 1.09990, 1.10120]` | stop 1.09948、target 1.10128、`TARGET`、pips +12.0、r +2.0 |
| 8 | LONG `X_RR1_T6`（M5 のトリガ）、STOP 1.09908、6 本とも `[1.10000,1.10030,1.09980,1.10020]` | 6 本目の終値で `TIMEOUT`、exit 1.10020、pips +1.2、r +0.12、`bars_held = 6` |
| 9 | LONG `X_RR1`、STOP 1.09960（始値から 4 pips） | `UNEVALUABLE`、reason `STOP_LT_5`、r None |
| 10 | LONG `X_A10_10`、`atr_pips = 2.25` | `UNEVALUABLE`（2.25 pips < 5） |
| 11 | SHORT `X_P10_10`、足 `[1.10000, 1.10010, 1.09890, 1.09900]` | entry 1.09998、target 1.09898、`l + sp = 1.09896 <= 1.09898` → `TARGET`、pips +10.0、r +1.0 |
| 12 | SHORT `X_P10_10`、足 `[1.10000, 1.10010, 1.09893, 1.09900]` | `l + sp = 1.09899 > 1.09898` → 利確せず（スプレッドの分だけ届いていない）。この 1 本だけなら次へ進む |

### 3.9 ランダム基準（`research/baseline.py`。追補 §2.9 を固定幅の出口用に簡単にしたもの [C1-12]）

```python
BASELINE_EXITS: tuple[str, ...] = ("X_P10_10", "X_P5_5")     # 損切り幅がトリガに依らない出口だけ → 結果は (足, 方向) だけで決まる
@dataclass(frozen=True)
class BarOutcomeTable:
    tf: str; exit_id: str; cost_tag: str
    r: np.ndarray          # 形 (n, 2)。[k, 0] = LONG、[k, 1] = SHORT。CLOSED でなければ NaN
    pips: np.ndarray       # 同じ形
    ok: np.ndarray         # bool (n, 2)。outcome ∈ CLOSED
def bar_outcome_table(ctx: ResearchContext, tf: str, exit_id: str, cost_tag: str = "x1") -> BarOutcomeTable
    # 全部の足 k と両方向について「足 k でトリガが出たことにして」simulate した結果（stop は使われない）
@dataclass(frozen=True)
class BaselineStats:
    kind: str; tf: str; exit_id: str
    n_real: int; n_matched: int; n_unmatched: int; n_seeds: int
    real_win_rate: float | None; real_exp_r: float | None
    win_rate_mean: float | None; win_rate_lo: float | None; win_rate_hi: float | None     # seed 間の平均と 2.5%・97.5% 点
    exp_r_mean: float | None; exp_r_lo: float | None; exp_r_hi: float | None
    exp_pips_mean: float | None
    diff_exp_r: float | None; diff_exp_r_lo: float | None; diff_exp_r_hi: float | None    # 本物 − 基準
    p_real_ge: float | None       # (1 + #{seed: 基準の exp_r >= 本物の exp_r}) / (n_seeds + 1)
def matched_candidates(ctx, tf: str, real: Sequence[Trigger], tbl: BarOutcomeTable, split_of: Callable[[int], str]) -> dict[str, np.ndarray]
def baseline_stats(ctx, tf: str, kind: str, real: Sequence[Trigger], real_r: Mapping[str, float], tbl: BarOutcomeTable,
                   split_of: Callable[[int], str], *, n_seeds: int = BASELINE_SEEDS, seed0: int = BASELINE_SEED0) -> BaselineStats
def all_bars_stats(tbl: BarOutcomeTable, k_mask: np.ndarray) -> dict[str, float | int | None]     # 「全部の足で入った時」の勝率・期待値（参考）
```

```
対象 T = source == "REAL"、dup_of is None、kind と tf が一致、real_r に値がある（その出口で CLOSED）トリガ（id 昇順）
K = 同じ (kind, tf) の本物のトリガ足の集合
T ごとの候補の足 k'（seed に依らないので 1 回だけ作る。昇順の配列）:
    session_label(t_close[k']) == session_label(T.t_close_k)
    かつ local_dt(t_close[k'], LONDON).hour == local_dt(T.t_close_k, LONDON).hour
    かつ |t_close[k'] − T.t_close_k| <= 28 × 86400
    かつ split_of(t_close[k']) == split_of(T.t_close_k)                # 分割をまたがない
    かつ K のどの足からも 3 本より離れている
    かつ atr[k'] が NaN でない かつ tbl.ok[k', T の方向]
候補が空の T は数えない（n_unmatched）
seed s = 0..n_seeds−1: rng = np.random.default_rng(seed0 + s)。T を id 昇順に回し k' = cands[rng.integers(0, len(cands))]。
    その seed の基準 = 選んだ (k', T の方向) の tbl.r の平均（exp_r）、r > 0 の割合（勝率）、tbl.pips の平均
本物側 = 候補のあった T の real_r から同じ統計。p_real_ge は上の式（片側。本物が基準より良い時に小さい）
```

`X_RR1` などトリガの STOP を使う出口には基準を作らない（損切り幅を写す設計 §2.9 の方法は第 1 周では作らない）。

### 3.10 テスト（段階 3）

`tests/helpers/scripts.py`: `const_atr(n, pips=10.0) -> np.ndarray`、`sup_object(price=1.1000, atr_pips=10.0) -> LevelObject`（`new_object` を `c_k = 1.1020` で呼ぶ。`tol = 0.0003`）、`res_object(...)`（`c_k = 1.0980`）、`run_script(obj, rows, atr_pips=10.0) -> list[list[ObjEvent]]`（`rows[0]` は生成の足。足 1 から `step_object`）、`m5_for_sim(rows, start="2026-11-04T12:00:00Z")`、`make_trigger(**kw) -> Trigger`。

| ファイル | テスト | 内容（`L = 1.1000`、ATR 10 pips、`tol = thr = 3 pips`、`buf = 5 pips`。足は `(o,h,l,c)`） |
|---|---|---|
| `test_level_objects.py` | `test_touch_then_rejection` | SUP。足 1 `(1.1020,1.1022,1.1010,1.1012)` → イベントなし。足 2 `(1.1012,1.1013,1.1002,1.1008)` → `B1_TOUCH` LONG、stop 1.0995。足 3 `(1.1008,1.1021,1.1007,1.1020)` → `T3_REJECTION` LONG、stop 1.0995、`confirm_kind == "BODY"`。`touch_events == 1` |
| | `test_break_confirm_retest_confirmed` | SUP。足 1 `(1.1010,1.1012,1.0990,1.0992)` → `B2_BREAK` SHORT、stop 1.1017、状態 BROKEN。足 2 `(1.0992,1.0993,1.0980,1.0982)` → `T2_BREAK_CONFIRM` SHORT、stop 1.1017。足 3 `(1.0982,1.0998,1.0981,1.0995)` → イベントなし、状態 RETESTING、`retest_events == 1`。足 4 `(1.0995,1.0999,1.0983,1.0984)` → `T1_BREAK_RETEST` SHORT、stop 1.1005、`confirm_kind == "BODY"`、状態 CONFIRMED |
| | `test_failed` | 上の足 1 の後、足 2 `(1.0992,1.1015,1.0991,1.1012)` → イベントなし、状態 FAILED（`c > L + 1.0×ATR = 1.1010`） |
| | `test_expired_without_retest` | ブレイクの後、`(1.0980,1.0985,1.0975,1.0980)` を 37 本 → 36 本目まで BROKEN、37 本目で EXPIRED。イベントなし（2 本目の T2 は `c < c[break]` なので出る。それ以外なし） |
| | `test_expired_after_retest_wait` | リテスト（足 3）の後、確認足にならない足（`(1.0990,1.0992,1.0986,1.0990)`）を 13 本 → 13 本目で EXPIRED |
| | `test_third_retest_event_expires` | リテストイベント 3 回目（間を 4 本以上空けて 3 回 `h >= L − tol`）で EXPIRED |
| | `test_touch_and_break_exclusive` | 乱数（seed 0）で作った 5,000 本の足で、`touch_bar` と `break_bar` が同時に真にならない（判定を公開関数 `classify_bar(obj, o,h,l,c, atr_k) -> tuple[bool, bool]` にして検査） |
| | `test_touch_event_grouping` | タッチ足が足 2・3・5（間 3 本以内）→ `B1_TOUCH` は足 2 の 1 件、`touch_events == 1`。足 9（4 本空き）→ 2 件目 |
| | `test_res_mirror` | 上の 2 つの台本を `2×L − 価格`（高値と安値を入れ替え）で鏡写しにした RES で、方向が逆・STOP が `2×L − 元の STOP`（許容 1e-12） |
| | `test_no_event_on_creation_or_nan_atr` | 生成の足・ATR が NaN の足でイベントなし |
| | `test_levelbook_rearm_and_drop` | `small_ctx` の M5 で `LevelBook` を 3,000 本進める: 終端になった対象が同じ足で `gen + 1` に置き換わる。`levels_asof` から消えたキーが本から消える。常に `本のキー集合 == その足の levels_asof のキー集合` |
| `test_triggers.py` | `test_find_triggers_real_smoke` | `small_ctx`、`find_triggers(ctx, "M5")`: 5 種が全部 1 件以上。`source` に REAL と PLACEBO の両方。全トリガで `atr_pips > 0`、LONG は `stop < c[k]`、SHORT は `stop > c[k]`。件数を `print` |
| | `test_dup_of_marks_not_removes` | 同じ `(source, kind, side, k)` の集まりごとに `dup_of is None` がちょうど 1 件で、それが `(FAMILY_RANK, object_id)` 最小。`t_cluster_n` が集まりの件数と一致 |
| | `test_trigger_ids_unique_and_sorted` | id が一意。並びが §3.4 の順 |
| | `test_timeout_t_is_clock_time` | M5: `timeout_t − t_close_k == 28800`。M15: `43200` |
| | `test_safe_names` | `Trigger`・`SimResult`・`ExitSpec` の全フィールド名と `KINDS`・全 `exit_id` に、lint の正規表現が当たらない |
| `test_triggers_truncation.py` | `test_triggers_truncation_invariant` | `small_real`。乱数（seed 0）10 個の `i`（`2000..3999`）: 切り詰めたデータで `find_triggers` → 全データの結果のうち `t_close_k <= m5.t_close[i]` のものと **完全に同じリスト**（`Trigger` の `==`。M5 と M15） |
| `test_exits.py` | `test_exit_list_fixed` | `[e.exit_id for e in EXITS]` が §3.5 の 19 個と同じ順。`COMPUTED` が 16、`STATIC_UNEVALUABLE` が `X_P2_2, X_P3_3, X_P6_3` |
| | `test_exits_prereg_file_matches` | `research_state/c1/prereg/exits_c1.json == exits_json()`。`PRIMARY_EXIT == "X_P10_10"` |
| `test_sim.py` | `test_sim_examples` | `sim_examples_c1.json` の 12 件（§3.8）を 1 件ずつ |
| | `test_same_bar_stop_first` | 例 4 を SHORT の鏡写しでも |
| | `test_no_entry_gap_and_week_edge` | トリガ足の終値から 20 分空いて次の足 → `NO_ENTRY`/`ENTRY_GAP`。ENTRY の足が NY 金曜 15:30 → `NO_ENTRY`/`WEEK_EDGE` |
| | `test_friday_cutoff_exit` | NY 金曜 14:00 に入り、損切りにも利確にも届かない足が続く → 始値時刻が NY 16:55 の足の始値で `WEEKEND`/`FRIDAY` |
| | `test_gap_forced_exit_and_no_data` | 途中で 40 分の空白 → その前の足の終値で `WEEKEND`/`GAP`。データの最後まで決着しない → `NO_DATA`、`r is None` |
| | `test_unevaluable_independent_of_cost` | 同じトリガ・出口で `zero`/`x1`/`x2` の 3 つとも `UNEVALUABLE` かどうかが一致 |
| | `test_cost_monotone` | `small_ctx` の本物のトリガ 300 件 × `X_P10_10`: `r(zero) >= r(x1) >= r(x2)` が、3 つとも同じ足で同じ種類の決済になった件について成り立つ。全件の平均でも `zero >= x1 >= x2` |
| | `test_sim_fast_equals_reference` | `small_ctx` のトリガから 2,000 件 ×（`X_RR1`, `X_P10_10`, `X_A10_10_T12`）で `simulate == simulate_reference`（dataclass の `==`） |
| | `test_mark_overlap` | 手作り 3 件（entry_t/exit_t = 100/200、150/250、200/300）→ overlap は `[False, True, False]`。`dup_of` 付きと `NO_ENTRY` は常に False |
| | `test_mfe_mae` | 例 1 で `mfe_pips == 10.2`（高値 1.10110 − entry 1.10008）、`mae_pips == 1.8` |
| `test_baseline.py` | `test_bar_outcome_table_matches_simulate` | `small_ctx`、乱数 200 個の `(k, 方向)` で表の値 `==` 直接 `simulate` した値 |
| | `test_candidates_respect_rules` | 候補の全部が、同じ `session_label`・同じロンドンの時・28 日以内・同じ分割・本物のトリガ足から 3 本より遠い |
| | `test_baseline_deterministic` | 同じ入力で 2 回 → `BaselineStats` が `==` |
| | `test_p_value_formula` | 手作りの表（全部の足で `r = −1`）と本物 `r = +1` → `p_real_ge == 1/201`。逆（基準が全部 +1、本物 −1）→ `1.0` |
| | `test_unmatched_counted` | 候補が無いトリガ（1 件だけ別の時間帯）→ `n_unmatched == 1`、`n_matched == n_real − 1` |
| `test_null_random_walk.py` | `test_random_walk_has_no_edge` | **腕なしの確認**。seed 0・1・2 の `make_m5(6000, seed, sigma_pips=4.0)` と `make_h1_from_m5` で `find_triggers(ctx, "M5")` → 本物の代表トリガを `X_P10_10`・`ZERO_COST` で `simulate`。3 つを合わせて `n >= 300`、`|平均 r| <= 0.15`、`|勝率 − 0.5| <= 0.08`。**通らない時は seed・しきい値を変えず、先読みを探す**（報告に実測値を書く） |
| | `test_random_walk_cost_shifts_expectancy_down` | 同じ集合で `x1` の平均 r が `zero` より小さく、差が `−0.20 〜 −0.05`（往復 0.8〜1.3 pips ÷ 10 pips） |

### 3.11 段階 3 の完了条件

```bash
python3 -m pytest tests/research -p no:warnings 2>&1 | tail -1
python3 -c "
from collections import Counter
from tests.helpers.realdata import real_m5, real_h1
from fx_monitor.structure.asof import build_store
from fx_monitor.research.context import build_context
from fx_monitor.research.triggers import find_triggers
from fx_monitor.research.exits import EXITS
from fx_monitor.research.sim import simulate
from fx_monitor.research.costs import COST_AUTO
import time
m5 = real_m5(); ctx = build_context(build_store(m5, real_h1()))
for tf in ('M5', 'M15'):
    t0 = time.time(); tr = find_triggers(ctx, tf)
    print(tf, 'triggers', len(tr), 'sec', round(time.time() - t0, 1), sorted(Counter((t.source, t.kind, t.dup_of is None) for t in tr).items()))
    rep = [t for t in tr if t.dup_of is None and t.source == 'REAL']
    for e in EXITS:
        if e.status != 'COMPUTED': print(' ', e.exit_id, '評価不能（静的）'); continue
        oc = Counter(simulate(m5, t, e, COST_AUTO, 1e-4).outcome for t in rep)
        print(' ', e.exit_id, dict(sorted(oc.items())))"
```

出力（トリガの件数、出口ごとの結果の内訳 = 評価不能の率が分かる）を報告にそのまま貼る。**この段階では勝率・期待値を計算して眺めない**（検証期間を含む全データなので。件数と評価不能の率だけ）。`find_triggers` が 1 時間足あたり 5 分以内。加えて §0.9。

### 3.12 段階 3 でやってはいけないこと

- トリガの条件・定数（`params.py`）を、件数や成績を見てから変える。件数が少ない・多いは報告に書くだけ。
- 行を消す（`dup_of`・`NO_ENTRY`・`UNEVALUABLE`・`NO_DATA` も結果として返す）。
- 同じ足の損切りと利確を「利確」にする。5 pips 未満を計算して成績に入れる。
- `simulate` の中から因子・水準を読む（シミュレータはトリガ・出口・コスト・M5 足だけで決まる）。
- 段階 2 の登録簿・因子の関数を編集する。ランダム基準の seed を選び直す。

---

## 4. 段階 4 — 分割・統計・因子表・分析・報告・CLI

**前提**: 段階 1〜3 のファイルは編集しない（例外: `pyproject.toml` の `[project.scripts]` に 2 行足す）。分析の内容は §5（事前登録した分析計画）で決まっている。**結果を見てから §5 を変えない。**

### 4.1 作るファイル

```
src/fx_monitor/research/splits.py
src/fx_monitor/research/stats.py
src/fx_monitor/research/table.py
src/fx_monitor/research/analysis.py
src/fx_monitor/research/report.py
src/fx_monitor/tools/research_build.py
src/fx_monitor/tools/research_report.py
research_state/c1/prereg/splits_c1.json            （splits.splits_json() の出力）
research_state/c1/prereg/analysis_plan_c1.json     （analysis.plan_json() の出力。§5 の機械可読版）
tests/research/test_splits.py
tests/research/test_stats.py
tests/research/test_table.py
tests/research/test_analysis.py
tests/research/test_report.py
tests/research/test_build_determinism.py
tests/tools/test_research_cli.py
```

実行して作られるもの（コミット対象は §4.8）:

```
research_state/c1/discovery/{triggers.csv.gz, outcomes.csv.gz, baseline.csv, manifest.json, summary.json}
research_state/c1/prereg/candidates_c1.json        （発見期間の報告が機械的に書く。最大 3 件）
research_state/c1/validation/{triggers.csv.gz, outcomes.csv.gz, baseline.csv, manifest.json, summary.json}
research_state/c1/validation_log.jsonl
docs/research/report_c1.md
```

### 4.2 `research/splits.py`（境界は実ファイルから計算済みの固定値）

```python
T_DISCOVERY_START: int = 1791147600     # 2026-10-04T21:00:00Z = NY 日曜 17:00（EDT）
T_VALIDATION_START: int = 1795989600    # 2026-11-29T22:00:00Z = NY 日曜 17:00（EST）
T_DATA_END: int = 1797954300 + 300      # 最後の M5 足の終値 2026-12-22T15:50:00Z
SplitName = Literal["WARMUP", "DISCOVERY", "VALIDATION"]
def split_of(t_close_k: int) -> SplitName        # < 開始 → WARMUP。< 検証開始 → DISCOVERY。それ以外 → VALIDATION
def week_id(t_utc: int) -> int                   # trading_week_start(t_utc)
def day_id(t_utc: int) -> int                    # d1_bucket(t_utc)[0]
def truncate_for_discovery(m5: BarArray, h1: BarArray) -> tuple[BarArray, BarArray]
    # t_close <= T_VALIDATION_START の足だけ（index 0 から）。発見期間の作業は検証期間の足を **読み込まない**
def splits_json() -> str
```

| 区分 | 期間（トリガ足の終値時刻で分ける） | 実測 |
|---|---|---|
| WARMUP | 〜 2026-10-04T21:00:00Z | M5 846 本（2026-09-29 23:00 〜 10-02 21:25 UTC）。指標・波・ATR の準備。成績に使わない |
| **DISCOVERY（発見）** | 2026-10-04T21:00:00Z 以上、2026-11-29T22:00:00Z 未満 | M5 11,358 本、**取引週 8 つ**（NY 日曜 10/4・10/11・10/18・10/25・11/1・11/8・11/15・11/22 始まり） |
| **VALIDATION（検証）** | 2026-11-29T22:00:00Z 以上 〜 データの最後（2026-12-22T15:50:00Z） | M5 4,744 本、取引週 3 つ（11/29・12/6・12/13 始まり）＋ 2 日（12/20 始まりの週の月・火） |

週末をまたぐ建玉は無い（金曜 16:55 NY で強制決済）ので、境界をまたぐ取引は無い。H1 由来の因子は、どちらの区分でも「その足までの H1」を使う（過去 2.8 年分の H1 は準備に使ってよい）。

### 4.3 `research/stats.py`（設計 §5.6.4。numpy と `math` だけ）

```python
def wilson_ci(wins: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]         # n == 0 → (nan, nan)
def breakeven_win_rate(avg_win_r: float, avg_loss_r: float) -> float | None
    # 実績の損益分岐勝率 = avg_loss / (avg_win + avg_loss)（avg_loss は正の数）。どちらかが 0 以下・無い → None
def profit_factor(r: Sequence[float]) -> float | None                 # 勝ちの合計 / 負けの合計の絶対値。負けが 0 → None
def max_drawdown_r(r: Sequence[float]) -> float                       # 累積 R の、それまでの最高値からの最大の下げ（正の数）
def longest_losing_streak(r: Sequence[float]) -> int                  # r <= 0（勝ちでない）が続いた最大の回数（設計 §5.6.4 の例に合わせる）
def block_bootstrap_mean_ci(values: np.ndarray, blocks: np.ndarray, *, n_boot: int = 5000, seed: int = 20261222,
                            alpha: float = 0.05) -> tuple[float, float, int]
    # ブロック（週 id または日 id）を復元抽出。統計量 = Σ値 / Σ件数（ブロックごとの合計と件数だけで計算）。
    # 返り値 = (下限, 上限, ブロック数)。ブロック数 < 2 → (nan, nan, ブロック数)
def block_bootstrap_diff(values: np.ndarray, group: np.ndarray, blocks: np.ndarray, *, n_boot: int = 5000,
                         seed: int = 20261222, alpha: float = 0.05) -> tuple[float, float, float, float, int]
    # group は 1/0。統計量 = mean(group == 1) − mean(group == 0)。両方の群を **同じブロック抽出** で再計算する。
    # どちらかの群が 0 件になった抽出は捨てる（有効な抽出が 1,000 未満なら全部 nan）。
    # p = min(1, 2 × min((1 + #{diff* <= 0}) / (m + 1), (1 + #{diff* >= 0}) / (m + 1)))（m = 有効な抽出の数。両側）
    # 返り値 = (diff, 下限, 上限, p, ブロック数)
def block_bootstrap_slope(x: np.ndarray, y: np.ndarray, blocks: np.ndarray, *, n_boot: int = 5000, seed: int = 20261222,
                          alpha: float = 0.05) -> tuple[float, float, float, float, int]
    # 最小二乗の傾き（y を x に回帰）。ブロックごとの n, Σx, Σy, Σxy, Σx² から計算。p は上と同じ両側の式
def bh_fdr(p: Sequence[float | None], q: float = 0.10) -> list[bool | None]
    # Benjamini–Hochberg。None は検定の数に数えず None を返す
@dataclass(frozen=True)
class CellStats:
    n: int; wins: int; losses: int; zeros: int
    win_rate: float | None; win_lo: float | None; win_hi: float | None         # r > 0 が勝ち。Wilson 95%
    avg_win_r: float | None; avg_loss_r: float | None; breakeven: float | None
    exp_r: float | None; exp_r_lo_w: float | None; exp_r_hi_w: float | None; n_weeks: int     # 週ブロック
    exp_r_lo_d: float | None; exp_r_hi_d: float | None; n_days: int                           # 日ブロック（参考）
    exp_pips: float | None; pf: float | None; max_dd_r: float | None; max_losing_streak: int | None
    trades_per_week: float | None; flag: Literal["OK", "REF", "INSUFFICIENT"]
def cell_stats(r: np.ndarray, pips: np.ndarray, t: np.ndarray, week: np.ndarray, day: np.ndarray, *, weeks_in_split: float) -> CellStats
    # 時刻順に並べてから計算。flag: n < MIN_CELL → "INSUFFICIENT"（表示「件数不足」。数値は None にする）、
    #   n < REF_CELL → "REF"（表示「参考」）、それ以外 "OK"
MIN_CELL: int = 30; REF_CELL: int = 100; FDR_Q: float = 0.10; N_BOOT: int = 5000; BOOT_SEED: int = 20261222
```

### 4.4 `research/table.py`（因子表。**1 行 = 1 トリガ**、結果は別の表で **1 行 = (トリガ, 出口, コスト設定)**）

```python
TRIGGER_META_COLS: tuple[str, ...] = ("id", "kind", "tf", "side", "source", "k", "t_close_k", "split", "week_id", "day_id",
                                      "dup_of", "object_id", "level_price", "stop", "atr_pips", "timeout_t")
OUTCOME_COLS: tuple[str, ...] = ("trigger_id", "exit_id", "cost_tag", "outcome", "reason", "entry_t", "entry", "stop", "target",
                                 "exit_t", "exit", "pips", "r", "risk_pips", "bars_held", "ambiguous", "mfe_pips", "mae_pips", "overlap")
@dataclass(frozen=True)
class BuildResult:
    split: str; out_dir: Path; n_triggers: int; n_outcomes: int; manifest: dict

def build_tables(m5: BarArray, h1: BarArray, split: Literal["DISCOVERY", "VALIDATION"], out_dir: Path, *,
                 events: EventCalendar = NO_CALENDAR, split_fn: Callable[[int], str] | None = None,
                 progress: bool = False) -> BuildResult
    # split_fn はテスト専用（小さいデータ用）。渡した時は手順 1 の切り詰めをせず、split_of の代わりに使う。CLI は渡さない
def write_csv_gz(path: Path, columns: Sequence[str], rows: Iterable[Sequence[object]]) -> None
def read_csv_gz(path: Path) -> tuple[list[str], list[dict[str, object]]]
def load_joined(state_dir: Path, exit_id: str, cost_tag: str = "x1") -> list[dict[str, object]]
    # triggers と outcomes を trigger_id で結んだ行（トリガの全列 ＋ 結果の列）
def fmt_value(v: object) -> str        # None → ""。bool → "1"/"0"。int → str。float → repr(round(v, 10))。str はそのまま
```

`build_tables` の手順:

```
1. split == "DISCOVERY" → (m5, h1) = truncate_for_discovery(m5, h1)。検証期間の足には触れない
2. ctx = build_context(build_store(m5, h1), events=events)
3. tf ∈ TRIGGER_TFS: trig = find_triggers(ctx, tf)。split_of(t.t_close_k) == split のものだけ残す（WARMUP は書かない）
4. triggers の行 = TRIGGER_META_COLS ＋ dict(t.attrs) の t_* ＋ compute_factors(ctx, tf, k, side)。列の順 = TRIGGER_META_COLS, factor_columns(("TRIGGER","BAR","LEVEL","GROUP"))
5. outcomes の行 = トリガごとに、COMPUTED の出口 16 個 × "x1"、SENS_EXITS × ("zero", "x2")（計 22 行）。mark_overlap を掛ける
6. baseline.csv = (tf, kind, exit_id) ごとの BaselineStats（BASELINE_EXITS × 5 種 × 2 時間足 = 20 行）＋ all_bars_stats（tf × exit_id、kind = "ALL_BARS"）
7. 書き出し: 行の並び = triggers は (tf, k, source, kind, side, id)、outcomes は (trigger_id の triggers での順, EXITS の順, cost_tag の順 x1 < zero < x2)
   gzip は gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0)、改行 "\n"、csv.writer(lineterminator="\n")
8. manifest.json = {"split", "inputs": {ファイル名: sha256}, "n_m5", "n_h1", "files": {名前: {"sha256", "bytes", "rows"}},
                    "params": params.py の全定数, "calendar_status": events.status, "exits": [...], "cost_tags": [...]}（sort_keys、時刻・ホスト名・所要時間を入れない）
```

### 4.5 `research/analysis.py`

```python
def main_rows(rows: Sequence[Mapping]) -> list[Mapping]
    # 主要統計に入れる行: dup_of が空、overlap == 0、outcome ∈ CLOSED。**これ以外の絞り込みを足さない**
def funnel(state_dir: Path, exit_id: str) -> list[dict]
    # (tf, kind, source) ごと: 全トリガ → dup_of なし → NO_ENTRY → UNEVALUABLE → NO_DATA → CLOSED → overlap を除いた数
def run_discovery(state_dir: Path) -> dict        # §5 の H1〜H8 を全部計算して summary（辞書）を返す。state_dir/discovery/summary.json に書く
def select_candidates(summary: Mapping) -> list[dict]      # §5.5 の規則で最大 3 件。理由と数値つき
def run_validation(state_dir: Path, candidates: Sequence[Mapping]) -> dict
def plan_json() -> str                            # §5 の内容（仮説、族、検定、しきい値、候補の規則、主軸の出口）
```

候補の 1 件 = `{"slot": "A"|"B"|"C", "desc_ja": str, "tf": str, "kinds": [..] | "ALL", "exit_id": "X_P10_10", "cost_tag": "x1", "filter": {"col": str, "op": ">="|"==", "value": int} | None, "discovery": {n, win_rate, breakeven, exp_r, exp_r_lo_w, exp_r_hi_w}}`。

### 4.6 `research/report.py`（日本語の報告 `docs/research/report_c1.md`）

```python
FORBIDDEN_WORDS: tuple[str, ...] = ("確認済み", "保証")
PROVISIONAL_LINE: str = "※ この節の数字はすべて暫定です（データ: yfinance の 5 分足 約 12 週、価格 約 1.2 pips 刻み、スプレッドは仮定）。"
def render_report(state_dir: Path) -> str
def write_report(state_dir: Path, out_path: Path) -> None
def yen_example(exp_r: float | None, lo: float | None, hi: float | None, *, n_trades: int = 100, account_jpy: int = 100_000,
                risk_pct: float = 0.5) -> str
    # 1R = 100,000 円 × 0.5% = 500 円。期待 = exp_r × 100 × 500 円。ぶれ幅 = lo, hi に同じ計算。
    # 例: exp_r = +0.05 → "+2,500 円"、−0.12 → "−6,000 円"。None → "計算できません（件数不足）"
```

**報告の構成（見出しと順番は固定。`## ` の見出しの直後の行は必ず `PROVISIONAL_LINE`）**:

| 節 | 中身 |
|---|---|
| `# 第 1 周の研究報告（暫定）` | 作成に使ったデータのファイル名と sha256 の先頭 12 桁、`manifest` の件数 |
| `## 0. 最初に読む所` | **固定の出だし**（下の 5 つを、この順で、必ず）: (1) `### なぜ暫定なのか`（期間 12 週・発見 8 週・検証 3 週と 2 日、価格の刻み、bid/ask なし、1 分足なし、同じ足は損切り扱い、5 pips 未満は評価不能）、(2) `### データの欠点`（`quality_summary` の実測値、欠落の数）、(3) `### 勝率だけでは増えない`（「勝率 60% でも、勝ち 5 pips・負け 10 pips なら 100 回で −100 pips」の例と、「この報告では勝率の隣に必ず損益分岐の勝率・件数・期待値を書きます」）、(4) `### 見つかったこと／見つからなかったこと`（H1〜H7 の結論を 1 行ずつ。支持・不支持・件数不足・測定不能のどれか）、(5) `### 測れなかったこと`（イベント＝カレンダーなし、5 pips 未満の出口、M1 が要る約定順、None 率 1.0 の因子、分離できなかったフィボ、長期の再現性） |
| `## 1. 件数の流れ` | `funnel` の表（行を消していないことが分かるように、全トリガから主要統計までの件数） |
| `## 2. トリガ別の成績（主軸の出口 X_P10_10）` | (tf, kind) ごと: 件数／勝率と Wilson の幅／**損益分岐の勝率**／期待値（R と pips、週ブロックの幅、日ブロックの幅）／PF／最大連敗／最大の下げ（R）／週あたりの回数／**円の例**。隣に `X_RR1`（評価できた行だけ。評価不能の率つき）と `X_P5_5`（粗い・参考）。コスト 0・1 倍・2 倍の期待値 |
| `## 3. 腕なしとの比較` | H1（ランダム基準との差、seed 間の幅、p、BH の判定）、H2（プラセボ水準のトリガとの差）、全部の足で入った時の値 |
| `## 4. 要素の価値` | H3（T3 − B1、T2 − B2、T1 − B2） |
| `## 5. 重なりの数と成績` | H4。`c_groups_tech` = 0, 1, …, 8 ごとの表（件数・勝率・損益分岐・期待値と幅）、傾きと p、`c_groups_placebo` の同じ表を隣に |
| `## 6. 因子ごとの上乗せ` | H5 の全因子（上乗せの大きい順）: 因子の日本語名／成立した件数・しなかった件数／それぞれの勝率・損益分岐・期待値／差と幅／p／BH の判定／None の率。件数不足は「件数不足」。`lv_*` はプラセボ `lvp_*` の値を隣に。H6（上位足そろい）と H7（イベント）は別の小さい表 |
| `## 7. 探索の表（p 値なし）` | H8。セッション別、時間帯別（UTC の時）、ボラ区分別、水準の family 別、出口の一覧（評価不能の率つき）、方向別。冒頭に「この節は p 値を付けない探索です。比較の数は N 個あり、偶然に良く見える行が混ざります」 |
| `## 8. 検証に進める候補（最大 3）` | `candidates_c1.json` の内容と選んだ理由。無ければ「候補なし」 |
| `## 9. 検証の結果` | 検証を実行していなければ「未実施」。実行済みなら候補ごとの検証期間の表と判定、`validation_log.jsonl` の実行回数と理由（2 回以上なら冒頭に太字で警告） |
| `## 10. 次に何が要るか` | 固定文: 長い期間の M5/M1（bid/ask つき）、出典つきのイベント表、owner の口座の実測スプレッド。「この報告だけで規則を決めません」 |

**書き方の決まり**: 表で `勝率` の列がある時は、同じ表に必ず `損益分岐`・`件数`・`期待値(R)` の列がある。件数が `MIN_CELL` 未満の行は数字を出さず「件数不足」。`REF_CELL` 未満は行末に「参考」。数字は小数 3 桁（pips は 2 桁、率は % で 1 桁）。禁止語（`FORBIDDEN_WORDS`）を書かない（「利益を約束するものではありません」「まだ確かめられていません」のように書く）。日時・所要時間・乱数に依る文を入れない（同じ入力なら同じ文字列）。

### 4.7 CLI（`tools/research_build.py`、`tools/research_report.py`）

```
python3 -m fx_monitor.tools.research_build --split DISCOVERY [--state research_state/c1] [--m5 data/ohlc/yf_eurusd_m5_60d_20261222.csv]
                                           [--h1 data/ohlc/yf_eurusd_h1_730d_20261222.csv] [--events owner_inputs/history_events.csv]
python3 -m fx_monitor.tools.research_build --split VALIDATION [--force-revalidate "理由"]
python3 -m fx_monitor.tools.research_report [--state research_state/c1] [--out docs/research/report_c1.md]
```

- `pyproject.toml` の `[project.scripts]` の末尾に足す 2 行（これ以外を変えない）:
  `fx-monitor-research-build = "fx_monitor.tools.research_build:main"`、`fx-monitor-research-report = "fx_monitor.tools.research_report:main"`。
- `main(argv: Sequence[str] | None = None) -> int`。成功 0、使い方の誤り・守りの違反 2。標準出力は日本語の短い進み具合と、最後に `manifest` の要約。
- **検証の守り**（`--split VALIDATION`）: (1) `prereg/candidates_c1.json` が無い → 終了コード 2（「先に発見期間の報告を作ってください」）。(2) 候補が 0 件 → 何も計算せず `validation_log.jsonl` に「候補なし」と 1 行書いて終了 0。(3) `validation_log.jsonl` に実行の記録が既にある → `--force-revalidate "理由"` が無ければ終了コード 2。あれば理由を付けて追記して実行。(4) 記録の 1 行 = `{"run": 通し番号, "reason": str, "candidates_sha256": str, "inputs": {…sha256}}`（時刻を入れない）。
- `research_report`: `discovery/` があれば `run_discovery` → `summary.json`。`candidates_c1.json` が **無い時だけ** `select_candidates` の結果を書く（既にあれば上書きしない。検証の後で候補を変えられないように）。`validation/` があれば `run_validation`。最後に `write_report`。

### 4.8 何をコミットするか

- 必ず: `src/`・`tests/` の新規ファイル、`pyproject.toml`、`research_state/c1/prereg/*.json`、`research_state/c1/{discovery,validation}/{manifest.json, summary.json, baseline.csv}`、`research_state/c1/validation_log.jsonl`、`docs/research/report_c1.md`。
- `triggers.csv.gz`・`outcomes.csv.gz` は、**1 ファイル 20 MB 以下かつ 4 つの合計 40 MB 以下** の時だけコミットする。超えたらコミットせず（`git add` しない。`.gitignore` は編集しない）、`manifest.json` の sha256 と件数で再現できることを報告に書く。

### 4.9 テスト（段階 4）

| ファイル | テスト | 内容 |
|---|---|---|
| `test_splits.py` | `test_boundaries_are_ny_sunday_17` | `local_dt(T_DISCOVERY_START, NY)` と `local_dt(T_VALIDATION_START, NY)` が日曜 17:00。値が `1791147600`・`1795989600` |
| | `test_split_counts_real` | 実 M5 の `t_close` で WARMUP 846、DISCOVERY 11,358、VALIDATION 4,744 本。DISCOVERY の `week_id` が 8 種、VALIDATION が 4 種 |
| | `test_truncate_for_discovery_reads_no_validation_bar` | 切った後の M5 の最後の `t_close <= T_VALIDATION_START`、本数 846 + 11,358 |
| | `test_splits_prereg_file_matches` | `prereg/splits_c1.json == splits_json()` |
| `test_stats.py` | `test_wilson` | `wilson_ci(60, 100)` ≈ `(0.502, 0.691)`（許容 0.001）。`wilson_ci(0, 0)` は NaN |
| | `test_breakeven` | `breakeven_win_rate(1.0, 1.0) == 0.5`、`(2.0, 1.0) == 1/3`、`(0.5, 1.0) == 2/3`、`(0.9, 1.05)` ≈ `0.5385`（許容 1e-4） |
| | `test_drawdown_streak_pf` | `max_drawdown_r([1,-1,-1,1,-1]) == 2.0`、`longest_losing_streak([1,-1,-1,0,1]) == 3`（0 は勝ちでないので続きに数える）、`longest_losing_streak([-1,1,-1,-1]) == 2`、`profit_factor([2,-1,1,-1]) == 1.5`、負けなし → None |
| | `test_bh_fdr` | `bh_fdr([0.001, 0.04, 0.5], 0.10) == [True, True, False]`、`bh_fdr([0.04, None, 0.9], 0.10) == [True, None, False]`、`bh_fdr([0.06, 0.07], 0.10) == [True, True]`、`bh_fdr([0.2, 0.3], 0.10) == [False, False]` |
| | `test_bootstrap_constant` | 全部 0.3 の値・8 ブロック → `(0.3, 0.3, 8)`（許容 1e-12）。1 ブロック → NaN |
| | `test_bootstrap_ci_contains_mean_and_deterministic` | seed 0 の正規乱数 800 個（平均 0.1、8 ブロック）: 下限 < 標本平均 < 上限。同じ引数で 2 回 → 同じ値 |
| | `test_bootstrap_diff_known` | 群 1 が全部 +1、群 0 が全部 −1（各ブロックに両方ある）→ `diff == 2.0`、幅 `(2.0, 2.0)`、`p == 2/(5000 + 1)`。同じ分布の 2 群（seed 0、各 2,000 個、20 ブロック）→ `p > 0.05` |
| | `test_bootstrap_slope_known` | `y = 0.1×x`（ノイズなし、x は 0〜5）→ 傾き 0.1、幅 `(0.1, 0.1)`（許容 1e-9） |
| | `test_cell_stats_flags_and_values` | `r = [1,-1,1,1,-1]` を 30 回くり返し（n = 150）: `win_rate == 0.6`、`breakeven == 0.5`、`exp_r == 0.2`、`flag == "OK"`。n = 50 → `"REF"`。n = 29 → `"INSUFFICIENT"` で数値が None |
| `test_table.py` | `test_fmt_value` | `None → ""`、`True → "1"`、`0.1 + 0.2 → "0.3"`、`1.10008 → "1.10008"`、`3 → "3"` |
| | `test_csv_gz_roundtrip_and_deterministic_bytes` | 同じ行を 2 回書く → バイト列が同じ。読み戻すと列と件数が同じ、空欄は None |
| | `test_build_small` | `small_real` を `tmp_path` に DISCOVERY で作る（`small_real` は全部が発見期間より前〜発見期間の頭なので、テスト用に `split_of` を差し替える引数 `split_fn` を `build_tables` に持たせ、`lambda t: "DISCOVERY"` を渡す）: `triggers` の列が `TRIGGER_META_COLS + factor_columns(...)` と同じ順。`outcomes` の行数 = `triggers の行数 × 22`。`id` が一意 |
| | `test_rows_never_dropped` | 上の出力で、`find_triggers` が返した（その split の）トリガが全部 `triggers` に在る（`dup_of` つきも）。`outcomes` に `NO_ENTRY`・`UNEVALUABLE` の行が在る |
| | `test_unknown_stays_empty` | `f_ev_clear60` の列が全部空欄（0 でない）。`x_calendar_status` が全部 `UNKNOWN` |
| `test_analysis.py` | `test_main_rows_filter` | 手作り 6 行（dup つき、overlap、NO_ENTRY、UNEVALUABLE、TARGET、STOP）→ 残るのは最後の 2 行 |
| | `test_funnel_adds_up` | `全トリガ == dup つき + NO_ENTRY + UNEVALUABLE + NO_DATA + overlap + 主要統計` が (tf, kind, source) ごとに成り立つ |
| | `test_factor_lift_synthetic` | 手作りの 400 行（20 日 × 20 行。因子 A が 1 の行は `r = +1` が 70%、0 の行は 50%（seed 0）、因子 B は成績と無関係）→ A の上乗せ > 0、p < 0.05、B は BH で不支持 |
| | `test_insufficient_cells_not_tested` | 成立が 10 行しかない因子 → 結果が「件数不足」、p は None、BH の検定数に入らない |
| | `test_select_candidates_rules` | 手作りの `summary` 3 通り: (i) 何も基準を満たさない → `[]`。(ii) `c_groups_tech >= 3` だけ満たす → スロット A の 1 件で `filter == {"col": "c_groups_tech", "op": ">=", "value": 3}`。(iii) 全部満たす → 3 件、順番 A・B・C |
| | `test_plan_prereg_file_matches` | `prereg/analysis_plan_c1.json == plan_json()` |
| `test_report.py` | `test_report_mandatory_blocks` | 手作りの小さい `state_dir`（`test_build_small` と同じ作り方 → `run_discovery`）から `render_report`: 見出し `## 0. 最初に読む所` と 5 つの `###`（§4.6 の文字列そのまま）が、この順で在る。`## 1.`〜`## 10.` が全部在る |
| | `test_report_never_says_forbidden_words` | 報告の文字列に `確認済み`・`保証` が無い |
| | `test_every_section_says_provisional` | `## ` で始まる行の次の行が全部 `PROVISIONAL_LINE` |
| | `test_win_rate_never_alone` | Markdown の表の見出し行に `勝率` があれば、同じ行に `損益分岐`・`件数`・`期待値` が在る（全部の表） |
| | `test_yen_example` | `yen_example(0.05, -0.02, 0.12)` に `+2,500 円`・`−1,000 円`・`+6,000 円` が含まれる。`yen_example(None, None, None)` に `件数不足` |
| | `test_insufficient_shown_as_text` | 件数 29 のセルが「件数不足」と表示され、勝率の数字が出ない |
| | `test_report_deterministic` | 同じ `state_dir` で 2 回 → 同じ文字列 |
| | `test_validation_section_states_not_run` | `validation/` が無い時、`## 9.` に「未実施」 |
| `test_build_determinism.py` | `test_two_builds_identical_hashes` | `small_real` を別々の `tmp_path` に 2 回作る → `triggers.csv.gz`・`outcomes.csv.gz`・`baseline.csv`・`manifest.json` の sha256 が全部同じ。続けて報告も 2 回 → 同じ |
| | `test_manifest_has_no_wall_clock` | `manifest.json` のキーに時刻・所要時間・ホスト名・絶対パスが無い |
| `tests/tools/test_research_cli.py` | `test_validation_requires_candidates` | 候補ファイルなしで `main(["--split", "VALIDATION", "--state", tmp])` → 2 |
| | `test_validation_runs_once` | 小さいデータ（`--m5`/`--h1` に `tmp_path` へ書いた小さい CSV）で候補 1 件 → 1 回目 0、2 回目 2、`--force-revalidate "テスト"` つき 0 で、記録が 2 行・2 行目に理由 |
| | `test_report_does_not_overwrite_candidates` | 候補ファイルを置いてから `research_report` → 中身が変わらない |
| | `test_cli_help_exits_zero` | 両方の `--help` |

### 4.10 段階 4 の完了条件（この順に実行。**検証は最後に 1 回だけ**）

```bash
python3 -m pytest tests/research tests/tools/test_research_cli.py -p no:warnings 2>&1 | tail -1      # 先にテストを全部通す
python3 -m fx_monitor.tools.research_build --split DISCOVERY                                          # 発見期間だけ（20 分以内）
sha256sum research_state/c1/discovery/*
python3 -m fx_monitor.tools.research_build --split DISCOVERY --state "$(mktemp -d)/c1"                # 2 回目（別の場所）→ sha256 が同じこと
python3 -m fx_monitor.tools.research_report                                                           # 発見期間の報告と候補（最大 3）
cat research_state/c1/prereg/candidates_c1.json
git add research_state/c1/prereg/candidates_c1.json && git commit -m "…"                               # 候補を検証より前にコミット（履歴で順番が分かるように）
python3 -m fx_monitor.tools.research_build --split VALIDATION                                         # 1 回だけ
python3 -m fx_monitor.tools.research_report
cat research_state/c1/validation_log.jsonl
! grep -n -E "確認済み|保証" docs/research/report_c1.md
head -60 docs/research/report_c1.md
ls -l research_state/c1/discovery research_state/c1/validation
```

2 回目の作成先に `mktemp -d` を使うのは比較のためだけで、成果物ではない（コミットしない）。報告には各コマンドの実際の出力（末尾）を貼り、検証を何回実行したかを書く。加えて §0.9（`git status --short` に出る既存ファイルの変更は `pyproject.toml` だけ）。

### 4.11 段階 4 でやってはいけないこと

- 発見期間の作業（開発・デバッグ・報告の調整）で検証期間の表を作る・見る。`--force-revalidate` を理由なしに使う。
- 検証の結果を見てから、候補・因子の定義・投票列・出口・`MIN_CELL`・検定の族を変える。
- 勝率だけの表を作る。件数不足のセルに数字を出す。「探索」の表に p 値や「有意」を書く。
- 報告に「確認済み」「保証」「必ず勝てる」の類を書く。結果が悪い・何も見つからない時に、言い換えて良く見せる（「見つからなかった」と書く）。
- 主要統計の絞り込み（`main_rows`）に条件を足す。行を表から消す。
- 表の CSV を pandas で読む。出力に時刻を入れる。

---

## 5. 事前登録した分析計画（第 1 周。`research_state/c1/prereg/analysis_plan_c1.json` と同じ内容）

### 5.1 共通

- **データ**: §4.2 の DISCOVERY だけで H1〜H8 を計算する。VALIDATION は §5.5 の候補（最大 3 件）にだけ、1 回だけ使う。
- **主軸**: 出口 `X_P10_10`（損切り 10 pips・利確 10 pips）、コスト `x1`（仮定のスプレッド。§2.7）、統計量は **コスト後の期待値（R）** [C1-10]。固定幅なので全行が評価でき、損益分岐の勝率は `10.5 / 20.5 = 51.2%`（損切り時の滑り 0.5 pips 込み）に、スプレッドと入場の滑り（0.8〜1.2 pips）が乗る。実績の損益分岐（平均の勝ち・負けから）を毎回となりに書く。
- **対象の行**: `main_rows`（代表のトリガ・重なりなし・損益が確定）。本物の水準のトリガ（`source == REAL`）。
- **ぶれ幅**: 期待値は週ブロックのブートストラップ（発見期間は 8 ブロックしかないので、幅は粗い。そのことを報告に書く）と、日ブロック（約 40 ブロック）を両方出す。**検定（p 値）は日ブロック**で行う [C1-17]（週の入れ替え検定は最小の p が 1/8 で、検定として働かないため）。`n_boot = 5000`、seed `20261222`。
- **多重性**: 族ごとに Benjamini–Hochberg、`q = 0.10`。「支持」と書くのは BH を通り、**かつ** 比べる両方の群が `REF_CELL = 100` 件以上の時だけ。
- **件数**: `MIN_CELL = 30` 未満は「件数不足」（数字を出さない・検定しない）。100 未満は「参考」。
- **言葉**: 発見期間で BH を通ったものは「発見期間では支持」。規則として使える、とは書かない。

### 5.2 仮説

| ID | 問い | 統計量と検定 | 族の大きさ |
|---|---|---|---|
| **H1** | トリガは、同じ時間帯・同じ方向にでたらめに入るより良いか | (種類, 時間足) ごとに 本物 − ランダム基準（200 seed）の期待値（R）の差。片側 `p_real_ge` | 5 種 × 2 時間足 = 10 |
| **H2** | 本物の水準のトリガは、プラセボ水準（ずらした偽の水準）のトリガより良いか | (種類, 時間足) ごとに REAL − PLACEBO の期待値の差。日ブロックの両側 p | 10 |
| **H3** | 確認足・続きの足・リテストに価値はあるか | 時間足ごとに `T3_REJECTION − B1_TOUCH`、`T2_BREAK_CONFIRM − B2_BREAK`、`T1_BREAK_RETEST − B2_BREAK` の期待値の差。日ブロックの両側 p | 3 × 2 = 6 |
| **H4** | 根拠の重なり（成立したグループの数）が増えると成績は上がるか | 時間足ごとに、`r` を `c_groups_tech`（0〜8）に回帰した傾き。日ブロックの両側 p。参考に `c_groups_placebo` の傾きを隣に（検定しない） | 2 |
| **H5** | どの因子が成立している時に成績が上がるか | 登録簿の `test = True` の列（`f_htf_ma_all` と `f_ev_*` を除く）× 2 時間足。5 種のトリガを合わせた行で、成立（1）− 不成立（0）の期待値の差。日ブロックの両側 p。None の行はどちらにも入れない（None の率を表示） | 列の数 × 2（件数不足を除いた実数を報告に印字） |
| **H6** | 上位足（H1・H4・D1）の向きがそろっている方向の取引は良いか | 時間足ごとに `f_htf_ma_all` の 1 − 0 の差。日ブロックの両側 p | 2 |
| **H7** | 重要イベントから離れている時は良いか | 時間足ごとに `f_ev_clear60` の 1 − 0 の差 | 2（**出典つきのイベント表が無ければ「測定不能」**。現状は無い） |
| **H8** | 探索（p 値なし）: セッション、時間帯、ボラ区分、水準の family、方向、出口の一覧、`t_*` の属性 | 表だけ。比較の数を冒頭に書く | — |

### 5.3 報告に必ず並べる比較

本物とプラセボ（`lv_*` と `lvp_*`、`c_groups_tech` と `c_groups_placebo`）、トリガとランダム基準、コスト 0・1 倍・2 倍、主軸の出口と `X_RR1`・`X_P5_5`。

### 5.4 測れないと分かっているもの（報告の「測れなかったこと」に必ず書く）

5 pips 未満の損切り・利確（`X_P2_2`・`X_P3_3`・`X_P6_3`、M5 の ATR 系・トリガ STOP 系の大半）／同じ足の中の順番（損切り扱い）／イベントの因子と H7（カレンダーなし）／D1 の EMA200／スプレッドの実測／12 週より長い期間での再現。

### 5.5 検証に進める候補の選び方（機械的。最大 3 件。人が選ばない）

発見期間の `summary` から、主軸の出口・`x1`・`main_rows`・本物のトリガで:

- **スロット A（重なり）**: 時間足ごとに、`g ∈ {2, 3, 4, 5}` の小さい方から「`c_groups_tech >= g` の行が 100 件以上、かつ期待値（R）の週ブロック 95% 幅の下限 > 0」を満たす最初の `g`。両方の時間足で在れば下限が大きい方。
- **スロット B（因子）**: H5 で BH を通り、両方の群が 100 件以上の因子のうち、差の 95% 幅の下限が最大のもの 1 つ（その因子 = 1 の行。成立した行が 100 件以上で、期待値の下限 > 0 の時だけ）。
- **スロット C（トリガ）**: (種類, 時間足) の 10 個のうち、100 件以上で、期待値の週ブロック 95% 幅の下限が最大かつ > 0 のもの。
- 満たすものが無いスロットは空。**3 つとも空なら「候補なし」で、検証は行わない**（それも結果として報告する）。

**検証での判定（事前に固定）**: 候補ごとに検証期間の同じ条件の行で — 30 件未満 →「件数不足」／期待値の日ブロック 95% 幅の下限 > 0 →「検証期間でも正」／期待値 > 0 だが幅が 0 をまたぐ →「向きは同じ・未確定」／期待値 <= 0 →「再現せず」。検証は 3 週と 2 日しかないので、「検証期間でも正」でも昇格（実運用の規則にする）はしない。次の周でより長いデータで確かめる。

---

## 付録 A. この計画が設計・追補から変えた所

全部を `docs/DECISIONS.md` の C1-01〜C1-29 に、理由つきで記録しています。この文書の **[C1-xx]** はその番号です。
本文に番号を書いていない決定の場所: 因子表の保存形式 [C1-14] = §4.4・§4.8、期間の分割 [C1-16] = §4.2、件数の決まり [C1-18] = §4.3・§5.1、候補の選び方 [C1-19] = §5.5、因子の列の形と登録簿 [C1-23] = §2.2、owner の線の因子 [C1-25] = §2.7、検証の守り [C1-27] = §4.7、報告の書き方 [C1-28] = §4.6。

## 付録 B. 実装者への渡し方

1 段階 = 1 人の実装者 = 1 コミット（段階 4 は候補のコミットを含めて 2〜3）。実装者に渡すのは「§0 全部」＋「その段階の節」＋（段階 4 は §5）。前の段階のコードは読んでよいが編集しない。前の段階の不具合を見つけたら、作業を止めて報告に「段階 n の `関数名` が計画の §x.y と違う: …」と書く。
