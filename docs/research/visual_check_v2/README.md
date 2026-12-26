# 目で見て確認（第2版）: 新しい認識コードの「線・形」はあなたの認識と同じか

前の版は、数字の点検で「実体が突き抜けた斜め線」「天井ではない所のダブルトップ」「計算だけの水平線」が多いと分かりました。そこで認識の規則を書き直しました。**これが目で見て正しいかは、まだ誰も確認していません。** AIは図を目で判断できないので、あなたの答えだけが確認手段です。

## 図の選び方と見方

- 合図の種類ごとに、勝ち4件・負け4件を乱数（seed 20261223）で抽出し、5通貨ペアにばらけさせました。見栄えでは選んでいません。勝ち負けを同数にしているので、この図の勝率は実際の勝率ではありません。
- 1時間足（BID価格）。緑は陽線、赤は陰線。横軸は週末を詰めています。日時はUTC。
- **灰色の右側は、判断した時点では分からなかった未来です。** 右側を手で隠して見ると判断しやすいです。
- 合図の足の前150本（形や線の起点がもっと前にある場合はそこまで）と後40本を描いています。
- 線・帯・点は、コードが記録した座標そのものを描いています。
- 黒の点線がエントリー、赤が損切り、緑が利確(1R)、×が決済。約定は1分足の実際の買値・売値なので、BIDの足の上ではスプレッド分ずれることがあります。

## 言葉の定義（やさしい説明）

- **ATR**: 最近14本の1本あたりの平均的な値幅。近い・遠いはこれで測ります。
- **山と谷**: 直近の高値（安値）から ATRの2倍以上逆に動いたら、そこを山（谷）と確定します。確定する前の山谷は使いません。
- **水平線（帯）**: 幅が上下0.25ATRの帯。過去300本の中で、10本以上離れた2回以上、同じ帯で山（または谷）ができ、その間に終値が帯を向こう側へ抜けていないもの。これに加えて前日・前週の高値と安値（この場合、過去の反転点は「その高値・安値そのもの」1個だけのことがあります）。ピボット・フィボナッチ・きりのいい数字は線として使いません。
- **斜め線**: 過去200本の一番安い点（下降線なら一番高い点）を起点に、20本以上離れた別の谷（山）へ引く。起点と2点目のほかに、5本以上離れたタッチ（0.25ATR以内）が2回以上ある。成立時点で実体が線を0.1ATRより大きく越えていない。傾きは1本あたり ATRの0.01〜0.2。条件を満たすうち傾きが急なものから上下それぞれ2本まで。終値が0.25ATRより大きく抜けたら、その線は二度と使いません。
- **ダブルトップ／三尊（底は逆）**: 直前100本の最高値にできた形で、そこまでの上げ幅が形の高さの3倍以上。横幅12本以上、高さ3ATR以上、山（三尊は両肩）の高さの差は形の高さの25%以内（三尊の頭は肩より高さの15%以上高い）。ネックラインは間の谷（底の形なら間の戻り高値）の水平線で、三尊で2つある場合は頭から遠い方（天井型は低い方の谷、底型は高い方の戻り高値）。形が確定した後、終値が初めて抜けた足が合図。
- **合図の共通条件**: 合図の足の終値が、線・帯・ネックラインから1ATRより離れていたら見送ります。

## 点検役からの補足（数字で確かめたこと・図で特に見てほしい所）

