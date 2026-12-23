# DESIGN v2 — 「確率を上げる要素」を正直に測るための設計書

> **設計のみ・未実装。** この文書は設計です。ここに書かれた機能は 1 行も実装されていません。動作確認もしていません。
> **既存の条件は消しません。** ownerさんが決めた線引き条件・後から足したフィルタ・既存の検査規則はすべて残し、新しいものは「追加」だけで入れます（§2.3、§8.4、§15）。
> **この文書で確認済みと言えることはありません。** `file:line` の参照は事前調査（4つの調査メモ）からの引用で、実装者は使う前に必ず現物を読み直してください。データ入手先・処理時間・すべての既定値は未確認の提案です。**[提案]** と書いた数字は私（AI）の案で、ownerさんの確認が必要です。
> `docs/SPEC.md` は編集しません（SPEC.md:24-27 の規則）。SPEC への反映案は実装時に `docs/SPEC_proposal.md` として別に出します。

対象ブランチ: `claude/initial-scaffold-setup-naMYM` ／ 作成日: 2026-12-22 ／ 実装担当: 別のモデル（この文書だけで機械的に作業できることを目標にしています）

---

## 1. ownerさん向け 1 ページ要約

### 1.1 この設計の考え方（ownerさんの言葉から）

- 目標は「勝率が高い方法を見つけて、地味にお金を増やす」こと。
- 「どれも確率を上げる要素なだけだろ」— その通りに設計を組み直しました。トレンドライン、ブレイク、リテスト、確認足、三尊、MA、フィボ、上位足、イベント回避…**どれも単体では手法として扱いません。全部「要素（因子）」として表の 1 列にし、「その要素がある時とない時で、勝率と期待値が本当に変わるか」を過去データで測ります。**
- AI が先に「これが手法です」と決めることはしません。決めるのは「いつ・どこで入って・どこで切るか」という機械的なきっかけ（トリガ）だけで、それ以外の条件は 1 つも事前に足切りしません（§2）。

### 1.2 何ができるようになるか（実装されれば）

1. **線・チャネル・波形をコードが全部探す。** ownerさんの線引き条件（期間の最大/最小が起点、20本以上離す、端以外で2回タッチ、近ければタッチ扱い、急な方を優先）はそのまま残し、ペア（上の線＋下の線）や収束チャネル、三尊・逆三尊・ダブルトップ/ボトムを追加で出します。
2. **チャートが目に見えて変わる（早い段階で）。** 前の 6 件と同じ場面を、ローソク足の段と下の波形の段の両方に線を引いて、リンク一覧で渡します。これは過去データ集めより前にやります（§14 フェーズ3）。
3. **エントリー・損切り・利確を必ず図に出す。** 条件がまだ揃っていない時も「予定ENTRY／予定STOP／予定TARGET」とブレイクする価格を描きます。
4. **要素ごとの成績表。** 「上位足が同方向の時」「線が3回以上タッチの時」「確認足がある時」…の勝率・平均利益/平均損失・期待値（スプレッド込み）・件数・ぶれ幅・最大連敗・最大の落ち込みを並べます。要素が重なる数と成績の関係も出します。
5. **高勝率を優先した順位づけ。** コスト後にプラスが残る組み合わせの中で、勝率が高い順に並べます（§5.9）。
6. **円での説明。** 「100回やったら勝ち何回・負け何回、10万円で1回0.5%リスクなら約何円」という形で必ず書きます。数えた取引の実例チャートも 20 枚付けます。
7. **正直な状態表示。** 「機械検査のみ通過／owner目視待ち／owner目視OK」の3段階で、AI が「確認しました」と言うことはできなくします。

### 1.3 何はできないか

- **利益の保証はできません。** 一番ありそうな結果は「スプレッドを引くと残る優位性は見つからない」です。それも「やらない方がいい方法が分かった」という結果です。
- **勝率が高い＝儲かる、ではありません。** 勝率80%でも、+5pips を8回・-25pips を2回なら 10 回で -10pips です。勝率は必ず損益の大きさとセットで出します。
- **AI はチャートを目で見られません。** 線が「見た目として正しいか」を確認できるのは ownerさんの目だけです。コードが証明できるのは「タッチが何回」「実体が線を抜けていない」等の数字だけです。
- **ファンダ（中銀スタンス・要人発言）は 0 円では自動取得できません。** ownerさんが入力しない限り「未供給」と表示し、AI は推測しません。過去検証にも入りません。
- **発注はしません。** ブローカーには接続しません。実際に取引するかどうかは ownerさんが手動で、自分の判断で行います。
- **小さな優位性の確認には年単位かかります。** 1 回あたり +0.1R 未満の優位性は、500 回程度の取引がないと確認できません。月 5〜15 回なら数年です。
- 今ある 7 日分のデータと保存済み 6 件からは、勝率について何も言えません。

### 1.4 ownerさんにお願いすること（詳細は §3）

| いつ | お願い | 目安 |
|---|---|---|
| 最初（フェーズ0） | 手描き画像 7 枚をリポジトリに保存してよいかの返事。教材画像 73 枚の再送（任意） | 数分 |
| 最初（フェーズ0） | 「高勝率優先（利確を近く）」か「RR2.0 優先（利確を遠く）」かの選択（§3 Q1） | 例を読んで選ぶだけ |
| 最初（フェーズ0） | 過去データを手でダウンロードできるか（§3 Q2）。できない場合は線とチャートの改善だけ進みます | 手順書を見て判断 |
| 最初（フェーズ0） | ファンダ未入力の時の扱い（§3 Q3） | 選ぶだけ |
| フェーズ3 | 新しいチャート 6 枚を見て、線ごとに ○／×（「線③は間違い」と返信でも可）。「三尊なのに何もない」と言った場面を教える | 1 場面 2〜3 分 [提案] |
| フェーズ3 | 「線の引き方」説明書（日本語 1 ページ）を読んで直す | 10 分程度 |
| 研究後 | 成績表の結論（日本語 10 行）を読む。実弾は ownerさんの判断 | — |

### 1.5 今までの失敗がどう防がれるか

| 過去の失敗 | 原因 | この設計での防ぎ方 |
|---|---|---|
| 「確認した」と言ったのにしていない | AI の自己申告が検査と結び付いていなかった | 主張台帳（§10.3）。検査ごとに実行コマンドと結果を記録し、AI の報告は台帳の行をそのまま引用する。「検証済み」という語は出力しない |
| 線が少ない／間違った線 | AI に座標感覚がないのに座標を書かせた。線がローソク足と照合されていなかった | 座標は全部コード。AI は候補 ID を選ぶだけ（§9）。線ごとに「実体抜け回数」等を計算して表示（§8.4） |
| 条件を足したら必要な線が消えた | 追加が実質置き換えになっていた | 従来の方式で出る線は必ず残るテスト。場面ごとに「従来 N 本／新 M 本」を表示し、減ったら不合格（§8.4.5） |
| 三尊・収束チャネルを見逃す | 検出器がない／条件が固定 pips | 逆三尊・収束チャネルを追加。惜しくも外れた候補を「頭の高さ不足」等の理由つきで表示（§8.6） |
| 手順が「WAIT」だけ・中身のない理由 | AI が 29 手順を自由記述 | データで決まる手順はコードが事実入りの文を作る（付録B）。AI は選択と物語だけ |
| エントリー・損切り・利確がない | トリガと無関係に文章で書いていた | トリガ／予定プランから必ず数値で描く（§5.2、§9.7） |
| 「勝率」が取引の勝率ではなかった | 30/15pips 固定・時間順無視・コストなし | 1 分足で先に触れた方を判定、スプレッド込みの専用シミュレータ（§5.3）。旧ラベルは「勝率ではない」と表示 |
| チャートがほとんど変わらない／終わらない | 見える成果が最後だった | フェーズ3で見える成果を出し、そこで目視をもらってから先へ進む |
| 言ったことを忘れる／/tmp の成果物が消えた | ファイルに残していなかった | owner要件一覧・決定事項・全ツールをリポジトリに置く（§13）。/tmp に成果物を置かない |
| AI が規則を勝手に決める | 仮説を事実として実装 | 研究表では足切りしない（§2）。ライブ画面の関門は「ドクトリン由来・未検証」と表示し、測定後は実測値を横に出す |

---

## 2. 最重要原則：「どれも確率を上げる要素」

### 2.1 行を消さない規則（全コードに適用）

> **トリガが決めるのは「時刻・売買方向・ENTRY・STOP」だけ。それ以外の条件（線の等級、上位足の一致、収束中かどうか、確認足の種類、リテストの有無、RR、イベント、コスト比）は、研究表の列として記録するだけで、行（＝取引候補）を 1 つも削除しない。**

- 線の等級 A/B（実体抜けの有無）→ 因子 `f_line_grade_a`。トリガは A でも B でも発火する。
- 収束チャネルの中 → 因子 `f_inside_converging`。研究表ではトリガを止めない。
- ブレイク・リテスト・確認足そのものの価値 → 基準トリガ（`B1_TOUCH`、`B2_BREAK`）との比較で測る（§5.2）。
- 関門（上位足・イベント・急変・収束・RR・データ・ファンダ）→ 列 `g_*`。ライブ画面と同じ関数で計算する（§5.5）。

### 2.2 ライブ画面での関門の扱い

ライブの判定ページでは、ドクトリンと ownerさんの 2 つの優先原則（上位足優先・ファンダ優先）に従って関門が状態に上限をかけます。ただし:

1. 各関門に **「ドクトリン由来・未検証」** のラベルを付ける。研究で測定できたら「実測: この関門が閉じている時の期待値 −0.08R（n=412）」のように実測値を横に出す。
2. 関門が上限をかけている時も、**トリガだけならこうなる取引（ENTRY/STOP/TARGET）を必ず表示**し、止めている関門の名前を日本語で出す（§9.7）。
3. 測定の結果、関門に効果がないと分かっても、AI は関門を外さない。外すかどうかは ownerさんの決定（§3 Q10）。

### 2.3 追加のみの原則

- ownerさんの線引き条件（起点＝期間の極値、もう一端は 20 本以上先、端以外のタッチ 2 回相当、許容つき、急な方優先）と、後から残すと決めた 4 つ（スイング/メジャー重み、方向つき判定、ATR 比例許容、上位 K 本）は `OwnerLineRule`（§8.4.1）に固定値として持ち、変更にはテストが落ちる仕組みにする。
- 追加条件（実体抜け数など）は**属性とラベル**として付けるだけで、線を消さない。
- 既存の検査規則 F1〜F16、既存のテスト、既存スキーマの列挙値は変更しない（§15）。

---

## 3. ownerさんに決めてもらうこと

フェーズ0で聞くもの（Q1〜Q5）は、答えが出るまで「既定」で進み、既定で動いていることをページに表示します。

| # | 決めること | 選択肢（メリット／デメリット） | AI の推奨 | 答えるまでの既定 |
|---|---|---|---|---|
| Q1 | **高勝率優先か RR2.0 優先か** | (a) 利確を損切り幅と同じ距離に置く（RR1）: 勝ちやすい／1 回の勝ちが小さく、コストの割合が重い。(b) 利確を 2 倍の距離（RR2、ドクトリン通り）: 勝率は下がる（損益分岐 33%）／1 回の勝ちが大きい。例は §3.1 | **(a) RR1 を主軸**（目標が「勝率が高い方法」なので）。RR2 も常に横に並べて表示 | (b) ドクトリン通り。画面に「owner未決定」と表示 |
| Q2 | **過去データを手でダウンロードできるか** | (a) できる: 勝率の測定に進める／月 1 回の追加ダウンロードが必要。(b) できない: 線とチャートの改善だけ進む。勝率については何も言えない | (a)。まず 1 ファイルだけ落として形式を確認（手順書は §7.1.1） | (b) 扱い（研究フェーズは「データ待ち」） |
| Q3 | **ファンダ未入力の時** | (a) 止めない: 条件が揃えば「条件成立（ファンダ未確認）」と赤ラベルつきで表示／ファンダ優先の原則が弱まる。(b) 止める: ownerさんがスタンスを入力しない限り常に見送り／ほぼ常に見送りになる | (a)。ラベルは消せない仕様にする | (a) |
| Q4 | **手描き画像 7 枚の保存** | 保存すると線検出の基準にできる／個人のスクリーンショットがリポジトリに入る | 保存する | 保存しない（台帳に「owner返事待ち」） |
| Q5 | **「実体が線を抜けていない」を線の必須条件にするか** | (a) ラベルだけ（線は全部残る）。(b) 必須（抜けた線は出さない）: すっきりする／ownerさんの条件で出る線の約半分が消える（事前調査で 52% が実体抜け） | (a)。等級は因子として測ってから再検討 | (a) |
| Q6 | 線の「期間」は何本か | 60 本のみ／60・120・240 本（長い線も出る。線は増える） | 60 は必ず残し、120・240 を追加 | 同左 |
| Q7 | 「急な方」と「起点が極値に近い方」が食い違う時の優先 | 急な方優先（現行）／極値優先 | 現行のまま。並べた例の図をフェーズ3で見て決める | 現行 |
| Q8 | D（最近タッチした線だけ）・E（長い線を重視）を表示の絞り込みに使うか | 使う／使わない（ラベルと因子だけ） | ラベルと因子だけ。オン/オフ両方の図を見せる | 使わない |
| Q9 | 収束の判定（幅がどれだけ縮んだら「収束」か） | 幅が 8 割未満 [提案]／別の値 | アンカー5の図で確認して決める | 8 割 |
| Q10 | 測定で効果がなかった関門を外すか | 外す／残す | 測定結果を見てから | 残す |
| Q11 | D1/W1 のデータが足りない時 | (a) 見送り（ドクトリン :260 通り）。(b) 警告だけで通す | (a)。ライブでは日足を別取得して不足を防ぐ（§9.8） | (a) |
| Q12 | 昇格基準の数字（§5.9）と、最初のリスク割合 | 表の通り [提案]／変更 | 表の通り。リスクは 0.25〜0.5% から | 表の通り |
| Q13 | スプレッドの実測（ownerさんの口座で見える値） | 教えてもらえれば仮定を実測に置き換える | 入力する | 仮定値（§5.3） |
| Q14 | ドクトリン内の食い違い 3 件 | イベント前後 30 分か 60 分か／トレンドラインは 3 ピボットか owner 条件か／上位足レンジは見送りか | 60 分（30 分は因子として記録）／両方を別の生成器として持つ／D1 レンジで H4 が一方向なら可 | 同左 |
| Q15 | Dukascopy の過去ファイル（bid/ask 両方あり）を使うか | 使う: スプレッドを実測できる／配布元がブローカー | 使わない（既定） | 使わない |
| Q16 | SPEC.md の更新、孤立 PNG 110 枚の削除、`.gitignore` と追跡ファイルの食い違い | 実施／保留 | 提案書を見てから | 保留 |

### 3.1 Q1 の例（数字は説明用の架空の値です）

前提: 口座 10 万円、1 回のリスク 0.5% = 500 円（これを 1R と呼びます）。コストは 1 回あたり 0.15R と仮定。

| | RR1（高勝率型） | RR2（ドクトリン型） |
|---|---|---|
| 仮の勝率 | 60% | 40% |
| 100 回の内訳 | 勝ち 60 回 ×(+1R)、負け 40 回 ×(−1R) | 勝ち 40 回 ×(+2R)、負け 60 回 ×(−1R) |
| コスト前 | +20R | +20R |
| コスト（100 回 × 0.15R） | −15R | −15R |
| 残り | +5R ＝ 約 +2,500 円 | +5R ＝ 約 +2,500 円 |
| 連敗の体感 | 短め | 長め（10 連敗前後も普通に起こる） |
| 損益分岐の勝率（コスト前） | 50% | 33% |

同じ「+5R」でも、RR1 は勝率 55% に落ちるとマイナス（+10R−15R）、RR2 は勝率 35% に落ちるとマイナス（+5R−15R）です。どちらも保証はなく、実際の勝率は測るまで分かりません。

---

## 4. 能力宣言（全ページの先頭に自動生成）

`src/fx_monitor/tools/capability.py` が実行状態 `RunState`（付録A）から生成します。`RunState()` の既定値はすべて悲観側（未取得・なし）で、テストは「各フィールドを変えると対応する 1 行だけが変わる」「既定状態では ○ も OK も出ない」ことを確認します。

```
【このシステムができること／できないこと】(自動生成)
・目的：勝率が高く地味に増える方法を「探して、正直に測る」こと。線や判定文はそのための手段です。
・トレンドライン、ブレイク、リテスト、三尊、MA、フィボ、上位足…どれも単体では手法ではなく
  「確率を上げる要素」です。測るのは「要素があると本当に勝率と期待値が上がるか」です。
・勝率だけでは儲かりません。勝率80%でも +5pips×8回、-25pips×2回なら10回で -10pips です。
  必ず 勝率・平均利益/平均損失・期待値(コスト込み)・件数・ぶれ幅・最大の落ち込み・最大連敗 を並べます。
・「高勝率」と「RR2.0以上」は両立しにくい関係です(損益分岐勝率：RR1で50%、RR2で33%、コスト前)。
・利益は保証できません。一番ありそうな結果は「コスト後に残る優位性は見つからない」です。
・観測専用です。発注しません。実弾はownerが手動・自己判断で行います。
・AIはチャートを目で見られません。座標・計算・探索はコード、AIは候補の選択と説明だけ。
  線が見た目で正しいかを確認できるのはownerの目視だけです。
データ: {M1期間|未取得} / 品質 {OK|NG|未検査} / H1 {○×} H4 {○×} D1 {○×} W1 {○×}
スプレッド: {owner実測 x pips|仮定 x pips を全取引から差引}
予定イベント: {今週分 取得○|取得失敗} / 過去分 {出典つき n 件|未適用}
中銀スタンス・要人発言(手順1,4): {owner入力あり|未供給 → AIは推測しません}
為替介入帯(手順3): EUR/USDは対象外 / ストップ溜まり(手順18): 推定であり実測ではない
検査: 機械検査 {n}/{N} 通過（線の見た目・画像の正しさは機械検査の対象外）/ 目視 {未|OK|NG}
統計: 試した仮説 {k} 件 / ロックボックス開封 {m}/3 回 / 証拠段階: {なし|段階名}
主軸の出口: {RR1|RR2}（{owner決定|owner未決定・ドクトリン既定}）
```

既存の透かし文字列「観測専用 / READY通知不可 / 売買未使用」（`render/entry_chart.py:463` 付近）は全ページで維持します。

---

## 5. 背骨：要素を測る研究ループ

### 5.1 研究の問い

1. 少数の固定した**トリガ**（機械的なきっかけ）を全履歴で発火させる。
2. トリガ 1 件 = 1 行の**因子表**を作る。ドクトリンの全要素と全関門が列。値はトリガ足 `k` の時点で分かる情報だけで計算。
3. 各因子の**上乗せ効果**（ある時とない時の勝率・期待値の差）、**重なった数と成績の関係**、**重なり数の閾値**を、設計用データで求め、別期間のデータで 1 回だけ確かめる。

### 5.2 トリガ（5 種。うち 2 種は比較用の基準）

`X` = トリガ時間足（M5 / M15 / H1）。`NEXT_TF = {"M5":"M15","M15":"H1","H1":"H4"}`。`atr[j]` = `X` の ATR14（§8.1.2）。トリガが参照できる対象（Object、§8.2）は「`X` の対象」「`HTF_SR`」「`ROUND`」で、`trigger_eligible`（§8.3）が真のものだけ。等級 A/B は問わない。収束チャネルの中でも発火する。上位足の方向も問わない。

表記は「抵抗線を上に抜く／支持線で反発する」LONG 側。SHORT は上下を鏡写し。`L(j)` = 対象の足 `j` での価格、`thr(j)` = ブレイク閾値（§8.3）。

| ID | 何を測るための基準か | 発火条件（足 `k` の終値確定時） | 方向 | STOP |
|---|---|---|---|---|
| `B1_TOUCH` | 「触れただけ」の基準 | 状態 `INTACT` の対象で、足 `k` がタッチ足で、`k-3..k-1` にタッチ足がない | SUP→LONG、RES→SHORT | `min(L(k), l[k]) − 0.5×atr[k]` |
| `T3_REJECTION` | 確認足の価値（B1 との差） | `B1_TOUCH` の足を `j` として、`k` は `j..j+3` のうち確認足（§8.7.2 の 3 形のいずれか、対象から離れる向き）を満たす最初の足。なければ発火なし | 同上 | `min(L(k), min(l[j..k])) − 0.5×atr[k]` |
| `B2_BREAK` | 「抜けただけ」の基準 | 対象が足 `k` で `BROKEN` になった（`k = break_i`） | 抜けた向き | `min(L(k), l[k]) − 0.5×atr[k]` |
| `T2_BREAK_CONFIRM` | 次の足が続くことの価値（B2 との差） | `k = break_i + 1`、`c[k] > c[break_i]` かつ `c[k] > L(k) + thr(k)` | 抜けた向き | `min(L(k), l[break_i], l[k]) − 0.5×atr[k]` |
| `T1_BREAK_RETEST` | リテスト＋確認の価値（B2 との差） | 対象の状態が足 `k` で `CONFIRMED` になった（`k = confirmed_i`、§8.7） | 抜けた向き | `min(L(k), min(l[first_retest_i..k])) − 0.5×atr[k]` |

共通規則:

- **ENTRY** = 足 `k+1` の始値（シミュレータが 1 分足から決める。`Trigger` は価格を持たない）。
- **足 `k` と `k+1` は実データの足**（合成足でない、§7.2）で、`k+1` の始値時刻は `k` の終値時刻から 1 本分以内。満たさない時は結果 `NO_ENTRY` で記録。
- **週の最初の 2 時間・最後の 2 時間**（NY 時間 日曜 17:00〜19:00、金曜 15:00〜17:00）に ENTRY が来るトリガは `NO_ENTRY` で記録。
- **時間切れ**: トリガ足から M5 は 96 本、M15 と H1 は 48 本後の足の終値時刻。シミュレータはその時刻以降の最初の 1 分足で決済。
- **週末**: 金曜 16:55（NY）で強制決済。
- **同じ足の重複**: 同じ `(kind, tf, side, k)` のトリガが複数の対象から出たら、並び順 `(−menu_score, object_id)` の先頭を代表にし、残りは `dup_of = 代表の id` を付けて記録（主要統計から除外、行は残す）。
- **建玉の重なり**: 出口ごとに判定するので `SimResult.overlap` に持つ（§5.3）。
- 関門は発火を止めない。関門の値は列として記録する（§5.5）。

出口（全トリガを 3 通りすべてで計算。選ばない）:

- `X_RR1`: 利確 = 1.0R（高勝率型）。
- `X_RR2`: 利確 = 2.0R（ドクトリン :352）。
- `X_STRUCT`: 反対側の最も近い対象（状態 `INTACT`、`trigger_eligible`、時間足は `X` か `NEXT_TF[X]`、足 `k` での価格で比較）が 1.0R 以上離れていればそこ。なければ結果 `NO_TARGET`（X_STRUCT の統計から除外、行は残す）。

