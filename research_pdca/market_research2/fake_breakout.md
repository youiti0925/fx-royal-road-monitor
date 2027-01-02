# 抜けが本物か「だまし」かの調べ(調べた日: 2026-12-27)

ネットの調べだけ。成績は計算していない。私たちの価格データは使っていない。所有者の資料ではない。
印: 【読】= ページを開いて読んだ(取得ツールの小さい AI が抜き出した物。画面では見ていない)。【検】= 検索の要約だけ(未確認)。
前の調べと重ねていない物: 注文が固まる値段は `order_book_sources.md`、ほかの検証は `report.md`。

## 先に結論
- **FX で「この合図があれば本物の抜け」と数字で確かめた物は、見つからなかった(0 件)。**
- 型ごとの失敗率の数字はある。ただし**米国株の日足**で、FX ではない。
- ロンドンブレイク(東京の値幅を抜けたら入る)のブログ検証は、費用を引くと利益が消えるか小さい物が多い。
- 「値幅が狭い日だけ」にしぼる工夫は、試した 3 件で効かなかった。
- 上下に注文を置くやり方の一番の危険は、**両方つかまる往復ビンタ**と、指標の時のスプレッド(買値と売値の差)の広がり・注文価格のずれ。

言葉: ブレイク=線を抜けること。だまし=抜けてすぐ戻ること。OCO=片方が成立したら、もう片方を取り消す注文。逆指値=抜けたら成立する注文。ATR=最近の足の平均の値幅。

