"""実験。観測専用 / 売買未使用。手順OS8 の照らし: v6 の紙と一覧の数を、数を決めているプログラムの行と比べる。勝ち負けは読まない。
python3 -B step_os8_check.py            照らして owner_sheet_v6_links.csv(数とプログラムの行)と owner_sheet_v6_where.csv(番号ごとの紙の文・入り具合)を書く
python3 -B step_os8_check.py --break    書いた数を 1 つわざと変えて、止まるのを見る(書かない)"""
import csv
import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; R = H.parent; D = H / "draft_count"
sys.path.insert(0, str(H / "code"))
import step_os4_sheet as O      # noqa: E402  v5 の照らしの部品(プログラムの数・表の数)
import step_os8_v6 as V6        # noqa: E402
import step_os8_update as U   # noqa: E402  紙の数を表から取る
import step_os8_pairs as PR     # noqa: E402  数+何の数かの組の照らし
import step_os8_where as WH    # noqa: E402  書類が指す作りが今の出どころか
S = "v7_scenes/code/"

# (番号, 紙や一覧に書いた数, プログラム, 正規表現(群1), プログラムの数がこうであるはず)
LINKS = [
    ("K09幅", "0.25", "v7_checks/code/checks.py", r"^TOL_ATR = (\.\d+)", ".25"),      # K09 の幅(K40 は 3 pips のまま=決め 75 は取り消し)
    ("28", "5分足", S + "step_fo_cols.py", r'n5 = d\.n_at\("(M5)", T\); i0', "M5"),
    ("50", "2回以上", S + "step_gb4_roleD.py", r"if len\(st\) < (\d+): base", "2"),
    ("50", "2回以上", S + "step_as_table.py", r'\["v6"\]\["stops"\] < (\d+) else', "2"),
    ("52", "0.0001円", S + "step_gb4.py", r"\* (\d+)\)\) for q in range\(4\)\)", "10000"),
    ("56", "左右5本", S + "step_tr_k23k22.py", r"self\.f1\(d, T, tf, float\(lv\), 2\), self\.f1\(d, T, tf, float\(lv\), (\d+)\)", "5"),
    ("57", "3 pips", S + "step_tr3_cols.py", r"for p in P if abs\(round\(p, 3\) - tp\) <= (\.\d+) \+ 1e-9", ".03"),
    ("57", "左右5本", S + "step_tr3_cols.py", r"for k in range\(j - (\d+), j\)\)", "5"),
    ("58", "隣り合う2本", S + "step_tr3_cols.py", r'for name, gap in \(\("今", 0\), \("新", (\d+)\)', "1"),
    ("61", "0.001円", S + "step_tr3_cols.py", r'\(ob > (\.\d+) \+ 1e-9\)\.any\(\)\); aft', ".001"),
    ("65", "3本より近い", S + "step_gb4_roleD.py", r"j - G_\[-1\]\[1\] < (\d+): G_", "3"),
    ("A25", "25倍", S + "step_go_money.py", r"^LEVERAGE = (\d+)", "25"),
    ("A4週", "4週", S + "step_ft_judge.py", r"^BLOCK_DAYS = (\d+)", "28"),
    ("A20週", "20週", S + "step_ft_judge.py", r"^MIN_WEEKS, MIN_YEAR = (\d+), \d+", "20"),
    ("A30回", "30回", S + "step_ft_judge.py", r"^MIN_WEEKS, MIN_YEAR = \d+, (\d+)", "30"),
    ("add1", "世界時22時(朝7時)", "v4/code/v4.py", r'D\["end"\] = D\.t \+ pd\.Timedelta\("(\d+)h"\)', "22"),
    ("add2", "急騰の印の売りは×にしない", S + "step_tr_k06k01.py", r'return NG if buy and r\["state"\] == "急騰" and r\["after"\] else (OK)', "OK"),
    ("add3", "1時間足24本", S + "step_tr_k06k01.py", r"a = n - \((\d+) - forming\)", "24"),
    ("add4", "直近20日(通貨の強さ)", "v7_checks/code/checks.py", r"w = c\.iloc\[-(\d+):\]; diff", "20"),
    ("add4", "S&P500が20日", "v7_checks/code/checks.py", r"ch = float\(s\.iat\[-1\] / s\.iat\[-(\d+)\] - 1\)", "21"),
    ("add5", "値の日付の翌日から", "v7_checks/code/checks.py", r'c = D\["cur"\]\[D\["cur"\]\.(usable_from) <= T', "usable_from"),
    ("add6", "入る時刻より前なら同じ日も", "v7_checks/code/checks.py", r'D\[k\]\[D\[k\]\.datetime_utc (<) T\]\.sort_values', "<"),
    ("add7", "帯の中なら0", S + "step_tr_k23k22.py", r"edge = max\(lo - px, px - hi, (0\.0)\)", "0.0"),
    ("add8", "隣り合う2本", S + "step_tr3_cols.py", r'for name, gap in \(\("今", 0\), \("新", (\d+)\)', "1"),
    ("add9", "帯の外に出た量が0より大", S + "step_fr7_cols.py", r"if out\(j\) > w \+ (EPS)\), None\) if ok", "EPS"),
    ("K23帯", "3 pips未満は±1.5 pips", S + "step_ap_table.py", r"if hi - lo < (Z): m = \(lo \+ hi\) / 2", "Z"),
    ("K23帯", "4時間足600本", S + "step_gb2.py", r'if tf == "H4" and look == 60: look = (\d+)', "600"),
    ("K23帯", "1時間足240本", "v7_reading/code/read.py", r"^LEVEL_LOOK = dict\(H4=60, H1=(\d+)", "240"),
    ("K23抜け値段", "0.0006円", S + "step_af_table.py", r"abs\(\) < (6e-4)\)", "6e-4"),
    ("K23触れ", "6時間(4時間足は2本)", S + "step_af_table.py", r'^W6 = \{"M15": 24, "H1": 6, "H4": (\d+)\}', "2"),
    ("K23離れ", "2倍", S + "step_bc5_table.py", r"merge_sep\(d, tf, px, now, stf, (2\.0)\)", "2.0"),
    ("K23抜け回数", "2時間", S + "step_bc3_table.py", r"i - start > int\((\d+) \* AF\.PERH", "2"),
    ("旗の柱", "170本", S + "step_ds_cols.py", r"DR\.skeleton\(d, tf, n, top - (\d+)\)", "150"),
    ("旗の柱", "170本", S + "step_dr_cols.py", r"s = max\(0, first - (\d+)\)", "20"),
    ("K39骨組み", "0.8倍", "wave2/code/old_port.py", r"def zigzag\(merged, atr, rev=(0\.8)", "0.8"),
    ("K39目立ち", "0.3倍", "wave2/code/old_port.py", r"def swings\(pr, s, e, lb=3, min_prom=(0\.3)", "0.3"),
    ("K23止まり戻り", "0.5倍", S + "step_bc2_table.py", r'^KS = \(\("k05", (\.5)\)', ".5"),
    ("K23ひげ", "1.0倍", S + "step_bc5_table.py", r'^WS = \(\("1", (1\.0)\)', "1.0"),
    ("K23抜け4本", "4本", S + "step_as_table.py", r'"1時間足(\d)本"\) for i in np\.flatnonzero', "4"),
    ("同じ出来事", "30分以内", S + "step_bn_events.py", r"^WINDOWS = \(15, (30), 60\)", "30"),
    ("同じ出来事", "4分の1以内", S + "step_bn_events.py", r"^BAND = (\.25)", ".25"),
    ("K38点", "2点以上", S + "step_ds_cols.py", r"ok = up_n >= (\d) and dn_n >= 2", "2"),
    ("重なり", "10本以上", "v6/code/v6h.py", r"if span < (\d+): return", "10"),
    ("K20山谷", "2個以上", S + "step_dq2_k20.py", r'q\["within"\] >= (\d)\): continue', "2"),
    ("K43", "0.3〜1.0倍", S + "step_fr6_cols.py", r"if 1 <= k <= 2 and (0\.3) - EPS <= depth", "0.3"),
    ("戻り帯", "50〜61.8%", S + "step_gb2.py", r"Fp - st \* \.5 \* size, Fp - st \* (\.618) \* size", ".618"),
    ("壁ちょうど", "3倍", S + "step_dw6_k10.py", r"sg \* \(x\[0\] - E\) <= 3 \* a \+ (EPS)", "EPS"),
    ("急落同じ", "同じ大きさは急落", S + "step_tr_k06k01.py", r'else "急落" if fall (>=) rise', ">="),
    ("介入の上", "158円以上", "v7_guard/code/d05_06.py", r"price >= (158)", "158"),
]
# 番号 -> 紙の本文の文(その一部)。無い番号は書かない
WHERE = {
    1: '戻りの帯の作り方は、どの条件でも同じ1つにする', 2: '戻りの帯の作り方は、どの条件でも同じ1つにする', 3: "終値で78.6%を超えて戻した時だけ", 4: '根拠の帯で反転の足を見るのは、入る直前の戻りの中の足だけ', 5: "4時間足600本の中の、まだ越えられていない",
    6: '4時間足の線が越えられたかは5分足の終値も見る', 7: '抜けがいつ始まったかと、線へ戻った回数は、どの項目も同じ所から数える', 8: "4分の1か1 pipの大きい方", 9: '抜けがいつ始まったかと、線へ戻った回数は、どの項目も同じ所から数える', 10: "型の首の抜けも",
    11: "逆向きの型にも味方と同じ形の条件", 12: "交わって終わった三角は使わない", 13: "型があるのに形が合わなければ", 14: '下げなら最後の山を1 pipより大きく上回った時', 15: '値段が外にあるだけでは抜けと数えない',
    16: 'その中に居るかは1つ上の足でも見て', 17: "近さは入る値段から帯の端まで測り", 19: '週・日・4時間・1時間足が左右5本', 20: "800本より昔の日足の山", 21: "取引のある1時間足24本で測る",
    22: "米国の日付で前の日まで", 23: "型の味方は型の完成だけ", 24: "ダウの向きは1つにまとめる", 25: "間の深さは、型の完成や形の答えには入れない", 26: '終値が少しでも割ったら(戻り高値は越えたら)不合格',
    27: "押し安値を割ったかは、場面の足", 28: "抜けの確かめは5分足", 29: "ローソク足の味方は確かめの足", 30: "平均線はいつも軸の1つ", 31: "週足の山谷は200本の中は左右2本", 33: "反転の足のひげには下限を付けた",
    35: "上の足の線が「越えられた」は", 36: '反転の足のうち、ひげが実体の半分以上でよいのは', 37: "日足の線も4時間足と同じく", 38: "線が引けた時より前の抜けからも", 39: "抜けが決まった足は", 40: "5場面は探し忘れていた分",
    41: "線が一番急か一番外かを比べる相手", 42: '指標の印では、平均線の並びが入る向きと逆の時は平均線を味方に数えず', 43: '120時間(5日)より長い時', 44: 'まとめの点の平均線の軸は合格にしない', 45: "三角の両側に置く計画の線の値段",
    46: '上げの半分より小さければ「浅い」', 47: '役割が変わった帯(買いは下で支える帯、売りは上で抑える帯)は1本ずつ見て', 48: "戻りがまだ無い時の反転の足は", 50: "抜ける前に2回以上止まった物だけ", 52: "ひげは0.0001円まで比べる", 53: "型は形が合う物を先に選ぶ",
    54: "収束は形の合う三角とウェッジ", 55: "逆向きの型にも味方と同じ形の条件", 56: "割れた帯は使わない", 57: "利確の前後3 pipsの大きい線も数える", 59: '足の閉じる時刻は、日足と週足が世界時の22時', 60: "収束は形の合う三角とウェッジ",
    "add1": '足の閉じる時刻は、日足と週足が世界時の22時', "add2": "急に上がった直後に買う・売る", "add3": "取引のある1時間足24本で測る", "add5": "米国の日付で前の日まで", "add6": "中央銀行の姿勢は入る時刻より前の発表",
    "add7": "近さは入る値段から帯の端まで測り", "A25": "元手の25倍まで", "A4週": "4週ごとの2通り", "A20週": "週が20に足りないか", "A30回": "30回に足りない時は",
    18: "斜めの線の近さは、今の足の終値でなく", 32: "帯の中か外かを見る値段", 34: '最後の確認の問い1(流れがはっきりしているか)は', 49: '端ちょうどの終値を丸め直さず', 51: "日足の役割が変わった帯も",
    58: '隣り合う2本の足に並んでいれば1回と数える', 61: 'ちょうど0.001円は超えたにしない', 62: "プログラムにだけあった細かい決め", 63: 'その前の抜けは、帯の元の山や谷が決まる前の分も含め', 64: "線から離れたは、確かめた足か後の足", 65: '触れた足の番号の差が3未満なら同じ1回にする',
    66: '役割が変わった線の帯で判定に使う抜けも', 67: "戻りの深さは場面を見つけた足の", "add4": '米と日銀の一番新しい決定を足して読む', "add8": '隣り合う2本の足に並んでいれば1回と数える', "add9": '帯の外で1本閉じれば離れたと数える', "A27": '比べる形の差の幅(90%)も、日ごとと4週ごと',
    "K23帯": "役割が変わった線の帯は4時間足600本", "K23抜け値段": "値段の差が0.0006円未満", "K23触れ": 'まとまりの最初の触れから6時間ぶん', "K23離れ": '普段の値幅の2倍以上離れなければ、同じ1回に数える', "K23抜け回数": '線の抜けは、前に数えた抜けから2時間以内', "旗の柱": '旗の柱は、旗の最初の点の170本前からの足を、普段の値幅の0.8倍以上', "K39骨組み": "型の点を確かめる折れ線は",
    "K39目立ち": '折れ線(型の点を確かめる物と、旗の柱を測る物)に使う山谷は', "K23止まり戻り": '「線で止まった」と数えるのは', "K23ひげ": 'ひげ1本だけが線を', "K23抜け4本": '終値が4本続けば抜けで', "同じ出来事": '同じ抜けから出た場面は1つにまとめない',
    "K38点": "型の2本の線は、そろった後に", "重なり": '三角や旗と呼ぶのは、2本の線が両方ある所が10本以上', "K20山谷": '両端の間で線から普段の値幅の4分の1以内に山谷が2回以上ある線', "K43": "抜けた後の戻りは1〜2回", "戻り帯": "根拠の帯は、直近の大きい波の50〜61.8%",
    "壁ちょうど": "壁までがちょうど普段の値幅の3倍なら", "急落同じ": "下げと上げが同じ大きさの時は", "介入の上": "162円より上も同じ",
}
# items_text の数のうち、仮の数でない物(理由つき)
NOT_ASSUMP = [
    (r"20(15|19|2\d)(年|週)?|0?0|07|03|0分", "日付・時刻・足の区切り"),
    (r"2869(場面)?|2892|112|360|610|2226|1286|33|367|9585|2697|2460|2753|139|138|89|1180|387|369|367|275", "場面や行を数えた数"),
    (r"151\.452", "今の場面の一番大きい値段(説明の例)"),
    (r"100倍", "円から pips への書き直し"),
    (r"0\.000000001円?|0\.000001円", "計算の誤差の遊び"),
    (r"1度", "確かめた回数"),
    (r"304|557行?", "記録の番号・替わらなかった行の数"),
    (r"0\.75|1\.25|0\.1|158\.000", "一覧に別の書き方がある(75%・125%・10%・158円以上)"),
    (r"800|200|600|2\.0|0\.01|0\.03円?|0本|2個|23本|499本|35分|11本|0\.3本", "一覧に別の書き方がある(800本・200本・2倍・1pip・3pips・24本・500本・5〜35分・左右5本・0.3)か、条件の向きの数"),
]
# 文で読んで、一覧に無かった決め: (items_text の名前, 行, 何の数, 一覧にあれば当たる言葉)
BY_HAND = [
    ("line", 14, "同じ抜けとまとめる値段差 0.0006 未満", r"0\.0006|0\.06 ?pips"),
    ("line", 15, "帯の元: 直近60本(4時間)・240本(1時間)、0.5×ATR 以内は同じ帯、3pips 未満なら±1.5pips", r"1\.5 ?pips"),
    ("line", 23, "触れのまとまりは6時間ぶん", r"6時間"),
    ("line", 25, "2.0×ATR 離れないと同じ1回", r"2倍以上離れなければ|離れ.{0,20}(2倍|2本分)"),
    ("line", 26, "抜けの回数は2時間ぶんで1回", r"抜け.{0,30}2時間"),
    ("pattern", 31, "旗の柱は 0.8ATR の骨組み・170本前から", r"旗の柱.{0,30}170本前.{0,40}0\.8|旗の柱.{0,30}0\.8.{0,30}170本"),
    ("pattern", 36, "型の点を照らす骨組みは 0.8ATR", r"型の点.{0,30}折れ線.{0,30}0\.8"),
]
UNIT = r"(pips?|%|円|本|回|週|日分|日|年|倍|か月|時間|分|点|度|個|場面|分の\d+)"


