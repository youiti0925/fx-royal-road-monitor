# MSA は何のことか(調べた結果、2026-12-24)

## 結論
- **FX で「MSA」という名前の、周期を狙う手法は見つからなかった。**(日本語・英語で検索。見つからない=無い、ではない)
- どの候補も確かさは低い。下の順位は、所有者の言葉への合い方を AI が判断したもの。
- 所有者に意味は聞き返さない(M181「自分で調べろよ」)。上の 2 つを候補として作り、絵で見せるのがよい(AI の提案)。

## 所有者の言葉(owner_messages.txt)
- A(M059)「市場調査してね Msaとか簡単なよくある考えもあるから全部理解して」
- B(M078)「ある一定の周期は絶対あるからそこを一つ狙えればっていう話ねMSAとかのね、トレンドの逆にならなければね、」
- C(M079)「それがひとつのねらい目で もっとでかいところ狙えるポイントもあると思ってる」
- D(M081)「周期的なやつは理論上できても 人が張り付かないとできないから、そこを自動化」
- E(M056)「俺は小さな波でもすぐ入ってすぐ抜けるみたいな作戦でいい」
- F(M174)「MSA使った手法はどうなった？」

D(自動化)はどの候補でもできる。C は「MSA とは別の狙いもある」という話で、候補を分ける材料にならない。

引用の注意: web の引用は取得ツール(小さい AI が抜き出す)を通したもの。画面での目視はしていない。MAMA.pdf、Tutorial.pdf、msamanual.pdf は文字を取り出して直接読んだ。

## 順位

### 1. サイクル理論(日本で言う MMA サイクル=メリマン)。MSA は MMA の打ち間違い、という読み
- 名前: **打ち間違いというのは AI の推測。根拠の文は無い**(1 文字違いというだけ)。中身は B に一番合う。
- 定義: 「この周期を「サイクル」と呼びます」。安値から次の安値までが 1 回。
  http://www.matsui.co.jp/money-satellite/column/beginner/fx/analysis/cl-cycle-theory.html
