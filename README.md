# fx-royal-road-monitor v2

**今の状態と、何をしているか: [docs/HANDOFF.md](docs/HANDOFF.md)**(この README の下の説明は 2026-12-23 の物で古い)

5分FX チャートに対する **王道判定** の観測専用システム。

- **AI** が王道14手順に沿って分析・画面設計を行う
- **コード** は数値事実の提供と事後検証のみ
- **過去データ** が教師 (RAG コーパス、自動 outcome ラベル)
- **コスト** 研究と観測の本体は 0 円・API キー不要 (Claude Code subscription 内で完結)。

## 安全方針 (2026-12-22 に owner が一部変更)

- 研究 (`market`／`structure`／`research`) と観測 (`live`／`corpus`／`tools`) の層は観測専用のまま。**隔離した `src/fx_monitor/execution/` に、模擬取引（過去の足の再生）、リスク管理、台帳、画面／ファイルへの通知がある。既定は dry-run で、ネットワークに触れない。**
- **本物のお金の発注経路は存在しない。** 旧アプリにも無かった。足すことは禁止 (CI が検査)。
- **デモ口座のゲートウェイはまだ作っていない** (owner の口座とトークンが要る)。外部の通知サービス、有料の API も無い。
- 2026-12-22 の変更点: 「発注・ブローカー・通知のコードは永久禁止」を owner が取り下げ、旧アプリの模擬ブローカー・リスク管理・通知を隔離フォルダに移した。
- AI 出力の `observation_only=true` / `used_for_*=false` は Pydantic と Layer 3 検証で多重強制
- `execution/` の外へのブローカー / 取引執行 / 通知コードの混入は CI grep で検知 → 失敗。`execution/` の中は「外から import されない」「本番の環境名・通信の import が無い」を CI が検査
- 詳細: `.github/workflows/safety_lint.yml`

## アーキテクチャ

```
過去 OHLC アーカイブ (yfinance, 無料)
       ↓
candidate_filter で局面候補抽出 (offline)
       ↓
Claude Code 内で AI バッチ判定 (subscription, $0)
       ↓
60本後の price action から outcome 自動ラベル
       ↓
特徴ベクトル化 → JsonlVectorStore に保存
       ↓
ライブ (5分毎手動 or 自由なタイミング):
  数値事実 pack 構築 → 類似事例検索 → AI 判定 → Layer 3 検証 → 保存
```

## ディレクトリ構成

```
src/fx_monitor/
├── live/        数値事実層 (汚染禁止). pivots, market_pack, embedding, post_validate
├── corpus/      コーパス層. schema / store / outcome
├── offline/     オフラインバッチ. ohlc_archive, candidate_filter, batch_runner
├── ai/          AI 層. decision_screen_spec_schema, prompt_builder_v2, knowledge_pack_v2.json
├── render/      レンダラー. AI が出した spec を描画 (画面の scribe)
└── tools/       Claude Code 用 CLI. slash command が叩く

.claude/commands/
├── royal-road-check.md
├── royal-road-update-outcomes.md
├── royal-road-flag-dissent.md
├── royal-road-monthly-report.md
├── royal-road-dashboard.md
└── build-corpus-from-history.md
```

## セットアップ

```bash
git clone https://github.com/youiti0925/fx-royal-road-monitor
cd fx-royal-road-monitor
python -m venv .venv && source .venv/bin/activate
pip install -e .[dev,market]      # market は yfinance を含む
pytest                             # テストが緑であることを確認
```

## 使い方 (Claude Code 内)

### 1. 過去データから辞書(コーパス)構築

```
/build-corpus-from-history --symbol EURUSD=X --start 2026-02-01 --end 2026-05-01
```

batch_size 件処理して止まる。subscription 枠が回復したら再実行で継続。
進捗は `data/progress/<symbol>_<timeframe>.json` に保存。

### 2. ライブ判定

```
/royal-road-check
```

最新OHLC を読み込み → 類似過去事例検索 → AI 判定 → 検証 → コーパス保存。