def tok(s):
    s = re.sub(r"`[^`]*`|(?:決まり|決め|規則) ?\d+(?:・\d+)*|\d{4}-\d\d-\d\d[T ]?[\d:]*|(?<![\d.])[A-Za-z_]+\d[\w.]*|\d+ ?分足|\d+ ?時間足", "", s).replace(",", "")
    return {m[1] + (m[2] or "").replace("pips", "pip") for m in re.finditer(r"(\d+(?:\.\d+)?) ?" + UNIT + "?", s)}


def items_check(paper):
    """items_text の全部の表の数が一覧(紙・細かい一覧・ASSUMPTIONS_v6)のどこかにあるか。字が同じかで見るので、同じ数の別の決めは見落とす。"""
    have = tok(paper + "\n" + "\n".join((D / "ASSUMPTIONS_v6.csv").read_text(encoding="utf-8").splitlines()[1:]))
    out, files = [], {}
    for f in sorted(D.glob("items_text_*.csv")):
        name = f.stem[len("items_text_"):]; files[name] = list(csv.DictReader(f.open(encoding="utf-8-sig")))
        for i, r in enumerate(files[name], 1):
            bare = {re.match(r"[\d.]+", h)[0] for h in have}
            for t in sorted(x for x in tok(r["文"]) - have if not (x.replace(".", "").isdigit() and x in bare)):
                why = next((w for pat, w in NOT_ASSUMP if re.fullmatch(pat, t)), "")
                out.append(dict(表=name, 行=i, 項目=r["項目"], 数=t, 分け="仮の数でない" if why else "一覧に無い", 理由=why))
    for name, i, what, pat in BY_HAND:
        if not re.search(pat, paper):
            out.append(dict(表=name, 行=i, 項目=files[name][i - 1]["項目"], 数=what, 分け="一覧に無い", 理由="文で読んで確かめた"))
    return out, len(files)