基本構成は 5 トリガ × 3 出口 × 3 時間足 = 45。これ以上増やす時は必ず登録簿（§5.6.2）に追記する。

```python
# src/fx_monitor/research/triggers.py
TriggerKind = Literal["B1_TOUCH", "T3_REJECTION", "B2_BREAK", "T2_BREAK_CONFIRM", "T1_BREAK_RETEST"]

@dataclass(frozen=True)
class Trigger:
    id: str                 # f"{kind}-{tf}-{t_close_k}-{object_id}"
    kind: TriggerKind
    tf: Literal["M5", "M15", "H1"]
    k: int                  # トリガ足の index（tf の BarArray 上）
    t_close_k: int          # 足 k の終値時刻 (epoch 秒, UTC)
    side: Literal["LONG", "SHORT"]
    object_id: str
    object_kind: str
    stop: float             # チャート(bid)上の価格
    atr_pips: float
    timeout_t: int          # 時間切れ時刻 (epoch 秒)
    dup_of: str | None

def find_triggers(view: AsOfView, menu: StructureMenu, tf: str) -> list[Trigger]
# asof の足 k で新しく発火したトリガだけを返す。並びは (kind, object_id)。
```

### 5.3 コスト込みシミュレータ

```python
# src/fx_monitor/research/sim.py
@dataclass(frozen=True)
class CostModel:
    spread_day_pips: float = 0.6        # UTC 07:00-20:00            [提案]
    spread_night_pips: float = 1.0      # それ以外                    [提案]
    spread_rollover_pips: float = 2.5   # NY 16:55-18:05、NY 日曜 17:00-19:00、出典つきイベントの前後5分 [提案]
    slip_entry_pips: float = 0.2        # [提案]
    slip_stop_pips: float = 0.5         # [提案]
    multiplier: float = 1.0             # スプレッドとスリッページの両方に掛ける。報告は 1.0 / 1.5 / 2.0

ZERO_COST = CostModel(0.0, 0.0, 0.0, 0.0, 0.0, 1.0)

SimOutcome = Literal["TARGET", "STOP", "TIMEOUT", "WEEKEND", "NO_DATA", "NO_ENTRY", "NO_FILL", "NO_TARGET"]

@dataclass(frozen=True)
class SimResult:
    trigger_id: str; exit_rule: str; cost_multiplier: float
    outcome: SimOutcome
    entry_fill: float | None; exit_fill: float | None; entry_t: int | None; exit_t: int | None
    risk_pips: float | None; target: float | None
    r: float | None; pips: float | None          # コスト込みの実現値
    bars_held_m1: int; mae_r: float | None; mfe_r: float | None
    ambiguous: bool; overlap: bool

def spread_pips(t_utc: int, cost: CostModel, events: EventSet | None) -> float
def simulate(trigger: Trigger, exit_rule: str, m1: BarArray, cost: CostModel,
             events: EventSet | None, struct_target: float | None) -> SimResult
```

`spread_pips` の優先順位: (1) 出典つきイベントの前後 5 分、または NY 時間 16:55〜18:05、または NY 日曜 17:00〜19:00 → `rollover`、(2) UTC 7 時以上 20 時未満 → `day`、(3) それ以外 → `night`。すべて `multiplier` を掛ける。

約定規則（履歴は bid 価格と仮定。`sp` = その 1 分足の時刻でのスプレッド価格幅、`se`/`ss` = スリッページ価格幅）:

1. ENTRY の 1 分足 = `t >= trigger.t_close_k` の最初の実 1 分足。10 分以内になければ `NO_DATA`。
2. **LONG**: `entry_fill = o + sp + se`。`entry_fill <= stop` なら `NO_FILL`。`risk = entry_fill − stop`。`target = entry_fill + K×risk`（bid で判定）。
   - 損切り: bid の `l <= stop` で成立。`exit_fill = min(stop, その足の o) − ss`。
   - 利確: bid の `h >= target` で成立。`exit_fill = target`（有利な方向のずれは付けない）。
   - 時間切れ・週末: `exit_fill = c`（bid）。
3. **SHORT**: `entry_fill = o − se`。`entry_fill >= stop` なら `NO_FILL`。`risk = stop − entry_fill`。`target = entry_fill − K×risk`（ask で判定）。
   - 損切り: `h + sp >= stop` で成立。`exit_fill = max(stop, o + sp) + ss`。
   - 利確: `l + sp <= target` で成立。`exit_fill = target`。
   - 時間切れ・週末: `exit_fill = c + sp`。
4. ENTRY の足から時刻順に 1 分足を進め、先に成立した方で決まる。ENTRY の足自体も判定対象。
5. 同じ 1 分足で損切りと利確が両方成立する時は `STOP`、`ambiguous=True`。
6. `r = (exit_fill − entry_fill) / risk`（LONG）、`(entry_fill − exit_fill) / risk`（SHORT）。`pips = r × risk_pips`。
7. `overlap`: 同じ `(kind, tf, side, exit_rule)` の代表トリガ（`dup_of is None`）の前の取引が、この取引の `entry_t` の時点でまだ決済されていなければ `True`。主要統計から除外、行は残す。
8. コスト前の値は同じ関数を `ZERO_COST` で呼んで得る（別の列 `r_zero`）。
9. `K` = 1.0（X_RR1）、2.0（X_RR2）。X_STRUCT は `struct_target` を使い、LONG なら `struct_target − entry_fill >= 1.0×risk` でなければ `NO_TARGET`。

数値例（テスト fixture `tests/research/fixtures/sim_examples.json` にそのまま入れる。pip = 0.0001）:

| 例 | 入力 | 期待値 |
|---|---|---|
| LONG 利確 | `o=1.10000`、sp=0.6、se=0.2、`stop=1.09908`、X_RR1、後続足の bid 高値 1.10110 | `entry_fill=1.10008`、`risk_pips=10.0`、`target=1.10108`、`outcome=TARGET`、`r=+1.0`、`pips=+10.0` |
| LONG 損切り | 同上で後続足の bid 安値 1.09900（始値 1.09950）、ss=0.5 | `exit_fill=1.09903`、`pips=−10.5`、`r=−1.05` |
| SHORT 窓あけ損切り | `o=1.10000`、se=0.2、`stop=1.10098`、次の足が `o=1.10110` で開く、sp=0.6、ss=0.5 | `entry_fill=1.09998`、`risk_pips=10.0`、`exit_fill=1.10121`、`pips=−12.3`、`r=−1.23` |
| 同一足 | LONG で 1 本の 1 分足が `l<=stop` かつ `h>=target` | `outcome=STOP`、`ambiguous=True` |

勝ちは 2 通りで報告: 「利確到達率」（`outcome==TARGET` の割合）と「`r > 0` の割合」。時間切れの割合と時間切れの平均 R も必ず併記する（時間切れの小さなプラスで勝率が膨らむのを隠さない）。

既存の `corpus/outcome.py` は勝率の根拠には一切使わない（ENTRY/STOP/TARGET・時間順・コストを見ていないため。outcome.py:83-87, :105, :117-130）。

### 5.4 因子表

```python
# src/fx_monitor/research/factors.py
def compute_factors(view: AsOfView, menu: StructureMenu, trg: Trigger,
                    events: EventSet | None, prefs: OwnerPrefs) -> dict[str, int | float | str | None]
```

- `None` = 計算不能。偽としては扱わない。
- 二値因子は「ドクトリンが有利と言う向き」を 1 にする。
- 読んでよいのは足 `k` 以前の情報だけ。
- 出力: `data/research/runs/<run_id>/factor_table.csv`（トリガの列＋因子＋関門＋出口ごとの結果）。浮動小数は `%.10g`、改行 `\n`、行は `trigger.id` 昇順。
- 因子の一覧・型・二値化の規則・式は **付録C** に全部書いた。実装者は付録Cをそのまま `research_state/prereg/factors_v1.json` に写す（項目: `name`, `name_ja`, `type`, `binarize`, `formula`, `doctrine_line`, `source: doctrine|owner|design_default`）。
- 手順 1・3・4 は因子にしない（手順 3 は EUR/USD では対象外、スタンスと発言は 0 円のデータがない）。

### 5.5 関門（研究では列、ライブでは上限）

```python
# src/fx_monitor/research/gates.py   （judgement はここを import する。関門の計算は 1 か所だけ）
GateKey = Literal["g_htf", "g_event", "g_crisis", "g_convergence", "g_rr", "g_data", "g_fund"]
@dataclass(frozen=True)
class GateResult:
    key: GateKey; state: Literal["PASS", "BLOCK", "UNKNOWN"]
    status_cap: str | None        # §9.6 の StatusV3 のいずれか
    reason_ja: str; source: Literal["doctrine", "owner"]; measured_lift_ja: str | None

def shock(view: AsOfView) -> bool | None
def evaluate_gates(view: AsOfView, menu: StructureMenu, side: Literal["LONG", "SHORT"] | None,
                   planned_rr: float | None, calendar: CalendarResult, fund: FundInput | None,
                   prefs: OwnerPrefs) -> list[GateResult]
```

| 関門 | 規則 | 上限 |
|---|---|---|
| `g_htf`（上位足優先） | W1/D1/H4/H1 の Dow 状態のどれかが `UNKNOWN` → UNKNOWN（Q11 が (b) の時は D1/W1 の UNKNOWN は PASS＋警告）。`side` が H4 か D1 の Dow と逆（UP に対し SHORT、DOWN に対し LONG）→ BLOCK。D1/W1 の水準か丸い数字が進行方向の `3 × H1 の ATR14` 以内 → BLOCK。H4 が `RANGE`/`BROKEN` → PASS だが上限 `WAIT_BREAKOUT`。D1 が RANGE で H4 が一方向なら PASS（Q14） | HOLD（UNKNOWN の時は UNKNOWN） |
| `g_event`（ファンダ優先・予定） | 重要度 HIGH の USD/EUR イベントが前後 60 分以内 → BLOCK。カレンダー取得失敗 → UNKNOWN「カレンダー未取得のため判断不能」。研究では出典つき履歴がなければ `None` | WAIT_EVENT_CLEAR ／ UNKNOWN |
| `g_crisis` | `shock(view)` = 直近 3 本の完成 H1 足の（最高値−最安値）が `3 × H1 ATR14` 以上 → BLOCK。因子 `f_shock_clear` は同じ関数の否定 | HOLD |
| `g_convergence`（owner L9） | 現在値が有効な `CONVERGING` チャネルの 2 本の線の間 → BLOCK（方向不明） | WAIT_BREAKOUT、`side` 表示は NEUTRAL |
| `g_rr` | `planned_rr`（予定利確距離 ÷ 予定損切り距離、コスト前）が `rr_min` 未満 → BLOCK。`rr_min` = 1.0（主軸の出口が X_RR1 の時）／2.0（X_RR2・X_STRUCT の時）。コスト込み RR は表示のみ | HOLD |
| `g_data` | 品質不合格、最後の足が未完成、必要な時間足・指標の不足 | UNKNOWN |
| `g_fund` | スタンス未入力または期限切れ → UNKNOWN。Q3 が (a) なら上限はかけず `fund_unconfirmed=True`（赤ラベル）。(b) なら上限 HOLD | なし／HOLD |

研究表では各関門を `g_*` 列に 1（PASS）/0（BLOCK）/`None`（UNKNOWN）で記録し、H2（§5.6.3）で因子と同じ方法で効果を測る。`g_fund` は履歴がないので研究表では常に `None`、報告に「ファンダ優先は過去検証では未適用」と印字する。

### 5.6 分析と過剰適合の防止

#### 5.6.1 期間の分割

```python
# src/fx_monitor/research/splits.py
@dataclass(frozen=True)
class Splits:
    usable_start: str; design_end: str; validation_end: str; freeze_date: str   # ISO 日付 (UTC)
def load_splits(path: Path = Path("research_state/prereg/splits_v1.json")) -> Splits
def split_of(t_utc: int, splits: Splits) -> Literal["WARMUP", "DESIGN", "VALIDATION", "LOCKBOX", "FORWARD"]
```

- `usable_start` = 取り込んだ履歴の最初の日 + 156 週（W1 の助走）。
- `freeze_date` = `splits_v1.json` を最初に書いた時点で `MANIFEST.json` にある最後の 1 分足の UTC 日付。
- 履歴が 2010 年からある場合: DESIGN = `usable_start`〜2018 年末、VALIDATION = 2019〜2022 年末、LOCKBOX = 2023 年〜`freeze_date`、FORWARD = それ以降。
- 履歴が短い場合: `usable_start`〜`freeze_date` を日付で 60% / 20% / 20%。
- **昇格に必要な最小履歴は 10 年**（助走 3 年を除いて DESIGN 5 年以上・VALIDATION 3 年以上・LOCKBOX 2 年以上）。足りない時は研究は実行できるが、全報告に **「参考・昇格不可（データ期間不足）」** を印字し、段階は「候補」より先に進めない。
- 分割ファイルは最初の実行より前に書き、以後変更しない。

**ロックボックスの物理的な隔離**: `fx-monitor-build --split DESIGN` は DESIGN の終わりまでしかシミュレートしない。VALIDATION は `--split VALIDATION` を明示した時だけ。LOCKBOX の結果は `fx-monitor-research-lockbox --open <rule_id>` だけが、別ファイル `data/research/lockbox/<rule_id>.csv` に書く。開封は `research_state/lockbox_log.jsonl` に追記。**開封は生涯 3 回まで**。4 回目はコードが拒否し、以後の昇格は FORWARD データだけで行う。

#### 5.6.2 登録簿

`research_state/registry.jsonl`（コミット対象。`data/` は `.gitignore:34` で無視されるので置かない）。分析 1 回ごとに `{run_id, date, git_sha, config_hash, data_manifest_hash, split, hypothesis_id, n_tests_in_run, cumulative_tests}` を追記。累計は全報告に「これまでに試した仮説の数」として印字。

#### 5.6.3 分析の順番（`research/analysis.py`）

**主構成（事前登録）**: 時間足ごとに 1 つ、`(T1_BREAK_RETEST, 主軸の出口)`。主軸の出口は Q1 の答え（未回答なら X_RR2）で、`research_state/prereg/primary_v1.json` に最初の実行前に書く。それ以外の構成の結果は「探索」と表示し、規則づくりには使えない。

1. **H0 基準**: 全 45 構成について、絞り込みなしの成績。横に「腕なし」の参考を 2 つ並べる — (i) 同じ時刻で方向だけランダム、(ii) ランダムな足で同じ ATR 比の損切り・利確（各 200 回、seed 0〜199、足は同じ週の中から一様に選ぶ）。
2. **H0b トリガの比較**: `T3 − B1`、`T2 − B2`、`T1 − B2` の期待値の差（時間足ごと、主軸の出口）。これが「確認足」「次の足の継続」「リテスト」という要素そのものの実測。9 検定として登録簿に数える。
3. **H1 ドクトリンの数え上げ（当てはめなし）**: `c_triple`（0〜3）と `c_five`（0〜5）の値ごとの勝率・期待値。傾きの検定は「値に対する期待値の回帰の傾き」を週ブロック・ブートストラップして 95% 区間を出す。「重なるほど勝つ」というドクトリンの主張を直接確かめる。
4. **H2 因子ごとの上乗せ（DESIGN のみ、主構成のみ）**: 付録C の二値化後の列（関門 `g_*` を含む）1 つにつき検定 1 つ。検定族は「全列 × 3 時間足」（約 40 × 3）で Benjamini–Hochberg（q = 0.10）。各列について: あり/なしの件数、勝率、期待値、差と 95% 区間（`block_bootstrap_diff`）、p 値（`block_permutation_p`）。**「支持」** の条件は全部:
   - BH で採択。
   - 期待値の差が +0.05R 以上、かつ差の下限 > 0（勝率だけの上昇は不可）。
   - あり側・なし側とも 300 取引以上、かつ取引のある週が 100 週以上。
   - 年別の符号: 両側とも 30 取引以上ある年のうち `ceil(2/3 × 年数)` 以上で差が正。該当年は最低 4 年。
5. **H3 重なりの曲線**: `score` = 支持された因子のうち成立している数（重みは全部 1。係数の当てはめなし）。支持が 8 個を超えたら差の下限が大きい順に 8 個。支持因子のどれかが `None` の行は除外し、除外率を印字。score の値ごとに勝率・期待値・月あたり取引数の表と図。単調かどうかは見たまま書く。
6. **H4 閾値**: 主構成について、閾値 `X`（最大 8 通り）のうち「コスト ×1.5 で期待値の下限 > 0、かつ月 4 取引以上」を満たす最小の `X`。選べるのは `X` だけで、構成は選べない。評価した `X` の数だけ登録簿に数える。該当なしなら「候補なし」と書いて次の登録済み仮説へ。候補規則は `research_state/rules/<rule_id>.json`（付録A `RuleFile`）に固定。
7. **検証**: 固定した規則を VALIDATION に 1 回だけ適用。
8. **ウォークフォワード（DESIGN 内）**: DESIGN の 6 年目以降の各年 `Y` について、`Y` より前だけで手順 4〜6 をやり直し、得た規則を `Y` に適用。その年の取引が 30 以上で期待値 > 0 なら「正」。
9. **頑健性（DESIGN のみ）**: 事前に名指しした 5 つの数字 — `k_tol`、ブレイク 0.3×ATR、STOP 0.5×ATR、リテスト待ち 36 本、確認足の実体 1.0×ATR — をそれぞれ ±20% 動かし、規則の期待値が正のままか。10 回分を登録簿に数える。
10. **因子の対**: 事前に並べた 10 組だけ、各マス 100 取引以上、「探索のみ・根拠ではない」と表示。規則には使わない。

コードで強制する上限: 検証に進める候補規則は最大 3、決定木・係数の当てはめ・パラメータ格子は禁止、パラメータを変えると `config_hash` が変わり新しい登録が必要、n < 30 のマスは表示しない、n < 100 は「参考（件数不足）」。

#### 5.6.4 統計関数（`research/stats.py`）

取引は互いに独立ではない（同じ値動きから複数のトリガ、上位足の状態は何週間も同じ）ので、区間と p 値はすべて **ISO 週を 1 かたまり** として計算する。

```python
def week_ids(t_utc: np.ndarray) -> np.ndarray                      # ISO 年*100 + 週
def block_bootstrap_mean(x: np.ndarray, block_ids: np.ndarray, n: int = 2000, seed: int = 0) -> tuple[float, float, float]
    # 週を復元抽出し、選ばれた週の全行で平均。返り値 (平均, 2.5%点, 97.5%点)。勝率は x に 0/1 を渡す
def block_bootstrap_diff(x: np.ndarray, flag: np.ndarray, block_ids: np.ndarray, n: int = 2000, seed: int = 0) -> tuple[float, float, float]
    # mean(x[flag==1]) − mean(x[flag==0]) を同じ週抽出で
def block_permutation_p(x: np.ndarray, flag: np.ndarray, block_ids: np.ndarray, n: int = 2000, seed: int = 0) -> float
    # 週の並びを円環としてずらし（ずらし量は 1..週数−1 から一様）、flag を週ごと付け替える。
    # 片側 p = (1 + #{diff_perm >= diff_obs}) / (n + 1)
def bh_fdr(pvals: Sequence[float], q: float = 0.10) -> list[bool]
def max_drawdown_r(r: np.ndarray) -> float                         # 累積 R の最大下落（正の数）
def longest_losing_streak(r: np.ndarray) -> int                    # r <= 0 の最長連続
def profit_factor(r: np.ndarray) -> float                          # 正の合計 / |負の合計|。負がなければ inf
def block_drawdown_quantiles(r: np.ndarray, block_ids: np.ndarray, n_trades: int, sims: int = 5000, seed: int = 0) -> dict[str, float]
    # 週を復元抽出して n_trades に達するまで連結し、最大下落を計算。返り値キー "p50","p95","p99"（単位 R）
def wilson_ci(wins: int, n: int, z: float = 1.96) -> tuple[float, float]   # 参考表示のみ（独立を仮定するため主要判定には使わない）
def summarize(rows: Sequence[SimResult], t_utc: np.ndarray) -> Stats       # Stats は付録A
```

既知の答えでのテスト: `wilson_ci(60, 100)` ≈ `(0.502, 0.691)`（小数 3 桁）、`max_drawdown_r([1,-1,-1,1,-1])` = 2.0、`longest_losing_streak([1,-1,-1,0,1])` = 3、`profit_factor([2,-1,1,-1])` = 1.5、`bh_fdr([0.001,0.04,0.5], 0.10)` = `[True, True, False]`。

**必要な件数の目安**（報告に常に印字）: 勝率 60% のぶれ幅は、独立な 100 件で約 ±10 点、370 件で約 ±5 点、1000 件で約 ±3 点。取引がかたまって起きる分、実際はこれより広い。

#### 5.6.5 報告（`research/report.py`）

出力は `docs/research/report_<run_id>.html`（日本語）と `report.json`。

**先頭の固定欄（日本語・10 行以内・専門用語なし）**:

```
結論: {使える候補あり | まだ不明 | 使えない}（根拠の段階: {候補|検証通過|…}）
100回取引した場合の例: 勝ち {a} 回・負け {b} 回・時間切れ {c} 回、合計 約 {p} pips
10万円で1回0.5%リスクなら: 約 {y} 円（悪い場合 {y_lo} 円 〜 良い場合 {y_hi} 円）
最悪の連敗(過去): {s} 回 ／ 最大の落ち込み(過去): 約 {d} 円
この数字の当てにならなさ: {n} 回・{w} 週分のデータ。勝率は {lo}%〜{hi}% のどこかです。
コストを1.5倍にすると: {…}  ／ イベント回避: {出典つき n 件で適用|未適用} ／ ファンダ優先: 過去検証では未適用
これまでに試した仮説の数: {k}（多いほど「たまたま」の当たりが混ざります）
```

**順位表**: コスト ×1.5 で期待値の下限 > 0 の規則だけを、勝率（`r > 0` の割合）の高い順に並べる。勝率の下限が「損益分岐勝率 + 3 点」**[提案]** に届かない規則には「勝率の線に未達」と表示（損益分岐勝率 = `1 / (1 + 実現RR)`、実現RR = 平均勝ち R ÷ 平均負け R の絶対値）。

**実例ギャラリー**: 数えた取引から乱数（seed 0）で 20 件（勝ち 10・負け 10、足りなければある分）を選び、ENTRY/STOP/TARGET と参照した線を描いたチャートを付ける。ownerさんが「自分が知っている形か」を目で確かめるため。

**本体**: 規則 × 分割ごとに `Stats` の全項目を、コスト 1.0 / 1.5 / 2.0 倍で。内訳は セッション、時間帯、H4/D1 の方向、イベントの近さ、年、時代（2010–2014 / 2015–2019 / 2020 以降。昔はスプレッドが広かったため）、ボラティリティ 3 分位。

**完全性検査**: `report.assert_complete(report_json)` は、キー `win_rate` を持つ辞書が `n, n_weeks, win_ci, target_hit_rate, share_timeout, realised_rr, breakeven_win_rate, exp_r, exp_r_ci, max_dd_r, longest_losing_streak, cost_multiplier` のどれかを欠くと例外。勝率だけの表示は作れない。

