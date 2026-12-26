"""37回目: 未決の値を1つずつ変えて、入りが何回変わるかを数える。成績(損切り・利確に届いたか)は計算しない。
big_wave のコードと ASSUMPTIONS.csv を作業フォルダに写し、1か所だけ書き換えて動かす。元のファイルは変えない。
使い方: python vary.py <作業フォルダ> [名前の頭 ...]   結果は <作業フォルダ>/vary.json(済みの物は飛ばす)"""
import csv
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
STUDY = REPO / "research_pdca/big_wave"
DRIVER = """
import sys, json
sys.dont_write_bytecode = True
import rules as Q
j = Q.load()
out = {}
for name, s in (("v1", False), ("v2", True)):
    d = j.choose(s)
    out[name] = [[a, b, round(float(e), 3), round(float(x), 3), round(float(g), 3)] for a, b, e, x, g in zip(d.side, d.time, d.entry, d.stop, d.g1)]
    out[name + "_scenes"] = len(Q.scenes(d))
print("RESULT" + json.dumps(out))
"""
F, R, C, K, L, SH, CA, IN, DI = ("finder.py", "rules.py", "record.py", "common.py", "lines.py", "shapes.py", "candles.py", "indicators.py", "directions.py")
ROWTEXT = {r["item"].split()[0]: r["value"] for r in csv.DictReader(open(STUDY / "ASSUMPTIONS.csv", encoding="utf-8-sig"))}


def row(item, old, new):
    return ("row", item, old, new)


# 名前: (変えた中身, [書き換え], 足の作り直しが要るか)。名前の「:」の前が ASSUMPTIONS.csv の番号
V = {}


def add(name, label, *edits, bars=False):
    V[name] = (label, list(edits), bars)


SA_F = [(F, "self.adj = gap", 'self.sa = _sa(bars, "{tf}")\n        self.adj = gap'),
        (F, "class _Side:", 'def _sa(bars, tf):\n    k = np.searchsorted(bars[tf].end.values, bars["M15"].end.values, side="right") - 1\n    return bars[tf].atr.values[np.maximum(k, 0)]\n\n\nclass _Side:'),
        (F, "STOP * a[t]", "STOP * X.sa[t]"),
        (R, 'F.STOP * m15.atr.iat[r["i"]]', 'F.STOP * F._sa(book.bars, "{tf}")[r["i"]]'),
        (R, "F.STOP * m15.atr.iat[n]", 'F.STOP * F._sa(book.bars, "{tf}")[n]')]
WALL_CALL = "= wall_ahead(book, T, sign, entry, atr)"
DAILY = 'daily = dow_states(bars["D"], P.k_htf, low_first(bars["D"], bars["M1"], P.k_htf))[0]'

add("BASE", "今の版")
add("D02:2022-07から", "期間の始まりを2022-07-01に", row("D02", "2022-01-01", "2022-07-01"), bars=True)
add("D02:2025-01まで", "期間の終わりを2025-01-01に", row("D02", "2025-07-01", "2025-01-01"), bars=True)
add("D03:ask", "売値(ask)の1分足", (K, "Bid", "Ask"), bars=True)
add("D04:UTC0時", "日足・4時間足を世界標準時0時で区切る", (K, '.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)', ""),
    (K, 't = pd.DatetimeIndex(local_shifted) - pd.Timedelta(hours=7)', "return pd.DatetimeIndex(local_shifted)"), bars=True)
add("D05:1分足から", "15分足を1分足から直接作る", (K, 'bars["M5"].groupby(bars["M5"].t.dt.floor("15min"), sort=True)', 'm1.groupby(m1.t.dt.floor("15min"), sort=True)'), bars=True)
add("D06:閉じた4時間足だけ", "波の端に、できかけの4時間足を使わない", (F, "tail = h[s:t + 1].max() if s <= t else -np.inf", "tail = -np.inf"))
add("D07:5分足で入る", "入る足を5分足に(本数はそのまま)", (K, 'bars["M1"] = _frame', 'bars["M15"] = bars["M5"].copy()\n    bars["M1"] = _frame'), bars=True)
add("D07:30分足で入る", "入る足を30分足に(本数はそのまま)", (K, 'bars["M15"] = _frame(P, bars["M5"].groupby(bars["M5"].t.dt.floor("15min"), sort=True), "15min")',
    'bars["M15"] = _frame(P, bars["M5"].groupby(bars["M5"].t.dt.floor("30min"), sort=True), "30min")'), bars=True)