# 決め 51〜66 がプログラムに入っているか: 番号 -> (分け, 行を探す (ファイル, 正規表現) の並び, ひとこと)
IMPL = {
    51: ("入っている", [(S + "step_gb4_roleD.py", r"^def judge\(")], "日足の帯に順の決まりを全部当てている"),
    52: ("入っている(K40 の足だけ)", [(S + "step_gb4.py", r"^def exact_bar\(")], "K24・K41 の足の比べ方は確かめていない"),
    53: ("入っている", [(S + "step_fs12.py", r"^def choose\(")], ""),
    54: ("入っている", [(S + "step_fs12.py", r"^def inside54\(")], ""),
    55: ("入っている", [(S + "step_fs12.py", r"^def reverse55\(")], ""),
    56: ("入っている", [(S + "step_tr3_cols.py", r"決め56"), (S + "step_tr3_cols.py", r"^def broken_of\(")], "三角の平らな辺は答えが変わらない理由を控えで扱う"),
    57: ("入っている", [(S + "step_tr3_cols.py", r"^def k57_one\(")], ""),
    58: ("入っている(K20 だけ)", [(S + "step_tr3_cols.py", r"^def within_n\(")], "K18・K28 が同じ部品かは確かめていない"),
    59: ("入っている(区切りは変えない)", [("v4/code/v4.py", r'D\["end"\] = D\.t \+ pd\.Timedelta\("22h"\)')], "替わる行の数は一覧に書いた"),
    60: ("入っている", [(S + "step_fs12.py", r"決め 60")], ""),
    61: ("入っている", [(S + "step_tr3_cols.py", r"^def patch_tie\("), (S + "step_tr3_cols.py", r"^def patch_int\(")], ""),
    62: ("プログラムの直しではない(文に足すだけ)", [], "足した文とコードが同じかは確かめていない"),
    63: ("入っている", [(S + "step_gb4.py", r"# 決め63"), (S + "step_gb4_roleD.py", r"^def prior\(")], ""),
    64: ("入っている", [(S + "step_fr7_cols.py", r"# 決め 64")], ""),
    65: ("入っている", [(S + "step_gb4.py", r"# 決め65")], "決定の表は済(02:46 の版)"),
    66: ("入っている", [(S + "step_gb4.py", r"^def patch66\(")], "決定の表は済(02:46 の版)"),
}