### 5.7 パイプライン自身の検査

| 検査 | 内容 | 実行 |
|---|---|---|
| 切り詰め不変 | `rng = np.random.default_rng(0)`、asof を `range(1500, n−1)` から 200 個。`menu_json(build(full, asof=i)) == menu_json(build(full.slice(0, i+1), asof=i))`（slice は index 0 から）。メニュー・状態・トリガ・因子すべて | pytest |
| 未来差し替え | 足 `i` より後を別 seed の続きに差し替えても、`i` 時点の出力が同じ（乗算ノイズは使わない） | pytest |
| コールドスタート同等 | 200 個の asof で、「直近 `W=1500` 本だけを流した結果」と「全履歴を流した結果」のメニュー・状態・トリガが一致（§8.8）。不一致なら `W` を増やす。テストは緩めない | pytest（slow） |
| キャッシュ＝再生 | `StructureCache` の状態が `replay_state` と一致 | pytest |
| 無作為データ（総量） | `synth.random_walk_m1(n_days, seed)`（1 分あたり σ = 0.8 pip）で seed 0〜4、各 5,000 トリガ以上。`ZERO_COST`・X_RR1・`ambiguous` 除外で `|mean(r)| <= 0.04`。コストありでは `mean(r) < mean(r_zero)`。`ambiguous` の割合 < 2% | `fx-monitor-build --null`（pytest 既定からは外す） |
| 無作為データ（因子） | 実または合成の因子表で、結果列を週ブロック内でかき混ぜて H2 を 50 回（seed 0〜49）。支持因子が 0 個の回が 40 回以上 | 同上 |
| 仕込み検出 | 合成因子表（2,000 行以上）で `f_planted==1` の行の勝ちを確率 0.65 に設定（seed 0）。H2 が `f_planted` を支持し、他の支持は 1 個以下 | pytest（slow） |
| 決定性 | 同じ入力で 2 回ビルドし `factor_table.csv` の SHA-256 が一致 | `fx-monitor-build` |
| 事前登録の順序 | `git log --format=%ct -1 -- <path>` で prereg ファイルが登録簿の最初の行より前 | `fx-monitor-verify` の主張 `PREREG_BEFORE_RESULTS` |

性質テストは numpy の固定 seed で 200 ケース回す（hypothesis は依存に入れない）。

### 5.8 LLM も 1 つの要素として測る

LLM の `would_take` と `grade`（§9.4）は因子表に結合し、他の因子と同じ方法で測る（取る／見送るの期待値の差、同じ score の中での差）。

- 根拠として数える行の条件: (1) トリガ時刻が判定モデルの知識の締め日より後、(2) 判定時に結果が未確定、(3) 判定がフォワード記録の連鎖に入っている。
- モデルの締め日は `owner_inputs/models.json`（`{"<モデル名>": {"knowledge_cutoff": "YYYY-MM-DD"}}`）に ownerさんが入れる。未登録のモデルは `evidence="CONTAMINATED"`。実装者（AI）が締め日を推測して書いてはいけない。
- 古い履歴への判定は「参考」表示のみ。モデルが変わったら別系列。
- 採用条件: 取る−見送るの差の下限 > 0、両側 100 件以上。何も足さない可能性も十分ある。
- ライブ判定とバッチのトリガの照合: 種類・時間足・方向が同じで `|t_close_k の差| <= その時間足 1 本分`。照合できなかった行は件数を報告する（黙って捨てない）。

### 5.9 フォワード観察と昇格

- **厳密なフォワード（月次）**: ownerさんが新しい月の 1 分足を入れ、`fx-monitor-research-forward --rule <id>` が固定規則を適用して `research_state/forward/<rule_id>.csv` に追記。
- **ライブ観察（参考値）**: 判定フローがライブのトリガを全部（関門で止まったものも）、結果が出る前に `research_state/forward/triggers.jsonl` に追記。行 = `{seq, prev_sha256, payload}`、ハッシュは `json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))` の SHA-256、最初の行の `prev_sha256` は 0 を 64 個。`fx-monitor-forward-check` が連鎖を再計算する。
- **ライブとバッチの突き合わせ**: 月次バッチのたびに照合率を出す。直近 3 か月の照合率が 80% 以上の間だけライブページに過去成績（`score_history`）を表示し、下回ったら「統計は参考外（ライブデータ不一致）」。ライブの行は昇格の統計に入れない（テストで保証）。
- **owner記録**: `owner_inputs/owner_log.csv`（列 `t_utc,trigger_id,would_take,spread_pips,note`）。ownerさんの取る/見送るも因子になり、スプレッドの実測は仮定を置き換える。

**証拠の段階 [提案・Q12]**（状態ラベルだけ。発注機能は存在しない）:

| 段階 | 条件 |
|---|---|
| 1 候補 | DESIGN: 300 取引以上・100 週以上、コスト ×1.5 で期待値の下限 > 0、期待値 +0.05R 以上 |
| 2 検証通過 | VALIDATION（1 回適用）: 150 取引以上・50 週以上、期待値 > 0 かつ下限 > −0.05R、損益比（profit factor）1.15 以上、30 取引以上ある年の 75% 以上（最低 3 年）で正、頑健性 10 回すべて正、ウォークフォワードの 70% 以上が正 |
| 3 ロックボックス通過 | 開封 1 回: 100 取引以上・30 週以上、コスト ×1.5 で期待値 > 0 |
| 4 外部データ総合 | VALIDATION＋LOCKBOX＋FORWARD の合算: 400 取引以上・100 週以上、コスト ×1.5 で期待値の下限 > 0、期待値 +0.05R 以上、損益比 1.15 以上。FORWARD 単独で 6 か月以上・60 取引以上、期待値が合算の下限以上。ownerさんの実測スプレッドがコスト仮定以下。主軸が高勝率型（Q1=a）なら、合算の勝率の下限が損益分岐勝率 + 3 点以上 |
| 5 証拠基準を満たした（判断はowner） | 段階 4、§5.7 の検査が同じ git SHA で通過、`owner_inputs/ack.json` の `risk_sheet_read_at` がある |

- 段階 3・4 を点推定だけで判定しないのは、優位性ゼロの規則でも「60 取引で期待値 > 0」を約半分の確率で通ってしまうため。
- 落ち込みの基準は VALIDATION の成績を `block_drawdown_quantiles` にかけた値（DESIGN は選んだ後の数字で甘いので使わない）。フォワードで 95% 点を超えたら「一時停止」表示、99% 点を超えるか 12 か月の期待値が 0 以下なら `RETIRED`。
- 関門を通らなかったら次の登録済み仮説へ進む。「やめる」は選択肢に出さない。
- **期間の正直な見通し**: 月 4 取引の規則が FORWARD 60 取引に届くのは 15 か月後。+0.1R 未満の優位性の確認には 500 取引程度、+0.05R なら 1,500 取引以上が必要で、月 5〜15 取引なら数年かかる。

### 5.10 「地味に増やす」ためのリスク情報（表示のみ）

`research/risk_info.py` が文章と表を出す。発注機能・自動計算での建玉指示はない。

- 定率リスク: 口座の 0.25〜0.5% から始め、1% を超えない。
- 枚数の式: `通貨量 = 口座残高 × リスク% ÷ (損切り幅pips × 1通貨あたりの1pipの価値)`。
- 自分用の停止線: 1 日 −2R、1 か月 −6R でその期間は休む。
- 予想される最長連敗: およそ `ln(N) / ln(1 / (1 − 勝率))`。勝率 55% で 500 回なら約 8 連敗。
- 落ち込みの 50% / 95% / 99% 点（円換算つき）。
- 「地味に」の現実的な幅: 1 回 +0.05〜+0.10R、月 5〜15 回、リスク 0.5% なら月におよそ +0.1%〜+0.75%（ミスなしの場合）。

---

## 6. 全体構成と役割分担

```
L0 市場データ   1分足CSV(手動DL) → 品質検査 → M5/M15/H1/H4/D1/W1
L1 as-of       確定足のみ・確定済みピボット・指標の系列
L2 構造        生成器 → ローソク足照合 → 対象(Object, 固定ID) → 状態機械
L3 トリガ      5種。ENTRY時刻とSTOPだけを決める
L4 因子・関門   トリガ1件 = 1行
L5 シミュレータ 1分足・先着・コスト込み
L6 分析        上乗せ効果、重なり曲線、閾値、分割、登録簿、報告
L7 判定        パックv3 → LLMはID選択と物語 → 検査 → コンパイル → 既存レンダラ
L8 正解データ   owner の ○× と手描き → 線スコア、主張台帳
L9 フォワード   連鎖つき記録、月次バッチ、証拠段階
```

| 仕事 | コード | LLM | owner |
|---|---|---|---|
| 探索・幾何・算術・座標 | 全部 | なし | — |
| ENTRY / STOP / TARGET / RR | 全部 | なし | — |
| データで決まる手順の判定 | 確定 | コメントのみ | — |
| 波形・ビルドアップ・ストップ帯の候補選び | 候補を出す | ID を選び理由を書く | — |
| 日本語の物語 | 事実の文はテンプレート | 書く | — |
| スタンス・発言 | なし | owner 入力の言い換えのみ | 入力する／未供給のまま |
| 見た目の正しさ | 数値の性質のみ | できない | 唯一の確認者 |
| 統計・証拠段階 | 全部 | なし | 実弾の判断 |

新パッケージ（`src/fx_monitor/` の下）: `market/`、`structure/`、`research/`、`judgement/`、`annotate/`。既存の `live/`、`ai/`、`corpus/`、`render/` は残し、従来の判定経路はそのまま動く。

依存は numpy + pydantic + 標準ライブラリ（`zoneinfo`, `csv`, `json`, `hashlib`, `gzip`）のまま。YAML・pyarrow・hypothesis は足さない。

### 6.1 命名と安全検査（必ず守る）

- コミット前に `.github/workflows/safety_lint.yml` の grep 4 本をそのまま実行する（`tools/verify.py` の主張 `SAFETY_LINT` に写す）。1 件でも当たれば FAIL。
- 同ファイル 22 行目の禁止語は、**コメント・docstring・日本語文・テスト名にも書かない**。言及が必要な時は「safety_lint.yml に列挙された名前」と書く。使ってよい語: `sim`, `trigger`, `fill`, `forward`, `outcome`。
- `MarketAnalysisPackV2` と `src/fx_monitor/live/` 配下には、名前に `pattern_kind` / `neckline_price` / `possible_double_top` / `*_draft` を含むフィールド・ファイルを足さない（既存テスト `tests/ai/test_prompt_builder_v2.py:120-134`、`tests/live/test_market_pack_v2.py:57-67` が禁止）。構造の出力は `fx_monitor/structure` と `JudgementPackV3` だけに置く。新しいフィールド名は `object_kind`、`neck_object_id`。
- 状態 `SETUP_COMPLETE` はコード（`derive_status`）だけが出す。LLM は状態を上げられない（検査 V3）。`from_ai_to_ready` 等の lint 対象の名前・概念を作らない。
- 新しいページは透かし「観測専用 / READY通知不可 / 売買未使用」を必ず含み、「READY通知可能」「本番通知ON」「売買可能」を含まない（`tests/test_ai_authored_decision_screen_renderer.py:145-152`）。テスト `test_new_pages_contain_watermark_and_no_forbidden_tokens`。

> 追補 (2026-12-22, owner の方針変更): 「発注・ブローカー・通知のコードは永久禁止」は取り下げられた。隔離した src/fx_monitor/execution/ の中だけが例外で、
> 既定は dry-run・模擬・ネットワークなし。本物のお金の発注経路は無い。この層 (この文書の対象) の決まりは変わらない。詳細: docs/CYCLE2_PLAN.md §4、docs/DECISIONS.md C2-25。

---

## 7. データ層

### 7.1 入手先（すべて未確認。フェーズ0で 1 ファイルだけ試す）

| 入手先 | 用途 | 限界 |
|---|---|---|
| HistData.com の「Generic ASCII M1」EUR/USD を ownerさんがブラウザで取得 | 研究用の主履歴（目標 2010 年〜） | bid のみ。非公式の 1 配信元。**形式・入手可否・利用条件は誰も確認していない**（`docs/DECISIONS.md` にその旨を書く）。生データはコミットしない |
| ownerさん自身の取引ツールからの CSV 書き出し | HistData が使えない時の代替 | `fmt="generic"` で取り込む |
| Dukascopy の過去ファイル | bid/ask 両方（スプレッド実測） | 既定では使わない（Q15） |
| yfinance（既存） | ライブの参考表示のみ | 現行ファイルは 64% がヒゲなし・13% が高値=安値。研究には使わない |
| `data/ohlc/experiment_7day.json`（既存） | フェーズ1〜3 の線・チャート確認専用 | 「線の確認用・勝率の根拠ではない」と必ず表示。品質検査は不合格になる想定 |

実装者は、ownerさんの明示の許可と利用条件の確認なしに自動ダウンロードを実装しない。

#### 7.1.1 ownerさん向け手順書（フェーズ0で実装者が完成させる）

`docs/OWNER_DATA_GUIDE.md` に日本語で書く。必須項目: サイト名と開くページ、押すボタンの順番、ファイル数（年ごと 1 ファイル想定・未確認）、置き場所（`data/history/raw/`）、取り込みコマンド 1 行、所要時間の目安、スマホだけの場合にできること／できないこと、うまくいかない時の代替（上の表の順）。**最初は 1 ファイルだけ**取り込んで形式を確かめ、合わなければその場で止めて日本語で報告する。

**7 日分のファイルしかない場合に渡せるもの**: 線・チャネル・波形の検出と表示、判定ページの改善、注釈ページ。**渡せないもの**: 勝率・期待値に関する一切の数字。

### 7.2 モジュール

```python
# src/fx_monitor/market/bars.py
@dataclass(frozen=True)
class BarArray:
    tf: str
    t: np.ndarray        # int64 epoch 秒、足の始値時刻、UTC
    t_close: np.ndarray  # int64
    o: np.ndarray; h: np.ndarray; l: np.ndarray; c: np.ndarray   # float64
    n_src: np.ndarray    # int16、元になった実 1 分足の本数。0 = 合成足
    def slice(self, start: int, stop: int) -> "BarArray"

def load_m1(years: Sequence[int], root: Path = Path("data/history/m1")) -> BarArray   # EURUSD_<year>.npz (t,o,h,l,c)
def load_legacy_m5_json(path: Path) -> BarArray         # experiment_7day.json 用。n_src は 5 を入れる
def fill_grid(m1: BarArray) -> BarArray                 # 取引時間内の欠けた分を合成足で埋める
def resample(m1: BarArray, tf: Literal["M5","M15","H1","H4","D1","W1"]) -> BarArray
def resample_from(bars: BarArray, tf: str) -> BarArray  # M5→M15/H1、H1→H4、D1→W1（ライブ・7日ファイル用）
def completed_upto(bars: BarArray, asof_t: int) -> int  # t_close <= asof_t かつ完成している足の本数

# src/fx_monitor/market/symbol.py
def symbol_meta(symbol: str) -> SymbolMeta              # pip 幅。10000 を直書きしない

# src/fx_monitor/market/histdata_import.py
def parse_histdata_m1(path: Path) -> BarArray
def import_file(path: Path, fmt: Literal["histdata_m1","generic"], out_dir: Path = Path("data/history/m1")) -> ManifestEntry

# src/fx_monitor/market/quality.py
def check_quality(m1: BarArray) -> QualityReport
```

**想定する HistData の形式（取り込み時に断言し、違えば停止）**: 1 行 `YYYYMMDD HHMMSS;O;H;L;C;V`、区切りはセミコロン、ヘッダなし、時刻は足の始値時刻、夏時間なしの EST（UTC に直すには +5 時間）。`t_close = t + 60`。違った時のメッセージ: 「このファイルは想定した形式ではありません。取り込みを中止しました。最初の 3 行: …」。20 行の合成見本を `tests/market/fixtures/histdata_sample.csv` に置く。

**時刻の意味の検査（不合格なら停止）**:
1. UTC 換算後、土曜（UTC）に足がない。
2. 1 月の 1 週と 7 月の 1 週で、週末前の最後の足が NY 時間 16:55〜17:00、週の最初の足が NY 時間 17:00〜17:10。
3. 出典つきイベント（§7.3）が 10 件以上ある場合、値幅が最大の NFP 10 回で、1 分足の最大値幅が NY 時間 08:30〜08:32 にある。

**格子と合成足**: 取引時間は NY 時間 日曜 17:00〜金曜 17:00（`zoneinfo("America/New_York")`）。その中で欠けた 1 分は、直前の終値で平ら（o=h=l=c）な合成足（`n_src=0`）で埋める。上位足は 1 分足から集計し、`n_src` は実足の合計。**足が「完成」** = `t_close <= asof_t` かつ `n_src >= 期待本数の 50%`。合成足（M5 以上では `n_src == 0`）は、ピボット・タッチ足・トリガ足・ENTRY 足になれない。

**時間足の境界**: M5・M15・H1 は UTC の時計。D1 は NY 17:00〜17:00、H4 はその境界から 4 時間ごと、W1 は NY 日曜 17:00 から。上位足を読む方法は `completed_upto` だけ。

**品質検査**:
- 致命的（停止）: 時刻の重複・逆順、`l <= min(o,c) <= max(o,c) <= h` の違反。
- 一覧表示: 取引時間内の 5 分超の欠落、値幅が中央値の 20 倍を超える足。
- 警告: M5 で高値=安値の足が 3% 超、ヒゲなしの足が 15% 超。
- 除外: UTC 07:00〜20:00 の M5 格子のうち合成足が 2% を超える週はシミュレーションから外し、週の一覧を報告に載せる。

**コミットする状態ファイルの置き場**: `data/` は git で無視されるので、コミットが必要なものは全部 `research_state/` と `owner_inputs/` に置く。

| パス | 中身 |
|---|---|
| `research_state/MANIFEST.json` | 取り込んだファイルごとの名前・SHA-256・行数・最初と最後の時刻・品質の要約 |
| `research_state/registry.jsonl`、`lockbox_log.jsonl` | §5.6 |
| `research_state/prereg/*.json` | 因子・分割・主構成・因子の対の事前登録 |
| `research_state/rules/<rule_id>.json` | 固定した規則 |
| `research_state/history_events.csv` | 出典つきイベント履歴 |
| `research_state/forward/` | フォワード記録 |
| `research_state/judgements_v3/` | v3 判定の保存先 |
| `owner_inputs/fundamentals.json`、`preferences.json`、`models.json`、`ack.json`、`owner_log.csv` | ownerさんの入力 |
| `annotations/owner/` | ownerさんの ○× と手描き |

テスト `test_committed_state_paths_not_gitignored`: 各パスに対し `git check-ignore` が 0 以外を返す。生データ（`data/history/raw/`、`data/history/m1/`）と実行出力（`data/research/runs/`）は無視されたまま。

### 7.3 カレンダーとファンダ

```python
# src/fx_monitor/market/events.py
class CalendarStatus(str, Enum):
    OK = "OK"; UNAVAILABLE = "UNAVAILABLE"; SOURCED_HISTORY = "SOURCED_HISTORY"; NOT_APPLIED = "NOT_APPLIED"
@dataclass(frozen=True)
class CalendarResult: status: CalendarStatus; events: tuple[Event, ...]
def load_history_events(path: Path = Path("research_state/history_events.csv"), m5: BarArray | None = None) -> CalendarResult
def events_near(events: Sequence[Event], t_utc: int, minutes: int) -> list[Event]
def load_live_calendar(now_utc: datetime) -> CalendarResult
def load_fund_input(path: Path = Path("owner_inputs/fundamentals.json"), now_utc: datetime) -> FundInput | None
```

- **履歴**: `history_events.csv`（列 `ts_utc,currency,impact,name,source,checked_by`）は**ヘッダだけの空ファイルで始まり、状態は `NOT_APPLIED`**。
  - **実装者（AI）は日付を記憶から打ち込んではいけない。** 行を足せるのは、ownerさんが開いた公式ページ（米労働統計局の日程、FRB の会合日程、ECB の日程など）の URL かファイルを `source` に持つ場合だけ。`source` が空の行は読み込み時に拒否。
  - 例外として NFP だけは規則（毎月第 1 金曜 NY 08:30）で生成してよいが、`source="rule_generated_unverified"` と明記する。
  - **自動の健全性検査**: 各行について、`ts_utc` から始まる 5 分の値幅が「過去 20 日の同じ時刻の 5 分値幅の中央値 × 2」以上である行が 90% 未満なら、状態は `NOT_APPLIED` のまま（イベント因子はすべて `None`）。通るまで報告は「イベント回避: 未適用」と印字。
- **ライブ**: 既存の Forex Factory 今週分。取得失敗は `UNAVAILABLE` を返し、空リストにしない（`tools/check_prepare.py:85-86` の握りつぶしは v3 経路では起こさない）。
- **スタンス・発言**: `owner_inputs/fundamentals.json`（`{stance_fed, stance_ecb, remarks[], entered_at, valid_until}`）。無い・期限切れは `None` →「未供給」。過去検証には入れない。AI は作らない。

### 7.4 先読み禁止の規則（全コード共通）

1. 関数は `asof_i`（最後の確定足）を受け取り、`index <= asof_i` だけを読む。
2. ピボットは、その規模の確定足 `conf_* <= asof_i` の時だけ、その規模として使える。
3. 上位足は `completed_upto` 経由でのみ読む。
4. ENTRY は足 `k+1` の始値。トリガと因子は足 `k+1` 以降を読まない。
5. 過去事例の検索は、時刻 T では「結果の確定時刻が T より前」の事例だけを返す（v3 の保存先で実装。既存 `corpus/store.py:193` は変更しない）。
6. 指標と ATR の系列は、読み込んだ系列の最初から 1 回だけ計算する（300 本の窓ごとに計算し直さない）。
7. 全フェーズで切り詰め不変テストと未来差し替えテストを回す。

### 7.5 ライブのデータ経路（0 円・すべて参考値）

- 取得（既存 `offline/ohlc_archive.fetch_ohlc` を使う。取得できる深さは**未確認**で、想定は M5 約 60 日、H1 約 730 日、D1 は複数年）: M5、H1、D1。M15 は M5 から、H4 は H1 から、W1 は D1 から `resample_from` で作る。
- 取り込み済みの 1 分足履歴がある場合は、それを土台にしてライブ分を後ろにつなぐ。つなぎ目が 7 日を超えて空いていたら `g_data` を UNKNOWN にする。
- 最後の足は、終値時刻が「現在 − 1 本分」以前でなければ捨てる（未完成の足を使わない）。
- 時間足が取得できない時は例外にせず `coverage[tf].ok = False`。テストあり。
- ライブのトリガは yfinance の足で計算するので、研究の母集団とは違う。§5.9 の照合率で扱う。

---

## 8. 構造エンジン

### 8.1 as-of ビュー

