# 旧アプリとの突き合わせ (暫定)

生成: `python3 scripts/crosscheck_legacy.py`。データは yfinance の 1 時間足 (bid/ask なし)。
コストは 0、T は終値約定の数字なので、この結果を旧アプリが勝てる／勝てないの根拠にしない。

- 使った足: 11544 本 (2024-03-06T00:00:00+00:00 〜 2026-01-16T22:00:00+00:00、始値の時刻)。発見期間の終わりまで (前の暖機を含む)。VALIDATION・LOCKBOX は使わない。
- T の約定の前提 (T の申告): bid_ask_mode=not_modelled、engine_version=backtest_engine.run_engine_backtest、execution_mode=synthetic_backtest、fill_model=close_price、slippage_mode=not_modelled、spread_mode=not_modelled、synthetic_execution=True

## 違いの一覧

1. 約定: T はシグナルの足の終値、こちらは次の足の始値 (T `backtest_engine.py:201-215` の `fill_model: close_price`)。
2. コスト: T は 0 (スプレッド・滑りなし、と T 自身が申告)。こちらはこの突き合わせでは 0 に合わせ、研究では仮定のコストを入れる。
3. ATR: T は `ewm(alpha=1/14, adjust=False, min_periods=14)` (T `risk.py:22-25`)、こちらは窓 (週末) の足を除いた Wilder の ATR。損切り・利確の幅が少し違う。
4. 損切りと利確が同じ足: どちらも損切りを優先 (T `backtest_engine.py:786-795`)。同じ。
5. 窓: T は窓を飛び越えても損切りの価格で決済、こちらは足の始値 (不利な方) で決済。
6. 期限: T は 48 本目の終値、こちらは `TIMEOUT` (48 本)。週末: こちらは金曜に強制決済・週の端では入らない。T は持ち越す。
7. T は同時に 1 つしか持たない。こちらは全部の行を残し、重なりに印を付ける。
8. T の最終判断には、型・上位足・リスク関門・(偽の) LLM の助言の鎖が入る。こちらの `LEGACY_VOTE` は 4 指標の多数決だけ。
9. T のシグナルは「状態」(BUY が続く足は全部 BUY)、こちらのトリガは「立ち上がり」(変わった足だけ)。
10. 期間: 発見期間まで。T の数字は T の資金・複利の計算を含むので、損益率ではなく pips で比べる。

## (A) シグナル (足ごと、足 50 以降)

| 項目 | 値 |
|---|---|
| 比べた足 | 11494 |
| T の記録が無い足 | 0 |
| 一致 | 11494 |
| 不一致 | 0 |
| T の `final_action` が `technical_only_action` と違う足 | 26 |

シグナルの一致率: 100.00%

不一致はありません。

## (B) 取引 (T の取引ごと)

こちらは T の ENTRY の足にトリガを置き、`X_HA20_30`・コスト 0 で計算した。`SAME` は理由が同じで損益の差が 2.0 pips 以内。

| 分類 | 件数 |
|---|---|
| SAME | 49 |
| ENTRY_PRICE | 1 |
| EXIT_REASON | 3 |
| NO_ENTRY_HERE | 0 |
| WEEKEND_HERE | 13 |
| 合計 | 66 |

両方に損益がある 66 件の合計: T -259.3 pips、こちら -403.5 pips。