add("D09:ただの平均", "ATR をただの平均に", (K, "(out[i - 1] * (n - 1) + tr[i]) / n", "tr[i - n + 1:i + 1].mean()"), bars=True)
add("D10:1本前", "形を探す時の ATR を1本前で測る", (F, 'self.H4h, self.H4l, self.H4c =', "self.a = np.r_[np.nan, self.a[:-1]]\n        self.H4h, self.H4l, self.H4c ="))
for k in (2, 3, 7, 10):
    add(f"W03:{k}本", f"日足の山谷を左右{k}本", row("W03", "左右5本", f"左右{k}本"))
add("W03:4時間足と同じ決め方", "日足の向きも押し安値の終値割れだけで決める", (F, DAILY, 'daily = push_states(bars["D"], P.k_htf, low_first(bars["D"], bars["M1"], P.k_htf))[0]'))
add("W05:見送る", "日足が不明なら見送る", (F, 'X.daily[w.jd] == "down"', 'X.daily[w.jd] in ("down", "unknown")'))
add("W07:売りはやめる", "売りだけ、直前の高値を超えたら波をやめる", (F, "self.hi_bar, self.last =", 'self.held = self.held if sign > 0 else np.where(self.state == "up", self.held, -1)\n        self.hi_bar, self.last ='))
for k in (125, 180, 360, 500):
    add(f"W09:{k}本", f"始まりを{k}本の中で探す", row("W09", "250本", f"{k}本"))
add("W10:広げない", "窓を広げない", row("W10", "10本以内", "0本以内"))
add("W10:30本", "左端から30本以内なら広げる", row("W10", "10本以内", "30本以内"))
add("W11b:ヒゲ", "78.6% をヒゲで超えたら終わり", (F, "(H4c[e + 1:j + 1] <", "(H4l[e + 1:j + 1] <"), (F, "(H4c[e4 + 1:j + 1] <", "(H4l[e4 + 1:j + 1] <"))
add("W11b:終わらない", "78.6% を超えても波をやめない(戻り100%まで)", (F, "P.fib_end *", "1.0 *"))
add("W13:使う", "始まりと端が同じ足の波も使う", (R, " & ~d.same_bar.astype(bool)", ""))
add("W14:すぐ次の波", "終わった後、端が新しくなくても始める", (F, "e = x if (up and x != e) else -1", "e = x if up else -1"))
add("W15:売りなし", "買いだけにする", (R, "def next_bar(", 'RULES["buy"] = lambda r, x, ind: r.side == "long"\n\n\ndef next_bar('))
for a, b in (("50", "61.8"), ("50", "78.6"), ("38.2", "61.8"), ("45", "66.8"), ("38.2", "70")):
    add(f"Z01:{a}-{b}", f"戻りの帯を {a}〜{b}%", row("Z01", "38.2% から 78.6%", f"{a}% から {b}%"))
add("Z02:入る値段も帯", "入る時の値段も帯の中だけ", (R, "    return d[~d.daily_bad", "    now = (d.g1 - d.entry) / (d.g1 - d.wave_start)\n    d = d[(now >= lo) & (now <= hi)]\n    return d[~d.daily_bad"))
for k in (2, 4, 5):
    add(f"P02:{k}本", f"15分足の谷を左右{k}本", row("P02", "左右3本", f"左右{k}本"))
for k in (3, 9, 12):
    add(f"P03:{k}本", f"2回の試しの間 {k}本以上", row("P03", "6本", f"{k}本"))
for k in (6, 20, 27):
    add(f"P04:{k}本", f"型の最短 {k}本", row("P04", "12本", f"{k}本"))