# 表がまだ下書きの決め: (番号, 表の名前, 確かめる行 (ファイル, 正規表現, あるはず) の並び)。表が tables/ に入るまでは「つないだ後に確かめる」と一覧に出すだけ。
# 入った後は、行の並びが空か、行の数が違えば止める
PENDING = [
    ("72", "step_gb5_cols", [(S + "step_gb5.py", r'if "(72)" in on and o', "72")]),
    ("76", "step_wk2_cols", [(S + "step_wk2.py", r"w >= half and w >= (\d+) \* b and w >= \d+ \* other: return .pin.", "2"),
                            (S + "step_wk2.py", r"half = .*, (0\.\d+) \* float\(A\) \* 10000", "0.5")]),
]


def check_pending():
    wait, bad = [], []
    for n, table, lines in PENDING:
        joined = (D.parent / "tables" / f"{table}.csv.gz").exists()
        got = [(f, find(f, pat) if (R / f).exists() else (None, None), want) for f, pat, want in lines]
        ng = [(n, table, f, g, want) for f, (no, g), want in got if no is None or g != want]
        if joined: bad += ng or ([] if lines else [(n, table, "確かめる行がまだ決まっていない")])
        else: wait.append(f"決め{n}({table}): つないだ後に確かめる。" + ("プログラムの行 " + " ".join(f"{f}:{no}" for f, (no, _g), _w in got) + (" 数が違う" + str(ng) if ng else " は今の下書きで合う") if lines else "確かめる行はまだ無い"))
    return wait, bad