| ENTRY の足 (始値, UTC) | 向き | T の理由 | T pips | こちらの結果 | こちら pips | 差 | 分類 |
|---|---|---|---|---|---|---|---|
| 2024-03-14T13:00:00+00:00 | BUY | stop | -16.3 | STOP | -16.3 | -0.0 | SAME |
| 2024-03-14T14:00:00+00:00 | BUY | stop | -17.6 | STOP | -17.6 | -0.0 | SAME |
| 2024-03-20T18:00:00+00:00 | SELL | stop | -20.0 | STOP | -20.0 | +0.0 | SAME |
| 2024-04-04T07:00:00+00:00 | SELL | stop | -15.1 | STOP | -15.1 | +0.0 | SAME |
| 2024-04-04T14:00:00+00:00 | SELL | take_profit | +26.7 | TARGET | +26.7 | -0.0 | SAME |
| 2024-04-11T14:00:00+00:00 | BUY | stop | -28.1 | STOP | -28.1 | +0.0 | SAME |
| 2024-04-15T14:00:00+00:00 | BUY | stop | -23.6 | STOP | -23.6 | +0.0 | SAME |
| 2024-04-19T01:00:00+00:00 | BUY | take_profit | +29.3 | TARGET | +29.3 | -0.0 | SAME |
| 2024-04-26T14:00:00+00:00 | BUY | take_profit | +38.0 | WEEKEND (FRIDAY) | +13.7 | -24.3 | WEEKEND_HERE |
| 2024-04-30T12:00:00+00:00 | BUY | stop | -24.1 | STOP | -24.0 | +0.0 | SAME |
| 2024-05-01T18:00:00+00:00 | SELL | take_profit | +36.0 | TARGET | +36.0 | -0.0 | SAME |
| 2024-05-24T12:00:00+00:00 | SELL | stop | -16.4 | WEEKEND (FRIDAY) | +3.5 | +19.9 | WEEKEND_HERE |
| 2024-06-07T14:00:00+00:00 | BUY | stop | -25.4 | WEEKEND (FRIDAY) | -11.7 | +13.7 | WEEKEND_HERE |
| 2024-06-10T12:00:00+00:00 | BUY | take_profit | +35.3 | TARGET | +33.6 | -1.7 | SAME |
| 2024-06-12T12:00:00+00:00 | SELL | take_profit | +35.1 | STOP | -23.4 | -58.4 | EXIT_REASON |
| 2024-06-13T16:00:00+00:00 | BUY | stop | -28.0 | STOP | -28.0 | +0.0 | SAME |
| 2024-06-20T08:00:00+00:00 | BUY | stop | -12.3 | STOP | -12.3 | +0.0 | SAME |
| 2024-06-24T10:00:00+00:00 | SELL | take_profit | +26.2 | STOP | -17.5 | -43.7 | EXIT_REASON |
| 2024-07-05T00:00:00+00:00 | SELL | stop | -10.8 | STOP | -10.8 | +0.0 | SAME |
| 2024-07-18T19:00:00+00:00 | BUY | stop | -16.4 | STOP | -16.4 | +0.0 | SAME |
| 2024-07-29T08:00:00+00:00 | BUY | stop | -15.7 | STOP | -15.7 | +0.0 | SAME |
| 2024-08-02T12:00:00+00:00 | SELL | stop | -28.5 | STOP | -28.5 | +0.0 | SAME |
| 2024-08-05T07:00:00+00:00 | SELL | stop | -32.1 | STOP | -32.1 | +0.0 | SAME |
| 2024-08-08T13:00:00+00:00 | BUY | take_profit | +34.8 | TARGET | +34.8 | -0.0 | SAME |
| 2024-08-14T07:00:00+00:00 | SELL | stop | -16.0 | STOP | -16.0 | +0.0 | SAME |
| 2024-08-23T14:00:00+00:00 | SELL | max_holding | +17.5 | WEEKEND (FRIDAY) | -16.3 | -33.7 | WEEKEND_HERE |
| 2024-09-03T00:00:00+00:00 | BUY | stop | -13.9 | STOP | -13.8 | +0.1 | SAME |
| 2024-09-16T03:00:00+00:00 | SELL | stop | -16.2 | STOP | -15.2 | +1.0 | SAME |
| 2024-09-23T07:00:00+00:00 | BUY | take_profit | +36.6 | TARGET | +36.6 | -0.0 | SAME |
| 2024-09-25T19:00:00+00:00 | BUY | take_profit | +37.1 | TARGET | +37.1 | -0.0 | SAME |
| 2024-10-10T08:00:00+00:00 | BUY | stop | -14.0 | STOP | -14.0 | +0.0 | SAME |
| 2024-10-21T15:00:00+00:00 | BUY | stop | -17.3 | STOP | -17.3 | +0.0 | SAME |
| 2024-10-25T12:00:00+00:00 | SELL | take_profit | +24.0 | TARGET | +24.0 | -0.0 | SAME |
| 2024-11-04T00:00:00+00:00 | SELL | stop | -24.4 | STOP | -20.2 | +4.2 | ENTRY_PRICE |
| 2024-11-06T01:00:00+00:00 | BUY | stop | -35.5 | STOP | -35.4 | +0.1 | SAME |
| 2024-11-06T02:00:00+00:00 | BUY | stop | -43.3 | STOP | -43.2 | +0.1 | SAME |
| 2024-11-06T03:00:00+00:00 | BUY | stop | -47.6 | STOP | -47.5 | +0.1 | SAME |
| 2024-11-08T16:00:00+00:00 | BUY | stop | -33.3 | WEEKEND (FRIDAY) | +10.3 | +43.6 | WEEKEND_HERE |
| 2024-11-12T03:00:00+00:00 | BUY | stop | -21.6 | STOP | -21.5 | +0.0 | SAME |
| 2024-11-12T10:00:00+00:00 | BUY | stop | -22.2 | STOP | -22.1 | +0.0 | SAME |
| 2025-01-07T07:00:00+00:00 | SELL | take_profit | +44.4 | TARGET | +44.3 | -0.1 | SAME |
| 2025-01-16T15:00:00+00:00 | SELL | stop | -28.5 | WEEKEND (FRIDAY) | +30.7 | +59.2 | WEEKEND_HERE |
| 2025-02-11T16:00:00+00:00 | SELL | stop | -19.4 | STOP | -19.4 | +0.1 | SAME |
| 2025-02-28T18:00:00+00:00 | BUY | take_profit | +40.3 | WEEKEND (FRIDAY) | +15.1 | -25.3 | WEEKEND_HERE |
| 2025-03-03T12:00:00+00:00 | SELL | stop | -28.3 | STOP | -26.8 | +1.5 | SAME |
| 2025-03-06T01:00:00+00:00 | SELL | stop | -40.3 | STOP | -40.3 | +0.0 | SAME |
| 2025-05-13T18:00:00+00:00 | SELL | stop | -32.6 | STOP | -32.5 | +0.1 | SAME |
| 2025-05-19T08:00:00+00:00 | SELL | stop | -33.6 | STOP | -33.1 | +0.5 | SAME |
| 2025-05-27T07:00:00+00:00 | BUY | stop | -27.2 | STOP | -27.1 | +0.1 | SAME |
| 2025-05-29T15:00:00+00:00 | SELL | stop | -40.6 | WEEKEND (FRIDAY) | +23.2 | +63.9 | WEEKEND_HERE |
| 2025-06-06T14:00:00+00:00 | BUY | take_profit | +47.7 | WEEKEND (FRIDAY) | +3.9 | -43.8 | WEEKEND_HERE |
| 2025-06-12T23:00:00+00:00 | SELL | take_profit | +49.2 | TARGET | +49.2 | -0.0 | SAME |
| 2025-06-23T18:00:00+00:00 | SELL | stop | -40.4 | STOP | -39.8 | +0.6 | SAME |
| 2025-07-03T12:00:00+00:00 | BUY | take_profit | +46.9 | TARGET | +46.9 | -0.0 | SAME |
| 2025-07-10T14:00:00+00:00 | BUY | max_holding | -6.8 | WEEKEND (FRIDAY) | +8.2 | +15.0 | WEEKEND_HERE |
| 2025-07-29T06:00:00+00:00 | BUY | take_profit | +45.9 | TARGET | +45.6 | -0.3 | SAME |
| 2025-07-29T12:00:00+00:00 | BUY | stop | -34.5 | STOP | -34.3 | +0.1 | SAME |
| 2025-08-01T12:00:00+00:00 | SELL | stop | -51.4 | WEEKEND (FRIDAY) | -40.2 | +11.2 | WEEKEND_HERE |
| 2025-08-07T05:00:00+00:00 | SELL | take_profit | +35.1 | TARGET | +35.1 | -0.0 | SAME |
| 2025-08-12T16:00:00+00:00 | SELL | stop | -35.6 | STOP | -35.6 | +0.0 | SAME |
| 2025-08-15T13:00:00+00:00 | SELL | take_profit | +34.9 | WEEKEND (FRIDAY) | +1.4 | -33.6 | WEEKEND_HERE |
| 2025-08-18T16:00:00+00:00 | BUY | take_profit | +32.9 | STOP | -21.9 | -54.8 | EXIT_REASON |
| 2025-08-22T14:00:00+00:00 | SELL | take_profit | +55.6 | WEEKEND (FRIDAY) | -4.1 | -59.7 | WEEKEND_HERE |
| 2025-09-02T07:00:00+00:00 | BUY | stop | -24.8 | STOP | -24.8 | +0.0 | SAME |
| 2025-09-24T09:00:00+00:00 | BUY | stop | -21.2 | STOP | -21.2 | +0.0 | SAME |
| 2026-01-12T07:00:00+00:00 | SELL | take_profit | +31.8 | TARGET | +31.8 | -0.0 | SAME |