for k in (96, 200, 400):
    add(f"P05:{k}本", f"型の最長 {k}本", row("P05", "136本", f"{k}本"))
add("P07:斜め", "三尊のネックを、頭の左右の山2つを結ぶ斜めの線に", (F, "return h[nb], nb, p2, p1, form",
    "hl, hr = highs[highs < A], highs[highs > A]\n            if form == 'hs' and len(hl) and len(hr):\n                u, v = int(hl[np.argmax(h[hl])]), int(hr[np.argmax(h[hr])])\n                return h[u] + (h[v] - h[u]) * (t - u) / (v - u), nb, p2, p1, form\n            return h[nb], nb, p2, p1, form"))
add("P07:最後の山", "ネックを、間の一番新しい山に", (F, "nb = int(highs[np.argmax(h[highs])])", "nb = int(highs[-1])"))
add("P11:1日で忘れる", "一番深い足が96本より古ければ、直近96本の一番深い足を中心に", (F, "            ret = (w.end - l[L]) / (w.end - w.start)\n            if t <= L:",
    "            if brk is None and t - L > 96:\n                L = t - 96 + int(np.argmin(l[t - 96:t + 1]))\n            ret = (w.end - l[L]) / (w.end - w.start)\n            if t <= L:"))
for k in ("0.3", "1.0"):
    add(f"P12:{k}", f"肩は頭より ATR×{k} を超えて高い谷", (F, "l[i] - l[A] > SAME * a[A]", f"l[i] - l[A] > {k} * a[A]"))
add("P12:最初の右肩", "右肩は頭の後の最初の谷", (F, 'left[-1], right[-1], "hs"', 'left[-1], right[0], "hs"'))
add("E02:何度目でも", "最初の抜けでなくてもよい", (F, "-np.inf]) >= neck:", "-np.inf]) >= np.inf:"))
for k in (12, 48, 96):
    add(f"E07:{k}本", f"戻りを {k}本まで待つ", row("E07", "24 本", f"{k} 本"))
for k in ("0", "0.5", "1.0"):
    add(f"E09:{k}", f"一度離れる幅 ATR×{k}", row("E09", "ATR×0.3", f"ATR×{k}"))
for k in ("0", "0.15", "0.5"):
    add(f"E10:{k}", f"戻ったとする近さ ATR×{k}", row("E10", "ATR×0.3", f"ATR×{k}"))
for k in (1, 3):
    add(f"E11:{k}回", f"戻りは {k}回まで", row("E11", "2回", f"{k}回"))
add("E12:ネックの外で閉じるだけ", "前の足の高値を超えなくてもよい", (F, "c[t] > h[t - 1] and c[t] > neck", "c[t] > neck"))
add("E12:入る向きの色", "入る向きの色で、ネックの外で閉じた足", (F, "c[t] > h[t - 1] and c[t] > neck", "c[t] > X.o[t] and c[t] > neck"))
add("E14b:費用1pip", "利確÷損切りに費用1pipを入れる", (R, "(d.g1 - d.entry) / (d.entry - d.stop)", "((d.g1 - d.entry).abs() - 0.01) / ((d.entry - d.stop).abs() + 0.01)"))
for tf in ("M5", "H1", "H4"):
    add(f"S02:{tf}", f"損切りの幅を {tf} の ATR で", *[(f, a, b.replace("{tf}", tf)) for f, a, b in SA_F])
add("X01:一番手前の線", "利確を一番手前の4時間足の山谷に", (R, "    d = d.assign(rr=((d.g1 - d.entry) / (d.entry - d.stop)).round(3))",
    '    near = d.near_high.where(d.side == "long", d.near_low).astype(float).fillna(d.g1)\n    d = d.assign(rr=((near - d.entry) / (d.entry - d.stop)).round(3))'))
add("X01:型の値幅分", "利確を型の値幅分に", (R, "    d = d.assign(rr=((d.g1 - d.entry) / (d.entry - d.stop)).round(3))",
    "    d = d.assign(rr=((d.neck - d.low + d.neck - d.entry) / (d.entry - d.stop)).round(3))"))
