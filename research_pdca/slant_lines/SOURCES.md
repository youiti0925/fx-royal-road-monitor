# Sources (観測専用 / READY通知不可 / 売買未使用)

## Quotes used
- CORE K17 (threshold, owner): "A slanted trendline follows the owner rule: it starts at the lowest low (or highest high) of the period, its two end points are at least 20 candles apart, and it has at least 2 touches not counting the two end points." quote: 最小値がろうそくの本数20以上離れていてタッチ数が2回(期間の最初と最後は無視それは絶対タッチしてるから)だったらどうだろ / 最小値っていったのは例えで最大値でもいい
- CORE K21 (show_owner): 間違った線もありそう — "whether a body crossing rejects a line was never decided: the owner must decide from sample charts."
- CORE K22 (must, owner): 4. ライン分析を行う / トレンドライン / ネックライン / 斜めの線引ければどこがレンジでどこがサポートかもわかるのに / **水平線と同等以上に重要**
- CORE K25 (forbid): 最終的に収束して爆発するけど、それがどっちに行くか判断不能 / 負けてたけど、この状態を買うなんてありえないだって売り圧力強くなってきてるから
- CORE K26 (show_owner): 少なくともどっちかのラインブレイクしたらどっちが強いか判断できるから
- CORE K28 (threshold): ネックラインを実体クローズで抜けたか + ビルドアップ前提があるか + 次足の方向継続(フェイク除外)。実体抜けの幅は ATR×0.3 以上を目安。
- CORE K38 (must): 5. セットアップを探す / 三尊 / 上昇フラッグ / ウェッジ / 第2波エントリー / 形を暗記でなく『今のトレンドがどちらか』を前提にパターン評価。
- docs/doctrine_v7.md line 280: 押し安値・戻り高値を3点以上連結する斜めライン。最新タッチからの経過時間が短いほど有効。**水平線と同等以上に重要**
- Owner M210: 割れた線って次のトレンド変換するタイミングの証明だよね？ / M211: よくある流れで、少し戻ってきて、触れるけど、すぐ下がるなら下に行くっていう根拠にも使えるからね
- Owner M212-M213: 斜めでも実際あるだろ？ 三角ってそうだったよね / 三角は1番チャンスな気がするけどけね 収縮して、どっちかに爆発するからね …
- Owner M216: 三角はどっち行くかわからないだろ？ でもどっちにか行くだろ？
- masterclass_roadmap/READING.md slide 7 (AI transcription, not in repo): 上昇は安値を結ぶ斜めの支持線、下降は高値を結ぶ斜めの抵抗線

## Read
CORE.csv rows found by search (K13-K38 slant/line rows); owner_decisions.md lines 140-185; owner_messages.txt M037, M039, M208-M219; doctrine_v7.md grep hits; watch_lines README, lines.py, pics.py, tables.py.
## Not read
Owner images, the original slides (only grep hits of READING.md), the Drive design report (grep hits only), the full 10-step text (CORE quotes only), LEDGER except grep hits.