- 長さ(同じページ): 「4H(アルファ)サイクルは5～8日程度」「メジャーサイクルは、20～35日」「プライマリーサイクルは、18～30週」
- 入る: 上げでは「次の安値で買い注文を入れるのが基本的なエントリーのスタイル」。下げは次の高値で売り。
- 出る: 買いは周期の始まりの安値を割ったら損切り。利確の決まった形はこのページでは確認できていない。
- トレンド: 「ライトトランスレーションが形成されるときは、上昇トレンドにあり」(山が真ん中より右なら上げ、左なら下げ)
- 弱い点: 同じページは、この理論だけでは売買の合図がはっきりしないと書いている(要約)。長さは数日〜数か月で、E の小さい波より長い。別の記事は週の数字が違う(約17〜18週 https://note.com/go2jpn/n/n08b9924e1533)。
- 合い方: A △(日本の FX ではよくある) / B ○ / E △ / F ×(名前が違う)

### 2. 移動平均(SMA や MA の打ち間違い)
- 名前: **推測。** 「MSA」を移動平均の意味で使っている資料は見つからなかった。以前の AI は確かめずにこう読んだ。正しいとも違うとも言えない。
- 定義: 直近の終値の平均を線にしたもの。
- 入る(例): 「5分足を見ながら、１H、4HのMAを順側で15MAに戻ってきた一度目の反発を狙い、順張りエントリー」 https://fx-works.jp/syuhou/6432/
- 出る(同じページ): 「15MAの逆側に終値が確定して、終わったら損切」。利確は前の高値・安値など。
- トレンド: 「15分足、1時間足のSMAが順方向時しかトレードしません」
- 周期: MA の設定は「期間」。価格の周期そのものではない。線への戻りが繰り返す、という形なら周期に近い(AI の解釈)。
  以前の探索 docs/research/explore_ma_cycle.md は「SMA20 に触れる間隔は偽データより少し揃っていた」と書く(事前登録なし。今回は再実行していない)。
- 合い方: A ○(簡単でよくある) / B △ / E ○ / F △

### 3. MESA(John Ehlers の周期の測り方。MAMA/FAMA、サイン波)
- 名前: 「MESA, is an acronym for Maximum Entropy [Spectral Analysis]」。MSA とは E が抜けた形(打ち間違いは推測)。
- 中身: 相場を「Trend Mode」と「Cycle Mode」に分ける。「These two modes are traded in distinctly different, and often opposite, ways.」
  http://www.technicalanalysis.org.uk/cycles/Tutorial.pdf
- 入る・出る: サイン波の 2 本の線の交差。「The two lines cross SHORTLY BEFORE the peaks and valleys」。MAMA と FAMA の交差も使う https://www.mesasoftware.com/papers/MAMA.pdf
- トレンド: トレンドの時は周期の合図を使わず、流れに付いていく(同 Tutorial。「set our strategy to a simple buy-and-hold until the trend disappears」)。
- 別の実装例: 日足、ADX(14) が 25 未満の時だけ、損切りは決めていない https://arrowalgo.com/mesa-sine-wave-strategy/
- 参考: 本人の MAMA 交差の試験は株 100 銘柄で勝ちは「37.5% of all the trades」。FX ではない。
- 合い方: A ×(簡単ではない) / B ○ / E △ / F △

### 4. 相場の形の分析(Market Structure Analysis。高値・安値の更新)
- 名前: 略して MSA と呼ぶ資料は見つからなかった。出てくる略語は BOS、MSS。
- 中身: 直近の高値・安値を足の終値で抜けたら形の変化。戻りを待って入る。損切りは形が崩れる所。
  https://fxopen.com/blog/en/what-is-a-break-of-structure-and-how-can-you-trade-it/ (検索の要約のみ。ページは未確認)
- 周期の話ではない。トレンドに沿う考えは入る。
- 合い方: A △ / B × / E △ / F △

### 5. Momentum Structural Analysis(Michael Oliver の会社。略称がそのまま MSA)
- 名前: **文字が一致し、実在する。** ただし中身が合わない。
- 中身: 値段ではなく勢い(平均線からの離れ)のグラフに線を引き、割れたら流れの変化と見る。
  「our emphasis is on the momentum of price and the trend structures」
  http://www.olivermsa.com/uploads/1/3/8/7/13879182/msamanual.pdf
- 足: 短期は日足を 3 日・10 日平均と比べる。長期は月足を 36 か月平均などと比べる(同 PDF)。
- 公式サイトは長期中心で、日計りは対象外という趣旨 https://www.olivermsa.com/msa-methodology.html
- 入る・出るの機械的な決まりは未確認。一定の周期の話は読んだ範囲に無い。
- トレンド: 大きい流れに逆らう短い動きを区別せよ、と書く。
- まねた公開の道具: 平均線からの % の線。「This is not a buy/sell signal generator by itself」 https://de.tradingview.com/script/teJJ1vnV-Momentum-Structural-Analysis/
- 合い方: A × / B × / E × / F △

### 合わないもの
- TradingView の「MSA Indicator」= Market Statistical Arbitrage Model。招待制で中身は見えない。値が +17.50 超で買われすぎ、-17.50 未満で売られすぎ https://jp.tradingview.com/script/RnqOtezo-MSA-Indicator
- Market System Analyzer(売買成績を調べるソフト) https://www.adaptrade.com/MSA/MSA4UsersGuide.pdf (未確認、検索結果のみ)
- 測定システム解析(製造業の MSA)。FX と無関係。
- 時間帯の分析(Multi/Market Session Analysis): その略で呼ぶ資料は見つからなかった。

## 次の作り方(AI の提案。所有者の言葉ではない)
1. 「上の足の流れの向きだけ」+「繰り返す戻りの終わりで入る」を共通にする(B)。
2. 版 ア: 安値から安値までの本数を数え、次の安値が来る頃に買う(順位 1)。
3. 版 イ: 移動平均まで戻って反発したら入る(順位 2)。
4. 足、本数、平均の期間は「調べて決めた(AI の仮定)」と札を付け、根拠の文を横に書く。
5. 成績を出す前に、線・入る所・損切り・利確の絵を見せ、study_gate を通す。

## 読んだもの
- owner_messages.txt(M056、M059〜M064、M078〜M081、M174 の周り)、owner_decisions.md の該当部分、LEDGER.md の S11 周り、explore_ma_cycle.md(冒頭と見出し周りだけ)
- 上の URL のうち: matsui、note(go2jpn)、fx-works 6432、arrowalgo、olivermsa の方法ページと msamanual.pdf(前半)、MAMA.pdf、Tutorial.pdf(該当部分)、TradingView 2 件
- 所有者の資料の文字版(research_pdca/materials/drive/ の txt)と research_pdca/textbooks/notes_*.md は語の検索のみ。「MSA」という語は見つからなかった

## 読んでいないもの(未確認)
- YouTube の動画・説明欄・字幕(検索結果の題名だけ。ログインの壁には当たっていない)
- X の投稿本文、Yahoo!知恵袋の本文
- fxteclab.seesaa.net(403)、mesasoftware の TrendModesCycleModes.pdf(404)
- Ehlers の本、メリマンの原典、有料の教材、MSA の有料レポート
- 画像(所有者の参考画像、教材の図)は今回見ていない