add("C01:何度でも", "1つの押しに何度でも入る(同じ足は1回)", (R, '.drop_duplicates(["side", "end_i", "kind"])', ""))
add("C01:型を分けない", "1つの押しに、型を問わず最初の1回だけ", (R, '.drop_duplicates(["side", "end_i", "kind"])', '.drop_duplicates(["side", "end_i"])'))
add("C02:戻りを残す", "同じ足なら戻りの入りを残す", (R, 'ORD = {"A": 0, "B": 1, "S": 2}', 'ORD = {"A": 1, "B": 0, "S": 2}'))
for k in (1, 6, 24):
    add(f"C03:{k}時間", f"穴を {k}時間に", row("C03", "3時間", f"{k}時間"))
add("C03:穴の隣は使わない", "穴の隣の足を使った形を外す", (R, "    return d[~d.daily_bad", "    d = d[~d.gap_bad.astype(bool)]\n    return d[~d.daily_bad"))
add("C04:見ない", "山でも谷でもある足は、いつも山が先", (F, "    out = set()\n    for j in np.nonzero(hi & lo)[0]:", "    out = set()\n    for j in ():"))
add("C05:後の足", "同じ高さは後の足", (K, "h[j:] > h[:-j]", "h[j:] >= h[:-j]"), (K, "l[j:] < l[:-j]", "l[j:] <= l[:-j]"), (K, "h[:-j] >= h[j:]", "h[:-j] > h[j:]"), (K, "l[:-j] <= l[j:]", "l[:-j] < l[j:]"))
for k in (125, 180, 500):
    add(f"N01:{k}本", f"線を引く期間 {k}本", row("N01", "250本", f"{k}本"))
for k in (2, 5):
    add(f"N02:{k}本", f"線の山谷を左右{k}本", row("N02", "左右3本", f"左右{k}本"))
for k in ("0.15", "0.4", "0.6"):
    add(f"N05:{k}", f"触れたとする幅 ATR×{k}", row("N05", "ATR×0.3", f"ATR×{k}"))
for k in ("0.3", "0.8"):
    add(f"N06:{k}", f"同じ値段とする幅 ATR×{k}", row("N06", "ATR×0.5", f"ATR×{k}"))
add("N09:10円", "水平の線のキリ番を10円ごと", row("N09", "1円ごと", "10円ごと"))
add("N09:0.25", "水平の線のキリ番の近さ ATR×0.25", row("N09", "ATR×0.5", "ATR×0.25"))
for k in ("0.3", "0.5", "2"):
    add(f"N10:{k}", f"転換の線の突破の強さ ATR×{k}", row("N10", "ATR×1 ", f"ATR×{k} "))
for k in ("0", "0.25", "1.0"):
    add(f"N11:{k}", f"同じ価格帯の幅 ATR×{k}", row("N11", "ATR×0.5", f"ATR×{k}"))
for k in (1, 8, 16):
    add(f"N14:{k}本", f"急な値動きを直近{k}本で見る", row("N14", "直近4本", f"直近{k}本"))
for k in (30, 120):
    add(f"N15:{k}分", f"指標の前後{k}分", row("N15", "60分", f"{k}分"))
for k in ("0.5", "2"):
    add(f"N19:{k}", f"逆の長いひげ 実体の{k}倍", row("N19", "実体の1倍", f"実体の{k}倍"))
for k in ("1.5", "3"):
    add(f"N20:{k}", f"ピンバー 実体の{k}倍", row("N20", "実体の2倍", f"実体の{k}倍"))
