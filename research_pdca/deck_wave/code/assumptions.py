"""ASSUMPTIONS.csv を作る。幅を変えた時の数は tables/sensitivity.csv と switches.csv から。 python assumptions.py"""
import pandas as pd
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
A, M = "ai_assumption", "material"
# (項目, 値, 根拠の種類, 引用, 使う所, sensitivity の param)
ITEMS = [
    ("上の足の山谷の本数", "左右5本", "owner", "あってる", "scan.py P.kd / data.py:states", "kd"),
    ("向き", "押し安値・戻り高値を終値で割るまで同じ", "owner", "あってる", "data.py:states", None),
    ("損切りを型の外に出す幅", "ATR×0.5", "owner", "Q6 損切りは型の端(三尊なら右肩、ダブルなら山・谷)の少し外。「少し」は: ATRの0.5倍", "scan.py:row", "buf"),
    ("その ATR の足", "入る足", A, "", "scan.py P.buf_atr", "buf_atr"),
    ("ATR の本数", "14本(Wilder)", A, "", "data.py:atr", None),
    ("利益の下限", "損の2.0倍", M, "2.0未満なら final_status を HOLD に強制降格", "tables.py:gate", None),
    ("利益を測る先", "押しが始まった高値・安値", A, "", "scan.py:row", None),
    ("抜けの幅", "ATR×0.3", M, "実体抜けの幅は ATR×0.3 以上を目安。", "scan.py P.margin", "margin"),
    ("抜けの次の足", "同じ向きで続く", M, "次足の方向継続(フェイク除外)", "scan.py P.nextbar", "nextbar"),
    ("二番底の2つの差", "ATR×0.5", M, "2山の安値差はATRの0.5倍以内が目安。", "scan.py P.tol", "tol"),
    ("型の山谷の本数", "左右3本", A, "", "scan.py P.kp", "kp"),
    ("逆三尊の頭の低さ", "両肩より ATR×0.5", A, "", "scan.py P.head", "head"),
    ("左の底と押しの始まりの間", "上の足1本以上", A, "", "scan.py P.gap", "gap"),
    ("首を伸ばす長さ", "型の幅の1.0倍まで", A, "", "scan.py P.ext", "ext"),
    ("頭の候補の谷の数", "直近6個(右肩・左肩の探す範囲 10個も同じく AI)", A, "", "scan.py P.heads", "heads"),
    ("型が押しの一番安い所を含むこと(atlow)", "求めない", A, "", "scan.py P.atlow(前の作りは求める。steps.csv の段3)", None),
    ("右肩・後の底は、入る足までに確定した谷", "左右2本", A, "", "scan.py P.rpiv(doctrine の micro 2-2 を当てたのは AI)", "rpiv"),
    ("三尊の頭は、2つの首の間で一番先の所", "求める", A, "", "scan.py P.headmin(スライド7・8の絵の読み。直す前後の数は repair_steps.csv の段5)", None),
    ("押しの始まり", "上の足で最後に決まった山から後の一番高い所", A, "", "scan.py:_tops", None),
    ("型の戻り: 首から離れる幅", "ATR×0.3", A, "", "scan.py P.away", "away"),
    ("首・線に戻ったとみなす幅", "入る足 ATR×0.3", A, "", "scan.py P.touch", "touch"),
    ("旗の2本の線の幅の比", "0.7〜1.3", A, "", "scan.py:continuation(幅は変えて数えていない)", None),
    ("近い主要な線を探す本数", "上の足100本", A, "", "scan.py P.near(利確の別の列だけ)", "near"),
    ("大きい波の始まりを探す本数", "上の足250本", A, "", "scan.py P.wave(フィボの記録と M176)", "m176のwave"),
    ("M176 の例外をやめる戻り", "78.6%", A, "", "data.py:m176_extra(所有者は言っていない。doctrine の損切りの字を波の終わりと読んだ)", "m176のwave_limit"),
    ("M176 の例外を売りにも当てる", "鏡にする", A, "", "data.py:m176_extra", None),
    ("線の山の本数", "左右5本", A, "", "scan.py P.lk", "lk"),
    ("線に触れた回数", "2回以上(3回以上は強いと記録)", M, "①天井に2度抑えられる", "scan.py P.ltouch", "ltouch"),
    ("同じ高さとみなす幅", "線の足 ATR×0.5", A, "", "scan.py P.ltol", "ltol"),
    ("触れた回数に谷も数える", "数えない", A, "", "scan.py P.lboth", "lboth"),
    ("線の山を探す本数", "100本", A, "", "scan.py P.look", "look"),
    ("同じ足で複数の線を抜けた時", "一番外の線", A, "", "scan.py:setups", None),
    ("線の抜けを見る足", "線の足の終値(比べる用は入る足)", A, "", "scan.py:setups", None),
    ("戻りを数える前に離れる幅", "線の足 ATR×1.0", A, "", "scan.py P.depart", "depart"),
    ("線が終わる割れ", "入る足の終値が線の足 ATR×0.3 割る", A, "", "scan.py P.back", "back"),
    ("抜けてから待つ長さ", "線の足48本", A, "", "scan.py P.wait", "wait"),
    ("触れてから反発の足まで", "3本以内", A, "", "scan.py P.bounce", "bounce"),
    ("線の反発に反転の足を求める", "ピンバー・包み足・大陽線", M, "上位足の根拠ゾーンで下位足の反転が出ているか", "scan.py P.confirm(color=陽線だけ)", "confirm"),
    ("ピンバーのひげ", "下ひげが実体の2倍以上、上ひげは実体以下", A, "", "filters.py:candle", None),
    ("大陽線の実体", "ATR×1.0以上", M, "ブレイク方向への中型実体足(ATR×1.0以上)", "filters.py:candle", None),
    ("続かなかった抜けの後の線", "まだ生きているとみなす(K28 のだまし。最初の抜けと数える)", A, "", "scan.py:Lines(外すと大4h 340/191 小 1106/698。点検役の数)", None),
    ("戻りの番号", "1回目と2回目だけ(3回目以降は入らない)", A, "", "scan.py:Lines.run", None),
    ("指標の発表の前後", "60分(所有者は未決)", M, "60分以内の高インパクト指標", "filters.py:near(30分は switches.csv)", None),
    ("避ける発表の種類", "FOMC・日銀・CPI・PCE・雇用統計・GDP・ECB・英中銀を通貨の組ごと", A, "", "filters.py CAL_TYPES", None),
    ("急な値動きの大きさ", "値幅 ATR×3", M, "ATR×3以上の急落/急騰検出", "filters.py:sharp", None),
    ("急な値動きを見る本数", "入る足4本、上の足6本", A, "", "filters.py(1本・16本・入る足だけは switches.csv)", None),
    ("急な値動きは逆向きだけ止める(急騰後の売りにも鏡)", "逆向きだけ", A, "", "filters.py:sharp(向きを問わないは switches.csv)", None),
    ("介入の帯", "158〜162円の買い", M, "USD/JPY 158-162帯等", "filters.py:in_band", None),
    ("同じ注文", "向き・時刻・入る値段・損切りが同じ", A, "", "tables.py:once", None),
    ("同じ機会", "向きと押しの底を付けた1分足が同じ", A, "", "tables.py:opps(時刻でもつなぐ数は opp_linked)", None),
    ("4時間足・日足の区切り", "ニューヨーク17時", A, "", "data.py:make", None),
    ("助走", "最初の1週間は数えない", A, "", "data.py COUNT_FROM", None),
    ("根拠(スライド18)の線", "押しの底が生きた水平線から ATR×0.5 以内", A, "", "scan.py:records(記録だけ)", None),
    ("根拠の 25EMA・MACD・ピンバー", "25EMAに触れて上で閉じる・上向き(5本前比) / MACD 12・26 の谷2つの食い違い / 底の近くのピンバー", A, "", "scan.py:records(記録だけ)", None),
    ("キリ番", "100pips ごと", A, "", "scan.py:setups(記録だけ)", None),
    # ここから ground.py の記録の列(入る条件ではない)
    ("形(HH/HL)の分類でレンジとする物", "HH+HL=上昇、LH+LL=下降、ほかはレンジ(山谷は左右5本)", A, "", "ground.py:label", None),
    ("斜めの線の作り", "受け取った作り detect_extreme_anchored_trendline を呼んだ側の数字で使う(端の離れ20以上、重み1.5以上、swing 1.0・micro 0.7、片側3本まで)", M, "まずA + B 半分", "ground.py:owner_lines(M047・7ac46e7)", None),
    ("斜めの線に触れたとする幅", "ATR×0.6(最小0.5pip)。AI の3案の1番を所有者が選んだ", M, "1で", "ground.py:owner_lines(M048・d3c9783)", None),
    ("斜めの線の片側の本数", "3本まで(今の呼び出し側のコードは1本。CORE K18 の文も1本)", A, "", "ground.py TOP_K(所有者に聞く)", None),
    ("斜めの線の期間", "60・120・250本を並べる。8項目などに使うのは60本(決定ではない)", A, "", "ground.py PERIODS・USE(所有者に聞く)", None),
    ("斜めの線の山谷", "micro2・swing5・major10本、ATR×0.5 より小さい山谷は捨てる。始点は一番端の「確定した山谷」で、期間の最安値・最高値と違うことがある", A, "", "live/pivots_v2.py(受け取った作りの呼び出し側と同じ)", None),
    ("斜めの線が割れた", "始点より後の終値が1本でも線の向こう(幅なし)、または入る値段が線の向こう。残す読みと外す読みの両方を出す", A, "", "ground.py:owner_columns(所有者に聞く)", None),
    ("斜めの線が支えている", "今の線の値段が、入る値段の下(売りは上)。離れていても数える", A, "", "ground.py:owner_columns", None),
    ("斜めの線を引く足", "上の足と入る足の両方(どちらかで支えれば数える)", A, "", "ground.py:features", None),
    ("レジサポ転換の線の数字", "250本、山は左右3本、同じ値段 ATR×0.5、突破 ATR×1", A, "", "big_wave/code/lines.py:flip_lines(N06・N10)", None),
    ("3軸が同じ値段とする幅", "押しの一番先と帯が 上の足 ATR×0.5 以内(別の列は入る足の ATR)", A, "", "ground.py FLIP_SAME", None),
    ("フィボの帯に届いた", "押しの一番先が 50〜61.8% の中(50%以上は別の列)。型の場所は見ない", A, "", "ground.py:fib", None),
    ("軸Bに数える型", "反転の型と、押しの終わりの旗・三角", "owner", "フラッグ等も数える", "ground_tables.py:base", None),
    ("手前の大きな線", "日足・週足の確定した山谷(左右5本)で、終値がまだ越えていない物", A, "", "ground.py:walls", None),
    ("壁のキリ番の幅", "1円ごと(別に10円ごと、キリ番なし)", A, "", "ground.py ROUNDS", None),
    ("壁の ATR の足", "資料に無いので日足と入る足の2通り", A, "", "ground.py:features", None),
    ("8項目: 上位足方向", "週・日・4時間・1時間の向きに逆が1つでもあれば反対、1つでも同じなら賛成。週足が不明なら賛成にしない", A, "", "ground.py:features", None),
    ("8項目: ダウ構造", "組の上の足の HH/HL の形(レンジは不明)", A, "", "ground.py:features", None),
    ("8項目: サポレジ", "壁があれば反対、転換の線か斜めの線が支えれば賛成", A, "", "ground.py:features", None),
    ("8項目: チャートパターン", "型があれば賛成。反対は決めていない", A, "", "ground.py:features", None),
    ("8項目: ローソク足反応", "入る足の反転の足か底の近くのピンバーで賛成、逆のひげが実体より長ければ反対", A, "", "ground.py:features", None),
    ("8項目: インジケーター", "25EMA の向き(5本前比)と MACD(12,26,9)の賛成・反対の足し合わせ", A, "", "ground.py:indicators", None),
    ("8項目のうち数える物", "型・ファンダ・リスク位置は反対になれないので外した5つ(指標も外した4つも出す)。上の足の向きは4通りの読み", A, "", "ground_tables.py:eight2", None),
    ("8項目: ファンダメンタルズ", "集めていないので全部「不明」", A, "", "ground.py:features", None),
    ("8項目: リスク位置", "利益が損の2倍以上なら賛成(元の一覧では全部賛成になる)", A, "", "ground.py:features", None),
    ("6つの質問の読み方", "1=上の足の向き(M166) 2=支える線 3=上と入る足の向き 4=25EMA 5=反転の足か転換の線 6=損切りがある", A, "", "ground.py:features", None),
    ("5軸の読み方", "ダウ=上の足の向き 線=支える線 MA=25EMA の向き オシレーター=MACD 値動き=反転の足", A, "", "ground.py:features", None),
    ("戻りの深さ", "2通り: 抜けた後の先から戻った幅 / 首との差", A, "", "ground.py:features", None),
    # ここから slant_ret(code/slant.py)
    ("slant_ret: 線が固定される時", "抜けの足の1本前までの足(期間60・120・250本)で引き、引き直さない", A, "", "slant.py:breaks", None),
    ("slant_ret: 抜けは線ごとに最初の1回", "2つ目の端の後に確かな抜けがあった線は使わない。端より前に終値が越えた線は残す(列 closed_through)", A, "", "slant.py:breaks", None),
    ("slant_ret: 線の向き", "受け取った作りの上から3本を引いた後で、自分の側の向き(買いは下がる線)だけにする", A, "", "slant.py:breaks", None),
    ("slant_ret: 上の足の線を入る足で読む", "上の足の番号+足の中の経過で線の値をなめらかに伸ばす", A, "", "slant.py:follow", None),
    ("slant_ret: 戻りの幅と回数", "水平の線の方法と同じ値(離れる1.0・触れる0.3・抜け返し0.3 ATR、48本、3本以内、1回目と2回目)を斜めの線にも使う", A, "", "slant.py:follow(S.P)", None),
    ("slant_ret: B と C の利確", "抜けた後・戻る前の一番先(水平の線の方法と同じ)。A は上の足の押しが始まった所", A, "", "slant.py:entry", None),
    ("tri_slant: 収縮とみなす幅の比", "終わりの幅が始まりの幅の0.7倍以下(0.5・0.9・1.0は tri_slant_sensitivity.csv)", A, "", "tri_slant.py SHRINK", None),
    ("tri_slant: 平らな線とみなす幅", "2つの山(谷)の差が ATR×0.5 以内(scan の P.tol。0.3・1.0も)", A, "", "tri_slant.py:kind_of", None),
    ("tri_slant: 形の点", "確定した直近の山2つ・谷2つ(左右3本。2本・5本も)が交互", A, "", "tri_slant.py:quads", None),
    ("tri_slant: 形の寿命と戻りを待つ長さ", "旗・三角と同じ(形の幅の1.0倍)", A, "", "tri_slant.py", None),
    ("tri_slant: 組 B の利確", "型の高さ(押しの始まりが無いため)。pull_over は見ない", A, "", "tri_slant.py:passed", None),
    ("both_sides: もみ合い", "直近20本の値幅が ATR×3 以下(2・4倍、12・40本は both_sensitivity.csv)", A, "", "both.py SQ_N SQ_K", None),
    ("both_sides: 箱・旗", "両方の線が平ら=箱。平行(幅の比0.7〜1.3)で斜め、来た向きが合う=旗", A, "", "both.py:shapes", None),
    ("both_sides: 予約を置く場所の3つの読み", "線+差 / 線±ATR×0.3 / 形の一番大きい振れの外。どれも選んでいない", A, "", "both.py:scene", None),
    ("both_sides: 損切りと利確の読み", "反対の線 か 形の真ん中 / 形の高さ か 損の2倍", A, "", "both.py:scene", None),
    ("both_sides: 予約がたまる所の代わり", "線の先 ATR×1.0 以内の前の山谷(上の足100本ぶんの探し幅は入る足で100本)か、1円のキリ番", A, "", "both.py:scene / signs.py", None),
    ("印: 寄せ(ビルドアップ)", "抜ける向きに谷が切り上がる(直近2つ)かつ後半の値幅が前半より小さい、の両方で yes", A, "", "signs.py:measure", None),
    ("印: 線に触れた回数", "高値が線の ATR×0.3 以内に来て終値は越えない区間の数", A, "", "signs.py:measure", None),
    ("印: 前のだまし", "形の始まりから抜けの前までに、終値が線を越えて次の足が続かなかった数", A, "", "signs.py:measure", None),
    ("印: 次の上の足の線", "確定した上の足の山(左右5本、直近100本)で終値がまだ越えていない一番近い物", A, "", "signs.py:measure", None),
    ("斜めの線: first の読み", "1つ目の端の次の足から抜けの前の足まで、終値が線を越えた足が無い線だけ(first=幅なし、first_k28=ATR×0.3)。同じ関数の全部の候補から残し、急な順に3本", A, "", "slant.py:alive(所有者に聞く)", None),
    ("斜めの線: 戻りの幅の区切り", "5・10・20・48本以内の数を並べる。どれも決めていない", A, "", "slant.py:returns", None),
    ("寄せ(build-up)の読み", "直近2つの谷(売りは山)が切り上がる、かつ後半の値幅÷前半<1。両方でyes。both と signs で同じ1つ", A, "", "both.py:buildup(CORE K27 ①の読み方)", None),
    ("三角の大きさと触れた回数", "幅10・20・40本、高さATR×1・2・3、触れた回数2と3を数えて並べるだけ。触れた=線のATR×0.3以内に来て終値は越えない足のまとまり", A, "", "tri_slant.py:sizes・contacts", None),
    ("斜めの線: 端の間の離れた触れ", "端と互いから3本より離れ、ATR×0.6・0.3・0.1以内。三角は辺の2点の間、別の読みで抜けの足まで。記録だけ", A, "", "slant.py:separate_touches(M039 の読み方。所有者に聞く)", None),
    ("両側の場面: 上の足で変わる列", "場面は入る足ごとに1回。htf_dir などは 15分は4時間、5分は1時間の値", A, "", "both.py:uniq", None),
    ("long: 辺の引き方", "直近6つの確定した山(谷)のどの2つでも。終値が越えていない線だけ。一番の線 = 触れた回数→端が一番端→長い。各側1本", A, "", "long.py:pairs・best(所有者に聞く)", None),
    ("long: 触れ", "端どうし20本以上・端を除いて2回(所有者 M039)。幅 ATR×0.6/0.3、触れどうし3本以上。両側/抜けた側だけの2つの読み", A, "", "long.py(幅と間隔と当て方は AI)", None),
    ("K27 ③の山", "形より前の山(both と signs で同じ)", A, "", "both.py:scene・signs.py:measure", None),
    ("long2: 三角の引き方", "山は直近10、触れどうし2本以上、相手の線は順に探し終値の越えは ATR×0.3 まで、順は傾き→一番端(M039の言葉の順)、幅は2本ともある所で比0.7/0.5", A, "", "long2.py(所有者に聞く)", None),
    ("against: 前の波(戻しの深さの元)", "向きを決めている線(押し安値/戻り高値。kd=5)から、その向きで一番伸びた所まで。上の足の閉じた足", A, "", "against.py:record(記録だけ)", None),
    ("against: 戻しの深さ", "(波の端 − 端の後の判断の足までの一番深いひげ) ÷ 波の高さ。1.0=全部戻した", A, "", "against.py:record(記録だけ)", None),
    ("against: 戻しの区切り 50/61.8/78.6/100%", "数字は資料(K31・K53・K14)。これより深い入りを外すという使い方は AI", A, "", "against.py:readings(条件にしていない)", None),
    ("against: 押しの長さと波の長さ", "上の足の本数。押し<波 の読み", A, "", "against.py:record(条件にしていない)", None),
    ("against: 25EMA の側", "25本。閉じた最後の足の EMA と入る値段を比べる", A, "", "against.py:record(条件にしていない)", None),
    ("mainline: 日足も4時間足も同じ向き・2022-02-11から", "始まりの時期(向きがまだ無い)は数えない。週足は見ない", A, "資料 K08・K11(doctrine 264行)、所有者 M164。調整役の AI の決定", "mainline.py:main_line", None),
    ("mainline: 上の足の波1つにつき1回", "同じ向き・上の足・波の端の足の入りは最初の1回", A, "", "mainline.py:count", None),
    ("mainline: 大きい波の78.6%を実体で抜けた", "上の足の閉じた足の終値。入る足の終値の版も並べる。条件にしていない", A, "資料 K53。どの足の実体かは資料に無い", "mainline.py:Big(記録だけ)", None),
    ("mainline: 上の足と同じ向き(K27)", "日足と足の組の上の足の両方が同じ向きで yes", A, "", "mainline.py:sign_count(条件にしていない)", None),
    ("mainline: 3つそろわない抜けは戻りだけ", "3つ未満の抜けの行を外した時の回数", A, "資料 K27・K43。組み合わせ方は AI", "mainline.py:k27_tables(条件にしていない)", None),
    ("両側の予約: ためと間隔", "ためは片側以上(両側も並べる)。注文の間は差(スプレッド)の10倍以上", A, "", "mainline.py:both_tables(王道に足さない)", None),
    ("mainline2: 最後の波の深さの区切り", "61.8/78.6/90%。ひげ・上の足の終値・入る足の終値の3通り", A, "78.6% は資料 K53。どの波・どの足の実体かは資料に無い。90% は調整役の指定", "mainline2.py(条件にしていない)", None),
    ("mainline2: 型の高さ ÷ 押しの高さ", "10/20/30%。反転の型は shape_over_pull の高さ、三角は形の中の高値−安値(始まりの幅の版も並べる)", A, "資料にも元のスライドにも大きさの数字は無い。所有者には聞いていない。使う前に聞く", "mainline2.py(条件にしていない)", None),
    ("mainline2: 型の長さ・上の足のATR・線を越えた回数", "抜けまでの本数の比、上の足のATRで割った高さ、終値が線を移った回数(押しの始まりから・直近200本)", A, "", "mainline2.py(記録だけ)", None),
    ("mainline2: 首の傾きの区切り", "0.25/0.5/1.0(首の2点の高さの差÷首から頭の高さ)", A, "doctrine 392行は水平または緩斜とだけ書く。数字は無い", "mainline2.py:neck_readings(条件にしていない)", None),
    ("mainline2: 肩のそろい", "左右の肩の深さの小さい方÷大きい方、頭までと頭からの本数の比", A, "", "mainline2.py(記録だけ)", None),
    ("round72: 聞く絵の選び方", "本筋の大の三尊・逆三尊(抜けで入る・型の高さ20%以上)から傾き0〜1.5に一番近い物。±0.05はくじ83", A, "", "pics72.py:questions", None),
    ("core_rows: 転換の線・フィボの帯に「着いた」", "大きい波の戻り50%以上か、転換の線の重なり(ATR×0.5)", A, "", "core_rows.py:reached / zone", None),
    ("core_rows: ヒゲ・足の形の区切り", "ピンバー=ヒゲが実体の2倍以上、ヒゲ=実体より長い、大陽線=実体ATR×1以上、はらみ=実体が前の実体の中", A, "資料は「明確に長い」「前足の実体内に収まる小さな足」", "core_rows.py:candle_types", None),
    ("core_rows: トリプルの底の数え方", "二番の型の手前10個の山谷のうち、高さの差がATR×0.5以内で、その間の高値も終値で越えた物", A, "doctrine「2山の安値差はATRの0.5倍以内が目安」「ダブルトップ/ボトムの3山版」", "core_rows.py:neck_close", None),
    ("core_rows: 決まりをまとめて当てる読み", "同じ番号は最初の読み(3つの根拠は2つ以上)", A, "", "core_rows.py:TOGETHER", None),
    ("round74: 手前の大きい線", "前の日・前の週の高値安値と4時間足の山谷(左右5本・直近200個)で、終値がまだ越えていない物。キリ番は入れない", A, "", "pics74.py:Walls", None),
    ("round74: ためを絵で並べる測り方", "抜ける直前8本の値幅÷その前の時点のふつうの足", A, "", "pics74.py:before_range", None),
    ("round74: 戻りの深さ", "抜けた線(の延長)を通り越した分÷抜けの足の時点のふつうの足", A, "", "pics74.py:depths", None),
    ("asmaterial: 確認足の大きさ", "実体÷その足の1本前のATR(14)(入る足の時間足)。長ひげは実体より長い(2倍の読みも並べる)", A, "", "asmaterial.py:candle", None),
    ("asmaterial: 手前の線の主要", "日足・週足の左右5本の山谷で終値がまだ越えていない物(ground.py:walls)。入る向きの先だけ", A, "", "asmaterial.py:keep_wall", None),
    ("asmaterial: 線を越えて戻った深さ", "抜けた線(の延長)を越えた分÷入る足のATR(14)", A, "", "asmaterial.py:columns", None),
]
COLS = (("大: 4時間足→15分足", "大4h"), ("大: 1時間足→15分足", "大1h"), ("小: 上の2組を合わせて", "小"))


def main():
    s = pd.read_csv(STUDY / "tables/sensitivity.csv", keep_default_na=False)
    s = s[s.method == "3つの重なりを除く"]

    def nums(d):
        out = []
        for frame, tag in COLS:
            x = d[d.frame == frame]
            if len(x):
                out.append(f"{tag} {x.entries.iloc[0]}/{x.opportunities.iloc[0]}")
        return " ".join(out)

    base = nums(s[s.param == "基準"])
    rows = []
    for item, value, basis, quote, used, param in ITEMS:
        rng = ""
        if param:
            x = s[s.param == param]
            vals = list(dict.fromkeys(x.value.astype(str)))
            rng = f"基準 {base} | " + " | ".join(f"{v}: {nums(x[x.value.astype(str) == v])}" for v in vals)
        rows.append(dict(item=item, value=value, basis=basis, quote=quote, where_used=used,
                         counts_entries_opportunities=rng))
    pd.DataFrame(rows).to_csv(STUDY / "ASSUMPTIONS.csv", index=False, encoding="utf-8-sig")
    print(len(rows), sum(r["basis"] == A for r in rows))


if __name__ == "__main__":
    main()