- この40枚は、乱数（seed 20261223）で選び直すと同じ40件が同じ順で出ることを確認しました。図の線・帯・点は、認識コードを別に走らせ直して得た座標と40件すべて一致しました。
- 図は40枚だけで、合図は全部で 8,749件あります。40枚で「はい」が多くても、全体が正しいとは言えません。
- **斜め線**: 「実体が線を越えていない」のは線が成立した時点までの話です（0.1ATRまでのはみ出しは許しています）。成立したあと合図までの間に、実体が0.1ATRより大きく線を越えた足がある合図が、タッチ反発で10%、抜けて戻り試しで33%あります。図の「線が成立」の縦線より右で、実体が線を越えていないかを見てください。
- **水平線**: 合図の約7割は「前日・前週の高値安値」で、そのうち大半は過去の反転点が青丸1個（その高値・安値そのもの）だけです。これを「何度も止められた線」と同じに扱ってよいかを見てください。青丸が2個以上の帯は合図の約3割、3個以上は約6%です。
- **形**: 合図は全部で151件（1通貨ペアあたり月0.5件）と少ないです。「直前100本の一番高い（安い）所にある」「そこまでの値動きが形の高さの3倍以上」は数字では全件満たしていますが、形として自然かは目でしか分かりません。
- 詳しい結果は `docs/research/recognition_v2.md` にあります。

## 答え方

各図の下の「はい / いいえ / 微妙」のどれかを残してください。勝ち負けは気にせず、「その線・帯・形を、自分でも同じように引く（認める）か」だけで判断してください。「いいえ」「微妙」の理由（起点が違う、帯が太すぎる、など）が一言あると、次に直せます。

## 水平線で跳ね返り（逆張り）（LEVEL_REJECT）

### LEVEL_REJECT 1: EURUSD 2026-02-10 15:00（勝ち）

![LEVEL_REJECT_1_EURUSD](img/LEVEL_REJECT_1_EURUSD.png)

`LEVEL_REJECT_1_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_REJECT 2: USDJPY 2025-02-21 00:00（勝ち）

![LEVEL_REJECT_2_USDJPY](img/LEVEL_REJECT_2_USDJPY.png)

`LEVEL_REJECT_2_USDJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_REJECT 3: AUDUSD 2025-12-26 09:00（勝ち）

![LEVEL_REJECT_3_AUDUSD](img/LEVEL_REJECT_3_AUDUSD.png)

`LEVEL_REJECT_3_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_REJECT 4: GBPUSD 2025-11-05 01:00（勝ち）

![LEVEL_REJECT_4_GBPUSD](img/LEVEL_REJECT_4_GBPUSD.png)

`LEVEL_REJECT_4_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_REJECT 5: USDJPY 2022-11-07 11:00（負け）

![LEVEL_REJECT_5_USDJPY](img/LEVEL_REJECT_5_USDJPY.png)

`LEVEL_REJECT_5_USDJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_REJECT 6: GBPUSD 2025-08-21 06:00（負け）

![LEVEL_REJECT_6_GBPUSD](img/LEVEL_REJECT_6_GBPUSD.png)

`LEVEL_REJECT_6_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_REJECT 7: AUDUSD 2022-05-18 15:00（負け）

![LEVEL_REJECT_7_AUDUSD](img/LEVEL_REJECT_7_AUDUSD.png)

`LEVEL_REJECT_7_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_REJECT 8: EURUSD 2022-06-10 01:00（負け）

![LEVEL_REJECT_8_EURUSD](img/LEVEL_REJECT_8_EURUSD.png)

`LEVEL_REJECT_8_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

## 水平線を抜けて戻り試し（順張り）（LEVEL_BREAK_RETEST）

### LEVEL_BREAK_RETEST 1: GBPUSD 2024-08-16 05:00（勝ち）

![LEVEL_BREAK_RETEST_1_GBPUSD](img/LEVEL_BREAK_RETEST_1_GBPUSD.png)

`LEVEL_BREAK_RETEST_1_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_BREAK_RETEST 2: USDJPY 2022-01-26 12:00（勝ち）

![LEVEL_BREAK_RETEST_2_USDJPY](img/LEVEL_BREAK_RETEST_2_USDJPY.png)

`LEVEL_BREAK_RETEST_2_USDJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_BREAK_RETEST 3: AUDUSD 2022-07-17 23:00（勝ち）