add("N22:試しの足だけ", "反転の足を試しの足だけで探す", (CA, "for t in (p, p + 1):", "for t in (p,):"))
add("N22:次の3本まで", "反転の足を試しの足から次の3本までで探す", (CA, "for t in (p, p + 1):", "for t in (p, p + 1, p + 2, p + 3):"))
add("N22:判断の足だけ", "反転の足を、入る足だけで見る", (C, "points = [int(p) for p in (r.test1_i, r.low_i, r.low2_i) if p >= 0]", "points = [i]"))
NEXT = "(m15.c.iat[n] > m15.c.iat[m] and m15.c.iat[n] > m15.o.iat[n])"
add("N24:色は見ない", "次の足は、抜けた足の終値より先で閉じるだけ", (R, NEXT, "(m15.c.iat[n] > m15.c.iat[m])"))
add("N24:色だけ", "次の足は、入る向きの色だけ", (R, NEXT, "(m15.c.iat[n] > m15.o.iat[n])"))
add("K28:戻りの入りにも", "次の足の続きを、戻りの入りの抜けにも当てる", (R, "        d = self.rows\n", "        d = self.rows\n        ok = [_cont(self.book, r) for r in d.itertuples()]\n        d = d[np.array(ok) | (d.kind != 'B').values]\n"),
    (R, "class Judge:", "def _cont(book, r):\n    m15 = book.side[1 if r.side == 'long' else -1]['M15']\n    m = int(r.brk_i)\n    return m + 1 < len(m15) and m15.c.iat[m + 1] > m15.c.iat[m] and m15.c.iat[m + 1] > m15.o.iat[m + 1]\n\n\nclass Judge:"))
for k in (1, 3):
    add(f"N25:{k}本", f"ための谷を左右{k}本", row("N25", "左右2本", f"左右{k}本"))
for k in (10, 50, 200):
    add(f"N28:{k}本", f"移動平均 {k}本", row("N28", "20本", f"{k}本"))
add("N28:EMA", "移動平均を指数平滑に", (IN, "ma = c.rolling(MA).mean()", "ma = c.ewm(span=MA, adjust=False).mean()"))
add("N29:50本3シグマ", "ボリンジャー 50本・3シグマ", row("N29", "15分足20本、2シグマ", "15分足50本、3シグマ"))
add("N30:50本40%", "絞り 直近50本の下から40%", row("N30", "直近100本の下から20%", "直近50本の下から40%"))
add("N30:帯歩き5本", "帯歩き 直近5本", row("N30", "直近3本の終値", "直近5本の終値"))
add("N31b:9→5", "MACD のならしを5本", row("N31b", "9本", "5本"))
add("N31b:9→12", "MACD のならしを12本", row("N31b", "9本", "12本"))
add("N32:9本", "RSI 9本", row("N32", "14本", "9本"))
add("N32:21本", "RSI 21本", row("N32", "14本", "21本"))
add("N34:日足で見る", "相場の状態を日足の向きで決める(レンジあり)", (C, 'favour["H4"] != 0', 'real["D"] in ("up", "down")'))
add("N34:4時間足のダウ", "相場の状態を4時間足の山谷2組で決める(レンジあり)", (C, 'favour["H4"] != 0', '_h4(book, T) in ("up", "down")'),
    (C, "def one(book, r):", "def _h4(book, T):\n    if not hasattr(book, 'h4dow'):\n        book.h4dow = dow_states(book.bars['H4'], book.P.k_h4)[0]\n    return book.h4dow[book.closed('H4', T) - 1]\n\n\ndef one(book, r):"))
for k in (3, 10):
    add(f"N35:{k}本", f"週足・1時間足の山谷を左右{k}本", row("N35", "左右5本", f"左右{k}本"))