```python
# src/fx_monitor/structure/asof.py
@dataclass(frozen=True)
class TFView:
    tf: str; bars: BarArray; asof_i: int
    atr14: np.ndarray; pivots: tuple[Pivot, ...]; ind: IndicatorSeries
@dataclass(frozen=True)
class AsOfView:
    symbol: str; t_utc: int; views: dict[str, TFView]
class BarStore:                      # 時間足ごとの全 BarArray と、全系列で 1 回計算した atr14 / pivots / ind を持つ
    def __init__(self, m1: BarArray | None, bars: dict[str, BarArray]) -> None
def build_asof(store: BarStore, t_utc: int) -> AsOfView
STRUCT_LOOKBACK = {"M5": 300, "M15": 300, "H1": 300, "H4": 300, "D1": 250, "W1": 156}   # 生成器が読んでよい本数
IND_MIN_BARS = 1300                                                                      # 指標が有効になる最小本数
```

#### 8.1.1 ピボット（`structure/pivots.py`。既存 `live/pivots_v2.py` は触らない）

```python
@dataclass(frozen=True)
class Pivot:
    i: int; t: int; price: float; kind: Literal["H", "L"]
    conf_micro: int | None; conf_swing: int | None; conf_major: int | None   # その規模として確定した足。該当しなければ None
def scale_asof(p: Pivot, asof_i: int) -> Literal["micro", "swing", "major"] | None   # conf <= asof_i の最大規模
def compute_pivots(bars: BarArray, atr14: np.ndarray) -> list[Pivot]
def pivots_asof(pivots: Sequence[Pivot], asof_i: int, lo_i: int = 0) -> list[tuple[Pivot, str]]
```

```
規模 = ((2,2,"micro"), (5,5,"swing"), (10,10,"major"))            # ドクトリン :436
各規模 (left, right) について、 i in range(left, n − right):
    合成足は対象外。 atr14[i + right] が NaN なら対象外。
    高値ピボット: 窓 [i−left, i+right] に h[i] より高い足がなく、少なくとも 1 本は厳密に低い   # 既存と同じ（同値を許す）
    突出 = h[i] − min(l[窓]) >= 0.5 × atr14[i + right]                                      # 既存と同じ 0.5（全規模）
    成立したら conf_<規模> = i + right
(安値は鏡写し)
```

- 突出の倍率は**既存どおり全規模 0.5**。規模ごとに 1.0 / 2.0 に上げる案は「別案」として `params.py` に名前だけ置き、線スコア（§12）が改善した時に ownerさんの決定で採用する。
- 同値の重複ピボットは**消さない**（既存の挙動。ownerさんの線のタッチ数に影響するため）。重複の影響は問い合わせ時に処理する: Dow 用には「同じ種類が続いたらより極端な方を残す」、新しいタッチ数は「3 本以内のタッチ足を 1 イベントにまとめる」。
- 全系列で 1 回計算してよい（各ピボットは `[i−left, i+right]` と `atr14[i+right]` だけに依存するため）。テスト: 500 個の asof で、`bars[:i+1]` での総当たり再計算と、`pivots_asof` の結果（規模ラベル込み）が一致。

#### 8.1.2 ATR と指標（`structure/indicators_series.py`）

- `TR[j] = max(h−l, |h−c[j−1]|, |l−c[j−1]|)`。週の最初の足は `TR = h−l`（週末の窓を入れない）。
- `atr14[j]` = 直近 14 本の TR の単純平均（`j < 14` は NaN）。Wilder 型にしない理由: 値が `j−14..j` だけで決まり、切り詰め不変になる。
- `IndicatorSeries`: SMA20、SMA75、EMA200、ボリンジャー(20, 2)、RSI14、MACD(12,26,9) の全系列。
- 再帰型の指標は「最初の period 本の単純平均」で種を作り、**`5 × period` 本経過するまで NaN**（EMA200: 1,000 本、MACD: 130 本、RSI: 70 本）。研究でもライブでも同じ規則。ライブで本数が足りなければ値は `None`、`g_data` に理由を出す。
- テスト: 1,300 本の切り出しで計算した値と全履歴での値が相対誤差 1e-6 以内。

#### 8.1.3 Dow 状態（`structure/dow.py`）

```python
def dow_state(view: TFView) -> Literal["UP", "DOWN", "RANGE", "BROKEN", "UNKNOWN"]
```

1. `scale_asof` が swing 以上の確定ピボットを時刻順に並べ、同じ種類が続いたらより極端な方だけ残す。
2. 4 個未満（高値 2・安値 2 が揃わない）→ `UNKNOWN`。
3. 最後の高値 2 つ `H1<H2の順`、安値 2 つ: 高値切り上げかつ安値切り上げ → `UP`。両方切り下げ → `DOWN`。それ以外 → `RANGE`。
4. `UP` で、最後の安値ピボットより後の足に、その安値を下回る終値がある → `BROKEN`（`DOWN` は鏡写し）。

### 8.2 対象（Object）

線・チャネルの境界・水平線・上位足の水準・丸い数字・ネックラインを 1 つの型にする。

```python
# src/fx_monitor/structure/objects.py
ObjectKind = Literal["TL_OWNER", "TL_PIVOT3", "TL_ENVELOPE", "TL_PARTNER", "HORIZ", "HTF_SR", "ROUND",
                     "NECK_DT", "NECK_DB", "NECK_HS", "NECK_IHS"]
@dataclass(frozen=True)
class StructObject:
    id: str
    kind: ObjectKind
    tf: str; side: Literal["RES", "SUP"]
    i0: int; t0: int; p0: float; i1: int; t1: int; p1: float   # 線上の点。水平なら p0 == p1
    created_i: int                 # その対象が最初に分かった足
    tol: float                     # 生成時に固定した許容幅（価格）
    gens: tuple[str, ...]          # 生成器の印。例 ("LEGACY60",) ("CORE120","P3")
    touch_events: tuple[int, ...]  # タッチイベントの最初の足
    attrs: dict[str, float | int | str | bool | None]
    why_ja: str                    # owner 向けの 1 文（テンプレートで生成）
    rule_trace: tuple[str, ...]

def price_at(obj: StructObject, i: int) -> float
```

- **ID**: 線は `f"{kind}-{tf}-{side}-{t0}-{t1}-{tag}"`（`tag` = 生成器の印の先頭、例 `LEGACY60`、`CAND120`）。水平系は `f"{kind}-{tf}-{side}-{t0}-0-P{価格を pip 単位に丸めて ×10 した整数}"`。正規表現: `[A-Z0-9_]+-(M5|M15|H1|H4|D1|W1)-(RES|SUP)-\d+-\d+-[A-Z0-9]+`。
- 端点は「線の上の点」として保存する（既存 `live/structure_detector.py:149-152` はピボット価格を入れており傾きとずれる。既存は触らず、新しい型で正しく持つ）。
- 水平の対象: `i0` = 最初にタッチした足、`i1 = created_i`。

### 8.3 共通の定義（抵抗線 RES で記述。支持線は鏡写し）

- **許容幅（対象ごとに生成時に固定）**: `tol = max(0.5 pip, k_tol × atr14[i1])`。`k_tol` は生成器ごと（owner 線 0.6、それ以外 0.30 **[提案]**）。`LEGACY60` の線は既存と同じ `max(0.5, 0.6 × 窓の ATR(pips))`。
- **ブレイク閾値**: `thr(i) = max(0.3 × atr14[i], tol)`（ドクトリン :316 の 0.3 以上を満たす）。
- **ブレイク足**: `i > i1`（水平は `i > created_i`）で `c_i > L(i) + thr(i)`。
- **タッチ足**: 実足で、`|h_i − L(i)| <= tol` かつ `max(o_i, c_i) <= L(i) + tol` かつブレイク足でない。→ タッチ足とブレイク足は同時に成立しない（テストあり）。
- **タッチイベント**: 間が 3 本未満のタッチ足をまとめたもの（平らな天井は 1 回）。
- **実体抜け**（端点の間 `i0 < i < i1` だけで数える）: `max(o_i, c_i) > L(i) + tol`。**ヒゲ抜け**: `h_i > L(i) + tol`。`i1` より後で終値が `thr` を超えたら、それは抜けではなく**ブレイク**。
- **有効（alive）**: `INTACT` の対象で、`i1` より後にブレイク足がない。
- **トリガ対象になれる（trigger_eligible）**: 終端状態でなく、斜めの線は `asof_i − last_touch_i <= ext`、`ext = max(12, min(60, (i1 − i0) // 2))`（`last_touch_i` は最後のタッチイベントの足。なければ `i1`）。水平系は期限切れ（3 回ブレイク）でなければ可。**表示はこの条件と無関係**（古い線も等級つきで表示する）。短い線を何十本も先まで延長して水準扱いしないための制限。

### 8.4 線の生成器

#### 8.4.1 G1 — ownerさんの条件（そのまま保持）

```python
# src/fx_monitor/structure/lines.py
@dataclass(frozen=True)
class OwnerLineRule:
    anchor: str = "period_extreme"         # owner: 起点は期間の最大/最小
    min_duration_bars: int = 20            # owner: 20 本以上離す
    min_additional_touches: float = 1.5    # owner: 端以外のタッチ 2 回 →「A + B 半分」で 1.5
    endpoints_excluded: bool = True        # owner: 最初と最後は数えない
    k_tol: float = 0.6                     # owner: 近ければタッチ扱い → ATR 比例 0.6
    tol_floor_pip: float = 0.5
    prefer: str = "steepest"               # owner: 傾きが大きい方
    swing_weight: float = 1.0              # 残すと決めた 4 つ (1) 規模の重み
    micro_weight: float = 0.7
    direction_aware: bool = True           # (2) 方向つき判定
    atr_proportional_tol: bool = True      # (3) ATR 比例許容
    top_k: int = 3                         # (4) 上位 K 本
    mandatory_lookback: int = 60           # 従来の窓
    extra_lookbacks: tuple[int, ...] = (120, 240)   # 追加（Q6）
    extra_grade_a_k: int = 3               # 追加枠: 上位 K に入らなかった等級 A の線
```

テスト `test_owner_rules_present`: フィールドの削除・既定値の変更があると失敗する。変更するには `docs/DECISIONS.md` に ownerさんの決定を書き、テストの期待値を同じコミットで直す。

**G1a `LEGACY60`（従来の線を作りから保証する）**: 時間足ごとに、窓 `bars[asof_i−59 .. asof_i]` を既存の型に変換し、**既存の関数をそのまま呼ぶ**。

```
candles = 窓の 60 本を既存 Candle 型に変換
atr_pips, pivots = tools/check_prepare.py:72-73 と同じ呼び方（live/atr.py の atr、live/pivots_v2.detect_multi_scale_pivots）
for kind in ("HIGH", "LOW"):
    res = detect_extreme_anchored_trendline(pivots, kind=kind, min_duration_bars=20,
              min_additional_touches=1.5, tolerance_pip=max(0.5, 0.6*atr_pips),
              top_k=3, micro_weight=0.7)            # live/structure_detector.py:604-724
    lines = [] if res is None else (res if isinstance(res, list) else [res])
    各 line → StructObject(kind="TL_OWNER", side="RES" if kind=="HIGH" else "SUP", gens=("LEGACY60",), ...)
```

窓の中の情報しか使わないので先読みはない。既存関数の戻り値のフィールド名は実装時に現物で確認する。

**G1b `CORE`（追加の期間と、ローソク足起点）**: 既存関数は起点の選び方が内部にあり窓の長さも受け取らないので、追加分は同じ規則の再実装 `owner_lines_core` で作る。

```python
def owner_lines_core(pivots: Sequence[CorePivot], kind: Literal["HIGH", "LOW"], rule: OwnerLineRule,
                     tol_pip: float, pip: float, extra_anchor: CorePivot | None = None) -> list[CoreLine]
# CorePivot = (index, price, kind, scale)   scale は "micro"|"swing"|"major"|"candle"
```

- **同等性テスト**: `extra_anchor=None` の時、同じピボット列を渡した既存関数（`top_k=3`）の結果と `(start_index, end_index, round(slope, 9))` の並びが一致。乱数で作った 200 組と既存 6 場面で確認。
- 使い方: `extra_lookbacks` の各期間について、`compute_pivots` の as-of ピボット（窓内、規模は `scale_asof`）を渡す。印は `CORE120` / `CORE240`。
- **追加 A1（ローソク足の起点）**: 窓の最高値（RES）／最安値（SUP）の足に同じ種類のピボットが無い時だけ、その足を `extra_anchor`（scale `"candle"`）として渡し、そこを起点にした線も出す。60・120・240 すべてで行う。印は `CAND60` など。
- 並び順は既存と同じ `(−|傾き|, −タッチ数)`。**追加条件は並び順を変えない。**

**追加の属性 A2〜A6（線は消さない。ラベルと因子になるだけ）**:

| ID | 属性 | 定義 |
|---|---|---|
| A2 | `body_pierce_count`、`wick_pierce_count` | §8.3（端点の間） |
| A3 | `alive` | §8.3 |
| A4 | `bars_since_last_touch` | `asof_i − last_touch_i`（ownerさんの D） |
| A5 | `duration_bars` | `i1 − i0`（ownerさんの E） |
| A6 | `candle_touch_events` | ローソク足のタッチイベント数（ピボットのタッチとは別に数える） |
| — | `grade` | `"A"`: `body_pierce_count == 0` かつ `alive`。それ以外 `"B"` |

**ブレイク時の凍結**: 対象が `BROKEN` になる時、`break_i − 1` までの足で評価した値を `grade_at_break`、`body_pierce_at_break`、`touch_events_at_break`、`bars_since_last_touch_at_break` として固定する。ブレイク系のトリガと因子 `f_line_grade_a` は凍結値を読む（ブレイクした瞬間に `alive` でなくなり等級 B に落ちて、ブレイクのトリガが等級 A では決して発火しない、という矛盾を防ぐ）。テスト: 「等級 A の線 → きれいなブレイク → リテスト → 確認」の台本で `T1_BREAK_RETEST` が 1 件、`f_line_grade_a = 1`。

**出力**: 各期間・各側について、既存順の上位 `top_k` 本（等級を問わない）＋ 上位に入らなかった等級 A の線を最大 `extra_grade_a_k` 本（追加枠）。ページに「owner条件で N 本（うち実体抜けなし M 本）」と表示。

#### 8.4.2 G2 — ドクトリンの 3 ピボット線（:280）

```python
def gen_pivot3_lines(view: TFView, side: Literal["RES", "SUP"], *, min_sep: int = 10,
                     max_pivots: int = 25, k_tol: float = 0.30) -> list[StructObject]
```

直近 25 個の swing/major ピボット（その側）の全ペアのうち 10 本以上離れたものに線を引き、「タッチイベント 3 以上（端点を含む）・端点間の実体抜け 0・ヒゲ抜け 1 以下」を残す。印 `P3`。

#### 8.4.3 G3 — 包絡線（既定オフ）

`(i, h_i)` の上側凸包の辺（窓 40/80/160/300）。線スコアの再現率が低いと ownerさんが判断した時だけオンにする。

#### 8.4.4 G4 — 相棒の線（ペアを必ず出す）

ownerさんの手描きは全部「上の線＋下の線」のペアなので、メニューに載る各線に相棒を必ず 1 本付ける。

```
RES の線 U について、区間 S = [U.i0, min(asof_i, U.i1 + ext)]:
  (a) 実線の相棒: 反対側の G1/G2 の線のうち S と 20 本以上重なるもの。あれば重なりが最長のもの
  (b) 平行移動の相棒（常に作る）: d = max over 実足 i in S of (U(i) − l_i)。 線 P(i) = U(i) − d
      kind="TL_PARTNER", side="SUP", gens=("PAR",), attrs.partner_of = U.id, タッチイベントは §8.3 で数える
(SUP の線は鏡写し)
```

#### 8.4.5 重複のまとめ・メニュー・「線が減らない」保証

- **重複**: 同じ時間足・同じ側で、`price_at(asof_i)` と `price_at(中点)` の差がどちらも `tol` 以内なら同じ線。並び点数の高い方を残し（同点なら ID の小さい方）、`gens` を合併。**`TL_OWNER` は他の種類に吸収されない**（吸収する側になる）。`LEGACY60` 同士は重複処理しない。
- **メニュー**: `TL_OWNER` は**全部**載せる（上限で切らない）。それ以外は 時間足・側ごとに線 6 本、チャネル 3 組、波形 3 個、水準 8 本まで。
- **並び点数**（固定の重み。当てはめない。点数自体も因子 `f_menu_score` として測る）:
  `score = 2·min(タッチイベント, 5) + min(期間/20, 3) + (2 if 最後のタッチから20本以内) + (1 if 斜めの線で傾きが NEXT_TF の Dow と同じ向き) − 3·実体抜け − 1·ヒゲ抜け`
- **保証テスト**:
  1. `test_legacy_lines_all_in_menu`: 既定の設定のまま、6 場面＋乱数 200 窓で、既存関数（owner のパラメータ、`top_k=3`）が返す線がすべてメニューにあり、描画リスト（§11）にも入っている。G1a が既存関数を直接呼ぶので成立するはずだが、重複処理・上限で落ちないことをこのテストで守る。
  2. ページごとに「従来方式 N 本／新方式 M 本」を表示。`M < N` なら検査 FAIL。
  3. `F15`（既存の検査、`top_k=1`）は従来経路でそのまま。新経路の G1 は `top_k=3`。この違いを `DECISIONS.md` に書く。

#### 8.4.6 「線の引き方」説明書

`fx-monitor-explain-lines` が `OwnerLineRule` と §8.3 の定義から `docs/LINE_RULES_ja.md` を生成する。1 条件 1 行で「条件・数字・誰が決めたか（owner／AI の追加）・図の例 1 枚」。Q7（急な方 vs 極値）、Q8（D・E のオン/オフ）は同じ場面の並べた図を付ける。フェーズ3で ownerさんに読んで直してもらう。

### 8.5 チャネル（`structure/channels.py`）

```python
def pair_channels(view: TFView, lines: Sequence[StructObject], *, min_overlap: int = 20,
                  containment: float = 0.85, conv_ratio: float = 0.8, div_ratio: float = 1.25) -> list[Channel]
```

1. 候補の組: (a) メニューの RES 線 × SUP 線（等級は問わない）、(b) 各線とその平行移動の相棒（`partner_synthetic=True`）。
2. 重なり `ov = [max(i0), min(asof_i, min(i1) + ext)]`。長さ 20 本以上。
3. `width(i) = U(i) − L(i)`。`ov` の全ての足で `width > 0`。
4. 収まり率 = `L(i) − tol <= c_i <= U(i) + tol` の足の割合 >= 0.85。
5. `width_start = width(ov[0])`、`width_asof = width(asof_i)`、`ratio = width_asof / width_start`。
6. 種類: `ratio < 0.8` → `CONVERGING`（傾きの符号は問わない。三角もウェッジも入る）、`0.8〜1.25` → `PARALLEL`、`> 1.25` → `DIVERGING`。
7. `CONVERGING` の追加条件（満たさなければ `PARALLEL` 扱いにせず不採用）: `width_asof >= 1.0 × atr14[asof_i]`、交点 `apex_i > asof_i` かつ `apex_i − asof_i <= 2 × len(ov)`、asof の終値が 2 本の間、各線が `ov` の中にタッチイベント 2 つ以上。
8. `alive` = 2 本とも alive。順位 = `(収まり率 降順, 重なり 降順, id)`。
9. 表示は 12 本先まで延長。

- 研究では収束の中でもトリガを止めない（因子 `f_inside_converging`、`f_converging_break`）。ライブでは `g_convergence` が「収束中・ブレイク待ち」にする。既存 F16 は従来経路でそのまま残り、新経路では使わない。
- **発生率**: 合成データでの機械テスト — ランダムウォーク（seed 0〜19）で `CONVERGING` の発生率 40% 以下 **[提案]**、仕込んだチャネルでは 100% 検出。実データの発生率は、DESIGN から乱数で選んだ 1,000 個の asof で測って**記録するだけ**（成績を見て調整しない）。
- **手描きとの照合（基準テスト）**: アンカー 1・2・4・5・6 の場面で、チャネルの組が少なくとも 1 つ返り、AI が画素から推定した範囲（アンカー2: 18〜55 本目の下降と 35〜64 本目の上昇、アンカー5: 25〜69 本目の上昇、アンカー1: 0〜62 本目の下降、アンカー6: 7〜50 本目の上昇、アンカー4: 範囲は未推定）の 50% 以上と重なること。アンカー5は `CONVERGING` になるか、ならなければ図を付けて Q9 を ownerさんに聞く。
  - 範囲は「AI の画素推定・owner未確認」（約 ±2 本）。場面とアンカー番号の対応は `docs/SPEC.md:65-74` と `data/corpus/default/entries.jsonl` から実装時に特定する。特定できなければ台帳に `NOT_CHECKED（owner に確認が必要）` と書き、推測で埋めない。
  - 不合格でも閾値をこの 5 場面に合わせて調整しない。結果をそのまま ownerさんに見せる。
- チャネルの成績は発生率ではなく、owner の注釈に対する再現率で報告する（§12）。

### 8.6 水準・波形・フィボ

**水準（`structure/levels.py`）** `gen_levels(view, *, k_cluster=0.5, min_touches=3) -> list[StructObject]`

1. swing/major の確定ピボット価格（直近 `STRUCT_LOOKBACK` 本）を昇順に並べる。
2. 貪欲な 1 次元のまとめ: かたまりを始め、`価格 − かたまりの最小 <= 0.5 × atr14[asof_i]` の間は追加。水準価格 = かたまりの中央値を 1 pip に丸めた値。
3. タッチイベント 3 以上を採用。`role_reversal` = 上からも下からもタッチイベントがある。
4. ブレイク回数 = 終値が `thr` を超えた回数（前のブレイクの後に終値が反対側へ戻ってから数え直す）。3 回で期限切れ（:163-165）。
5. 追加: 丸い数字（50/100 pip 刻み、現在値から 150 pip 以内）= `ROUND`、前日と前週の高値・安値（NY 17:00 区切り）、完成した H4・D1 の足で同じ処理 = `HTF_SR`。
6. 順位 = `(タッチ 降順, |価格 − 終値| 昇順)`、上位 8。
7. 本当の 24 時間・1 週間の高値安値はここで計算する（既存の `high_24h` は実は 5 時間。既存フィールドは触らない。§15）。

**波形（`structure/patterns.py`）** `gen_patterns(view) -> tuple[list[Pattern], list[PatternNearMiss]]`

| 波形 | 規則（数字はすべて `design_default`。ownerさんの指摘で直す前提） |
|---|---|
| ダブルトップ／ボトム | swing/major の山 2 つの差が `0.5 × ATR` 以内（:364）、5 本以上離れ、間に反対のピボット。ネック = その反対ピボットの価格の水平線（`i0` = そのピボット） |
| 三尊／逆三尊 | 頭が両肩より `1.0 × ATR` 以上先、両肩の差が `1.0 × ATR` 以内、頭は区間全体の極値、ネック = 間の反対ピボット 2 つを結ぶ線（斜め可） |
| 共通 | 前の流れ: `|c[最初のピボット] − c[最初のピボット − 40]| >= 3 × atr14[最初のピボット]`。波形の最後のピボットが asof から 30 本以内。`NECK_*` の対象を作り `attrs.height_pips` を持つ。状態はネックの対象の状態機械から読む（`INTACT`→形成中、`BROKEN`→ネック割れ、`RETESTING`/`CONFIRMED`→リテスト） |