![LEVEL_BREAK_RETEST_3_AUDUSD](img/LEVEL_BREAK_RETEST_3_AUDUSD.png)

`LEVEL_BREAK_RETEST_3_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_BREAK_RETEST 4: EURUSD 2025-05-28 18:00（勝ち）

![LEVEL_BREAK_RETEST_4_EURUSD](img/LEVEL_BREAK_RETEST_4_EURUSD.png)

`LEVEL_BREAK_RETEST_4_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_BREAK_RETEST 5: AUDUSD 2023-08-11 17:00（負け）

![LEVEL_BREAK_RETEST_5_AUDUSD](img/LEVEL_BREAK_RETEST_5_AUDUSD.png)

`LEVEL_BREAK_RETEST_5_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_BREAK_RETEST 6: USDJPY 2025-03-27 14:00（負け）

![LEVEL_BREAK_RETEST_6_USDJPY](img/LEVEL_BREAK_RETEST_6_USDJPY.png)

`LEVEL_BREAK_RETEST_6_USDJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_BREAK_RETEST 7: EURUSD 2025-02-06 10:00（負け）

![LEVEL_BREAK_RETEST_7_EURUSD](img/LEVEL_BREAK_RETEST_7_EURUSD.png)

`LEVEL_BREAK_RETEST_7_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LEVEL_BREAK_RETEST 8: EURJPY 2024-08-19 16:00（負け）

![LEVEL_BREAK_RETEST_8_EURJPY](img/LEVEL_BREAK_RETEST_8_EURJPY.png)

`LEVEL_BREAK_RETEST_8_EURJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

## 斜め線にタッチして反発（順張り）（LINE_TOUCH）

### LINE_TOUCH 1: EURUSD 2024-09-30 16:00（勝ち）

![LINE_TOUCH_1_EURUSD](img/LINE_TOUCH_1_EURUSD.png)

`LINE_TOUCH_1_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_TOUCH 2: EURJPY 2026-10-08 22:00（勝ち）

![LINE_TOUCH_2_EURJPY](img/LINE_TOUCH_2_EURJPY.png)

`LINE_TOUCH_2_EURJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_TOUCH 3: AUDUSD 2022-05-24 15:00（勝ち）

![LINE_TOUCH_3_AUDUSD](img/LINE_TOUCH_3_AUDUSD.png)

`LINE_TOUCH_3_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_TOUCH 4: GBPUSD 2026-10-29 08:00（勝ち）

![LINE_TOUCH_4_GBPUSD](img/LINE_TOUCH_4_GBPUSD.png)

`LINE_TOUCH_4_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_TOUCH 5: GBPUSD 2024-12-10 13:00（負け）

![LINE_TOUCH_5_GBPUSD](img/LINE_TOUCH_5_GBPUSD.png)

`LINE_TOUCH_5_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_TOUCH 6: AUDUSD 2026-04-22 22:00（負け）

![LINE_TOUCH_6_AUDUSD](img/LINE_TOUCH_6_AUDUSD.png)

`LINE_TOUCH_6_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_TOUCH 7: EURJPY 2024-08-07 23:00（負け）

![LINE_TOUCH_7_EURJPY](img/LINE_TOUCH_7_EURJPY.png)

`LINE_TOUCH_7_EURJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_TOUCH 8: EURUSD 2025-04-10 11:00（負け）

![LINE_TOUCH_8_EURUSD](img/LINE_TOUCH_8_EURUSD.png)

`LINE_TOUCH_8_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

## 斜め線を抜けて戻り試し（抜けた方向）（LINE_BREAK_RETEST）

### LINE_BREAK_RETEST 1: AUDUSD 2025-03-05 11:00（勝ち）

![LINE_BREAK_RETEST_1_AUDUSD](img/LINE_BREAK_RETEST_1_AUDUSD.png)