add("N36:ファンダ以外の番号", "8項目の「上の足」から週足を外す", (C, '("W", "D", "H4")]', '("D", "H4")]'))
add("N36:ローソク足は確認の足だけ", "ローソク足の賛成を、確認の足(ATR×1.0)だけに", (C, '1 if (x["reversal"] or x["confirm"])', '1 if x["confirm"]'))
add("N37:2番は斜めの線だけ", "2番の質問を、斜めの線が引ける時だけ はい", (C, 'drawable=bool(sl["support"]["final"] is not None or flips or strong)', 'drawable=bool(sl["support"]["final"] is not None)'))
add("N37:2番は転換か水平だけ", "2番の質問から斜めの線を外す", (C, 'drawable=bool(sl["support"]["final"] is not None or flips or strong)', "drawable=bool(flips or strong)"))
add("N40:4時間足だけ", "収束を4時間足だけで見る", (C, 'for tf in ("H1", "M15"):', "for tf in ():"))
add("N40:見ない", "収束を見ない", (R, 'return not x["converging"]', "return True"))
add("N41:左右3本", "手前の線の山谷を左右3本", (C, "pivot_flags(h, l, book.P.k_h4)", "pivot_flags(h, l, 3)"))
add("N42:12時間", "予定表を前後12時間", (C, 'pd.Timedelta("24h")', 'pd.Timedelta("12h")'))
add("N42:48時間", "予定表を前後48時間", (C, 'pd.Timedelta("24h")', 'pd.Timedelta("48h")'))
for k in ("5", "1", "0.5"):
    add(f"N44:{k}円", f"壁のキリ番を{k}円ごと", ("rowre", "N44", "10円ごと", f"{k}円ごと"), (C, 'ROUND_STEP = V.num("N44", r"(\\d+)円ごと")', 'ROUND_STEP = V.num("N44", r"([\\d.]+)円ごと")'))
add("N45:1日・1日", "4時間足6本→2本、日足3本→1本", row("N45", "直近6本", "直近2本"), row("N45", "直近3本", "直近1本"))
add("N45:倍", "4時間足12本・日足6本", row("N45", "直近6本", "直近12本"), row("N45", "直近3本", "直近6本"))
for k in (150, 600):
    add(f"N46:{k}本", f"収束を見る範囲 {k}本", row("N46", "直近300本", f"直近{k}本"))
add("N47:50〜61.8だけ", "根拠Aを50〜61.8%だけに", (R, "int(r.retrace >= AXIS_A_FROM)", 'int(x["axis_a"])'))
add("N47:38.2以上", "根拠Aを38.2%以上に", (R, "r.retrace >= AXIS_A_FROM", "r.retrace >= 0.382"))
add("N48:線は斜めの線だけ", "5軸の線を斜めの線だけに", (C, 'line_below=bool(below or flips or horizontal["損切り"]["strong"])', "line_below=bool(below)"))
add("N48:線は転換の線だけ", "5軸の線を転換の線だけに", (C, 'line_below=bool(below or flips or horizontal["損切り"]["strong"])', "line_below=bool(flips)"))
add("N48:ダウは日足", "5軸のダウを日足に", (C, '(x["eight"]["ダウ"] == 1)', '(x["favour"]["D"] == 1)'))
add("N49:幅なし", "旗・三角の抜けは終値が線の外なら足りる", (SH, "c[t] >= U(t) + BRK * at", "c[t] > U(t)"))
for k in (2, 5):
    add(f"SH1:{k}本", f"旗・三角の山谷 左右{k}本", row("SH1", "左右3本", f"左右{k}本"))
for k in ("0.3", "0.8"):
    add(f"SH2:{k}", f"線からの幅 ATR×{k}", row("SH2", "ATR×0.5", f"ATR×{k}"))
for k in ("0.25", "1.0"):
    add(f"SH3:{k}", f"横ばいの幅 ATR×{k}", row("SH3", "ATR×0.5", f"ATR×{k}"))
for a, b in (("0.6", "1.4"), ("0.8", "1.2")):
    add(f"SH4:{a}-{b}", f"平行の比 {a}〜{b}", row("SH4", "0.7 から 1.3", f"{a} から {b}"))
for k in (3, 12):
    add(f"SH5:{k}本", f"線の両端 {k}本以上", row("SH5", "6本", f"{k}本"))
for k in (2, 4):
    add(f"SH6:{k}点", f"線は{k}点以上", row("SH6", "3点", f"{k}点"))
