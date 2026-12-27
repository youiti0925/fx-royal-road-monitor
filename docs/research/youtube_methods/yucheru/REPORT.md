# ユーちぇる (Yucheru) — method research (2026-12-27)

**No video was watched.** YouTube watch pages returned HTTP 429 (3 tried, then stopped; no retry or workaround). Everything below is from channel listing pages and the RSS feed, his blog, broker (外為どっとコム) pages, the publisher page and third-party sites. See `notes.md` for source IDs like [B-CPI].

## 1. Who
- 「ユーちぇる監督【株・FXが動く理由がわかる】」(formerly ユーちぇる社長 / ユーロドル攻略チャンネル), https://www.youtube.com/@toushi-yucheru — about 150,000 subscribers, 440 videos on the channel page. Confidence: certain (matches the owner's screenshot).
- Book: 『トレトレFX』(KADOKAWA, 2026) [KADO]. Blog [BLOG], note https://note.com/eur_usd (12 items: 11 free, mostly indicator explainers; 1 paid travel diary), X https://twitter.com/EURUSDsenmon (not opened).

## 2. What he says
| Topic | Content | Source |
|---|---|---|
| Markets | Started as EUR/USD specialist [S20]; recent material is mainly USD/JPY and the dollar index (DXY), also stocks and gold | RSS titles, [B-CPI] |
| Style | Swing, aiming 100–300 pips; "fundamentals 50 / technical 50" (profile, 2021) | [PROF] |
| Direction | 「ファンダメンタルズでトレード方向を見定める　テクニカルで利確や損切りを見定める」 | [B-CPI] own |
| Direction | 大口 (large players) follow fundamentals, so trade with fundamentals | [RSS] own |
| Timeframes | Charts shown: daily, 1h (images in shots/). Weekly levels must always be checked, even when scalping | shots, [S20] |
| Timeframes | Recommends entering on long-timeframe grounds, even monthly; swing for beginners | [S21a] (broker's summary) |
| Place | Horizontal levels, trendlines, head-and-shoulders in a congestion; "use limit orders well" | [S21a] |
| Place | Long-period Fibonacci lines "almost never fail" (2020) | [S20] own |
| Entry size | Start small, add when it moves your way, cut if it goes against you | [I2] own |
| Target | Stretch profits as far as possible; called himself a contrarian swing trader (2021) | [I2] own |
| Stop | Places no resting stop order (to avoid stop hunting), cuts by hand | [TP-tsuka] third party, **unconfirmed** |
| Stop | Titles: "only 3 criteria for cutting a loss", "textbook stop placement does not win" (content unseen) | titles |
| Events | Take positions off before major releases; does not trade the jobs report itself (2020) | [S20] own |
| Do not | Trade when uncertainty rises: no position → stay out; holding → close | [B-WON] own |
| Do not | Counter-trade a move backed by fundamentals (逆張り厳禁) | [B-LEAK], [B-CHINA] own |
| Do not | Expect much on US/UK holidays (large players absent; very low edge) | [B-TRUMP] own |
| Do not | Start with scalping as a beginner | [S20] own |
| Psychology | His own past failure: averaging down on a technical-only inverse head-and-shoulders | [I2] own |
| Holding time | Swing; no number of days found | — |
| Trades per day/week, time of day | **Not found** (one title says fewer trades raise profit) | — |
| Money management | Low lot / low leverage, stay in the market | [TP-tsuka], [TP-mp] third party |

**Claimed results:** 90% swing win rate within 2 years [PROF] (self-reported profile text). No broker statement, contest result or full trade log found. **Not verifiable.** A broker hosting his seminar states it does not guarantee interview content [I1]. Third-party income figures (e.g. 4億) have no basis shown; ignore.

**Possible change over time:** 2021 "contrarian", "oscillators not needed" [I2] versus 2025-26 "follow fundamentals, no counter-trading". 2022: "use several indicators; if only one, Bollinger bands" [T22].

## 3. His reasoning method (why price moves)
1. **US data vs forecast** (CPI, PPI, jobs, ISM, JOLTS): stronger → yields up, USD up; weaker → USD down [B-CPI], [B-NFP].
2. **Horizon:** short-term reaction is versus forecast; medium-term trend is versus the previous value and several months, read against whether the Fed is in a hiking or cutting phase [B-RET].
3. **Weighting:** FRB targets PCE; CPI moves the chart most; NFP can reverse the whole week, ADP/JOLTS are minor [B-CPI], [B-NFP].
4. **Yen = risk currency:** stocks up → yen weak; stocks down → yen strong. USD and stocks moving the same way gives a clean USD/JPY move; opposite ways, a muddy one [B-NFP].
5. **"Textbook reaction fails" is information** (e.g. hot data but no USD buying → check the detail or positioning) [B-RET].
6. **Material is dead on full retrace:** if price gives back the whole news move, drop the bias [B-WON].
7. **Month-end:** a trendless market going into month-end flows is hard to trade [B-RET].
8. **Longer-run yen weakness (Sep 2025):** trade deficit, digital deficit, NISA foreign-stock buying, importer TARF, limited BoJ hikes [B-LEAK].
9. Other inputs seen in titles/links only: Fed Watch (hourly), real rates, IMM positioning, options market, intervention, US politics, AI stocks, seasonality (EquityClock).

His chart furniture (read from his own blog images): white horizontal levels, mostly round numbers (USD/JPY 140.5, 142, 145, 147, 148.5, 150, 151.276); long and short trendlines and a channel; Bollinger bands; moving averages; Ichimoku cloud; **weekly pivots** (P, S1–S3, R1–R5); Fibonacci retracement (DXY 0.236/0.382/0.5).
- `shots/blog_cpi_1.jpg` USD/JPY daily, `shots/blog_cpi_2.jpg` DXY daily, `shots/blog_won_2.jpg` USD/JPY 1h (one level = start of the news rally, broken downward).

## 4. Rules as far as they can be coded
`[?]` = a number or definition he did not give (must be asked or declared an assumption; none is filled in here).
1. Instrument: USD/JPY; watch DXY alongside [B-CPI]. EUR/USD was the earlier focus.
2. Bias: USD bias from the latest major US data surprise and the Fed phase [B-CPI, B-RET]; yen bias from stock direction [B-NFP]. How to combine conflicting inputs [?].
3. Trade only in the bias direction [B-LEAK].
4. Places: weekly/daily horizontal levels, trendlines, weekly pivots, long-period Fibonacci. How a level is chosen [?]; which swing for Fibonacci [?].
5. Event: USD/JPY support test at the 50% of the previous large daily candle, or a round level (147.00 example) [B-CPI]. "Large" [?].
6. Trigger: head-and-shoulders / double top-bottom at the place, limit order [S21a]. Pattern definition, candle confirmation [?].
7. Size: partial first, add on favourable move [I2]. Fractions and add condition [?].
8. Invalidation A: the news move is fully retraced → bias cancelled (start price of the news candle) [B-WON]. This is the most precise rule found.
9. Invalidation B: pivot + trendline both broken on DXY → further dollar move [B-WON]. Close or intrabar [?].
10. Stop: at price invalidation, by hand; distance [?].
11. Target: 100–300 pips [PROF]; take profit at technical levels [B-CPI]. Which level [?].
12. No new entry before major releases; reduce/exit [S20]. Minutes before [?] (he gives 30 min as an alarm example for the jobs report).
13. No entry on US holidays [B-TRUMP] ("very low edge", not an absolute ban in his words); no entry when uncertain [B-WON] ("uncertain" [?]).

**Left to judgment / not found:** level selection, trendline anchoring, pattern definition, stop distance, partial-exit rule, lot/risk %, number of trades, time of day, session, conflict resolution between fundamentals and chart.

**Reader-reported book points** (a reader's review on the publisher page, not checked against the book) [KADO-R]: upper timeframe over lower, horizontal lines over trendlines; take profit once at an upper-timeframe reversal point; a fake break of a level is cut only after the trend has clearly changed; head-and-shoulders: right shoulder is the stop line; necklines often fake; double top/bottom: enter on the trendline break of the second peak's inner structure; retracing beyond 61.8 tends to turn into a range; wait for ascending/descending triangles to resolve.

## 5. Claims a program could check against price data
1. CPI/NFP surprise sign vs USD/JPY direction (needs forecast data).
2. Full retrace of a news candle → continuation against the news direction.
3. 50% of a large daily candle acts as support/resistance.
4. Long-period Fibonacci levels react more than random levels.
5. Weekly pivot + trendline break → follow-through.
6. US/UK holidays: smaller range / no follow-through.
7. Month-end and month-start flows (title: 大口は月初・月末に仕掛ける).
8. Stocks down → yen up.
9. Monthly seasonality (title, アノマリー).
10. IMM net-position extremes vs later USD/JPY (title; his threshold and direction not seen).
11. Real-rate differential → currency trend (title).
12. "Bonus market every 2 months" (title; conditions not seen).

## 6. Videos to watch (relevance by title; exact date where the RSS gave it, else YouTube's relative age)
| Title | Age | URL |
|---|---|---|
| 水平線を使って誰でも簡単にできる。FXで10万を100万にしたトレード戦略 | 3y | https://youtu.be/CSsZX-1ZESo |
| 「ダウ理論」を使って水平線を引き、大口とシンクロするトレード手法 | 3y | https://youtu.be/KUGOxl3BkOE |
| このタイミング以外トレード禁止 | 3y | https://youtu.be/mB6SVLxReGc |
| デイスイング手法を解説します | 1y | https://youtu.be/vv3-DJT_wiY |
| 再現性あるエントリータイミングの取り方 | 4y | https://youtu.be/yL6dfgW4rig |
| ユーちぇるが『勝てるエントリーポイント』を解説 | 6y | https://youtu.be/O5jE5SukbRE |
| 損切りの判断基準は３つしかない | 5y | https://youtu.be/4Pr2Ol9gZFU |
| 教科書的な損切り設定では勝てない理由 | 1y | https://youtu.be/QIdlKchlULE |
| 利確セミナー | 6y | https://youtu.be/z3leKG5EIYc |
| 賞味期限が切れたライン | 1y | https://youtu.be/xBLdYYczW90 |
| 最も勝率が高いエントリー根拠とは？ | 7y | https://youtu.be/IdPWOUKIqiU |
| ラインの引き方 | 7y | https://youtu.be/vCe-iMSw-XM |
| 引いたラインが正しいかを確認する方法 | 7y | https://youtu.be/YuSBywc5_BA |
| 移動平均線を複数足で組み合わせたら | 6y | https://youtu.be/r1KICS_E5bw |
| 4時間足スイング | 6y | https://youtu.be/eIoePop7rSc |
| 3時間『スイングセミナー』 | 6y | https://youtu.be/Jtn25mVXM94 |
| 資金管理・適正ロット | 4y | https://youtu.be/5ioAUB2ARS8 |
| 勝率が上がるトレードルール10選 | 4y | https://youtu.be/fn-HG8DgnKY |
| 実質金利でエントリー方向 | 2y | https://youtu.be/592fa3YcEWo |
| 大口の売り買いを予測する方法 | 2y | https://youtu.be/LhCTrm_VyS0 |
| Fed WatchをFXトレードに活かす | 4mo | https://youtu.be/zDaObEcPMt4 |
| 月末リバランス・月末フロー | 4y | https://youtu.be/l9jp-04Vp70 |
| 月ごとの値動きパターン(アノマリー) | 1y | https://youtu.be/zYyFeLONqPo |
| IMMの円買い越し幅が大きすぎて | 3mo | https://youtu.be/Y0MBgSb5jV0 |
| オプション市場ではこんなことが | 3d | https://youtu.be/RMPSzbUCOU8 |
| 今の相場で絶対にやってはいけないこと | 2026-11-22 | https://youtu.be/4M3fTA7xjiQ |
| レンジに安心できない理由 | 2026-10-18 | https://youtu.be/_gBGkbXVnEw |

## 7. Source classes and what was not opened
- **His own words:** blog posts (B-*), RSS descriptions, interview answers [I1][I2], seminar Q&A transcript [S20], video titles (titles only say a topic exists).
- **Written by others:** broker profile/summaries [PROF][S21a][T22], publisher copy [KADO], reader review [KADO-R], third-party sites [TP-*].
- **Search snippet only (not opened):** his FX攻略.com column 「水平線はフィボナッチだけでOK」 https://fx-koryaku.com/fxcolumn/youcheru-trading-gym-202011 (host unreachable: DNS / proxy 502). Worth opening by hand: it is his own serial column.
- **Not opened:** YouTube watch pages (429), so no descriptions of older videos, chapters, transcripts or video charts; X (HTTP 402); members-only videos; the book itself; Amazon page; seminar videos.
- Note: the channel's public RSS feed (latest 15 descriptions) was requested once after the 429; it answered 200.