- **惜しい候補**: 条件を 1 つだけ満たさなかった候補を `PatternNearMiss(type, points, failed_rule_ja)` として返し、デバッグ層に「頭の高さ不足 0.7ATR（基準 1.0）」のように日本語で表示する。ownerさんが規則を直せるようにするため。
- **基準テスト**: ownerさんが「ヘッドショルダーなのに何もない」と言った場面は特定できていない（事前調査で不明）。フェーズ0〜3で ownerさんにその場面の 3 点をタップしてもらい、その窓を基準テストにする。それまで台帳は `HS_GOLDEN: NOT_CHECKED（owner の指定待ち）`。
- 意味のない `confidence` の数字は出さない。
- **未実装と明記するもの**: トリプルトップ／ボトム、フラッグ、ペナント、（収束チャネル以外の）三角。手順 11 の文に「未実装の波形: …」と必ず出す。

**フィボ（`structure/fib.py`）** `trend_leg(view: AsOfView, tf: str) -> FibLeg | None`: H1 の Dow が `UP`/`DOWN` の時だけ、`tf` の major 確定ピボットのうち、その向きの最後の 1 組（UP なら最後の安値→その後の最高の高値）。ゾーン = 50〜61.8%。Dow が `RANGE`/`BROKEN`/`UNKNOWN` なら `None`（因子も `None`）。既存の窓の極値アンカー（`live/indicators.py:207-234`）は従来経路に残す。

### 8.7 ブレイク／リテストの状態機械（`structure/events.py`）

```python
State = Literal["INTACT", "BROKEN", "RETESTING", "CONFIRMED", "FAILED", "EXPIRED"]
@dataclass(frozen=True)
class ObjState:
    object_id: str; state: State; dir: Literal["UP", "DOWN"] | None
    break_i: int | None; left_i: int | None; first_retest_i: int | None
    retest_events: int; confirmed_i: int | None; frozen: dict[str, float | int | str | None]
def advance(st: ObjState, obj: StructObject, j: int, view: TFView) -> ObjState
def replay_state(obj: StructObject, view: TFView) -> ObjState      # created_i+1 から asof_i まで advance を順に適用
```

**状態は「再生」が正**: `replay_state` が唯一の定義で、キャッシュは高速化にすぎない（テスト `test_cache_equals_replay`）。

#### 8.7.1 遷移（抵抗線を上に抜く場合。鏡写しあり。足 `j` の比較はすべて `atr14[j]`）

1. `INTACT → BROKEN`: `j` がブレイク足（§8.3）。`break_i = j`、`dir = "UP"`、属性を凍結（§8.4.1）。
2. 離れ: `left_i` = `j >= break_i` で `c[j] >= L(j) + thr(j)` を満たす最初の足（ブレイク足自身も可）。
3. `BROKEN → RETESTING`: `j > left_i` で `l[j] <= L(j) + tol`。`first_retest_i = j`。リテストイベントは間が 3 本未満の足をまとめて数える。
4. `RETESTING → CONFIRMED`: `c[j] > L(j)` かつ確認足（§8.7.2）。リテスト足自身でもよい。`confirmed_i = j`。
5. `→ FAILED`: `BROKEN`/`RETESTING` で `c[j] < L(j) − 1.0 × atr14[j]`。他の遷移より先に判定。
6. `→ EXPIRED`: `first_retest_i` がないまま `j − break_i > 36`、または `j − first_retest_i > 12`、またはリテストイベントが 2 を超える（:320）。`INTACT` のまま `trigger_eligible` を失い、追跡期限（§8.8）を過ぎた対象も `EXPIRED`。
7. `CONFIRMED`・`FAILED`・`EXPIRED` はその ID の終端。`INTACT` には戻らない。

ドクトリンの「リテストの深さ ATR×0.3〜1.0」はあいまいなので、この読み方（0.3 以上離れてから戻り、1.0 を超えて終値で突き抜けない）を `DECISIONS.md` に書いて ownerさんに確認する。

#### 8.7.2 確認足（上向き。下向きは鏡写し）

- 大陽線: `c[j] − o[j] >= 1.0 × atr14[j]`。
- ピンバー: `min(o,c) − l >= 2 × |c − o|` かつ `c >= l + (2/3)(h − l)`。
- 包み足: `c[j] > o[j]`、`c[j−1] < o[j−1]`、`c[j] >= o[j−1]`、`o[j] <= c[j−1]`。

どの形だったかは因子 `f_confirm_kind` に記録する。

テスト: 台本つきの足列 6 本（CSV）と足ごとの期待状態を `tests/structure/fixtures/state_*.csv` に置く（各状態に 1 回は到達）。

### 8.8 対象の追跡・コールドスタート・処理時間

```python
# src/fx_monitor/structure/engine.py
def build_structure(view: AsOfView) -> StructureMenu       # 付録A
class StructureEngine:                                     # 研究もライブも同じクラスを使う
    def __init__(self, store: BarStore, tf_list: Sequence[str], start_t: int) -> None
    def step(self, t_utc: int) -> StructureMenu            # 1 本進める
REPLAY_BARS = 1500          # ライブはこの本数だけ流してから現在の足を見る
TRACK_BARS = 120            # 生成器が最後に出してから追跡を続ける本数
MAX_LIFE_BARS = 600         # 対象の最長寿命（created_i から）
```

- **追跡の規則**: 生成器が一度出した対象は ID で追跡し続ける。追跡をやめるのは、終端状態になった時、`asof_i − max(最後に生成器が出した足, last_touch_i, break_i) > TRACK_BARS` の時、`asof_i − created_i > MAX_LIFE_BARS` の時。生成器の窓から起点が外れても、ブレイク後のリテスト待ちは途切れない。
- **ライブの定義**: 「同じ `StructureEngine` を直近 `REPLAY_BARS` 本に流した結果」。研究は 2010 年から流し続けるので、両者が一致することを §5.7 の「コールドスタート同等」テストで確認する。一致しなければ `REPLAY_BARS` を増やすか、両方の経路で `MAX_LIFE_BARS` を縮める。テストは緩めない。
- **再計算の間引き**: 時間足ごとに、その時間足のピボットが確定した時・対象の状態が変わった時・`LEGACY60` の窓が動いた時だけ生成器を回す（`LEGACY60` は毎足）。
- **処理時間の関門（フェーズ2の完了条件）**: 合成 1 年分で、M5 1 本あたりの構造更新が平均 3 ミリ秒以下（1 コア。16 年で約 1 時間）**[提案・未計測]**。満たせない時の順番: (1) ローソク足照合のベクトル化、(2) G2 のピボット上限 25 の徹底、(3) G3 オフの確認、(4) **M5 をトリガ時間足から外す**（コストが損切り幅の 20〜60% になる懸念とも整合）。テストやしきい値を緩めて通さない。メニューは `config_hash` をキーにキャッシュする。

---

## 9. LLM との契約（判定レイヤ）

### 9.1 手順の担当

機械用の項目は新ファイル `src/fx_monitor/judgement/step_contract.json`（手順キー → `owner`, `allowed_verdicts`, `required_facts`）に置く。`knowledge_pack_v2.json` は編集しない（既存のプロンプトと文書生成に新しいキーが混ざるのを防ぐ）。テスト: キーの集合が知識パックの 29 手順と一致。

| 担当 | 手順 | LLM ができること |
|---|---|---|
| `CODE_FINAL` | 2（急変・発表直後の部分）、3（常に対象外）、5〜10、13、15〜17、19〜29 | コメントを足すだけ。判定は変えられない |
| `CODE_PROPOSES_LLM_SELECTS` | 11、12、14、18（18 は「推定」と表示） | 候補 ID を選び、許された範囲で判定し、理由を書く |
| `OWNER_INPUT_OR_NOT_SUPPLIED` | 1（スタンスの部分）、4、手順 2 のキーワード部分 | owner 入力の言い換えだけ。入力がなければコードが「未供給」に固定 |

`CODE_FINAL` の手順の文は、コードが日本語テンプレートに事実を埋めて作る。各手順の事実・判定規則・テンプレートは **付録B** に全部書いた。

### 9.2 既存スキーマは変えない（対応表で橋渡し）

既存の `Verdict`（5 値、`ai/decision_screen_spec_schema.py:23`）と `FinalStatus`（7 値、:47-55）は閉じた列挙で、多数の既存コードが依存している。**値は足さない。** v3 は自分の列挙を持ち、既存レンダラに渡す時だけ下の表で変換する。

```python
# src/fx_monitor/judgement/enums.py
VerdictV3 = Literal["PASS", "WAIT", "WARN", "BLOCK", "UNKNOWN", "NOT_APPLICABLE", "NOT_SUPPLIED"]
StatusV3 = Literal["UNKNOWN", "SUPPRESSED", "HOLD", "WAIT_EVENT_CLEAR", "WAIT_BREAKOUT", "WAIT_RETEST",
                   "WAIT_TRIGGER", "SETUP_COMPLETE"]
STATUS_ORDER: tuple[str, ...] = ("UNKNOWN", "SUPPRESSED", "HOLD", "WAIT_EVENT_CLEAR", "WAIT_BREAKOUT",
                                 "WAIT_RETEST", "WAIT_TRIGGER", "SETUP_COMPLETE")   # 左ほど制限が強い
```

| v3 | 既存 v1 への変換 | 備考 |
|---|---|---|
| 判定 `NOT_APPLICABLE` | `UNKNOWN`、`result_ja` の先頭に「対象外：」 | ページは v3 の表示名を使う |
| 判定 `NOT_SUPPLIED` | `UNKNOWN`、先頭に「未供給：」 | 同上 |
| 状態 `SETUP_COMPLETE` | `WAIT_TRIGGER` | 表示名は「条件成立」。観測専用であることは変わらない |
| 方向 `LONG` / `SHORT` / なし・収束 | `BUY` / `SELL` / `NEUTRAL` | |
| `provider` | `"claude"` | 安全フラグ 4 つは既定値のまま |

テスト: 全 v3 列挙値を含む fixture で `AiDecisionScreenSpec.model_validate(compile_spec(sel, pack).model_dump())` が通り、`parse_decision_screen_spec` が安全側の代替仕様を返さない。

### 9.3 パック

```python
# src/fx_monitor/judgement/pack_v3.py
class StepFact(BaseModel):
    key: str; name_ja: str; owner: str
    code_verdict: VerdictV3 | None; allowed_verdicts: list[VerdictV3]
    facts: dict[str, FactValue]            # FactValue = {value, unit, tf, source_fn}
    sub_facts: dict[str, VerdictV3] = {}   # 手順 2 用: {"shock":..., "post_event":..., "keywords":"NOT_SUPPLIED"}
    evidence_ids: list[str]; missing_inputs: list[str]; text_ja: str

class JudgementPackV3(BaseModel):
    pack_id: str; asof_utc: datetime; symbol: str
    capability_ja: str; coverage: dict[str, TfCoverage]
    menu: StructureMenu; triggers: list[TriggerModel]; plans: list[Plan]; primary_plan_id: str | None
    labels: dict[str, str]                 # 対象ID → 「線①」などの短い名前
    step_facts: list[StepFact]             # ちょうど 29、ドクトリン順
    gates: list[GateResultModel]; code_factors: dict[str, int | float | str | None]
    code_status: StatusV3; code_side: Literal["LONG", "SHORT", "NEUTRAL"]; fund_unconfirmed: bool
    score: int | None; score_history: ScoreStats | None      # この score の過去成績（件数・区間つき）。なければ None
    legacy_line_count: int; new_line_count: int              # §8.4.5
    retrieved_cases: list[CaseDigest]; provenance: Provenance

def build_pack_v3(view: AsOfView, menu: StructureMenu, calendar: CalendarResult, fund: FundInput | None,
                  prefs: OwnerPrefs, cases: Sequence[CaseDigest], run_state: RunState) -> JudgementPackV3
```

- プロンプト（`judgement/prompt_v3.py: build_prompt(pack) -> str`）は候補を「ID・短い名前・座標・`why_ja`」の表で見せる。プロンプトと検査は同じメニューを読む（従来の F15/F16 の食い違いは新経路では起きない）。
- 古い文言（「14手順」「システムは線を先に決めない」、`ai/prompt_builder_v2.py:34-37`）は v3 プロンプトに入れない。既存の v2 プロンプトは触らない。
- 過去事例は必ず母数つきで見せる（「同じ因子構成 n=…、勝率 …%（…〜…%）」）。逸話だけでは見せない。

### 9.4 LLM の出力

```python
# src/fx_monitor/judgement/selection_schema.py
class Scenario(BaseModel):
    id: Literal["S_MAIN", "S_ALT", "S_NONE"]; side: Literal["LONG", "SHORT", "NEUTRAL"]
    plan_id: str | None; object_ids: list[str]; pattern_id: str | None
    story_ja: str; invalidation_ja: str

class LlmStepJudgement(BaseModel):
    key: str; verdict: VerdictV3; evidence_ids: list[str]; reason_ja: str

class JudgementSelectionV3(BaseModel):
    pack_id: str
    scenarios: list[Scenario]               # 2〜3 個。S_NONE（見送りの論拠）は必須
    selected: Literal["S_MAIN", "S_ALT", "S_NONE"]
    proposed_status: StatusV3               # code_status と同じか、より制限が強い
    step_judgements: list[LlmStepJudgement] # LLM 担当の手順だけ
    step_comments: dict[str, str]
    would_take: bool; grade: Literal[0, 1, 2, 3]; doubt_ja: str
    market_story_ja: str; unknowns_ja: list[str]
```

価格・足番号・数値のフィールドは 1 つもない。

### 9.5 文中の数字はトークンで書く

- 文法: `\{\{(C|F):([A-Za-z0-9_\-:.]+)\.([a-z_0-9]+)\}\}`。`C` = 対象・プラン（ID または短い名前のキー）、`F` = 手順の事実（`手順キー.事実名`）。
- 使える属性: 線・水準は `price_at_asof, p0, p1, touch_count, body_pierce_count, duration_bars, bars_since_last_touch, grade_ja`。プランは `entry, stop, target, rr, break_level`。事実は `step_facts[key].facts` のキー。
- コードが展開して日本語の表記（価格は小数 5 桁、pips は小数 1 桁）にする。展開後の文では ID を短い名前（「線①」）に置き換える。

### 9.6 状態の決め方

```python
# src/fx_monitor/judgement/status.py
def derive_status(gates: Sequence[GateResult], primary: Plan | None, prefs: OwnerPrefs) -> tuple[StatusV3, str, bool]
    # 返り値: (状態, 止めている関門の日本語名（なければ ""）, fund_unconfirmed)
```

1. 基本の状態 = 主プランの段階: `BREAK_WAIT`→`WAIT_BREAKOUT`、`RETEST_WAIT`→`WAIT_RETEST`、`CONFIRM_WAIT`→`WAIT_TRIGGER`、`FIRED`→`SETUP_COMPLETE`。プランなし → `HOLD`。
2. 関門の上限のうち `STATUS_ORDER` で最も左のものと、基本の状態の、左側を採る。
3. `g_fund` が UNKNOWN で Q3=(a) なら `fund_unconfirmed=True`。表示は「条件成立（ファンダ未確認）」のように必ず括弧つき。

### 9.7 予定プラン（条件が揃う前でも ENTRY/STOP/TARGET を出す）

```python
# src/fx_monitor/judgement/plans.py
def make_plans(view: AsOfView, menu: StructureMenu, triggers: Sequence[Trigger], prefs: OwnerPrefs,
               max_plans: int = 4) -> list[Plan]         # Plan は付録A
```

各時間足 `X` で、`trigger_eligible` かつ `|L(asof) − 終値| <= 3 × atr14` の対象について（LONG 側。SHORT は鏡写し。`a = atr14[asof_i]`、`K` = 主軸の出口の倍率）:

| 対象の状態 | 段階 | ブレイク価格 | 予定ENTRY | 予定STOP |
|---|---|---|---|---|
| `INTACT`（RES） | `BREAK_WAIT` | `L + thr` | `L + thr` | `L − 0.5a` |
| `BROKEN` | `RETEST_WAIT` | — | `L + tol` | `L − 0.5a` |
| `RETESTING` | `CONFIRM_WAIT` | — | 現在の終値 | `min(L, リテスト以降の最安値) − 0.5a` |
| asof の足でトリガ発火 | `FIRED` | — | 現在の終値（実際は次の足の始値） | `trigger.stop` |

`予定TARGET = 予定ENTRY + K × (予定ENTRY − 予定STOP)`（X_STRUCT は反対側の対象）。`planned_rr` = 利確距離 ÷ 損切り距離。並び = `(FIRED 優先, 並び点数 降順, id)`、先頭が主プラン。図には「条件成立前の予定」と明記して描く。**関門が上限をかけていても主プランは必ず表示**し、「止めている関門: 上位足（H4 が下降で買いと逆）」のように出す。

### 9.8 1 回の判定の流れ

1. `fx-monitor-judge-prepare [--asof ISO]`: データ取得（§7.5）→ `StructureEngine` を `REPLAY_BARS` 本流す → パックとプロンプトを `data/pending_judgements_v3/<pack_id>.{json,prompt.md}` に書く。
2. LLM が `JudgementSelectionV3` を 1 つ書く（1 パスのみ）。
3. `fx-monitor-judge-submit --pack <id> --json-file <path>`: 検査して `validator_report.json` を書く。
4. 修理: LLM は報告と自分の JSON だけを受け取り、指摘されたフィールドだけ直す。最大 2 回。
5. まだ不合格: `fallback_selection(pack)`（主プランと owner 線を選び、LLM 担当の手順は `UNKNOWN`）を使い、`llm_status="FAILED_REPAIR"` と目に見える帯を出す。黙って代替しない。
6. `fx-monitor-judge-finalise --pack <id>`: コンパイル → 描画 → `research_state/judgements_v3/<pack_id>.json`（`JudgementRecordV3`、付録A）に保存 → フォワード記録に追記。

従来の `check_prepare` / `check_finalise` / `corpus/store.py` / `validate_entry` は v3 経路から呼ばない。v3 の保存先は別なので、既存の検査規則 F7/F15/F16（60 本窓・最も急な線・チャネル内は中立）と衝突しない。

### 9.9 コンパイル（`judgement/spec_compiler.py`）

```python
def display_window(view: AsOfView, tf: str, n: int = 60) -> DisplayWindow     # 主プランの時間足の直近 60 本
def compile_spec(sel: JudgementSelectionV3, pack: JudgementPackV3, win: DisplayWindow) -> AiDecisionScreenSpec
def build_display_pack(win: DisplayWindow) -> MarketAnalysisPackV2            # 既存 build_market_pack_v2 を呼ぶ
```

- 座標はメニューから写すだけ。足番号は表示窓の中の相対番号。線は窓の右端から 12 本先まで延長してよい（v3 の検査だけがこの範囲を使う）。
- ENTRY/STOP/TARGET の線はプランから。RR の文は算術から。29 手順は `step_facts` と LLM の判定から（§9.2 の変換）。
- `MarketAnalysisPackV2.timeframe`（`live/market_pack_v2.py:104`）は `Literal["M5"]` なので、M15・H1 の表示のために `Literal["M5", "M15", "H1"]` に**広げる**（値を足すだけ。`live/` への変更はこの 1 行のみ）。同じコミットで `live/embedding.py`、`ai/prompt_builder_v2.py`、`tests/live/test_market_pack_v2.py` を読み、`"M5"` 前提の箇所がないか確認して結果を台帳に書く。問題があれば広げずに、M15/H1 の主プランは「図は M5 で表示」に落として ownerさんに報告する。

---

## 10. 検査規則と主張台帳

### 10.1 既存の規則（従来経路でそのまま。変更・削除なし）

F1、F4、F5/F6、F7、F8、F9、F15、F16、`post_validate` はすべて現状のまま。`corpus/entry_validator.py` と `live/post_validate.py` は編集しない。

### 10.2 新経路の規則

```python
# src/fx_monitor/judgement/selection_validator.py
def validate_selection(sel: JudgementSelectionV3, pack: JudgementPackV3) -> list[Issue]      # V1〜V10, N3, N4
def validate_compiled(spec: AiDecisionScreenSpec, pack: JudgementPackV3, win: DisplayWindow) -> list[Issue]   # C1〜C6, N1, N2, N5
```

| 規則 | 検査 | 対象 |
|---|---|---|
| V1 | すべての ID がパックにある | 選択 |
| V2 | 判定が `allowed_verdicts` の中。`CODE_FINAL` の手順に判定を書いていない | 選択 |
| V3 | `proposed_status` が `code_status` より緩くない（`STATUS_ORDER`） | 選択 |
| V4 | 生の価格・pips を書いていない（`\d\.\d{3,5}`、数字＋pips/ピップ）。SPEC.md:626-635 の禁止表現がない | **LLM が書いた欄だけ** |
| V5 | 日本語（トークン → ID の順に取り除いた後、英字の割合 15% 未満） | LLM が書いた欄だけ |
| V6 | 理由は 30 字以上、根拠 ID を 1 つ以上、他の手順と同文でない | LLM が書いた欄だけ |
| V7 | 選んだシナリオの方向がプランの方向と一致 | 選択 |
| V8 | `S_NONE` がある | 選択 |
| V9 | すべてのトークンが展開できる | 選択 |
| V10 | `unknowns_ja` が未供給の入力をすべて挙げている | 選択 |
| N3 | owner 線（等級 A）があるなら、選んでいるか `doubt_ja` に理由がある | 選択 |
| N4 | パックが供給している入力に「未供給」と書いていない | 選択 |
| C1〜C4 | F1・F4・F5/F6・F8・F9 と同じ内容を v3 の窓で確認（文の長さ・29 手順・ENTRY と STOP の距離・線の 4 座標・ENTRY/損切り/利確の線） | コンパイル後 |
| C5 | 足番号が `[0, 60 + 12)` | コンパイル後 |
| C6 | 既存 `post_validate(spec, build_display_pack(win))` にエラーがない | コンパイル後 |
| N1 | 損切りと利確が ENTRY の正しい側 | コンパイル後 |
| N2 | RR をコードが再計算し、文・状態と一致 | コンパイル後 |
| N5 | 座標がメニューと完全に一致 | コンパイル後 |

「LLM が書いた欄」= `story_ja, invalidation_ja, reason_ja, step_comments, doubt_ja, market_story_ja, unknowns_ja`。コードのテンプレート文には V4〜V6 を適用しない（テンプレートは価格を含む）。テンプレートは手順名を含むので互いに同文にならない。V4・V5 は正規表現の近似で、正しい文を落とすことも漢数字を見逃すこともある。C1〜C6・N1・N2・N5 の失敗は LLM の誤りではなくコードの不具合として扱う。

### 10.3 主張台帳と 3 段階の状態

```python
# src/fx_monitor/tools/claims.py
@dataclass(frozen=True)
class Claim:
    id: str; phase: int; kind: Literal["pytest", "command", "owner"]; target: str; not_covered_ja: str
CLAIMS: list[Claim]
```