def find(f, pat):
    for no, line in enumerate((R / f).read_text(encoding="utf-8").splitlines(), 1):
        m = re.search(pat, line)
        if m:
            g = next((x for x in m.groups() if x is not None), None) if m.groups() else ""
            return no, g
    return None, None


def check_links(links):
    rows, bad = [], []
    for key, written, f, pat, want in links:
        no, got = find(f, pat)
        ok = no is not None and got == want
        rows.append(dict(番号=key, 書いた数=written, プログラム=f"{f}:{no}" if no else f, 行の数=got or "", あるはず=want, 照らし="合う" if ok else "違う・行が無い"))
        if not ok: bad.append((key, written, f, no, got, want))
    return rows, bad


def same_counts(broken=0):
    """3 つの紙(1 枚目・細かい一覧・平易な紙)の数が同じか。違えば返す(止まる)。数え元は細かい一覧の ・ と 資 の行と、仮の表の行。
    ASSUMPTIONS_v6 は行の分け方が仮の表と違うので行数は比べず、足した仮(V の行)が名前で入っているかを見る。"""
    rd_ = lambda n: (D / n).read_text(encoding="utf-8")
    sheet, lst = rd_("OWNER_SHEET_v6.md"), rd_("OWNER_SHEET_v6_list.md")      # 短い平易な紙には一覧の個数を書かない
    n = sum(1 for l in lst.splitlines() if l.startswith("   ・") or re.match(r"資\d+\. ", l)) + broken
    bad = [("数が違う", name, got, n) for name, t in (("1枚目", sheet),) for got in [int(re.search(r"全部書[^(]*\((\d+)個\)", t)[1])] if got != n]
    asm = list(csv.DictReader((D / "owner_sheet_v6_assump.csv").open(encoding="utf-8")))
    m = re.search(r"仮は(\d+)個", lst)
    n_asm = sum(a["分け"] != "記録の数" for a in asm)                           # 記録の数は決めでないので仮に数えない
    if int(m[1]) != n_asm: bad.append(("数が違う", "一覧の頭の仮の数", int(m[1]), n_asm))
    items = {r["item"] for r in csv.DictReader(rd_("ASSUMPTIONS_v6.csv").splitlines()[1:])}
    start = next(i for i, a in enumerate(asm) if a["仮のid"] == "V10")
    bad += [("ASSUMPTIONS_v6 に無い", a["仮のid"], a["項目"], "") for a in asm[start:] if a["仮のid"].startswith("V") and int(a["仮のid"][1:]) > 34 and a["項目"] not in items]
    return bad


