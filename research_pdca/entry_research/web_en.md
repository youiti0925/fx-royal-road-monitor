# web_en — 英語の教材で「入る所」はどこに置かれているか

作成: 2026-12-24 (UTC)。表は `web_en.csv`(E01〜E25 が読んだ資料、X01〜X05 が読めなかった資料)。
図の置き場所: `research_pdca/textbooks/figures/web_entry_en/`(git に入らないフォルダ。58 ファイル = 落とした 48 枚 + webp を png に直した写し 10 枚)。

**注意**: これは所有者の資料ではない。他人の教材の調べ。ここに書いた数字や決まりを、所有者の王道の決まりとして使ってよいかは、所有者に聞くまで未決。
自分たちの場面の勝ち負けは計算していない。

## 1. 数字を先に

- 読んだ資料: 25 件(うち 2 件は今回は元を開かず、リポジトリ内のノート経由)。読めなかった資料: 5 件。
- 落とした図: 48 枚。**実際に開いて見た図: 25 枚**。残り 23 枚は落としただけで未確認。
- 「帯(ゾーン)に触れた所で入る」と教える資料: 25 件中 2 件(E20 の指値、E22 の「確認なしでも可」)。どちらも「選択肢の 1 つ」としての扱い。
- 「値が流れの向きに動き直した証拠を待ってから入る」と教える資料: 25 件中 23 件。(分け方は筆者の読み。著者が自分でそう数えたわけではない)

## 2. 何を読んだか / 読んでいないか

### 読んだ(本文を自分で取得して読んだ)
E01〜E05 Adam Grimes のブログ 5 本、E06 Convergent Trading、E07・E08 Tradeciety 2 本、E09 Daily Price Action、E10・E11 FXOpen 2 本、E12・E17〜E20 Trading Setups Review 6 ページ、E13 Joe Ross『Law of Charts』PDF、E14 RoboForex(スペランデオの解説)、E15 Bulkowski 1-2-3、E21 Rayner Teo、E22 Nial Fuller 2 本、E23 StockCharts ChartSchool 2 ページ、E24 EBC(ラシュキ「聖杯」の解説)。
多くは全文ではなく、入り方の節だけ。範囲は csv の「読んだ範囲」列に書いた。

### リポジトリに既にあった物(今回はノートを読んだ。元は今回開いていない)
- `research_pdca/textbooks/notes_07.md` 4 章(Bulkowski のリテスト後の入り方 3 種)→ E16
- `research_pdca/textbooks/notes_06.md` 3-8、3-9、6 章(スローバックの頻度・期限、型の間隔)
- `research_pdca/textbooks/notes_05.md` 2.5〜2.6(Volman の合図の足)→ E25
- `notes_01`〜`04`、`08` は見出しだけ見た。中身は今回読んでいない。
- `classics_dl/`、`jp_books/`、`papers_precise_rules/` はファイル名の一覧だけ見た。中身は今回開いていない(Osler の論文 3 本は未読)。

### 読めなかった(未確認)
- **Al Brooks**(brookstradingcourse.com): 502 が 3 回。検索の要約しか見ていない。
- **Lance Beggs / YTC**(yourtradingcoach.com): 証明書エラーと 502。掲示板の第三者の一言だけ。
- **Babypips**: 403。**Investopedia**: 自動取得を拒否しているので行っていない。**LuxAlgo**: 403。
- **Adam Grimes の本**『The Art and Science of Technical Analysis』、**Volman の本の有料部分**、**Raschke『Street Smarts』の原書**、**Sperandeo『Trader Vic』の原書**: 開いていない。解説ページ経由。
- YouTube: この担当では見ていない。

検索結果の要約文(AI が作った物)は根拠に使っていない。

## 3. 資料がそろって言っていること