`fx-monitor-verify`（`python -m fx_monitor.tools.verify`）が `reports/verify/<git_sha>[-dirty].json` に行 `{claim_id, check_command, input_sha256[], output_sha256, result: PASS|FAIL|NOT_CHECKED, checked_by: code|owner}` を書く。後のフェーズの主張は `NOT_CHECKED`。`FAIL` は実行した検査だけに付く。

**ownerさんに見せるフェーズの状態は 3 つだけ**:

| 表示 | 条件 |
|---|---|
| 機械検査のみ通過 | そのフェーズの `pytest`/`command` の主張がすべて PASS。`owner` の主張が残っている |
| owner目視待ち | 上に加えて、ownerさんに見てもらう物（リンク）を渡した |
| owner目視OK／owner目視NG | ownerさんが返事をした |

- `NOT_CHECKED` の行があるフェーズに **「完了」という語を使わない**。「検証済み」という語はどこにも出さない。
- 「機械検査 n/N 通過」の横に、必ず「**機械検査が見ていないもの**: 線が見た目で正しいか、画像が正しく描けているか、ownerさんの意図に合うか」を印字する。
- **実装者の報告文の規則**: 作業報告は台帳の行をそのまま引用する（例: 「STRUCT_TRUNCATION: PASS／REF_IMAGES: NOT_CHECKED（owner返事待ち）」）。台帳にない成功を文章で主張しない。この規則は `docs/DECISIONS.md` に書き、`CLAUDE.md` への追記は ownerさんの承認を得てから行う。
- 構造のフェーズには、ownerさんだけが通せる実チャートの主張を最低 1 つ入れる（§14）。

---

## 11. 描画とページ

### 11.1 既存レンダラへの追加（既存の呼び出しとテストは変えない）

```python
# src/fx_monitor/render/entry_chart.py   既存関数に省略可能な引数を 1 つ足す
def render_entry_chart_png(..., overlay: RenderOverlay | None = None) -> ...
# RenderOverlay: 指標の系列、描く対象の一覧（主パネル／波形パネル）、印（ブレイク足・リテスト足・確認足）、凡例、層の指定
```

`overlay=None` なら今までと同じ出力（既存の `tests/render` がそのまま通ること）。`overlay` がある時:

- 選ばれた線を**ローソク足の段と下の波形の段の両方**に描き、右端まで延ばす（ownerさんが 2 回依頼）。
- チャネルの 2 本は同じ色。収束は「収束中・ブレイク待ち」。
- ブレイク足・リテスト足・確認足に印。ブレイク価格に水平の点線。
- ENTRY／STOP／TARGET はプランから（予定の時は「予定」と表示）。
- 波形の点に日本語の名前（三尊、逆三尊、ダブルトップ、ダブルボトム）。
- MA とボリンジャーは系列で描く（今は現在値の水平線、`entry_chart.py:161-199`）。
- 副ファイル `<png>.objects.json`: `[{id, label, kind, panel, data: [[i, price], ...]}]`（データ座標のみ）。テスト: 選ばれた対象の ID が `main` と `skeleton` の 2 回出る。

### 11.2 既定のページに描くもの（描きすぎない）

| 描くもの | 表現 |
|---|---|
| LLM が選んだ線、owner 条件の線（等級 A） | 実線・番号つき |
| owner 条件の線（等級 B） | 細い点線・番号つき（消さない） |
| 主プランの ENTRY/STOP/TARGET、ブレイク価格 | 太線・日本語ラベル |
| 相棒の線、主プランに関係するチャネル・波形 | 同系色の破線 |
| それ以外の候補（G2、水準、他の時間足） | 既定ページには描かない。デバッグ層だけ |

- 番号つきの凡例: 「線① 期間最高値を起点、25 本先の高値と結ぶ。途中タッチ 2.5、実体抜け 0、現在も有効」のように 1 線 1 文（属性から生成）。
- **その場で間違いを伝える方法**: 各線の横に ○／× ボタン（押すと JSON がコピーされる）と、「線③は間違い」と返信するだけでもよい、という案内。どちらも `annotations/owner/` の同じ形式に保存する（§12）。

### 11.3 ページの最初の画面

1. 能力宣言の要約 2 行と検査の状態（3 段階）。
2. **結論**: 状態の日本語名（付録D）＋方向＋「止めている関門」。
3. **ENTRY／STOP／TARGET**（予定か成立か、RR、コスト込み RR）。
4. **理由 3 行**（主プランの対象・上位足・重なりの数と、その数の過去成績または「統計なし」）。
5. チャート。「従来方式 N 本／新方式 M 本」。
6. 物語、シナリオ（見送りの論拠を含む）。
7. 29 手順（折りたたみ）。各関門には「ドクトリン由来・未検証」または実測値。

owner 向けの HTML/PNG に、未翻訳の列挙値や生の ID を出さない（付録D の表で変換。テスト `test_owner_pages_have_no_raw_enum_or_id`）。

### 11.4 その他

- `fx-monitor-diagnose <pack_id>` が 3 層を別々に報告: データ（足の品質とハッシュ）／仕様（全座標とメニューの比較）／描画（副ファイルの内容と仕様の比較）。
- デバッグ層の画像: (1) 足とピボットだけ、(2) ＋全候補と等級・惜しい波形候補と不成立の理由、(3) ＋ LLM の選択。
- 描画の例外はページに表示する（v3 のページ生成では握りつぶさない。既存 `tools/dashboard.py:455-461` は触らない）。
- ダッシュボードの先頭ページにリンク一覧。未来の足は既定で表示（v3 のページは保存済みの足を自分で読む）。`.claude/commands/royal-road-dashboard.md` の更新案を出す。

---

## 12. ownerさんの正解データ（注釈）

ownerさんの時間が一番貴重なので、**基本は ○／× のタップだけ**。線を描くのは任意。

`fx-monitor-annotate --window-id W --out docs/annotate/W.html`

```python
# src/fx_monitor/annotate/page.py
def build_annotation_page(window: AnnotWindow, menu: StructureMenu, out: Path) -> Path
# window_id = f"{symbol}_{tf}_{asof_iso}_{n_bars}"
```

- 1 ファイルで完結する HTML（外部の JS/CSS なし。`http` という文字列を含まない）。インライン SVG、幅 360px の viewBox。`x = 8 + i × bar_w`、`y` は `[最安値 − 余白, 最高値 + 余白]` の線形写像。データは `<script type="application/json" id="d">` に足・ピボット・対象を埋め込む。JS の関数: `toIndex(x)`、`toPrice(y)`、`snap`（12px 以内の最寄りピボット）。
- 上がローソク足、下が波形。検出した線は番号と 1 文つきで、○／×／不要 のボタン。
- 任意: 2 点タップで線を描き、種類（抵抗線／支持線／チャネル上／チャネル下／ネックライン／水平線）を選ぶ。波形ボタンで三尊などの 3 点を指定。「収束中・方向不明」スイッチ。
- 「コピー」で JSON をクリップボードへ。ownerさんがチャットに貼り、`fx-monitor-annotate-save --json-file <path>` が `OwnerAnnotation`（付録A）で検査して `annotations/owner/<window_id>.json` に保存する。
- 目安: ○× だけなら 1 場面 2〜3 分 **[提案・未計測]**。
- 機械テスト: 埋め込み JSON が往復する、`http` を含まない、例の JSON が `OwnerAnnotation.model_validate` を通る。**タップ操作そのものは機械テストできない**ので、台帳は `ANNOTATE_UI: NOT_CHECKED` のまま ownerさんの確認を待つ。

```python
# src/fx_monitor/annotate/line_score.py
def match(owner_line: OwnerLine, obj: StructObject, atr: float) -> bool
    # 同じ側、足の重なりが owner の線の 60% 以上、重なり区間の平均価格差 <= 1.0×ATR、傾きの差 <= 0.15×ATR/本
def score_detector(annotations_dir: Path) -> LineScore     # 適合率・再現率・×の率・チャネル再現率・場面別
def paired_compare(before: LineScore, after: LineScore) -> PairedResult
```

- `fx-monitor-linescore` が `reports/line_score/<git_sha>.json` を書く。「線が減った」「間違った線が増えた」を数字にする。
- **不合格の判定は対比較**: 同じ注釈済みの場面で、変更後が「owner と一致する線」を差し引き 3 本以上失った、または「owner が × を付けた線」を差し引き 3 本以上増やした、かつ対の符号検定で p < 0.05 の時だけ、pytest `test_line_score_no_regression` が失敗。適合率・再現率そのものは 60 場面たまるまで報告のみ（少ない場面では 5 点の差は誤差）。
- **検出器の数字の凍結は、ownerさんの手描きを条件にしない。** フェーズ3の ○× と「線の引き方」説明書への指摘を反映したら凍結し、`DECISIONS.md` に記録する。少数の場面に数字を合わせ込むと、その場面にだけ合う検出器になるため。

**手描き画像**: 7 枚が会話記録（JSONL の 887、896、1060、1091 行目）から取り出せる状態にあった。場所は一時的なので、**フェーズ0の最初の行動**として ownerさんに保存の可否（Q4）を聞く。会話記録が実装時に無ければ、実装者は「画像がありません。もう一度送ってください」と明示して頼む（`NOT_CHECKED` と書いて黙って進めない）。教材画像 73 枚は会話記録に無いので、再送をお願いする。画像は座標ではない。事前調査の足位置は AI の画素推定（約 ±2 本）で、ownerさんが注釈ページで指定し直すまで「AIの画素推定・owner未確認」と表示する。

任意の道具 `python -m fx_monitor.tools.recover_reference_images --transcript <jsonl> --out docs/reference/owner_drawn/`: 各行の `message.content[]` を走査し、`type=="image"` かつ `source.type=="base64"` の項目を `img_L<行番号>_<k>.<拡張子>` に書く。2 行の合成 JSONL でテスト。

---

## 13. 道具と再現可能なビルド

成果物を `/tmp` に置かない（消えたコーパス作成スクリプトの再発防止）。すべての道具は `src/fx_monitor/tools/<name>.py` に置き、`main(argv: list[str] | None = None) -> int` を持ち、`pyproject.toml` の `[project.scripts]` に登録する。パッケージが未インストールでも動くよう、受け入れ条件は `python -m fx_monitor.tools.<name>` の形で書く。

| コマンド | モジュール | 働き |
|---|---|---|
| `fx-monitor-verify` | `tools/verify.py` | 主張台帳 |
| `fx-monitor-capability` | `tools/capability.py` | 能力宣言の生成 |
| `fx-monitor-research-import <file> --fmt histdata_m1` | `tools/research_import.py` | 取り込み・日本語の品質報告・MANIFEST |
| `fx-monitor-build --config configs/build_v1.json --split DESIGN [--stage asof|structure|all] [--null]` | `tools/build.py` | 足 → 構造 → トリガ → 因子表 → シミュレーション。出力のハッシュを表示 |
| `fx-monitor-research-analyze --split DESIGN --hypothesis H2` | `tools/research_analyze.py` | 登録簿に記録される分析 1 回 |
| `fx-monitor-research-lockbox --open <rule_id>` | `tools/research_lockbox.py` | 開封（生涯 3 回） |
| `fx-monitor-research-forward --rule <id>` | `tools/research_forward.py` | 月次フォワード |
| `fx-monitor-forward-check` | `tools/forward_log.py` | 連鎖の検査 |
| `fx-monitor-judge-prepare / -submit / -finalise` | `tools/judge_*.py` | 判定 1 回 |
| `fx-monitor-anchors` | `tools/anchors.py` | 既存 6 場面を新経路で描いてリンク一覧を作る |
| `fx-monitor-annotate`、`-annotate-save`、`fx-monitor-linescore` | `tools/annotate*.py`、`tools/linescore.py` | 注釈と線スコア |
| `fx-monitor-explain-lines` | `tools/explain_lines.py` | 「線の引き方」説明書 |
| `fx-monitor-diagnose <pack_id>` | `tools/diagnose.py` | 3 層の診断 |

- 全パラメータは `src/fx_monitor/research/params.py` の凍結 dataclass `Params` 1 つに集める。各フィールドに出所（`doctrine:<行>` / `owner:<要件ID>` / `design_default`）をコメントで書く。
- `config_hash = sha256(json.dumps(asdict(params), sort_keys=True))`。
- 実行ごとに `data/research/runs/<run_id>/manifest.json`（git SHA、config hash、データの MANIFEST ハッシュ、出力ハッシュ）。
- `docs/DECISIONS.md`: ownerさんの条件の原文（日本語）、凍結した全パラメータ、§3 の全決定事項と答え、未確認事項（データの利用条件など）。
- `docs/OWNER_REQUIREMENTS.md`: 表 `ID | 要件(原文) | status(DONE/PARTIAL/TODO/NOT_POSSIBLE) | evidence claim_id`。テストが正規表現で読み、G1〜G4、C1〜C13、L1〜L10、V1〜V6、F-a〜F-i がすべてあることを確認。

---

## 14. 実装の順番

順番は固定。**見える成果（フェーズ3）を過去データの取り込みより前に置く。**

各フェーズの終わりの条件: (1) 素の `pytest` が通る、(2) フェーズ0で記録した「通過数」が減っていない、(3) 既存のテストファイルを削除・編集していない（§15 に挙げた例外を除く）、(4) `fx-monitor-verify` の台帳に FAIL がない、(5) safety_lint の 4 本が通る。状態の表示は §10.3 の 3 段階で、`NOT_CHECKED` が残るフェーズを「完了」と呼ばない。

### フェーズ0 — 土台と ownerさんの決定

- **最初の行動**: ownerさんに Q1〜Q5 を聞く（手描き画像の保存可否を含む）。答えを待たずに既定で進められる作業は進める。
- **ファイル**: `pyproject.toml`（`[tool.pytest.ini_options]` に `pythonpath = ["src"]` を追加、新しい script の登録）、`.github/workflows/tests.yml`（`pip install -e .[dev] && pytest -q`。ネットワーク要件は未確認）、`tools/verify.py`、`tools/claims.py`、`tools/capability.py`、`docs/DECISIONS.md`、`docs/OWNER_REQUIREMENTS.md`、`docs/OWNER_DATA_GUIDE.md`、`docs/SPEC_proposal.md`、`research_state/` と `owner_inputs/` の雛形（`history_events.csv` はヘッダのみ）。
- **基準の記録**: `python3 -m pytest -q | tail -1` の出力をそのまま `DECISIONS.md` に写す（事前調査では「195 passed, 4 skipped」「197 件」と数字が割れているので、実測を正とする）。
- **テスト**: `test_capability_default_is_pessimistic`、`test_capability_field_flips_one_line`、`test_owner_requirements_all_have_status`、`test_committed_state_paths_not_gitignored`、`test_new_pages_contain_watermark_and_no_forbidden_tokens`（雛形）。
- **機械検査の通過条件**: 素の `pytest` が収集エラーなしで通る。`fx-monitor-verify` が台帳を書く。
- **owner の主張**: `OWNER_DECISIONS_Q1_Q5`、`REF_IMAGES`。

### フェーズ1 — as-of の核（7 日分のファイルと合成データで作れる）

- **ファイル**: `market/bars.py`、`market/symbol.py`、`structure/asof.py`、`structure/pivots.py`、`structure/indicators_series.py`、`structure/dow.py`、`tests/helpers/synth.py`（`make_m1(n_days, seed)`、`random_walk_m1(n_days, seed)`）。
- **テスト**: 合成 1 分足の集計の往復、夏時間の切り替えをまたぐ D1 境界、`completed_upto` が未完成の足を返さない、合成足がピボットにならない、切り詰め不変（200 個）、未来差し替え、ピボットの総当たり一致（500 個・規模ラベル込み）、`atr14` が `j−14..j` だけに依存、指標の 1,300 本一致、4 個未満で Dow が UNKNOWN、既存 6 場面で新ピボット（0.5 倍率）の数が既存と大きく違わないことの報告（合否なし）。

### フェーズ2 — 構造エンジン

- **ファイル**: `structure/objects.py`、`lines.py`、`channels.py`、`levels.py`、`patterns.py`、`fib.py`、`events.py`、`engine.py`、`tools/explain_lines.py`。
- **テスト**: `owner_lines_core` と既存関数の同等性（200 組＋6 場面）、`test_owner_rules_present`、`test_legacy_lines_all_in_menu`、仕込んだ 4 タッチ線を傾きまで正確に検出、実体が交差する線は等級 B、等級 A の線に実体抜けがない（固定 seed 200 ケース）、タッチ足とブレイク足が同時に成立しない、ブレイク時の凍結（等級 A の線のブレイク→ `f_line_grade_a=1`）、相棒の線が必ず付く、合成ウェッジが `CONVERGING`、退化したチャネル（幅が負・交点が過去）が不採用、逆三尊の検出、惜しい候補に不成立の理由が付く、状態機械の台本 6 本、`test_cache_equals_replay`、メニュー全体の切り詰め不変、コールドスタート同等、処理時間の関門（§8.8）。
- **基準テスト（結果をそのまま報告。合わせ込まない）**: アンカー 1・2・4・5・6 のチャネル（§8.5）。

### フェーズ3 — ownerさんに見える成果（ここで目視をもらう）

- **ファイル**: `render/entry_chart.py`（`overlay` 引数の追加）、`tools/anchors.py`、`annotate/page.py`、`annotate/line_score.py`、`tools/annotate*.py`、`tools/linescore.py`、`tools/recover_reference_images.py`（任意）。
- **渡す物**: 既存 6 場面を新経路で描いたページ（`--asof` 指定、足と波形の両方に線、等級、チャネルのペア、三尊/ダブルトップの名前、ブレイクの印、予定 ENTRY/STOP/TARGET、未来の足）と、リンク一覧。すべてに **「線の確認用・勝率の根拠ではない」**。「線の引き方」説明書。Q6〜Q9 の並べた図。
- **テスト**: `overlay=None` で既存の描画テストが通る、副ファイルに選択対象が 2 回出る、ページに「従来 N 本／新 M 本」があり M >= N、生の ID・列挙値が出ない、注釈 JSON の往復。
- **owner の主張**: `ANCHORS_VISUAL`（6 場面の ○×）、`HS_GOLDEN`（三尊の場面の指定）、`LINE_RULES_DOC`（説明書への指摘）、`ANNOTATE_UI`。
- **ここで止まる**: ownerさんの目視（OK でも NG でも）と指摘の反映、検出器の数字の凍結が済むまで、フェーズ5 以降はこの検出器を使い始めない。フェーズ4 の実装者側の作業（4a）は並行してよい。

### フェーズ4 — 過去データ

- **4a（実装者・合成見本だけで作れる）**: `market/histdata_import.py`、`market/quality.py`、`market/events.py`、`tools/research_import.py`。テスト: EST→UTC、形式違いで日本語メッセージつき停止、時刻の意味の検査 3 つ、重複・欠落・異常値の検出、`experiment_7day.json` が品質検査で不合格、出典のないイベント行の拒否、イベントの健全性検査。
- **4b（ownerさんの作業）**: 手順書に従って 1 ファイル → 形式確認 → 残り。台帳は `DATA: NOT_CHECKED` から `PASS`/`FAIL` へ。データが得られない時は「データ待ち」と表示し、フェーズ5・6 は合成データで作り、フェーズ7 は始めない。

### フェーズ5 — トリガ・関門・シミュレータ

- **ファイル**: `research/params.py`、`research/triggers.py`、`research/gates.py`、`research/sim.py`、`tests/research/fixtures/*.json`（手作りの 12 列＋数値例 4 つ）。
- **テスト**: 数値例 4 つの完全一致、時間切れ、週末決済、`NO_ENTRY`（合成足・週の端）、`NO_FILL`、`NO_TARGET`、ENTRY が常に足 `k+1` の始値以降の最初の 1 分足、等級 B の線でも発火、収束チャネルの中でも発火し `f_inside_converging=1`、関門が BLOCK でも行が残る、同じ足の重複に `dup_of`、`overlap` が出口ごと、`shock` が関門と因子で同じ関数、スプレッドの優先順位。
- `fx-monitor-build --null` の総量検査（§5.7）。

### フェーズ6 — 因子表・統計・登録簿・報告

- **ファイル**: `research/factors.py`、`stats.py`、`splits.py`、`analysis.py`、`report.py`、`risk_info.py`、`research_state/prereg/*.json`。
- **テスト**: 統計関数の既知の答え、因子の切り詰め不変、VALIDATION/LOCKBOX の結果が指定なしでは生成されない、開封 4 回目の拒否、仕込み検出、かき混ぜ検査（50 回中 40 回以上で支持 0）、`assert_complete`、先頭の固定欄に円換算と当てにならなさの文がある、3 年分と 15 年分の fixture で分割と「昇格不可」表示、決定性（2 回のビルドでハッシュ一致）。

### フェーズ7 — 最初の本番の研究

- H0 → H0b → H1 → H2 → H3 → H4（DESIGN）、候補最大 3 つを VALIDATION へ。
- 結果は `docs/research/report_<run_id>.html`。固定した `rule_id` と段階、または「候補なし」と次の登録済み仮説。ownerさんは先頭 10 行と実例 20 枚を見る。

### フェーズ8 — 判定レイヤ

- **ファイル**: `judgement/enums.py`、`step_contract.json`、`step_rules.py`、`plans.py`、`status.py`、`pack_v3.py`、`prompt_v3.py`、`selection_schema.py`、`selection_validator.py`、`spec_compiler.py`、`store_v3.py`、`tools/judge_*.py`、`tools/diagnose.py`、`.claude/commands/royal-road-check.md` の更新案。
- **テスト**: W1 欠落で `g_htf` UNKNOWN、カレンダー失敗で `g_event` UNKNOWN、主軸 RR2 で予定 RR 1.28 → HOLD、手順 3 が対象外、未知の ID・生の価格・緩めた状態・英語の理由がそれぞれ正しい規則で拒否、コンパイル結果が既存スキーマと `post_validate` を通る、座標がメニューと一致、等級 A の線が「最も急」でなくチャネルもある fixture が通る、修理は 2 回で止まり帯つきの代替、関門が止めていても主プランが表示される、ファンダ未入力で「（ファンダ未確認）」が付く、安全フラグ 4 つの既存テストが通る、保存した判定の検索が T 以降の結果を返さない。
- **owner の主張**: `JUDGE_PAGE_VISUAL`。

### フェーズ9 — フォワード観察と証拠段階

- **ファイル**: `research/forward.py`、`tools/forward_log.py`、`research/promotion.py`、`research/reconcile.py`。
- **テスト**: 連鎖の検査が改ざんを検出、段階が fixture に対して表どおりに決まる、ライブの行が昇格統計に入らない、締め日未登録のモデルは `CONTAMINATED`、照合率 80% 未満で過去成績を隠す、`ack.json` がなければ段階 5 にならない。

---

## 15. 既存のコード・テスト・コーパスの扱い（ファイルごとの約束）