# 紙の 1〜12 の番号: 番号 -> その番号の文に必ずある言葉(3 つの紙で同じ並び)
TOPIC = {1: "入るな", 2: "8つ|8 つ|合図", 3: "4条件|4つの条件|条件 4 つ", 4: "抜け", 5: "キリ番|切りの", 6: "材料", 7: "戻", 8: "損切り", 9: "届いた", 10: "斜め", 11: "急に|急騰", 12: "ひげ"}
# 仮の表の行が指す紙の番号(12 個の中の物)
ASM_NO = {"A03": 9, "A04": 5, "A08": 10, "A20": 7, "A41": 9, "A42": 5, "A78": 10, "M01": 8, "V57": 12}


def numbering(d=D):
    bad = []
    for name in (U.S, U.P, U.Q):
        t = (d / name).read_text(encoding="utf-8")
        if name == U.P:      # 短い紙は、大きい決めが 1〜5、小さい決めが 小1〜小8(ほかの紙の 5〜12 と同じ物)
            t = re.sub(r"(?m)^5\. 私が絵を見て.*$", "", t)
            t = re.sub(r"(?m)^小(\d)\. ", lambda m: f"{int(m[1]) + 4}. ", t)
        heads = re.findall(r"(?m)^(\d+)\. (.*)$", t)
        if [int(n) for n, _ in heads] != list(range(1, 13)): bad.append(("番号の並び", name, [n for n, _ in heads])); continue
        bad += [("番号と中身が違う", name, n, x[:30]) for n, x in heads if not re.search(TOPIC[int(n)], x)]
    for a in csv.DictReader((d / "owner_sheet_v6_assump.csv").open(encoding="utf-8")):
        got = [int(x) for x in a["紙の番号"].split() if x.isdigit() and int(x) <= 12]
        if got != ([ASM_NO[a["仮のid"]]] if a["仮のid"] in ASM_NO else []): bad.append(("仮の表の紙の番号", a["仮のid"], got))
    return bad


def plain_lost(now):
    """前の版(_v5)の数が、平易な紙と別の紙を合わせた中に全部あるか。"""
    old = re.sub(r"(全部書[^(]*)\(\d+個\)", r"\1", re.sub(r"変わる\d+個", "変わる", (D / "OWNER_SHEET_v6_plain_v5.md").read_text(encoding="utf-8")))   # 一覧の個数は same_counts が照らす
    f = D / U.REPLACED                                          # step_os8_update が表の数に替えた前の値(単位つきも外す)
    gone = {x.replace(",", "") for x in (f.read_text(encoding="utf-8").split() if f.exists() else [])}
    return sorted(x for x in tok(old) - tok(now) - {"0"} if x.replace("場面", "") not in gone)      # 0 は「0場面」と書き方が変わった


