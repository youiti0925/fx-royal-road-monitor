# 周期(くり返す波)を狙う手法の市場調査

作成 2026-12-24(UTC)。成績は 1 つも計算していません。手法ごとの表は `cycle_methods.csv`。

## 先に結論
1. 調べた手法は 16 個。本文を開いて読んだ出どころは、外の 22 本とリポジトリ内の 4 つ。
2. 「MSA」は 1 つに決められませんでした。候補は 3 つです(下の 1)。
3. 「本数で底を当てる」やり方に、FX で費用を引いて勝てたという独立した検証は、読んだ範囲では 0 件です。
4. ルールが一番はっきり書けるのは Bressert 型です(時期の幅 → 指標が折り返す → その足の高値を抜いたら買う → 底の下に損切り、上の周期の向きだけ)。
5. YouTube の字幕は 1 本も取れませんでした(回数制限のあと「ロボットではない確認」。越えていません)。

## 1. 「MSA」は何か(確定できていない)

| 候補 | 中身 | 合う点 | 合わない点 |
|---|---|---|---|
| A. MASA さんの「MSA」 | 日本の FX の人の手法名。動画の題「【MSA】誰もが気づかない未来の水平線を使ったトレード手法 FX」(https://www.youtube.com/watch?v=2p4nhCH9iJE)。中心は「ビー」というローソク足の形 | 日本語・FX・名前がそのまま MSA | 正式な名前もルールも公開ページに無い。有料。周期の手法かどうか未確認 |
| B. Michael Oliver の MSA(Momentum Structural Analysis) | 値段と平均の離れ(%)を別のグラフにして、そこに線を引く。線を抜けたら向きが変わる | ルールの考えが公開されている | 主に月・四半期。「周期」を数える手法ではない。日本の「よくある考え」ではない |
| C. MA(移動平均)の書き間違い | 移動平均のまわりの波 | 「簡単なよくある考え」に合う | AI が確かめずに読んだもの。根拠なし |

- A の引用: 「僕のFXの考え形MSAのメインとなる」「ビーは最高です。」「特定のローソクのパターンを見てエントリーします。」(https://coconala.com/users/6052475 。書いているのは教わった人の出品ページ)
- A の申込先の題は「MAS＆MSACお申込みフォーム」で、仕組みの説明はありません(https://ssl.form-mailer.jp/fms/b7d854db821695)。
- B の引用: "our emphasis is on the momentum of price" / "Momentum usually leads, price follows." / 中期は "Measuring daily price action in relation to (oscillated against) such yardsticks as 50-day avg., 65-day avg."、短期は "Daily action measured against such yardsticks as 3-day or 10-day average."(http://www.olivermsa.com/uploads/1/3/8/7/13879182/msamanual.pdf)
- どれが所有者の言う MSA かは **未確認** です。所有者の指示(M181)どおり、聞いて止まらず、下の 5 の案で先へ進めます。

## 2. サイクル理論(日本で一番多いやり方)

安値から次の安値までを 1 周期にして、ローソク足の本数を数えます。

| 足 | 本数の目安 | 出どころ |
|---|---|---|
| 1分・5分 | 50〜100本(5分足) | https://ifrc.or.jp/fx/cycle-theory/ 「1dayサイクル＝5分足＜50本～100本前後＞」 |
| 1時間 | 80〜120本 | https://re54fx.fc2.net/blog-entry-35.html |
| 4時間 | 60〜80本 | 同上、https://fx-ten.jp/fxcycle/ |
| 日足 | 35〜45本 | 同上 |
| 週足 | **食い違い** 15〜21本(fx-ten、ifrc)/ 24〜35本(re54)/ 18〜30週(https://akiayamako.hatenablog.com/entry/2021/06/06/204309) | |

- ずれの許し幅: 「平均的な時間の６分の１」(re54)、「前後17%」(fx-ten)。
- 当たる割合「約80%」(re54)、「約8割」(fx-ten)は、**数えた根拠がどちらにも書かれていません**。
- 底の確かめ方は決まっていません。例:「安値をつけた足の高値を、その後の足が上抜いたら反転候補」「底の確定やその後の上昇を保証するものではありません」(https://a-kufx.com/fx-cycle-theory-8090.html)。別の例「10SMA上抜け＋MACDのゴールデンクロス→ボトムの可能性」(re54)。
- 右寄り・左寄り(ライト/レフトトランスレーション): 「サイクル内の高値が、時間的な中間点より後半」がライト(a-kufx)。右寄りは上げが強いので買い、左寄りは戻り売り。ifrc の形: 安値から20本以内に安値を割らなければ右寄りとみて買い、損切りは起点の安値。
- 注意: 右寄りか左寄りかは周期が終わるまで分かりません(a-kufx「仮説」)。fx-ten も理想の入り方は「後付けになりますが」と書いています。
- メリマン: 株(NYダウ)向けの週数。プライマリー17週(13〜21週)、ハーフ9週(7〜11週)、メジャー6週(5〜7週)(https://myhuhu.hatenablog.com/entry/2020/10/19/122735)。入る所・損切りは読んだページに無し(https://trade-academia.net/fx-cycle-theory/)。原典の本は未読。

## 3. 外国の周期の手法
- **Bressert**(周期+指標。一番ルールが具体的)
  - 原文 1998 年(https://c.mql5.com/forextsd/forum/86/1998tradingwithtimefractals-bressert.pdf): "buy bottoms in an uptrend and sell tops in a downtrend" / "Approximately 70% of all 20-bar cycles bottom within this band or +/- three bars." / 指標は RSI3M3(3本RSIを3本平均)。10本の底の当たり「80%+」は **本人の主張** で、第三者の確認なし。
  - 別の人が作り直したルール(https://www.tradingview.com/script/ARm00iF4-Bressert-Cycle-Signals/): 時期が来た・指標が折り返した・1つ上の周期が同じ向き。"A buy stop one tick above that bar's high is the entry, and the protective stop goes one tick below the cycle low."
- **Hurst**(https://notes.hurstcycles.com/from-analysis-to-trading/): 値段の中央値を周期の半分だけ先へずらした線(FLD)か、底2つを結んだ線を抜けたら合図。取る周期より長い周期が上向きの時だけ買う。底はそろいやすく天井はそろいにくい、と書いています。利確の決まりは無し。周期の分け方は手作業が多い。
- **Ehlers**(http://www.technicalanalysis.org.uk/cycles/Tutorial.pdf): 今の周期の長さを計算し、位相の sin と 45 度先の sin が交わったら天井・底の合図。位相の進みが理論の 67% 未満なら「トレンド中」とみて合図を使わない。波の幅が平均の足の2倍より小さければ見送り。本人も "cycles can come and go in the market" と書いています。為替の成績は本文に無し。

## 4. 流れの中の短い戻りを取る・時間の周期
- **Connors の RSI2**(https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2): 200日平均より上で RSI(2) が 5 以下なら買い、5日平均を上に抜けたら手じまい。損切りなし。**株の指数向け**で FX の根拠ではありません。
- **Raschke / Elder / 上の足+5分足のストキャス**: 検索の要約しか見ていません(本文 **未確認**)。
- **仲値**: ドル円を9時に買い10時に売ると、1470日で上昇740・下落722、有意な差なし(2012〜2017年。https://zai.diamond.jp/articles/-/271360)。
- **値決めの前後**(https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf、1999〜2019): ドルは東京の仲値・欧州の値決めの前に上がり、後で下がる。ただし "most of the trading profits disappear when transaction costs" (費用を入れると利益の大半が消える)。
- **通貨は自分の国の時間に安い**(https://www.snb.ch/en/publications/research/working-papers/2011/working_paper_2011_04): "a significant tendency for currencies to depreciate during local trading hours"。要約だけ読みました。
- 仲値後のドル円売りは、このリポジトリに別の記録があります(`docs/research/gotobi_fix.md`)。門ができる前の結果なので、ここでは成績を使いません。

## 5. 効くという根拠・効かないという根拠
- 費用込みの日中の機械売買(https://fraser.stlouisfed.org/files/docs/publications/frbsl_wp/1999-016.pdf、Neely と Weller): "we find no evidence of excess returns"。周期の手法そのものの検証ではありません。
- テクニカル全体のまとめ(https://farmdoc.illinois.edu/assets/marketing/agmas/AgMAS04_04.pdf、要約): 現代の研究 92 本のうち良い結果 58・悪い結果 24・混在 10。ただし後から条件を選ぶなどの問題が多い。良かったのは "at least until the early 1990s"。
- このリポジトリの探索(`docs/research/explore_ma_cycle.md`、EURUSD 1時間足 2024-03〜2025-06): 値動きの大きさには24時間の周期あり。**向きの周期は見つからず**、波の長さは偽データより揃っていると言えない。探索なので「だめ」の証明でもありません。

## 6. 自動にできるか
| 部品 | 自動化 |
|---|---|
| 本数を数える・時期の幅 | できる。ただし「どの安値を起点にするか」を決め方にする必要あり |
| 指標の折り返し・その足の高値抜け・底の下の損切り | できる |
| 上の足の向き | できる(今の王道の向きの決まりを使える) |
| 右寄り/左寄り | 進行中は確定しない。そのまま条件にはできない |
| Hurst の波の分け方 | 難しい |
| MASA さんの「ビー」 | 中身が無いので作れない |

「人が張り付かないとできないから、そこを自動化」には、本数の数え・指標・抜けの合図が合います。

## 7. 次に作る案(**AI の仮定**。調べて決めた。所有者の言葉ではない)
名前に頼らず、A〜C と Bressert に共通する形を 1 つだけ作る。
1. 向き: 上の足が上向きの時は買いだけ(所有者「トレンドの逆にならなければね」)。
2. 時期: 前の底から今の底までの本数の幅。本の数字は使わず、自分のデータで測る。
3. 合図: RSI3M3 が下の線を割って折り返す(Bressert)。
4. 入る: 折り返した足の高値を抜いたら買う(Bressert、a-kufx)。
5. 損切り: その底の下(Bressert、ifrc)。
6. 利確: **資料がばらばら**(平均線まで / 周期の真ん中 / 直近の高値)。未決。
- 足の組、指標の線の数字(30/70)、利確は未決。成績の前に、線・入る所・損切り・利確を描いた絵を所有者に見せ、`study_gate.py` を通します。
- 「時期の幅」あり・なしを両方数える必要があります(5 の探索で波の長さが揃わなかったため)。

## 8. 読んだ物・読んでいない物
**本文を開いて読んだ(一部だけの物も含む)外の 22 本とリポジトリ内の 4 つ**
a-kufx / fx-ten / trade-academia / myhuhu / akiayamako / re54fx / ifrc / coconala(users/6052475) / form-mailer / MSA の動画の説明欄 / olivermsa msamanual.pdf / olivermsa momentum101.pdf(語を拾い読み) / Ehlers Tutorial.pdf(一部) / Bressert 1998(一部) / TradingView BY_Tse / hurstcycles notes / stockcharts RSI2 / ザイFX / SNB(要約) / Bank of Canada 2021-48(一部) / Neely・Weller(冒頭) / Park・Irwin(要約と一部) / `docs/research/textbooks.md` / `research_pdca/textbooks/notes_0*.md`(周期の語で検索。周期の記述は見当たらず) / `docs/research/explore_ma_cycle.md`(一部) / `research_pdca/materials/owner_messages.txt`・`owner_decisions.md`(該当部分)

数え方: 上の一覧のうち後ろの 4 つがリポジトリ内の資料。
保存済みの字幕 7 本(megabank_captions)は周期の語で検索し、該当なし。

**読めていない・未確認**
- YouTube の字幕と映像: すべて blocked(MSA の動画を含む)。サイクル理論の動画は題名だけ。
- 開けなかった: coconala/services/3959218(404)、松井証券(403)、sys-tre(直接は 403。道具経由の要約のみ)、walterbressert.com(403)、avatrade 大循環分析(403)、wikifx(404)、Ito の仲値論文(403)、Hurst の PDF(取得失敗)、forex.etoblog(確認画面)。
- 検索の要約だけ: Raschke、Elder、移動平均線大循環分析、日本の5分足ストキャス/RSI の記事。
- Merriman・Hurst・Ehlers・Bressert の本。
- `docs/research/explore_new_orb.md`・`explore_new_timeofday.md` は冒頭だけ。
- 引用の一部は、ページを文字にする道具の出力で確かめたもので、画面の見た目とは照合していません。