### (1) 帯に着いただけでは入らない。値が流れの向きに動き直したのを見てから入る
- Grimes(E01): 「use a lower timeframe breakout as an entry, and this can be as simple as buying a breakout of the previous bar's high」
- Grimes(E04): 「we want to get on the train when it is already moving in the direction we want to go」
- Grimes(E02): 「enter when a pattern breaks in the expected trade direction」。崩れなければ入らない。
- EBC(E24、聖杯): 「Reaching the EMA is not an entry. Price must show the original trend returning.」
- Rayner(E21): 「wait for a higher close... then enter long at next candle open」
- Daily Price Action(E09): 割れる前に売るのは「selling into key support. That's never a good idea.」
- 図で確かめた物: `tsr_flag_ex1.png`(入る印は旗の線を終値で越えた足。押しの底ではない)、`tsr_swingmtf_win.png`(戻り高値の上の逆指値。底から数本後)、`tsr_123_win.png`(「Went long here」は点 2 の線を越えた足。底の点 1 や点 3 ではない)、`tsr_guide_db.png`(「Buy here」は二番底の間の山の線を越えた足)、`tsr_3step_win.png`(戻りの頂点ではなく、流れ向きの足が出た所)。
- 入る点を矢印や文字ではっきり示した図(上の 5 枚と `dpa_hs_entry2.png`、`conv_john_pic2.png`、`fxopen_bar_eurusd15m.png`)では、印は押しのいちばん深い点には付いていない。
- 足型で入る図(`rayner_10_pinbar.png`、`lttm_pb_pullbacks.png`、`robo_123_pinbar.png`)は、押しの端に出たピンバーそのものに印が付いている。ただし入るのはその足が確定した後(次の足、またはその足の安値割れ)。

### (2) 「何を越えたら入るか」は 5 通り。どれも「小さな戻り高値か線」を越える
| 越える物 | 資料 |
|---|---|
| 前の足の高値 | E01 Grimes、E24 聖杯、E25 Volman(合図の足を 1pip 越えた瞬間) |
| 押しの山を結んだ線(旗の線)。足の終値で | E17 TSR、E07 Tradeciety(5 分足の旗)、E04 |
| 押しの中の一番低い戻り高値 | E18 TSR(逆指値を切り下げていく)、E16 Bulkowski の Setup 3、E11 CHoCH |
| 1-2-3 の点 2(底の後の最初の山) | E12 TSR、E13 Ross、E14 スペランデオ解説、E15 Bulkowski |
| 線の上で出た拒否の足(ピンバー等)の確定 | E10 FXOpen、E21 Rayner、E22 Fuller、E19 TSR |

### (3) 形は上位足で決め、入るのは下位足
- Convergent(E06): 「identifying the structure on a higher timeframe, and triggering the setup with a slightly more zoomed in lens」。60・30・15 分 → 5 分・1 分。
- Tradeciety(E07): 4 時間足の抵抗線 → 15 分足の三尊のネック割れ。図 `tc_mtf_gbpusd_4h.png` → `tc_mtf_gbpusd_15m_hs.png` → `tc_mtf_gbpusd_15m_after.png` で確かめた。上位足 → 5 分足の旗(`tc_mtf_xau_flag.png`)。
- TSR(E20): 「A lower time frame to time the entry and limit risk」。
- FXOpen(E11): 4 時間足の帯 → 1 時間足の戻り高値越え(`fxopen_choch_1h.jpeg`)。

### (4) 下位足の中の順番: 最安値 → 戻り高値を越える → **最初の押し** → 上抜け
- Convergent(E06)の図 `conv_john_pic2.png` がいちばんはっきり描いている。3=投げの最安値、4=直前の山を越える高値、5=その後の押し(半値より上で止まる)、6=上抜け。
- 「いちばん使われる」のは 5(最初の押し): 「generally the most widely used among traders」。最安値(3)で入るのは「most aggressive and highest risk」。
- 同じ考えが別の名前で出てくる: Grimes の「入れ子の押し」(E03、旗を抜けた後の最初の止まり。図 `grimes_down_audusd.jpg` の矢印 2)、Ross の「ロス・フック」(E13、1-2-3 を抜けた後の最初の押し)、Grimes/Raschke の「Anti」(E04、流れが変わった後の最初の押し戻り)。

### (5) ネック・水準は「抜け」と「戻り(リテスト)」の 2 つの入り方がある
- 戻りで入るのを勧める: Daily Price Action(E09、図 `dpa_hs_entry2.png`)、Tradeciety(E08、図 `tc_ta_range.png`・`tc_ta_hs.png`)、FXOpen(E10、図 `fxopen_bar_eurusd15m.png`)。
- 戻りは来ないこともある: StockCharts(E23)「Sometimes, but certainly not always」。
- Bulkowski(notes_06・07 経由): 戻りは約 58% で起きる。待つと成績は下がる。待つなら「型の上端を終値でもう一度越えた時」に入るのが 3 つの中で最良(図 `bulk_ThrowTest1.jpg`)。米国株・日足の数字。