def main():
    text = (D / "OWNER_SHEET_v6.md").read_text(encoding="utf-8") + (D / "OWNER_SHEET_v6_list.md").read_text(encoding="utf-8")
    T = text.splitlines()
    mp = list(csv.DictReader((D / "owner_sheet_v6_map.csv").open(encoding="utf-8")))
    for r in mp: assert T[int(r["紙の行"]) - 1] == r["紙の文"], ("対応表の行が紙と違う", r["紙の行"])
    # v5 から来た行: プログラムの数と表の数を取り直す
    counts = O.counts(); old_bad = []; np_, nc = 0, 0
    ubad, uv, real = U.run(D, write=False)
    counts.update({k: (uv[k], "つないだ表") for k in ("k48", "k48n", "four", "broke3")})     # 古い表でなく、つないだ表の数で照らす
    asm = list(csv.DictReader((D / "owner_sheet_v6_assump.csv").open(encoding="utf-8")))
    ai = sum(a["分け"].startswith("AI") for a in asm); n_asm = sum(a["分け"] != "記録の数" for a in asm)
    own = dict(n_all=str(n_asm), n_ai=str(ai), n_doc=str(n_asm - ai))
    for r in mp:
        for k, v in re.findall(r"(\w+)=([^@]+)@\S+", r["プログラム"]):
            np_ += 1; got = O.prog(k)[0]
            if got != v or v not in r["紙の文"]: old_bad.append((r["紙の行"], k, v, got))
        for k, v in re.findall(r"(\w+)=([\d,]+)", r["数の出どころ"]):
            if k in counts:
                nc += 1
                now = own.get(k, counts[k][0])
                if now != v: old_bad.append((r["紙の行"], k, v, now))
    links = LINKS
    if "--break" in sys.argv: links = [(k, w, f, p, want + "9" if k == "A25" else want) for k, w, f, p, want in LINKS]
    rows, bad = check_links(links)
    bad += same_counts()
    import step_os8_anchor as AN                                # 一覧の数字と、プログラムの中の数の行の控え
    abad, atext = AN.check(); bad += abad
    print("数の控え:", atext, "違い", len(abad), abad[:3])
    num = numbering(); bad += num
    old_refs, n_refs = WH.stale(); bad += old_refs
    print("指す先を照らした行", n_refs, "古い", len(old_refs), old_refs[:3])
    print("紙の番号の違い", len(num), num)
    wait, pbad = check_pending(); bad += pbad
    print("つないだ後に確かめる", len(wait)); [print("  ", w) for w in wait]
    detail = (D / "OWNER_SHEET_v6_plain_detail.md").read_text(encoding="utf-8")
    papers = [(n, (D / n).read_text(encoding="utf-8")) for n in ("OWNER_SHEET_v6.md", "OWNER_SHEET_v6_plain.md")]
    bad += ubad
    print("表から取る紙の数(" + ("本番の表" if real else "稽古の表") + "):", len(U.SPOTS), "か所、違い", len(ubad), ubad[:5])
    hand = U.typed(D); print("表から取り直せていない「N場面」", len(hand), sorted({x[1] for x in hand}))
    bad += [("手で打ったままの数", x[0], x[1]) for x in hand]
    lost3 = plain_lost(papers[1][1] + detail); bad += [("前の版の数が 2 つの紙に無い", x) for x in lost3]
    print("平易な紙 2 枚を合わせた数の抜け", len(lost3), lost3)
    where = []
    new_id = {n: f"V{j:02d}" for j, (n, *_x) in enumerate(V6.NEW, 10)}
    for key in list(range(1, 68)) + [f"add{i}" for i in range(1, 10)] + ["A25", "A4週", "A20週", "A30回", "K23帯", "K23抜け値段", "K23触れ", "K23離れ", "K23抜け回数", "旗の柱", "K39骨組み", "K39目立ち", "K23止まり戻り", "K23ひげ", "K23抜け4本", "同じ出来事", "K38点", "重なり", "K20山谷", "K43", "戻り帯", "壁ちょうど", "急落同じ", "介入の上"]:
        a = WHERE.get(key)
        hit = [(i, s) for i, s in enumerate(T, 1) if a and a in s]
        assert not a or hit, ("紙にこの文が無い", key, a)
        st, refs, memo = IMPL.get(key, ("", [], "")) if isinstance(key, int) else ("", [], "")
        lines = []
        for f, pat in refs:
            no, _g = find(f, pat); assert no, ("プログラムの行が無い", key, f, pat); lines.append(f"{f}:{no}")
        vid = new_id.get(key, f"V{int(key[3:]):02d}" if str(key).startswith("add") else "")
        assert not vid or any(x["仮のid"] == vid for x in asm), vid
        where.append(dict(番号=key, 仮のid=vid, 紙の行=hit[0][0] if hit else "", 紙の文=hit[0][1].strip()[:80] if hit else "無し", プログラム入り=st, プログラムの行=" ".join(lines), ひとこと=memo))
    print("v5 からの行: プログラムの数", np_, "表の数", nc, "違い", len(old_bad), old_bad[:5])
    print("足した物とプログラムの行", len(rows), "違い", len(bad), bad)
    items, nf = items_check(text)
    miss = [x for x in items if x["分け"] == "一覧に無い"]
    print("items_text の表", nf, "一覧に無い数", len(miss), "(仮の数でないと分けた", len(items) - len(miss), ")")
    for x in miss: print("  ", x["表"], x["行"], x["項目"], x["数"])
    lines = text.splitlines() + [" ".join((r["item"], r["value"], r["quote"])) for r in csv.DictReader((D / "ASSUMPTIONS_v6.csv").read_text(encoding="utf-8").splitlines()[1:])]
    pairs, lost = PR.check(D, tok, lines)
    print("数と何の数かの組", len(pairs), "抜け", len(lost))
    for x in lost: print("  ", x["分け"], x["表"], x["行"], x["数"], x["文"][:60])
    print("紙に無い番号", [w["番号"] for w in where if w["紙の文"] == "無し"])
    if "--break" in sys.argv:
        assert same_counts(1), "紙の数を 1 つずらしても止まらない"
        AN.demo()                                               # 控え: プログラムの写し・紙の数を 1 つ変えて止まる
        import shutil, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for f in D.glob("*"):
                if f.is_file(): shutil.copy(f, tmp)
            q = Path(tmp) / "OWNER_SHEET_v6_plain.md"; t = q.read_text(encoding="utf-8")
            # 数の種類ごとに 1 つ、前の数(または違う数)を戻して止まるのを見る
            for kind, paper, key, before, after in (("分母", U.P, "n", "2024 年 1 月の {} か所", "2024 年 1 月の 1,621 か所"), ("小さい山谷の壁", U.P, "small", "のうち {} か所は", "のうち 434 か所は"), ("5つとも守る数", U.P, "left5", "5 つ全部を守ると、{} か所", "5 つ全部を守ると、527 か所"), ("理由の 5 つめだけ", U.P, "only5", "だけを守ると、{} か所", "だけを守ると、32 か所"),
                                        ("前の作りの表の行", U.P, "prev", "その {} か所には", "その 2,750 か所には"), ("結果の一覧の数", U.P, "seen854", "比べる相手の {} 回", "比べる相手の 855 回"), ("材料の○の数", U.P, "sellok", "のうち {} です", "のうち 139 です"), ("未決の数", U.P, "weak", "のうち {} 場面で", "のうち 3 場面で"),
                                        ("今の表の列", U.P, "four", "所は {} か所しか", "所は 157 か所しか"),
                                        ("表から毎回作り直す数", U.Q, "surge", "合わせて{}場面", "合わせて218場面"), ("足から数える数", U.Q, "stop", "うち{}場面で、もうけ", "うち9場面で、もうけ"),
                                        ("今の表で数え直す比べ", U.Q, "a20", "うち{}場面で答え", "うち366場面で答え"), ("ひげの下限", U.Q, "k24", "答えが{}場面、", "答えが452場面、")):
                now = before.format(uv[key]) if "{}" in before else before + uv[key]
                qq = Path(tmp) / paper; tt = qq.read_text(encoding="utf-8")
                assert tt.count(now) == 1, ("試す場所が無い", kind, now)
                qq.write_text(tt.replace(now, after), encoding="utf-8")
                hit = [x for x in U.run(tmp)[0] if x[:3] == ("数が違う", paper, key)]
                assert hit, ("戻しても止まらない", kind)
                print("止まった", kind, hit[0][3], "→ 正しくは", hit[0][4])
                qq.write_text(tt, encoding="utf-8")
            for paper in (U.S, U.P, U.Q):                          # 番号を 1 つ入れ替えたら止まるか
                qq = Path(tmp) / paper; tt = qq.read_text(encoding="utf-8")
                qq.write_text(re.sub(r"(?m)^4\. ", "9. ", tt, count=1), encoding="utf-8")
                assert numbering(Path(tmp)), ("番号を変えても止まらない", paper)
                qq.write_text(tt, encoding="utf-8")
            print("止まった 紙の番号")
            fd = Path(tmp) / "FIDELITY_v2.csv"; ft = fd.read_text(encoding="utf-8")
            assert "code/step_tr3_cols.py" in ft and not WH.stale(Path(tmp))[0]
            fd.write_text(ft.replace("code/step_tr3_cols.py", "code/step_dq2_k20.py"), encoding="utf-8")
            hit = [x for x in WH.stale(Path(tmp))[0] if x[2] == "K20"]
            assert hit, "K20 を昔の作りに戻しても止まらない"
            fd.write_text(ft, encoding="utf-8")
            print("止まった 指す先を昔の作りに戻す", hit[0][4:])
            q.write_text(t + "\n試し:777 か所\n", encoding="utf-8")
            assert [x[1] for x in U.typed(tmp)] == ["777"], "手で打った数を足しても止まらない"
            print("止まった 手で打った数を足す")
            q.write_text(t, encoding="utf-8")
            m2 = Path(tmp) / "owner_sheet_v6_map.csv"; mt = m2.read_text(encoding="utf-8")
            assert "four=" + uv["four"] in mt
            m2.write_text(mt.replace("four=" + uv["four"], "four=157", 1), encoding="utf-8")
            assert any(x[0] == "対応表の数が違う" for x in U.run(tmp)[0]), "対応表の数を戻しても止まらない"
            print("止まった 対応表の数")
        print("わざと変えた数で止まった" if bad else "止まらなかった"); sys.exit(0 if bad else 1)
    for f, data in (("owner_sheet_v6_links.csv", rows), ("owner_sheet_v6_where.csv", where), ("owner_sheet_v6_items.csv", items), ("owner_sheet_v6_pairs.csv", pairs)):
        with (D / f).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    # gb4 は作り直し中なので、無い数があっても止めない
    sys.exit(1 if bad or old_bad or any(x["表"] != "gb4" for x in miss + lost) else 0)


if __name__ == "__main__":
    main()
