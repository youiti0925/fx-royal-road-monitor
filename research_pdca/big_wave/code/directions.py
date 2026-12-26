"""足ごとの向きと、ダウの山と谷。どれも判断の時までに閉じた足だけで決まる(山谷は右に k 本そろってから)。"""
from common import dow_states
import values as V

K_OTHER = V.whole("N35", r"左右(\d+)本")
JA = {"up": "上", "down": "下", "range": "レンジ", "unknown": "不明"}


def states(book):
    """4つの足の向きと山谷を先に作る。足 i の値は足 i までで決まる。4時間足の向きは所有者の決め方(M166)。"""
    P, bars = book.P, book.bars
    out = {tf: dow_states(bars[tf], P.k_htf if tf == "D" else (P.k_h4 if tf == "H4" else K_OTHER)) for tf in ("W", "D", "H4", "H1", "E")}
    out["H4"] = (book.st4, out["H4"][1])
    out["D"] = (book.daily, out["D"][1])
    return out


def directions(book, T, sign):  # CORE K07
    """CORE K07: 週足・日足・4時間足・1時間足の向きを全部記録する(不明も書く。飛ばさない)。
    戻り値: {足: 実際の値段の向き}, {足: 入る向きから見て +1 同じ / -1 逆 / 0 どちらでもない}。"""
    real, favour = {}, {}
    for tf in ("W", "D", "H4", "H1"):
        n = book.closed(tf, T)
        s = str(book.states[tf][0][n - 1]) if n else "unknown"
        real[tf] = s
        favour[tf] = 0 if s not in ("up", "down") else (1 if (s == "up") == (sign > 0) else -1)
    return real, favour


def dow_class(book):  # CORE K13
    """4つの足の、山2つ・谷2つによる分類(上・下・レンジ・不明)。足 i の値は足 i まで。記録と絵に使う。
    入る向きを決めるのは今までどおり(4時間足は押し安値の式。所有者 M166。こちらにはレンジが無い)。"""
    P, bars = book.P, book.bars
    return {tf: dow_states(bars[tf], P.k_htf if tf == "D" else (P.k_h4 if tf == "H4" else K_OTHER))[0] for tf in ("W", "D", "H4", "H1", "E")}


def classify(book, T):  # CORE K13
    out = {}
    for tf in ("W", "D", "H4", "H1", "E"):            # E = 入る足
        n = book.closed(tf, T)
        out[tf] = str(book.dow[tf][n - 1]) if n else "unknown"
    return out


def labelled_swings(book, tf, T, last=8):  # CORE K13
    """CORE K13: 確定した山と谷に HH / LH / HL / LL を付ける(実際の値段)。戻り値: [(足の番号, 値段, 名前)]。
    分類(上・下・レンジ)は states() の dow_states の並びと同じ山谷。"""
    n = book.closed(tf, T)
    if not n:
        return []
    out, prev = [], {}
    for kind, i, price in book.states[tf][1][n - 1]:
        if kind in prev:
            name = ("HH" if price > prev[kind] else "LH") if kind == "H" else ("HL" if price > prev[kind] else "LL")
        else:
            name = kind
        prev[kind] = price
        out.append((int(i), float(price), name))
    return out[-last:]