**変えないもの**: `live/embedding.py`（`VECTOR_DIM`）、`RangePack` のフィールド名（`high_24h` 等）、`check_prepare` の既定の窓 60、`offline/ohlc_archive.py` のキャッシュ形式、`corpus/entry_validator.py` の定数と規則、`live/post_validate.py`、`live/structure_detector.py`、`live/pivots_v2.py`、`corpus/outcome.py`、`corpus/store.py`、`ai/prompt_builder_v2.py`、`ai/knowledge_pack_v2.json`、`ai/decision_screen_spec_schema.py`、`offline/batch_runner.py`、`postmortem/`、既存のテスト全部、`docs/SPEC.md`。

| 対象 | 行うこと（追加のみ） | 影響するテスト |
|---|---|---|
| `pyproject.toml` | `pythonpath`、script の追加 | なし |
| `live/market_pack_v2.py:104` | `timeframe` の Literal に `"M15"`, `"H1"` を追加（§9.9 の確認つき） | `tests/live/test_market_pack_v2.py` を読んで確認。期待値は変えない |
| `render/entry_chart.py` | 省略可能な `overlay` 引数 | `tests/render` はそのまま通ること |
| `tools/check_prepare.py` | `--asof ISO` を追加（既存の切り出しの前に `t <= asof` で切るだけ）。v2 プロンプトの「24h」という見出し文言は触らない（文言の修正は `SPEC_proposal.md` に提案として書く） | 既存テストはそのまま。新規 `test_check_prepare_asof` |
| `tools/dashboard.py`、`tools/monthly_report.py` | 既存の「勝率」の横に注記「旧ラベル（取引の勝率ではありません）」を足す提案を `SPEC_proposal.md` に書く。**ownerさんの承認後**に実施し、その時に `tests/tools/test_dashboard.py`、`test_other_tools.py` の該当の期待値を同じコミットで更新 | 承認後のみ |
| 保存済み 6 件 | 移動しない。`research_state/legacy_entries.txt` に ID を列挙し、統計から除外。「再現不能・参考」と表示（4 件は今の `post_validate` でエラー、2 件は後知恵の文を含む） | なし |
| 新しい保存先 | `research_state/judgements_v3/`。検索キーは因子ベクトル＋トリガの種類 | 新規 |
| `data/corpus_pngs/` の孤立 PNG 110 枚、`.gitignore` と追跡ファイルの食い違い | 一覧を出すだけ。削除は Q16 | なし |

---

## 16. できないこと

- 利益の保証。このドクトリンの中に、コスト後も残る高勝率の方法があるという保証。「見つからない」が一番ありそうな結果です。
- AI がチャートを目で確かめること。コードが示せるのは数字の性質だけです。
- ownerさんの手描きの線を完全に再現すること。近い直線の候補を出し、ownerさんが ○× を付けます。
- データからファンダ優先を判断すること。スタンス・発言・口先介入（手順 1・4・手順 2 のキーワード部分）は 0 円の構造化データがなく、過去検証もできません。
- 過去のイベント回避を完全に適用すること。出典つきで入れられた系列だけで、突発ニュースは対象外です。
- 手順 3（介入帯）を EUR/USD に適用すること。
- ストップ注文の位置を測ること（手順 18）。板情報がないので構造からの推定です。
- 出来高を使うこと（データにありません）。
- bid だけの履歴から、ownerさんの口座の実際のスプレッドと滑りを測ること。ownerさんが記録するまで仮定です。
- 実際の約定の再現（指標時のスプレッド拡大、約定拒否、ownerさんの反応時間と規律）。
- 過去データで LLM の判断を公正に測ること。締め日より後のフォワード分だけが根拠で、たまるのは遅いです。
- 複雑な因子の組み合わせを確実に検定すること。数千件のトリガでは、重み 1 の点数と単独因子の効果までしか安全に推定できません。本当に効く複雑な組み合わせを見逃す可能性があります。
- 小さな優位性を短期間で確認すること（§5.9）。
- 今ある 7 日分のファイルと 6 件から結論を出すこと。
- 消えた `/tmp` のコーパス作成スクリプト、`L_AUTO` の線を入れていた処理、教材画像 73 枚の復元。
- 0 円で研究品質のライブ信号を出すこと。ライブは参考値で、厳密なフォワードは月次です。
- 発注、ブローカー接続、建玉の自動計算。
- **この文書の時点で、何かが動くと確認すること。** データの入手可否、処理時間、既定値、既存コードとの適合（`timeframe` の拡張、既存関数の戻り値の形など）はすべて未確認です。

---

## 付録A. 型の定義

特記がなければ `@dataclass(frozen=True)`。pydantic と書いたものは `BaseModel`。`TriggerModel`・`GateResultModel` は `Trigger`・`GateResult` と同じ項目の pydantic 版（パックに入れるため）。

```python
# market
SymbolMeta(symbol: str, pip: float)                                   # EURUSD → pip=0.0001
ManifestEntry(file: str, sha256: str, rows: int, first_t: int, last_t: int, fmt: str, quality_summary: dict[str, float])
QualityReport(ok: bool, fatal: list[str], gaps: list[tuple[int, int]], spikes: list[int],
              share_h_eq_l: float, share_wickless: float, excluded_weeks: list[int], message_ja: str)
Event(ts_utc: int, currency: str, impact: str, name: str, source: str, checked_by: str)
EventSet = tuple[Event, ...]
FundInput(stance_fed: str, stance_ecb: str, remarks: tuple[str, ...], entered_at: str, valid_until: str)
OwnerPrefs(exit_rule: Literal["X_RR1", "X_RR2", "X_STRUCT"] = "X_RR2", exit_decided_by_owner: bool = False,
           fund_stance_required: bool = False, htf_unknown_blocks: bool = True)     # owner_inputs/preferences.json

# structure
IndicatorSeries(sma20, sma75, ema200, bb_mid, bb_up, bb_lo, rsi14, macd, macd_signal: np.ndarray)   # 無効な所は NaN
CoreLine(start_index: int, end_index: int, slope_pip_per_bar: float, intercept: float, weighted_touches: float,
         touch_indices: tuple[int, ...], anchor_scale: str)
Channel(id: str, tf: str, upper_id: str, lower_id: str, type: Literal["PARALLEL", "CONVERGING", "DIVERGING"],
        ov_start: int, ov_end: int, width_start: float, width_asof: float, ratio: float, apex_i: int | None,
        containment: float, alive: bool, partner_synthetic: bool)
Pattern(id: str, tf: str, type: Literal["DT", "DB", "HS", "IHS"], points: tuple[tuple[int, float], ...],
        neck_object_id: str, height_pips: float, state_ja: str)
PatternNearMiss(tf: str, type: str, points: tuple[tuple[int, float], ...], failed_rule_ja: str)
FibLeg(tf: str, i_start: int, p_start: float, i_end: int, p_end: float, zone_lo: float, zone_hi: float)
StructureMenu(asof_t: int, objects: tuple[StructObject, ...], states: dict[str, ObjState], channels: tuple[Channel, ...],
              patterns: tuple[Pattern, ...], near_misses: tuple[PatternNearMiss, ...], dow: dict[str, str],
              fib: dict[str, FibLeg | None], menu_score: dict[str, float], legacy_line_ids: tuple[str, ...])
def menu_json(menu: StructureMenu) -> str        # キー順固定・浮動小数 %.10g。テストの比較とハッシュに使う

# research
Stats(n: int, n_weeks: int, trades_per_month: float, win_rate: float, win_ci: tuple[float, float],
      target_hit_rate: float, share_timeout: float, mean_timeout_r: float, avg_win_r: float, avg_loss_r: float,
      realised_rr: float, breakeven_win_rate: float, exp_r: float, exp_r_ci: tuple[float, float], exp_pips: float,
      profit_factor: float, max_dd_r: float, longest_losing_streak: int, share_ambiguous: float, cost_multiplier: float)
ScoreStats(score: int, n: int, n_weeks: int, win_rate: float, win_ci: tuple[float, float], exp_r: float,
           exp_r_ci: tuple[float, float], split: str, rule_id: str | None)
RuleFile(rule_id: str, trigger_kind: str, exit_rule: str, tf: str, factors: list[str], threshold: int,
         config_hash: str, frozen_git_sha: str, frozen_at: str)
         # rule_id = rule_id を除いた JSON（キー順固定）の SHA-256 の先頭 12 桁。道具は git tag を打たない（手順書に書く）
Params(...)                                       # §13。全パラメータ。フィールドごとに出所コメント
RunState(m1_period: str | None = None, quality: str | None = None, tf_ok: dict[str, bool] = {}, spread_source: str | None = None,
         spread_pips: float | None = None, calendar_live_ok: bool = False, history_events_n: int | None = None,
         fund_supplied: bool = False, checks_passed: int = 0, checks_total: int = 0, visual: str | None = None,
         tests_tried: int = 0, lockbox_opened: int = 0, evidence_stage: str | None = None,
         exit_rule: str = "X_RR2", exit_decided_by_owner: bool = False)

# judgement
TfCoverage(ok: bool, bars: int, last_t: int | None, source: str, note_ja: str)
FactValue(pydantic: value: float | int | str | bool | None, unit: str, tf: str | None, source_fn: str)
Plan(pydantic: id: str, object_id: str, tf: str, side: Literal["LONG", "SHORT"],
     stage: Literal["BREAK_WAIT", "RETEST_WAIT", "CONFIRM_WAIT", "FIRED"], break_level: float | None,
     entry_plan: float, stop_plan: float, target_plan: float | None, planned_rr: float | None, exit_rule: str,
     trigger_id: str | None, label_ja: str)
CaseDigest(pydantic: case_id: str, asof_utc: datetime, outcome_known_at: datetime, summary_ja: str, base_rate: ScoreStats | None)
Provenance(pydantic: git_sha: str, kp_version: str, config_hash: str, data_manifest_hash: str | None, prompt_sha256: str | None, model: str | None)
Issue(pydantic: rule: str, severity: Literal["ERROR", "WARN"], field: str, message_ja: str)
StepContract(key: str, owner: str, allowed_verdicts: tuple[str, ...], required_facts: tuple[str, ...])
DisplayWindow(tf: str, bars: BarArray, i_first: int, i_last: int, forward_ext: int = 12)
JudgementRecordV3(pydantic: pack: JudgementPackV3, selection: JudgementSelectionV3, validator_reports: list[list[Issue]],
                  llm_status: Literal["OK", "REPAIRED", "FAILED_REPAIR"], status_v3: StatusV3, fund_unconfirmed: bool,
                  spec_v1: AiDecisionScreenSpec, evidence: Literal["FORWARD", "CONTAMINATED"],
                  visual: Literal["未", "OK", "NG"], outcome_known_at: datetime | None)

# render / annotate
RenderOverlay(series: dict[str, np.ndarray], objects: list[dict], markers: list[dict], legend: list[tuple[str, str]],
              layer: Literal["default", "bars_only", "candidates", "selection"])
AnnotWindow(window_id: str, symbol: str, tf: str, bars: BarArray, pivots: tuple[Pivot, ...], asof_i: int)
OwnerLine(pydantic: kind: Literal["RESISTANCE", "SUPPORT", "CH_UPPER", "CH_LOWER", "NECK", "HORIZONTAL"],
          i0: int, p0: float, i1: int, p1: float, pair_id: str | None)
OwnerAnnotation(pydantic: window_id: str, annotator: str, created: str, lines: list[OwnerLine],
                patterns: list[dict], verdicts: list[dict],          # verdicts: {object_id, verdict: "OK"|"WRONG"|"UNNEEDED"}
                undecidable: bool, note_ja: str)
LineScore(n_windows: int, precision: float, recall: float, wrong_flag_rate: float, channel_recall: float,
          per_window: dict[str, dict[str, int]])
PairedResult(lost_matches: int, gained_matches: int, gained_wrong: int, lost_wrong: int, p_value: float, regression: bool)
```

---

## 付録B. 29 手順の事実・判定規則・テンプレート（STEP_RULES）

`src/fx_monitor/judgement/step_rules.py: build_step_fact(key, view, menu, plans, gates, factors, calendar, fund) -> StepFact`。規則は上から順に判定し、最初に当たったものを採る。「プラン」= 主プラン。主プランがない時、方向に依存する手順は `WAIT`（文は「対象となる予定がまだありません」）。テンプレートの `{…}` はコードが埋める。文末は付録D の表示名で書く。数値の欄は例。

| # | キー | 担当 | 事実 | 判定規則 | テンプレート（骨子） |
|---|---|---|---|---|---|
| 1 | `fundamental_environment_check` | OWNER | 今日の予定イベント一覧、`fund` | `fund` なし → NOT_SUPPLIED。あり → LLM が言い換え、許可 {PASS, WARN} | 「ファンダ環境：本日の予定は{events_ja|取得失敗}。中銀スタンス・要人発言は{未供給のため判断しません|owner入力: …}。」 |
| 2 | `crisis_mode_detection` | CODE（副事実つき） | `shock`、直近の HIGH イベントからの分、キーワード=NOT_SUPPLIED | `shock` → BLOCK。発表後 0〜60 分 → BLOCK。カレンダー取得失敗 → UNKNOWN。他 → PASS | 「危機モード：直近 3 本の H1 の値幅は ATR の{x}倍（基準 3 倍）。重要発表から{m}分。要人発言のキーワードは未供給。」 |
| 3 | `intervention_zone_check` | CODE | — | 常に NOT_APPLICABLE | 「介入帯：ドクトリンは円絡みの通貨だけを定義しており、EUR/USD は対象外です。」 |
| 4 | `verbal_intervention_scan` | OWNER | `fund.remarks` | なし → NOT_SUPPLIED。あり → LLM、許可 {PASS, WARN} | 「口先介入：発言データは{未供給|owner入力 n 件}。」 |
| 5 | `htf_full_scan` | CODE | W1/D1/H4/H1 の Dow | どれか UNKNOWN → UNKNOWN。他 → PASS | 「上位足の確認：週足{…}、日足{…}、4 時間足{…}、1 時間足{…}。{不足があれば: ○○はデータ不足で判断不能}」 |
| 6 | `environment` | CODE | D1・H4 の Dow、プランの方向 | プランなし → WAIT。D1 か H4 が逆 → BLOCK。H4 が RANGE/BROKEN → WARN。他 → PASS | 「環境認識：日足{…}・4 時間足{…}で、{買い|売り}の予定と{一致|逆行|中立}。」 |
| 7 | `htf_dow` | CODE | H4 の Dow、最後の押し安値/戻り高値 | UNKNOWN → UNKNOWN。プランなし → WAIT。逆 → BLOCK。RANGE/BROKEN → WARN。一致 → PASS | 「4 時間足のダウ：{…}。直近の{押し安値|戻り高値}は{p}。」 |
| 8 | `htf_lines_check` | CODE | 進行方向で最も近い D1/W1 水準・丸い数字、距離（H1 ATR 倍） | D1 データなし → UNKNOWN。プランなし → WAIT。3 倍未満 → BLOCK。他 → PASS | 「上位足の壁：進行方向の最寄りは{名前}{p}で、ATR の{x}倍先（基準 3 倍）。」 |
| 9 | `horizontal_levels` | CODE | 水準の数、最寄りの水準のタッチ数・役割転換・ブレイク回数 | 終値から 3×ATR 以内にタッチ 3 以上の水準あり → PASS。他 → WARN | 「水平線：有効な水準は{n}本。最寄りは{p}（タッチ{t}回、役割転換{あり|なし}、抜け{b}回）。」 |
| 10 | `trendline` | CODE | owner 線の数 N、等級 A の数 M、3 ピボット線の数、従来方式の本数 | 等級 A で有効な線あり → PASS。線はあるが全部等級 B → WARN。なし → WAIT | 「トレンドライン：owner条件で{N}本（実体抜けなし{M}本）、3 点線{q}本。従来方式{n0}本。」 |
| 11 | `wave_pattern` | LLM 選択 | 波形候補、惜しい候補、未実装の波形名 | コード案: ネック割れ/リテストの波形あり → PASS、形成中 → WAIT、なし → WARN。許可 {PASS, WAIT, WARN} | 「波形：候補は{一覧}。惜しい候補{一覧と理由}。未実装の波形: トリプルトップ/ボトム、フラッグ、ペナント、三角。」＋LLM の理由 |
| 12 | `wave_lines` | LLM 選択 | 選んだ波形のネック・高さ | 波形なし → WAIT。許可 {PASS, WAIT} | 「波形の線：ネックラインは{線名}{p}、波形の高さ{h}pips。」＋LLM の理由 |
| 13 | `fibonacci_zone` | CODE | 波の始点・終点、50〜61.8% の帯、終値が中か | 波なし → UNKNOWN。帯の中 → PASS。他 → WAIT | 「フィボ：{始点}→{終点}の波で 50〜61.8% は{lo}〜{hi}。現在値は{帯の中|外}。」 |
| 14 | `buildup_check` | LLM 選択 | 対象ごとの直前 6 本と前 12 本の平均値幅の比、線との距離 | コード案: `f_buildup` 相当が成立 → PASS、他 → WAIT。許可 {PASS, WAIT, WARN} | 「ビルドアップ：{線名}の手前で値幅が{r}倍に縮小（基準 0.7 倍未満）。」＋LLM の理由 |
| 15 | `ma_alignment` | CODE | SMA75 との位置、上位足 SMA20 の傾き、EMA200 との位置 | SMA75 なし → UNKNOWN。プランなし → WAIT。全部一致 → PASS。他 → WARN | 「移動平均：価格は SMA75 の{上|下}、上位足 SMA20 は{上向き|下向き}、EMA200 の{上|下|算出不能}。予定の方向と{一致|一部不一致}。」 |
| 16 | `indicator_environment` | CODE | 時間足の Dow、BB 幅の順位（直近 300 本）、RSI | BB 幅が下位 20% → WAIT（スクイーズ）。Dow が RANGE → WARN。データ不足 → UNKNOWN。他 → PASS | 「相場の型：{トレンド|レンジ|スクイーズ}。BB 幅は直近 300 本の下から{x}%、RSI {v}。」 |
| 17 | `divergence_check` | CODE | 直近 2 つのスイング高値/安値での RSI・MACD | ピボット不足 → UNKNOWN。プランと逆向きのダイバージェンス → WARN。他 → PASS | 「ダイバージェンス：{高値側|安値側}で RSI{あり|なし}・MACD{あり|なし}。」 |
| 18 | `stop_zone_estimation` | LLM 選択（推定） | スイング高安 ± 0.5×ATR、丸い数字 | 許可 {PASS, WARN, UNKNOWN} | 「ストップ帯（推定であり実測ではありません）：候補は{一覧}。」＋LLM の理由 |
| 19 | `breakout` | CODE | プランの対象の状態、ブレイク価格、ブレイク足の実体比 | プランなし → WAIT。FAILED → BLOCK。INTACT → WAIT。BROKEN 以降 → PASS | 「ブレイク：{線名}は{未ブレイク(抜ける価格 {p})|ブレイク済み|失敗}。」 |
| 20 | `retest_second_wave` | CODE | リテスト回数、ブレイクからの本数 | EXPIRED → WARN。BROKEN → WAIT。RETESTING/CONFIRMED → PASS。他 → WAIT | 「リテスト：{待ち|{n}回目を確認中|確認済み|期限切れ}（ブレイクから{b}本）。」 |
| 21 | `confirmation_candle` | CODE | 確認足の形、実体の ATR 倍 | 発火済み → PASS。他 → WAIT | 「確認足：{大陽線|大陰線|ピンバー|包み足|まだ出ていません}（実体は ATR の{x}倍）。」 |
| 22 | `mtf_alignment` | CODE | `f_htf_*_align` の 4 つ | どれか None → UNKNOWN。プランなし → WAIT。H4 か D1 が −1 → BLOCK。H1 と H4 が 1 → PASS。他 → WARN | 「時間足の一致：週{○△×}・日{○△×}・4 時間{○△×}・1 時間{○△×}（{c}/4 が同方向）。」 |
| 23 | `triple_confluence_count` | CODE | `c_triple` と内訳 | プランなし → WAIT。1 以下 → WARN。2 以上 → PASS | 「三重の重なり：{c}/3（フィボ{○×}・波形{○×}・役割転換{○×}）。ドクトリンでは{見送り水準|候補|最良}。」 |
| 24 | `confluence_count` | CODE | `c_five` と内訳、score と過去成績 | プランなし → WAIT。2 以下 → WARN。3 以上 → PASS | 「根拠の数：{c}/5。同じ数の過去成績は{勝率…% 期待値… 件数…|統計なし}。」 |
| 25 | `entry_price` | CODE | プランの段階、ENTRY | プランなし → WAIT。FIRED → PASS。他 → WAIT | 「エントリー：{予定|成立} {p}（{線名}の{ブレイク|リテスト|確認}）。」 |
| 26 | `stop_price` | CODE | STOP、距離（pips、ATR 倍） | プランなし → WAIT。距離 < 0.5×ATR → WARN。他 → PASS | 「損切り：{予定|成立} {p}（エントリーから{d}pips、ATR の{x}倍）。」 |
| 27 | `target_price` | CODE | TARGET、出口の種類 | プランなし → WAIT。X_STRUCT で対象なし → WARN。他 → PASS | 「利確：{予定|成立} {p}（{損切り幅の 1 倍|2 倍|反対側の{線名}}）。」 |
| 28 | `rr_check` | CODE | 予定 RR、基準、コスト込み RR | プランなし → UNKNOWN。基準未満 → BLOCK。他 → PASS | 「リスクリワード：{rr}（基準 {rr_min}、{owner決定|ドクトリン既定}）。コスト込みでは{rr_net}。」 |
| 29 | `event_clear` | CODE | 前後 60 分の HIGH イベント、取得状態 | 取得失敗 → UNKNOWN。あり → BLOCK。なし → PASS | 「イベント：前後 60 分に重要指標は{なし|{名前}が{m}分後}。{取得失敗のため判断不能}」 |

---

## 付録C. 因子の定義（`research_state/prereg/factors_v1.json` に写す）

記号: `k` = トリガ足、`X` = トリガ時間足、`N = NEXT_TF[X]`、`a = atr14_X[k]`、`obj` = 参照した対象、`L = price_at(obj, k)`、`jN` = `N` の最後の完成足。「凍結」= ブレイク系トリガ（B2/T2/T1）では `*_at_break` の値、タッチ系（B1/T3）では足 `k−1` 時点の値。方向の表記は LONG（SHORT は鏡写し）。型: B=二値、O=順序、C=カテゴリ、F=実数。C は水準ごとの指示列（`f_obj_kind__TL_OWNER` など）に展開して二値にする。`None` はそのまま `None`。