## 1. 本物とだましを分けると言われる合図
| 合図 | 中身 | 出どころ |
|---|---|---|
| ヒゲでなく終値 | 足が線の外で終わるまで待つ | [StockCharts](https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/symmetrical-triangle)【読】、[crexgroup](https://crexgroup.com/ja/fx/analysis-strategy/fx-triangle-strategy/)【読】、[sys-tre](https://sys-tre.com/blog/london-break-fx-method/)【読】 |
| どれだけ抜けたか | 株で 3% 以上、3 日持続、などの追加条件 | StockCharts【読】 |
| 同上(ATR) | 値幅が ATR に届かなければだまし | [DailyFX 2012](https://www.dailyfx.com/forex/education/trading_tips/daily_trading_lesson/2012/11/09/LEARN_FOREX_-_Trading_the_Very_Common_False_Breakout.html)【検】(ページは応答なし) |
| 次の足 | 次の足がすぐ内側に戻る=だまし | crexgroup【読】、[EBC](https://www.ebc.com/forex/failed-chart-patterns-how-to-spot-false-breakouts-bull-traps-and-invalidation)【読】 |
| 戻り(抜けた線まで戻って反発) | 戻りを待って入る | StockCharts、crexgroup、sys-tre、[外為どっとコム](https://www.gaitame.com/media/entry/2020/05/12/172524)【読】 |
| 三角のどこで抜けたか | 半分〜3/4 が理想。先端ぎりぎりは弱い | StockCharts【読】。2/3〜3/4 は crexgroup【読】 |
| 触れた回数 | 上下 2 回ずつ以上。3 回ずつが理想 | StockCharts【読】 |
| 抜ける前の縮み | 値幅と出来高が小さくなる | StockCharts【読】 |
| 出来高 | 抜ける足で増える | StockCharts、crexgroup【読】。FX は全体の出来高が無く、足の値動き回数で代用。代用が抜けの判定に効く検証は無し【検】 |
| 時間帯 | 日本時間 16〜17 時はだましが多い。静かな時間の抜けは弱い | sys-tre【読】、EBC【読】、[迷晴れ](http://mayohare-fx.com/rondon-method/)【読】(ロンドン初めのだましは本命と逆に出やすい) |
| 経済指標 | 発表の前後 30 分は入らない | sys-tre【読】 |
| 上の足の向き | 大きい足と同じ向きだけ | [OANDA](https://www.oanda.jp/lab-education/technical_analysis/price_action/false/)【読】、sys-tre【読】、[ザイ](https://zai.diamond.jp/articles/-/471449)【読】(足が大きいほどだましにくい) |
| 上の足の壁 | 抜けた先に大きい線があると失敗しやすい | EBC【読】 |
| キリのいい値段・損切りの固まり | 抜けると走る所がある | Osler(`order_book_sources.md` 4 章) |
| 2 回目の抜け | 1 回目の失敗のあとの 2 回目は信じやすい(Al Brooks) | [検索の要約](https://www.moneyshow.com/articles/tradingidea-48940)【検】 |
| 値動きの縮み(ボリンジャーの幅、NR7=7 本で一番小さい足、内側の足) | 縮んだ後は走る | [LuxAlgo](https://www.luxalgo.com/library/concept/nr4-nr7-narrow-range-bars.md)、[chartmill](https://chartmill.com/blog/wp-content/uploads/2014/03/TM201302.pdf)【検】。FX の検証は見つからず |

## 2. 本や研究の数字

### 2-1. Bulkowski の型の統計(**米国株・日足と週足・強い相場の時・手数料なし**)
「失敗」= 抜けた後に 5% も進まなかった割合。負けトレードの割合ではない。件数と期間は、読んだ転載には無い。
本家サイトは取得を拒否された(403)ので、転載を読んだ。

| 型 | 上に抜ける割合 | 失敗 上 / 下 | 目標(型の高さ)に届く 上 / 下 |
|---|---|---|---|
| 対称三角 | 60% | 25% / 37% | 58% / 36% |
| 上昇三角 | 63% | 17% / 38% | 70% / 44% |
| 下降三角 | 53% | 22% / 23% | 64% / 50% |
| 旗(フラッグ) | 60% | 44% / 45% | 46% / 46% |
| 上昇ウェッジ | 40%(下が 60%) | 19% / 51% | 63% / 32% |
| 長方形(底) | 59% | 15% / 24% | 79% / 55% |

出どころ: [snappchart の転載](https://www.snappchart.app/blog/pattern-library/chart-patterns-cheat-sheet)【読】。
- 下降ウェッジの上抜け失敗 26%、ペナント 54%: [Admirals の転載](https://admiralmarkets.com/education/articles/general-trading/bull-flag-pattern)【読】。
- 対称三角の戻り(抜けた線へ戻る): 上抜け 62%、下抜け 65%【検】。
- 型全体の戻り: 上抜け後 53%(12,256 件)、下抜け後 56%(10,878 件)。戻りは約 10 日。戻った後、86〜87% は元の向きに進んだ。[本人の記事](https://tradingmarkets.com/recent/two_patterns_you_never_heard_of_throwbacks_and_pullbacks-676785)【読】(市場と期間の記載なし)。
- 抜ける位置: 対称三角は先端まで約 74%、上昇三角は 60〜70%、下降三角は 61〜65%【検】(出どころで数字が違う)。
- 本抜けの前の「一時的なはみ出し」は、最後の向きも成否も当てない、と本人は言う【検】。
- 失敗して逆に抜けた型(busted: 10% も進まず反対側へ抜ける): 対称三角が下抜けに失敗して上へ出ると平均 +51%【検】[本家](https://thepatternsite.com/BustedPatterns.html)。

### 2-2. 為替の研究
| 研究 | データ | 主な結果 |
|---|---|---|
| [Curcio ほか 1997](https://typeset.io/pdf/do-technical-trading-rules-generate-profits-conclusions-from-szpwvhg0l0.pdf) | 為替 1 時間足、1989・1994 | 支持・抵抗の抜けは平均で利益なし(`report.md` で読んだ) |
| [Neely & Weller 2011 まとめ](https://fraser.stlouisfed.org/docs/publications/frbsl_wp/2011-001.pdf)【読】(PDF の該当行) | 主要通貨の研究の総まとめ | 単純な規則の超過利益は 1975〜1990 頃はあったが、1990 年代初めに消えた。抜けの規則(channel)も対象の 1 つ |
| Osler(NY 連銀) | 銀行の注文、1996〜2000 | `order_book_sources.md` 4 章 |

三角・ウェッジの抜けを FX で数えた論文は、今回は見つからなかった。

### 2-3. ロンドンブレイク・寄り付きの抜け
| 何 | 市場・期間・数 | 結果 | 種類 |
|---|---|---|---|
| [forexsignals.io](https://forexsignals.io/blog/london-breakout-strategy-tested)【読】 | ポンドドル・ユーロドル・ドル円、2016〜2026、15 分足 | 利確=損切り幅。ポンドドル 2,691 回: 費用前 +94.7R、スプレッド 1.4 で −37.8R。ユーロドル −135.8R。ドル円 +4.6R(ほぼ 0) | ブログ |
| [backtestingmax](https://www.backtestingmax.com/backtests/london-breakout)【読】 | 8 通貨+金、2020〜2025 | 終値で入る形は 18 通り中 5 だけ黒字。逆指値は 18 中 12 黒字だがスプレッド 0 の仮定で、費用を半分入れるとほぼ 0。ドル円は黒字(円安の買いが大半)。同じ日に両側を抜けることが多い | 販売元の宣伝ページ |
| [tasfx 2013](http://tasfx.net/2013/06/27/post-3196/)【読】 | ユーロドル、2010〜2013 | 損切り 20・利確 80 で勝率 30% 未満、全体は黒字。2005 年からだと負ける期間あり | ブログ |
| [note 金融工学パパ](https://note.com/urban_flux/n/nf2652addcb8b)【読】 | ドル円、2020〜2026、577 回 | +2,477pips。2023 年は −1,010pips(勝率 18.8%) | ブログ。費用の扱いは記載を確認できず |
| [Asia Forex Mentor](https://www.asiaforexmentor.com/breakout-retest-strategy-tested/)【読】 | 28 通貨、**日足**、2018〜2026 | 抜けて戻りで入る: 459 回、勝率 41%、1 回 +0.17R。条件追加で 109 回、47%、+0.37R(12 通りから後で選んだ) | 販売元のブログ |
| [Holmberg ほか 2013](https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html)【読】(要旨) | 原油先物(キーワードより) | 寄り付きの抜けは 0 より有意に利益。為替ではない | 論文 |
| [Zarattini ほか 2024](https://www.alexandria.unisg.ch/entities/publication/ab50f49b-4d5c-4aa8-aaa1-af7a4c131008)【検】 | 米国株 | 出来高が急に多い株の 5 分の抜けで利益。為替ではない | 未査読の論文 |

R = 1 回の損切り幅を 1 とした数え方。
**値幅が狭い日だけにする工夫**: forexsignals、backtestingmax、tasfx の 3 件とも、はっきりした改善なし。

## 3. 上下に両方置くやり方(所有者の案と同じ形)
| 項目 | 言われていること | 出どころ |
|---|---|---|
| 置く位置 | 値幅の 1〜2pips 外 | sys-tre【読】(ロンドン) |
| 同(指標) | 今の値から 15〜20pips、または ATR の 1.25〜1.5 倍。発表の 5〜15 分前 | [fxnx](https://fxnx.com/en/blog/news-straddle-profit-volatility-not-direction)【読】 |
| 損切り | 反対側の注文の値段(=値幅の反対側) | fxnx【読】、crexgroup【読】 |
| 同(近め) | 値幅の内側に実体で戻ったら出る/ATR の 0.5〜1 倍 | sys-tre【読】 |
| 同(真ん中) | 値幅の真ん中 → 試して改善なし | backtestingmax【読】 |
| 利確 | 型の一番広い幅を抜けた所から足す | StockCharts、crexgroup【読】 |
| 同 | 損切りの 1.5〜2 倍(sys-tre)、2〜3 倍(fxnx) | 【読】 |
| 時間で出る | 指標は 15〜30 分で閉じる | fxnx【読】 |
| 反対の注文 | 取り消す(OCO)のが普通 | fxnx【読】 |
| 同(残す) | 残すと、両方成立した時点で損が固定される(損切りを置かない形の話)。両建て禁止の会社もある | [forexop](https://forexop.com/learning/straddle-trade-intro/)【読】 |
| OCO の弱点 | 一瞬のはみ出しで片方が成立し、本命側が取り消される | [検索の要約](https://forums.babypips.com/t/straddle-trading-the-news-article/1232404)【検】 |

危険:
- 往復ビンタ(片方が成立→戻って損切り。反対も残せば 2 回負ける)。[financialsource](https://financialsource.co/en/why-straddle-news-trading-doesnt-work)【読】
- 指標の時はスプレッドが広がり、値が届かなくても成立・損切りになる。注文価格より悪い値で成立する。fxnx、financialsource、forexop【読】。日本の会社の「原則固定」も指標の前後は対象外になる例【検】[FXTF の注意書き](https://www-hp.fxtrade.co.jp/doc/spread_risk.pdf)。
- 業者が「今の値からこれ以上離さないと置けない」幅を決めている場合がある。[MQL5 の説明](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants)【読】。所有者の業者の幅は未確認。

枚数(危険の大きさ)の決め方: **読んだ 2 ページ(fxnx、forexop)に決まりは無かった。**
ただの計算として: 反対を残す場合、最悪は損切り 2 回分。ずれとスプレッドの分は別に増える。

## 4. だましの後にすること
| やり方 | 中身 | 出どころ |
|---|---|---|
| まず決めた所で切る | 損切りを遠くへ動かさない。腹いせの反対売買をしない(だましは値幅の真ん中に戻るだけの事も多い) | EBC【読】 |
| 反対に入る(ドテン) | 線を抜ける→内側で終わる→戻りが失敗→逆の勢い、の順を待つ。損切りはだましの先端の外 | EBC【読】 |
| 失敗の抜けを別の手法にする | 前の高値安値を少し超えて、内側で終わったら逆に入る。損切りはヒゲの先の外、目標は値幅の反対側。2B・スプリング・アップスラストは仲間 | [LuxAlgo](https://www.luxalgo.com/library/concept/swing-failure-pattern.md)【読】(勝率の数字は「無い」と明記) |
| タートルスープ | 20 日安値を更新(前の安値は 4 日以上前)→前の安値の少し上に買いの逆指値、損切りは当日安値の下 | Raschke・Connors の本の紹介【検】[例](https://www.tradingview.com/script/28gN99Tw-Turtle-Soup-Indicator/) |
| 入り直し | 2 回目の抜けを待つ | §1 の Brooks【検】 |
| 時間で切る | 例: 10 本で +0.5R に届かなければ出る | [babypips](https://www.babypips.com/trading/explainer-time-stops-exit-trades-not-working)【検】。数字は例 |

Brooks の「レンジの抜けの約 8 割は失敗」は本人の目安で、研究の数字ではない【検】。

## 5. 日本語の記事と動画
記事(【読】): [crexgroup 三角持ち合い](https://crexgroup.com/ja/fx/analysis-strategy/fx-triangle-strategy/)、[sys-tre ロンドンブレイク](https://sys-tre.com/blog/london-break-fx-method/)、[迷晴れ ロンドン初動](http://mayohare-fx.com/rondon-method/)、[OANDA ダマシ](https://www.oanda.jp/lab-education/technical_analysis/price_action/false/)、[ザイFX レンジブレイクのダマシ](https://zai.diamond.jp/articles/-/471449)、[外為どっとコム チャネル](https://www.gaitame.com/media/entry/2020/05/12/172524)、[tasfx 検証](http://tasfx.net/2013/06/27/post-3196/)、[note 検証](https://note.com/urban_flux/n/nf2652addcb8b)

YouTube(**題名だけ。中身・字幕・説明は見ていない**。1 本開いたが、題名も説明も取れなかった):
- [三角保ち合い完全攻略 だましに遭いにくい引き方から…](https://www.youtube.com/watch?v=e0uB4efE-gw)
- [三角保ち合い・ペナント・フラッグを徹底解説](https://www.youtube.com/watch?v=WwNCVZYWCoQ)
- [三角持ち合いのチャートの見極め方と注意点 Vol.7](https://www.youtube.com/watch?v=gIVeUNtfNYY)
- [なぜブレイクで負けるのか?](https://www.youtube.com/watch?v=hIzdD9lGe6k)
- [ブレイク→押し目この流れを守るだけで…](https://www.youtube.com/watch?v=tUtpe23sxBc)

## 6. まとめの表
「1 分足だけで計算」= 時刻つきの始値・高値・安値・終値だけでできるか。「できる」は、数字の決め方があれば、の意味(その数字は資料か所有者の答えが要る)。

| 合図 | 言っている人 | 測った根拠(数字・市場) | 1 分足だけで計算 |
|---|---|---|---|
| 終値で抜ける | StockCharts、crexgroup、sys-tre | FX ロンドンの終値で入る形は 18 通り中 5 だけ黒字(backtestingmax。だましが減るかは測っていない) | できる |
| ATR の何倍抜けた | DailyFX | なし | できる |
| 次の足が続く | crexgroup、EBC | なし | できる |
| 戻りを待つ | 多数 | 株: 戻りは 53〜56% で起きる。FX 日足ブログ +0.17R(待たない場合との比較なし) | できる |
| 三角の半分〜3/4 で抜ける | StockCharts、crexgroup | 株: 平均の抜け位置は約 6〜7 割半【検】。位置ごとの成績は読めていない | できる(線の引き方を決めれば) |
| 触れた回数 | StockCharts | なし | できる(同上) |
| 抜ける前の縮み(幅・NR7・ATR の比) | StockCharts、chartmill ほか | 「狭い日だけ」は FX のブログ 3 件で改善なし | できる |
| 出来高 | StockCharts、crexgroup | 株: 出来高が多い抜けは戻りが 70% | **できない** |
| 時間帯 | sys-tre、迷晴れ、EBC | だまし率の数字なし | できる |
| 経済指標 | sys-tre | なし | **できない**(予定表が要る) |
| 上の足の向き | OANDA、sys-tre、ザイ | なし(今回の範囲) | できる(上の足は 1 分足から作れる) |
| 上の足の壁 | EBC | なし | できる(線の決め方が要る) |
| キリのいい値段 | Osler | 銀行の注文、為替 1996〜2000 | できる |
| 損切りの固まり | OANDA ほか | 同上 | **できない**(高値安値で代わりにするのは仮定) |
| 2 回目の抜け | Brooks | なし | できる |
| 型の種類 | Bulkowski | 株の失敗率(2-1) | できる(型の判定を決めれば) |
| スプレッドの広がり | fxnx ほか | なし(数字は会社ごと) | **できない**(買値と売値が要る) |

## 証拠がなく、意見のままの物
- ATR の何倍抜ければ本物か。
- 次の足、触れた回数、三角のどこで抜けるか、が FX の成否を分けるか。
- 時間帯ごとのだまし率(「16〜17 時が多い」の数字なし)。
- 指標の前後の上下置きで利益が出るか(検証を見つけられず)。
- 2 回目の抜けは信じやすい、レンジの抜けは 8 割失敗。
- 出来高の代わり(値動き回数)でだましを避けられるか。
- 反対の注文を残すと、だましの取り返しになるか(費用を入れた検証なし)。
- 2B・タートルスープが今の FX で勝てるか。

## 所有者に聞くこと(資料に無い。AI は決めていない)
1. 片方が成立したら、反対は取り消すか、残すか。
2. 注文は縮みの端から何 pips(または ATR の何倍)外に置くか。
3. 指標の前後も置くか。
4. だましで切った後、反対に入るか、休むか。

## 読んでいない・取れなかった物
- 拒否(403): thepatternsite.com(Bulkowski 本家)、thinkmarkets、babypips の掲示板。回り道はしていない。
- DailyFX は応答なし。
- 本(Bulkowski、Brooks、Sperandeo、Street Smarts、Crabel)の本文。
- YouTube の中身すべて。
- 所有者の資料(CORE.csv、スライド)は、この調べでは開いていない。