`LINE_BREAK_RETEST_1_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_BREAK_RETEST 2: EURJPY 2026-04-01 02:00（勝ち）

![LINE_BREAK_RETEST_2_EURJPY](img/LINE_BREAK_RETEST_2_EURJPY.png)

`LINE_BREAK_RETEST_2_EURJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_BREAK_RETEST 3: GBPUSD 2023-06-22 11:00（勝ち）

![LINE_BREAK_RETEST_3_GBPUSD](img/LINE_BREAK_RETEST_3_GBPUSD.png)

`LINE_BREAK_RETEST_3_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_BREAK_RETEST 4: EURUSD 2022-05-26 13:00（勝ち）

![LINE_BREAK_RETEST_4_EURUSD](img/LINE_BREAK_RETEST_4_EURUSD.png)

`LINE_BREAK_RETEST_4_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_BREAK_RETEST 5: USDJPY 2025-04-02 10:00（負け）

![LINE_BREAK_RETEST_5_USDJPY](img/LINE_BREAK_RETEST_5_USDJPY.png)

`LINE_BREAK_RETEST_5_USDJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_BREAK_RETEST 6: EURJPY 2022-04-07 15:00（負け）

![LINE_BREAK_RETEST_6_EURJPY](img/LINE_BREAK_RETEST_6_EURJPY.png)

`LINE_BREAK_RETEST_6_EURJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_BREAK_RETEST 7: AUDUSD 2023-09-13 18:00（負け）

![LINE_BREAK_RETEST_7_AUDUSD](img/LINE_BREAK_RETEST_7_AUDUSD.png)

`LINE_BREAK_RETEST_7_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### LINE_BREAK_RETEST 8: EURUSD 2022-02-18 12:00（負け）

![LINE_BREAK_RETEST_8_EURUSD](img/LINE_BREAK_RETEST_8_EURUSD.png)

`LINE_BREAK_RETEST_8_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

## ダブルトップ／三尊などのネックライン抜け（PATTERN_NECK）

### PATTERN_NECK 1: AUDUSD 2024-04-17 23:00（勝ち）

![PATTERN_NECK_1_AUDUSD](img/PATTERN_NECK_1_AUDUSD.png)

`PATTERN_NECK_1_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### PATTERN_NECK 2: GBPUSD 2023-09-11 05:00（勝ち）

![PATTERN_NECK_2_GBPUSD](img/PATTERN_NECK_2_GBPUSD.png)

`PATTERN_NECK_2_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### PATTERN_NECK 3: EURUSD 2022-01-14 13:00（勝ち）

![PATTERN_NECK_3_EURUSD](img/PATTERN_NECK_3_EURUSD.png)

`PATTERN_NECK_3_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### PATTERN_NECK 4: EURJPY 2024-01-26 10:00（勝ち）

![PATTERN_NECK_4_EURJPY](img/PATTERN_NECK_4_EURJPY.png)

`PATTERN_NECK_4_EURJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### PATTERN_NECK 5: AUDUSD 2025-09-26 17:00（負け）

![PATTERN_NECK_5_AUDUSD](img/PATTERN_NECK_5_AUDUSD.png)

`PATTERN_NECK_5_AUDUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### PATTERN_NECK 6: USDJPY 2022-01-25 00:00（負け）

![PATTERN_NECK_6_USDJPY](img/PATTERN_NECK_6_USDJPY.png)

`PATTERN_NECK_6_USDJPY` 自分でも同じものと認めるか: はい / いいえ / 微妙

### PATTERN_NECK 7: GBPUSD 2025-03-10 19:00（負け）

![PATTERN_NECK_7_GBPUSD](img/PATTERN_NECK_7_GBPUSD.png)

`PATTERN_NECK_7_GBPUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙

### PATTERN_NECK 8: EURUSD 2022-06-15 09:00（負け）

![PATTERN_NECK_8_EURUSD](img/PATTERN_NECK_8_EURUSD.png)

`PATTERN_NECK_8_EURUSD` 自分でも同じものと認めるか: はい / いいえ / 微妙