### (6) 損切りは「押しの端の向こう」。近すぎない
- 押し安値・投げの最安値・点 3・戻りの端の向こう(E06、E12、E17、E18、E10、E21、E24)。
- 余裕を取れ: E09「two-candle rule」(図 `dpa_hs_stop.png`。ブレイク足の 2〜3 本前の足の向こう)、E01「2-4 ATRs」、E19「at least 2.5 ATRs」。

### (7) 利確は「前の波の端」「型の値幅」「リスクの倍数」
- 上位足の波の高値の再テスト(E06)。型の高さ・旗のポールを当てる(E09、E17、E23、E04)。リスクの 2〜3 倍(E10、E22)、1 倍で一部(E01)。

## 4. 型の大きさ・期間について書いてあったこと(少ない)

| 内容 | 資料 | 対象 |
|---|---|---|
| 二番底の谷の間は 4 週間以上が望ましい。普通 1〜3 か月。間の山は 10〜20% の上げ。谷の差は 3% 以内 | E23 StockCharts | 米国株・日足 |
| 二番底の間隔は多くが 2〜7 週。リテストは 30 暦日以内 | notes_06 経由 Bulkowski | 米国株・日足 |
| 押しは 3〜15 本以内、帯の 20〜80% | E19 TSR | 3 分足の例 |
| 旗: 押しの中に戻り高値が最低 1 つ。20EMA より下に足が丸ごと出ない | E17 TSR | 日足・3 分足 |
| 三尊は 4 時間足・日足が信頼できる。5 分足だけなら他の根拠を重ねる | E09 Daily Price Action | FX |
| 1-2-3 は天井・底、または 50% 以上戻した所で探す | E13 Ross | 指定なし |
| 押しが最安値〜新高値の半分より上で止まる | E06 Convergent | 下位足 |

- **FX の 5 分足で「型は最低何本・何 pips」と数字で書いた資料は、今回読んだ中に無かった。**
- 図からの目測(著者の数字ではない): `tc_mtf_gbpusd_15m_hs.png` の 15 分足三尊は左肩からネック割れまで約 5 時間(15 分足で約 20 本)。`tc_mtf_xau_flag.png` の 5 分足の旗は約 1 時間強(十数本)。`grimes_down_audusd.jpg` の日足の旗は約 1 か月半。

## 5. 資料どうしで食い違う所

1. **リテストを待つか**: E09・E08 は「待つ方がよい」。Bulkowski(notes_07)は「待つと最良の場面を逃し成績が下がる」。
2. **入る所はどれだけ大事か**: Grimes(E03)「it really doesn't matter that much—if you get direction right... and are consistent」。E05 でも「how do you actually get in. (Answer: we don't really care.)」。他の資料は入り方を細かく決める。
3. **確認なしの指値**: E20(50〜61.8% の帯に指値)、E22(半値に指値、「enter blindly or wait for a price action confirmation」)は認める。E24・E09・E21 は認めない。
4. **型を始めた高値の上抜けで入る**: Grimes(E03)は「by far, my least preferred」。E06 は 3 つ目の選択肢として認める(動きが速い時)。
5. **型の底で入る**: Grimes(E03)「great trade location... but many of these entries will simply result in failure」。E06 も「highest risk」。勧める資料は無い。

## 6. まとめ(資料が言っていることだけ)

- 入る所は「帯の中のいちばん深い点」ではない。**下位足で、押しの流れが止まり、小さな戻り高値か線を越えた所**。
- いちばん多く勧められている形は「下位足で戻り高値を越えた後の、最初の小さな押しからの上抜け」。
- ネックは「終値で抜けた足」か「抜けた後の戻り」。戻りは来ないこともある。
- 損切りは押しの端の向こう。利確は前の波の端か型の値幅。

## 7. 分かっていないこと

- 所有者の資料(スライド、参考画像)が同じことを言っているか: この調べでは照らしていない。
- 所有者に見せた 24 枚(`research_pdca/triple2_draft/round5/`)のどこが、上の形と違うか: この担当では見比べていない。
- Al Brooks、Lance Beggs の元の文: 未確認。
- 5 分足での型の最低の大きさ: 数字の根拠なし。決めるなら「AI の仮定」として所有者に聞く項目。
- 落としただけで開いていない図 23 枚(csv に「落としたが未確認」と書いた物)。