add("W17:取り直さない", "端が動いても始まりはそのまま", (F, "if n0 == i0:", "if True:"))
add("P14:続ける", "損切りの値段に触れても形を続ける", (F, "if l[sb + 1:t + 1].min() <= l[sb] - STOP * a[t]:", "if False:"), (R, "    if sb >= i:\n", "    if True:\n"))
# 一覧に無かった決め事
add("N50:ECB・BOEも", "避ける発表に ECB と BOE も入れる", (C, 'USD_JPY = ("FOMC",', 'USD_JPY = ("ECB", "BOE", "FOMC",'))
add("N50:大きい4つだけ", "避ける発表を FOMC・日銀・CPI・雇用統計だけに", (C, 'USD_JPY = ("FOMC", "BOJ", "CPI", "PCE", "NFP", "GDP")', 'USD_JPY = ("FOMC", "BOJ", "CPI", "NFP")'))
for tf in ("H1", "H4", "D"):
    add(f"N51:{tf}のATR", f"壁までの距離を {tf} の ATR で測る", (C, WALL_CALL, f'= wall_ahead(book, T, sign, entry, float(book.view(sign, "{tf}", T).atr.values[-1]))'))
add("N51:割れた線も壁", "一度割れて反対の役目になった日足・週足の線も壁に数える", (C, "if p > entry and not ((later > p).any() if high_role else (later < p).any()):", "if p > entry and not (high_role and (later > p).any()):"))
add("N52:戻りの入りにも", "ためを、戻りの入りにも当てる", (R, 'return r.kind == "B" or x["buildup"]', 'return x["buildup"]'))
add("N53:はらみ足・下ひげも", "反転の足に、はらみ足と長い下ひげも数える", (CA, '{"pin", "engulf", "big_up"}', '{"pin", "engulf", "big_up", "harami", "lower_wick"}'))
add("N54:ひげごと包む", "包み足は、前の足のひげまで包む時だけ", (CA, "min(o, c) <= min(po, pc) and max(o, c) >= max(po, pc) and body > abs(pc - po)", "min(o, c) <= float(d.l.iat[i - 1]) and max(o, c) >= float(d.h.iat[i - 1])"))
add("SH7:下が平らな三角も", "下が平らな三角(抜けは上)も数える", (SH, "    if ratio < PAR[0] and dl > FLAT:", '    if ratio < PAR[0] and du < -FLAT and abs(dl) <= FLAT:\n        return "tri_flat"\n    if ratio < PAR[0] and dl > FLAT:'))
add("N16:162より上も", "162円より上の買いもしない", (C, "BAND_LO <= r.entry <= BAND_HI", "BAND_LO <= r.entry"))
# 資料の決まりを字のまま入れた時(切り替え。今は切ってある)
add("K23:4つ全部", "使う水平の線と転換の線を、4つの条件を全部通る物だけに", (C, "    x = dict(\n        fundamentals", '    _f = lambda q: (lambda f: f["higher"] and f["strong"] and f["round"] and not f["worn"])(L.four_filters(h4, daily_prices, q))\n    flips = [z for z in flips if _f((z["lo"] + z["hi"]) / 2)]\n    axis_c, strong = bool(flips), any(_f(p) for p in (neck, stop, target))\n    x = dict(\n        fundamentals'),
    (C, 'horizontal["損切り"]["strong"])', "_f(stop))"))
add("K23:キリ番以外の3つ", "使う水平の線と転換の線を、上の足・3回・ブレイク3回未満を通る物だけに", (C, "    x = dict(\n        fundamentals", '    _f = lambda q: (lambda f: f["higher"] and f["strong"] and not f["worn"])(L.four_filters(h4, daily_prices, q))\n    flips = [z for z in flips if _f((z["lo"] + z["hi"]) / 2)]\n    axis_c, strong = bool(flips), any(_f(p) for p in (neck, stop, target))\n    x = dict(\n        fundamentals'),
    (C, 'horizontal["損切り"]["strong"])', "_f(stop))"))