| 因子 | 型 | 定義 | 二値化 | 手順・出所 |
|---|---|---|---|---|
| `f_htf_h1_align`、`_h4_`、`_d1_`、`_w1_` | O | その時間足の Dow が UP → 1、DOWN → −1、RANGE/BROKEN → 0、UNKNOWN → None | `== 1` | 5,6,7,22 |
| `c_htf_align` | O | 上の 4 つのうち 1 の数（どれか None なら None） | `>= 3` | 22 |
| `f_htf_wall_clear` | B | `c[k]` から進行方向に `3 × H1 の atr14` 以内に、D1 由来の `HTF_SR`・100 pip 刻みの `ROUND`・前週高値/安値がない | そのまま | 8 |
| `f_tf_dow_align` | B | `X` の Dow が UP | そのまま | 24 |
| `f_next_dow_align` | B | `N` の Dow が UP | そのまま | 22 |
| `f_obj_kind` | C | `obj.kind` | 指示列 | 9,10,11 |
| `f_obj_touches3` | B | タッチイベント数（凍結）>= 3 | そのまま | 9 |
| `f_role_reversal` | B | 水平系で `role_reversal`。斜めの線は 0 | そのまま | 9 |
| `f_round_near` | B | `L` と最寄りの 50 pip 刻みの差 <= `0.25 × H1 の atr14` [提案] | そのまま | 9 |
| `f_line_grade_a` | B | 線（`TL_*`）で等級（凍結）が A。線でなければ None | そのまま | owner L2,L6 |
| `f_line_recent_touch` | B | 線で `bars_since_last_touch`（凍結）<= 30。線でなければ None | そのまま | owner L4 の D |
| `f_line_long` | B | 線で `duration_bars >= 40`。線でなければ None | そのまま | owner L4 の E |
| `f_line_owner_legacy` | B | `"LEGACY60" in obj.gens` | そのまま | owner L4 |
| `f_inside_converging` | B | 足 `k−1` の終値が、`k−1` 時点で有効な CONVERGING チャネルの中 | そのまま | owner L9 |
| `f_converging_break` | B | ブレイク系で、`obj` が `k−1`（T2 は `break_i−1`）時点で有効だった CONVERGING チャネルの境界 | そのまま | owner L9 |
| `f_channel_boundary` | B | `obj` がいずれかのチャネルの境界 | そのまま | 10 |
| `f_pattern_complete` | B | `obj.kind` が `NECK_*` | そのまま | 11,19 |
| `f_fib_zone` | B | `X` のフィボの波があり、`c[k]` が 50〜61.8% の帯の中。波がなければ None | そのまま | 13 |
| `f_buildup` | B | ブレイク系のみ（他は None）。`b = break_i`。`mean(h−l)[b−6..b−1] < 0.7 × mean(h−l)[b−18..b−7]` かつ `b−6..b−1` の終値がすべて `L` から `1 × a` 以内 | そのまま | 14 |
| `f_break_body50` | B | ブレイク系のみ。ブレイク足の `|c−o| >= 0.5 × (h−l)` | そのまま | 19 |
| `f_retest_single` | B | T1 のみ。リテストイベントが 1 回 | そのまま | 20 |
| `f_ma_side` | B | `c[k] > sma75_X[k]`。NaN なら None | そのまま | 15 |
| `f_ma_slope` | B | `sma20_N[jN] − sma20_N[jN−5] > 0`。NaN なら None | そのまま | 15 |
| `f_ema200_side` | B | `c[k] > ema200_X[k]`。NaN なら None | そのまま | 15 |
| `f_squeeze_before` | B | `k−1` の BB 幅が `k−300..k−1` の下位 20% 点以下。有効な幅が 300 本なければ None | そのまま | 16 |
| `f_rsi_div` | B | SHORT の場合で記述: `X` の確定 swing/major 高値ピボットの最後の 2 つ `H1, H2`（`H2.i >= k−60`、`k` 時点で確定）で `H2.price > H1.price` かつ `rsi[H2.i] < rsi[H1.i]`。2 つなければ None。LONG は安値で鏡写し | そのまま | 17 |
| `f_macd_div` | B | 同じ規則で MACD 線 | そのまま | 17 |
| `f_stop_beyond_swing` | B | `trigger.stop` が、`k−60..k` の最後の確定 swing/major 安値ピボットの価格より下。なければ None。（推定） | そのまま | 18 |
| `f_confirm_body` | B | 足 `k` の `c−o >= 1.0 × a` | そのまま | 21 |
| `f_power_candle` | B | 足 `k` の `c−o >= 2.0 × a` | そのまま | 21 |
| `f_confirm_kind` | C | 足 `k` の形: BODY / PIN / ENGULF / NONE（§8.7.2 の順で最初に当たったもの） | 指示列 | 21 |
| `f_event_clear60`、`f_event_clear30` | B | 出典つきイベントが前後 60 / 30 分にない。履歴の状態が `SOURCED_HISTORY` でなければ None | そのまま | 29 |
| `f_shock_clear` | B | `not shock(view)`。None は None | そのまま | 2 |
| `f_session` | C | 現地時計（夏時間つき）: LONDON = ロンドン 08:00〜16:30、NY = ニューヨーク 08:00〜17:00、TOKYO = 東京 09:00〜15:00。両方なら OVERLAP。優先 OVERLAP > LONDON > NY > TOKYO > OFF | 指示列 | ドクトリン外 |
| `f_stop_ge_5x_cost`、`f_stop_ge_2x_cost` | B | `|c[k] − stop| / pip >=` 5 倍 / 2 倍 ×（`spread_pips(t_close_k) + slip_entry + slip_stop`） | そのまま | ドクトリン外 |
| `f_menu_score` | F | §8.4.5 の並び点数（凍結） | `>= 8` [提案] | 設計 |
| `c_triple` | O | `[f_fib_zone==1] + [f_pattern_complete==1] + [f_role_reversal==1]`。`f_fib_zone` が None なら 0 として数える | `>= 2` | 23 |
| `c_five` | O | `[f_tf_dow_align==1] + [f_obj_touches3==1] + [f_ma_side==1] + [f_rsi_div==1 or f_macd_div==1] + [f_confirm_body==1]`（None は 0） | `>= 3` | 24 |
| `g_htf`、`g_event`、`g_crisis`、`g_convergence`、`g_rr`、`g_data` | B | §5.5 の関門（PASS=1、BLOCK=0、UNKNOWN=None）。`g_rr` は出口ごとに計算 | そのまま | 関門 |
| `f_llm_take`、`f_llm_grade` | B / O | フォワードの行だけ（§5.8） | `grade >= 2` | — |

事前に並べる因子の対 10 組（探索のみ）: `f_htf_h4_align × f_line_grade_a`、`f_htf_h4_align × f_obj_touches3`、`f_htf_d1_align × f_htf_h4_align`、`f_buildup × f_break_body50`、`f_fib_zone × f_role_reversal`、`f_confirm_body × f_obj_touches3`、`f_event_clear60 × f_shock_clear`、`f_ma_side × f_tf_dow_align`、`f_inside_converging × f_htf_h4_align`、`f_stop_ge_5x_cost × f_session__OVERLAP`。

---

## 付録D. 日本語の表示名（owner 向けの画面で使う。`src/fx_monitor/judgement/display_ja.py`）

| 種類 | 内部の値 → 表示 |
|---|---|
| 状態 | `UNKNOWN`→判断不能、`SUPPRESSED`→対象外（抑止）、`HOLD`→見送り、`WAIT_EVENT_CLEAR`→指標通過待ち、`WAIT_BREAKOUT`→ブレイク待ち、`WAIT_RETEST`→リテスト待ち、`WAIT_TRIGGER`→確認足待ち、`SETUP_COMPLETE`→条件成立（`fund_unconfirmed` なら「条件成立（ファンダ未確認）」） |
| 判定 | `PASS`→○、`WAIT`→待ち、`WARN`→注意、`BLOCK`→不可、`UNKNOWN`→判断不能、`NOT_APPLICABLE`→対象外、`NOT_SUPPLIED`→未供給 |
| 方向 | `LONG`→買い、`SHORT`→売り、`NEUTRAL`→方向なし |
| 対象 | `TL_OWNER`→owner条件の線、`TL_PIVOT3`→3 点の線、`TL_ENVELOPE`→外枠の線、`TL_PARTNER`→相棒の線、`HORIZ`→水平線、`HTF_SR`→上位足の水準、`ROUND`→丸い数字、`NECK_DT`/`NECK_DB`/`NECK_HS`/`NECK_IHS`→ネックライン（ダブルトップ／ダブルボトム／三尊／逆三尊） |
| 等級 | `A`→実体抜けなし、`B`→実体抜けあり |
| チャネル | `PARALLEL`→平行チャネル、`CONVERGING`→収束中、`DIVERGING`→拡大中 |
| 対象の状態 | `INTACT`→未ブレイク、`BROKEN`→ブレイク済み、`RETESTING`→リテスト中、`CONFIRMED`→確認済み、`FAILED`→失敗、`EXPIRED`→期限切れ |
| トリガ | `B1_TOUCH`→線に触れた、`T3_REJECTION`→反発を確認、`B2_BREAK`→抜けた、`T2_BREAK_CONFIRM`→抜けて次の足も続いた、`T1_BREAK_RETEST`→抜けて戻りを確認 |
| 出口 | `X_RR1`→損切り幅と同じ距離で利確、`X_RR2`→損切り幅の 2 倍で利確、`X_STRUCT`→反対側の線で利確 |
| 関門 | `g_htf`→上位足、`g_event`→指標、`g_crisis`→急変、`g_convergence`→収束、`g_rr`→リスクリワード、`g_data`→データ、`g_fund`→ファンダ |
| 結果 | `TARGET`→利確、`STOP`→損切り、`TIMEOUT`→時間切れ、`WEEKEND`→週末決済 |
| 証拠段階 | 候補／検証通過／ロックボックス通過／外部データ総合／証拠基準を満たした（判断はowner）／引退 |
| ID | `labels` により「線①」「水準②」「波形③」「チャネル④」「予定⑤」 |

因子名の日本語は `factors_v1.json` の `name_ja` を使う（例: `f_htf_h4_align`→「4 時間足が同じ向き」）。報告の統計用語は言い換える: 信頼区間→「ぶれ幅」、期待値→「1 回あたりの平均損益」、ドローダウン→「落ち込み」、profit factor→「損益比」。

---

## 付録E. 指摘 → 解決の対応表

記号: O = owner の目線、A = アルゴリズム、I = 実装者。採否: ○ = 採用、△ = 形を変えて採用、× = 不採用。

| # | 指摘（要約） | 重さ | 採否 | 解決（章） |
|---|---|---|---|---|
| O1 | 「全部要素」が半分しか適用されていない（トリガ・等級 A・T3 の上位足・収束・関門） | 致命 | ○ | 「行を消さない規則」§2.1。基準トリガ B1/B2 §5.2。等級 A/B 両方で発火、収束中も発火、T3 の上位足条件を削除、関門は列 §5.5。ライブは「ドクトリン由来・未検証」§2.2 |
| O2 | 「高勝率」が基準に入っていない。RR2.0 の関門 | 致命 | ○ | Q1 をフェーズ0へ、円の例 §3.1。勝率順の順位表と勝率の線 §5.6.5、段階 4 §5.9。`g_rr` は owner の出口に従う §5.5 |
| O3 | フェーズ7まで見える変化がない | 致命 | ○ | フェーズ3を見える成果にし、データ取り込みより前に置いた §14 |
| O4 | 追加が実質置き換え（等級、期間、ローソク足起点、上限） | 重 | ○ | G1a が既存関数を直接呼ぶ、追加枠、owner 線は上限・重複で落とさない、本数比較、Q5/Q6 を前倒し §8.4 |
| O5 | チャネルのペアが保証されない、基準テストなし | 重 | ○ | 相棒の線 §8.4.4、手描きとの照合 §8.5、Q9。注釈に対する再現率で報告 |
| O6 | 三尊の条件が AI の創作、未実装の波形が黙って落ちる | 重 | ○ | 惜しい候補の表示、owner 指定の基準テスト、`design_default` 表示、未実装の明記 §8.6 |
| O7 | 線の引き方の説明なし、注釈の負担が大きい | 重 | ○ | 説明書 §8.4.6、Q7/Q8、○× 既定・手描き任意・凍結は手描きを条件にしない §12 |
| O8 | 言い換えた過大申告（NOT_CHECKED で完了） | 重 | ○ | 3 段階の状態、「完了」禁止、見ていないものの印字、報告は台帳の引用 §10.3 |
| O9 | 結局ほぼ見送り表示、条件前の ENTRY がない | 重 | ○ | 予定プラン §9.7、止めている関門の表示、ライブのデータ経路 §7.5 |
| O10 | テンプレ文・英語の ID が owner 画面に出る | 重 | ○ | 付録D、短い名前、最初の画面の構成 §11.3、テスト |
| O11 | 報告が専門用語だらけ・円でない | 重 | ○ | 先頭の固定欄、実例 20 枚 §5.6.5、§3 を選択肢と例で記述 |
| O12 | データの手動取得を最後に聞いている | 重 | △ | Q2 をフェーズ0へ、手順書、7 日分だけの場合の範囲 §7.1。**「実装者がまず自動取得を試す」は不採用**: 利用条件が未確認で、owner の許可なく外部から取得しない |
| O13 | ファンダ優先が既定で弱められている、イベント表の作成者不明 | 重 | ○ | Q3 をフェーズ0へ、「（ファンダ未確認）」の消せないラベル §9.6、出典必須と健全性検査 §7.3 |
| O14 | 手描き画像がまた失われる | 軽 | ○ | フェーズ0の最初の行動、無ければ明示して再依頼 §12 |
| O15 | 描きすぎで読めない | 軽 | ○ | 既定ページの描画規則、番号つき凡例、その場の ○× §11.2 |
| O16 | 6 件の作り直しとリンクが明記されていない | 軽 | ○ | `fx-monitor-anchors`、リンク一覧、未来の足を既定表示 §11.4、§13 |
| A1 | 等級 A とブレイクが両立しない | 致命 | ○ | ブレイク時の凍結 §8.4.1、台本テスト |
| A2 | 研究とライブで対象・状態が違う | 致命 | △ | 追跡の規則と `REPLAY_BARS=1500`、コールドスタート同等テスト §8.8。「i1 から 300 本」は `TRACK_BARS`/`MAX_LIFE_BARS` に置き換え |
| A3 | ピボットの規模の後付け | 重 | △ | 規模ごとの確定足 §8.1.1。同値の重複は消さず、問い合わせ時に Dow とタッチイベントでだけ処理（既存の線を減らさないため） |
| A4 | 突出の倍率変更で線が減る | 重 | ○ | 全規模 0.5 のまま。別案は owner 決定で §8.1.1 |
| A5 | 許容幅とブレイク閾値の重なり | 重 | ○ | 対象ごとに固定した `tol`、`thr = max(0.3ATR, tol)`、排他テスト §8.3 |
| A6 | 欠落・週末と足番号 | 重 | ○ | 格子と合成足、週の最初の TR、`NO_ENTRY` §7.2、§5.2、§8.1.2 |
| A7 | 時刻の意味・時代別コスト・ロールオーバー | 重 | ○ | 時刻の検査 3 つ §7.2、NY 時間のロールオーバー §5.3、時代別の表 §5.6.5、利用条件は未確認と明記 |
| A8 | イベント表の捏造リスク | 重 | ○ | 出典必須、健全性検査、通るまで未適用 §7.3 |
| A9 | R の定義があいまい | 重 | △ | 約定価格基準の R、数値例、勝率 2 通り §5.3。「gross − net が cost/risk と 1e-9 で一致」は不採用（約定基準の R ではコスト前後で利確位置が変わり、等式が成り立たない。代わりにゼロコストの別実行と比較） |
| A10 | 重なり・独立性 | 重 | ○ | `overlap` を出口ごと、`dup_of`、週ブロックの区間と p 値、週数の条件 §5.2、§5.6 |
| A11 | 多重検定の族が未定義 | 重 | ○ | 主構成、二値化、1 族、最小効果、None の扱い、頑健性の 5 項目の名指し、H4 は閾値だけ §5.6.3 |
| A12 | ロックボックスの抜け道、短い履歴 | 重 | ○ | 分割ごとのビルド、生涯 3 回、最小 10 年、年の規則 §5.6.1 |
| A13 | 後段の関門に検出力がない | 重 | ○ | 合算の基準、VALIDATION 基準の落ち込み、年単位と明記 §5.9 |
| A14 | 無作為データ検査の指定ミス | 重 | △ | 総量検査（ゼロコスト、5 seed × 5,000 トリガ）と因子検査（50 回中 40 回）に分けた §5.7 |
| A15 | 処理時間が未計測 | 重 | ○ | 処理時間の関門と、満たせない時の順番 §8.8 |
| A16 | 関門がフェーズ7にあり因子と定義が違う | 重 | ○ | `research/gates.py`、`g_*` 列、`shock` を共通化 §5.5 |
| A17 | 指標の助走 | 重 | ○ | `5 × period`、1,300 本、W1 助走後に分割 §8.1.2、§5.6.1 |
| A18 | チャネルの退化、無制限の延長 | 重 | △ | 妥当性の条件 §8.5。延長の制限は「最後のタッチから」に変更し、表示には適用しない（古い owner 線を消さないため）§8.3 |
| A19 | ライブと研究の母集団の違い | 重 | ○ | 照合率 80%、未完成足の除外 §5.9、§7.5 |
| A20 | 線スコアの合否が誤差で揺れる | 軽 | ○ | 対比較、60 場面まで報告のみ、傾きは ATR 比 §12 |
| A21 | 細部の未定義（Dow、T3 の遅れ、ID 衝突など） | 軽 | ○ | §8.1.3、§5.2、§8.2、§8.6、§8.7、§5.3 |
| I1 | 新しい列挙値が既存スキーマに入らない | 致命 | △ | **既存スキーマに値を足さない**。v3 の列挙と対応表 §9.2（影響範囲を最小にするため。指摘の「消費者を全部直す」案は不採用） |
| I2 | コンパイル結果が既存の検査を通らない | 致命 | △ | v3 は別の保存先と `validate_compiled` を使い、`validate_entry`/`store.add` を通さない §9.8、§10.2。`timeframe` の拡張だけ採用 §9.9。`profile` 引数の追加は不採用（既存ファイルを触らないため） |
| I3 | pytest の基準と CI がない | 致命 | ○ | `pythonpath`、実測の記録、`tests.yml`、「pytest のテストが失敗する」と表現 §14 フェーズ0 |
| I4 | 安全検査に自分で引っかかる | 致命 | ○ | §6.1。段階 5 の名前を「証拠基準を満たした（判断はowner）」に変更 |
| I5 | G1 はラッパーでは作れない | 致命 | △ | 60 本は既存関数を直接呼ぶ（G1a）、追加分は再実装＋同等性テスト（G1b）§8.4.1。「等級ごとに top_k」は不採用（並び順を変えない） |
| I6 | トリガの定義が機械的でない | 重 | △ | §5.2。X_STRUCT の「等級 B 以外」は不採用（等級は因子） |
| I7 | コストと約定のあいまいさ | 重 | △ | §5.3（A9 と同じ R の定義に統一） |
| I8 | 因子の式がない | 重 | ○ | 付録C |
| I9 | 統計手続きと型が未定義 | 重 | ○ | §5.6.4、付録A |
| I10 | 状態機械が書けない | 重 | ○ | §8.7 |
| I11 | 切り詰め不変と矛盾する計算 | 重 | △ | 全系列で 1 回計算、単純平均 ATR、規模ごとの確定 §7.4、§8.1。「左側に同値があればピボットにしない」は不採用（既存のピボットと変わり、owner 線が減りうる） |
| I12 | データ取り込みが単独で完了できない、`data/` が無視される | 重 | ○ | `research_state/`、形式の断言、4a/4b、合成データ、イベントの規則 §7.2、§7.3、§14 |
| I13 | 移行が既存テストを壊す | 重 | ○ | §15（変えないものの一覧、追加のみ）。知識パックは編集せず別ファイル §9.1 |
| I14 | 手順のテンプレートと規則がない | 重 | ○ | 付録B、V4〜V6 は LLM の欄だけ、トークン文法 §9.5、§10.2 |
| I15 | 関門の細部と状態の順序、ライブのデータ経路 | 重 | △ | §5.5、§9.6、§7.5。**D1/W1 が不明の時に警告だけで通す既定は不採用**: ドクトリン :260 と上位足優先の原則に反するので既定は見送り、緩めるかは Q11。ライブは日足を別取得して不足自体を減らす |
| I16 | 生成器の順位・式がない | 重 | △ | §8.5、§8.6。チャネル候補を「等級 A だけ」にする案は不採用（等級は因子） |
| I17 | 注釈ページと描画の仕様がない | 重 | ○ | §12、§11.1（画素の往復は不採用、データ座標の副ファイルに） |
| I18 | 受け入れテストが検査不能 | 重 | △ | §5.7（seed・件数・ハッシュの対象・完全性検査を指定） |
| I19 | 台帳・能力宣言・道具の置き場 | 重 | ○ | §10.3、§4、§13 |
| I20 | LLM の根拠・フォワード記録の細部 | 重 | ○ | §5.8、§5.9、付録A `RuleFile` |
| I21 | 分割が履歴の長さに依存 | 軽 | ○ | §5.6.1 |
| I22 | 画像の復元道具、数字の食い違い | 軽 | ○ | §12（一度きりの行動、道具は任意）、基準は実測 §14、`top_k` の違いを記録 §8.4.5 |

---

## 付録F. 前の版（草案）の決定事項の扱い

| # | 草案の決定 | この版 |
|---|---|---|
| R1 | D1 の境界は NY 17:00（夏時間つき） | 維持 §7.2 |
| R2 | シミュレーションは 1 分足 | 維持 §5.3 |
| R3 | 生データはコミットしない、MANIFEST だけ | 維持。置き場を `research_state/` に変更 |
| R4 | 設定は dataclass と JSON | 維持 §13 |
| R5 | 分割は暦年で事前に固定 | 維持。最小 10 年を追加 |
| R6 | 出口は 3 つ | 維持 |
| R7 | トリガ時間足は M5/M15/H1 | 維持。処理時間が足りなければ M5 を外す |
| R8 | 最小の損切り幅は因子 | 維持（2 倍と 5 倍） |
| R9 | 実体抜けの線は等級で表す。**トリガは等級 A のみ** | **変更**: トリガは A/B 両方。等級は因子とラベルだけ |
| R10 | LLM は 1 パス＋修理 2 回 | 維持 |
| R11 | LLM の根拠は締め日より後だけ | 維持。締め日は owner 入力 |
| R12 | フォワード 6 か月・60 取引 | 維持し、合算の基準を追加 |
| R13 | 線の生成器は 3 つ | owner 線（従来＋追加）、3 点線、外枠（既定オフ）＋相棒の線 |
| R14 | ドクトリンの食い違いの扱い | 維持（Q14 で owner に確認） |
| R15 | スタンス未入力は止めない | 既定は同じだが、フェーズ0で owner に聞く（Q3）。ラベルは必須 |
| R16 | SPEC.md は編集しない | 維持 |
| — | 収束チャネルの中ではトリガを出さない | **変更**: 研究では出して因子にする。ライブの関門としては残す |
| — | T3 は上位足の方向を要求 | **変更**: 要求しない。上位足は因子 |
| — | 既存スキーマに状態・判定を追加 | **変更**: 追加しない（対応表） |
| — | 6 件を `legacy_v1/` に移動、埋め込みベクトルの変更、キャッシュ形式の変更 | **取りやめ**: 既存は動かさない §15 |