### 3. outcome 自動充填

```
/royal-road-update-outcomes
```

PENDING な判定で 60 本以上経過したものを yfinance で取得して outcome 計算。

### 4. その他

```
/royal-road-flag-dissent --id <entry_id> --note "..."   # 違和感フラグ
/royal-road-monthly-report                              # 月次自己診断
/royal-road-dashboard                                   # 静的HTML 再生成
```

## データの場所

| パス | 中身 |
|---|---|
| `data/corpus/<name>/entries.jsonl` | コーパスエントリ本体 |
| `data/corpus/<name>/vectors.npy` | 特徴ベクトル (linear cosine 検索) |
| `data/progress/*.json` | バッチ進捗ファイル |
| `data/pending_judgements/*` | `/royal-road-check` の途中状態 |
| `data/ohlc/*.parquet` | yfinance キャッシュ |
| `docs/live_dashboard/` | 静的ダッシュボード (file:// で開く) |

`data/` は `.gitignore` 管理(コミットしない)。

## 設計の要点

### コードでは無理な領域

王道 procedure の判定は決定論コードで完結しません。理由:

- **B.1 因果性**: 確認足判定に未来情報が要る
- **B.2 組み合わせ爆発**: 14手順×状態でルール量が破綻
- **B.3 過学習必然性**: パラメータ数 > 独立検証ケース数
- **B.4 非定常**: 市場レジーム変化に追従不能
- **B.5 形式仕様の不在**: 「ダウ崩れ」に唯一の定義がない
- **B.6 開いた状態空間**: 想定外イベントで未定義動作
- **B.7 タシット知識**: 熟練判断は言語化できない部分が大半

→ 手続き判断は AI、数値事実と事後検証はコード、という役割分担が現実解。

### コーパス = 学習ではなく辞書

LLM は推論時に学習しません(fine-tuning しない限り)。コーパスは **AI が毎回参照する外部辞書**。
`/royal-road-check` するたびに 1 ページ追加され、5 時間後に outcome が自動充填される。
使うほど分厚くなる構造。

## ライセンス

MIT

## 模擬取引の再生 (execution/)

過去の足を 1 本ずつ進めて、決めた規則のトリガを模擬で約定させます。**本物の発注はしません。**

```bash
python -m fx_monitor.execution.cli rules                       # 規則の一覧
python -m fx_monitor.execution.cli replay --rule PR_LEGACY_VOTE_H1 --from 2025-01-06 --to 2025-02-03 \
       [--ledger PATH] [--no-dry-run] [--balance-jpy 1000000] [--risk-pct 0.5] [--usdjpy 150] [--cost-tag x1] [--notify console|file:PATH|none]
python -m fx_monitor.execution.cli verify --ledger PATH        # 台帳の連鎖の検査
```

- 既定は dry-run（台帳はメモリだけ）。`--no-dry-run` と `--ledger` を両方付けた時だけファイルに書きます（それでも模擬）。台帳は空の（新しい）ファイルを指定します。
- 期間は `--from` 以上 `--to` 未満（UTC 0 時）。組み込みの規則で再生できるのは発見期間だけです。
- 出力の読み方: **1R** は 1 回の取引で損切りになった時の損失の大きさで、口座 1,000,000 円・リスク 0.5% なら約 5,000 円です。期待値 −0.03R は 1 回あたり約 −150 円の意味です。勝率は、必ず**損益分岐の勝率**（勝ちと負けの平均の大きさから決まる、損益がゼロになる勝率）と件数と並べて読みます。
- 終了コード: 0 正常／2 引数・期間・規則の誤り／3 研究のシミュレータとの不一致／4 台帳の連鎖が壊れている。
- **できないこと**: 本物の発注、デモ口座、実時間の動作、スワップ、証拠金の検査、EURUSD 以外。USDJPY は仮定の固定値、コストは仮定です。
- 組み込みの 3 つの規則は配管の確認用で、勝てる根拠は無い。