add("K48:反対1つで見送る", "8項目に反対が1つでもあれば見送る", (R, "def next_bar(", 'RULES["K48"] = lambda r, x, ind: -1 not in x["eight"].values()\n\n\ndef next_bar('))
add("K08:3つの足", "週足・日足・4時間足のどれかが逆なら見送る", (R, "def next_bar(", 'RULES["K08"] = lambda r, x, ind: x["eight"]["上の足"] != -1\n\n\ndef next_bar('))
add("K15:4時間足が同じ向きだけ", "4時間足が同じ向きの時だけ(買いも)", (R, "def next_bar(", 'RULES["K15"] = lambda r, x, ind: x["favour"]["H4"] == 1\n\n\ndef next_bar('))
add("K42:確認の足", "判断の足が ATR×1.0 以上の実体の時だけ", (R, "def next_bar(", 'RULES["K42"] = lambda r, x, ind: x["confirm"]\n\n\ndef next_bar('))
add("K29:3つ全部", "根拠3つだけ(Aは今の数え方)", row("N26", "2軸以上", "3軸以上"))
add("K44:指標を切る", "指標の票を全部無しに", (C, "def five_axes(x, indicators=True):", "def five_axes(x, indicators=False):"), (R, "return Rc.five_axes(x, ind) >= FIVE_MIN", "return Rc.five_axes(x, False) >= FIVE_MIN"))

# decisions.md のおすすめのうち、今の作りを変える物(5番 B・6番 手前・8番 はい)を重ねた時
_Z, _X, _N = V["Z01:45-66.8"][1], V["X01:一番手前の線"][1], V["K28:戻りの入りにも"][1]
add("おすすめ:5・8", "帯 45〜66.8% と、戻りの入りも次の足を待つ", *_Z, *_N)
add("おすすめ:5・6", "帯 45〜66.8% と、利確を手前の線に", *_Z, *_X)
add("おすすめ:6・8", "利確を手前の線にと、戻りの入りも次の足を待つ", *_X, *_N)
add("おすすめ:5・6・8", "5番・6番・8番のおすすめを全部", *_Z, *_X, *_N)


def build(work, name):
    label, edits, own = V[name]
    top = work / "copies" / name.replace("/", "_").replace(":", "_")
    study = top / "research_pdca/big_wave"
    shutil.rmtree(top, ignore_errors=True)
    shutil.copytree(STUDY / "code", study / "code", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(STUDY / "data", study / "data")
    shutil.copy(STUDY / "ASSUMPTIONS.csv", study)
    os.symlink(REPO / "data", top / "data")
    path = study / "ASSUMPTIONS.csv"
    for e in edits:
        if e[0] in ("row", "rowre"):
            rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
            hit = [r for r in rows if r["item"].split()[0] == e[1]]
            assert len(hit) == 1 and e[2] in hit[0]["value"], (name, e, hit)
            hit[0]["value"] = hit[0]["value"].replace(e[2], e[3])
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, rows[0].keys())
                w.writeheader()
                w.writerows(rows)
        else:
            p = study / "code" / e[0]
            s = p.read_text(encoding="utf-8")
            assert e[1] in s, (name, e[0], e[1])
            p.write_text(s.replace(e[1], e[2]), encoding="utf-8")
    env = dict(os.environ, TRIPLE2_CACHE=str(top / "cache" if own else work / "cache_shared"), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    p = subprocess.run([sys.executable, "-c", DRIVER], cwd=study / "code", env=env, capture_output=True, text=True)
    line = [x for x in p.stdout.splitlines() if x.startswith("RESULT")]
    shutil.rmtree(top, ignore_errors=True)
    return json.loads(line[0][6:]) if line else dict(error=p.stderr[-600:])


def main():
    work = Path(sys.argv[1]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    store = work / "vary.json"
    done = json.loads(store.read_text()) if store.exists() else {}
    todo = [n for n in V if n not in done or "error" in done[n]]
    if sys.argv[2:]:
        todo = [n for n in V if any(n.startswith(p) for p in sys.argv[2:])]
    if "BASE" in todo:
        done["BASE"] = build(work, "BASE")
        todo.remove("BASE")
    with ThreadPoolExecutor(4) as pool:
        for n, out in zip(todo, pool.map(lambda n: build(work, n), todo)):
            done[n] = dict(out, label=V[n][0])
            store.write_text(json.dumps(done, ensure_ascii=False))
            print(n, "ERR " + out["error"] if "error" in out else (len(out["v1"]), len(out["v2"])), flush=True)


if __name__ == "__main__":
    main()
