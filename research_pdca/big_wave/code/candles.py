"""ローソク足の形。買いの向きの座標(売りは符号を反対にした足)。渡す d は判断の時までに閉じた15分足だけ。"""
import values as V

CONFIRM = V.num("N18", r"ATR×([\d.]+)")
AGAINST = V.num("N19", r"実体の([\d.]+)倍")
PIN = V.num("N20", r"実体の([\d.]+)倍")
BIG = V.num("N21", r"ATR×([\d.]+)")
JA = {"pin": "ピンバー", "engulf": "包み足", "harami": "はらみ足", "big_up": "大陽線", "big_down": "大陰線",
      "lower_wick": "長い下ひげ", "upper_wick": "長い上ひげ"}


def kinds(d, i):  # CORE K41
    """CORE K41: 足 i の形(足 i と i-1 だけで決まる)。pin は入る向き側(下)のひげのピンバー。"""
    o, h, l, c, a = (float(d[k].iat[i]) for k in ("o", "h", "l", "c", "atr"))
    po, pc = float(d.o.iat[i - 1]), float(d.c.iat[i - 1])
    body, up, down = abs(c - o), h - max(o, c), min(o, c) - l
    out = set()
    if down >= PIN * body and down > up:
        out.add("pin")
    if c > o and pc < po and min(o, c) <= min(po, pc) and max(o, c) >= max(po, pc) and body > abs(pc - po):
        out.add("engulf")
    if max(o, c) <= max(po, pc) and min(o, c) >= min(po, pc):
        out.add("harami")
    if body >= BIG * a:
        out.add("big_up" if c > o else "big_down")
    if down > body:
        out.add("lower_wick")
    if up > body:
        out.add("upper_wick")
    return out


def names(found, sign):
    """実際の値段の向きの名前にする(売りは陽線と陰線、上ひげと下ひげが入れ替わる)。"""
    swap = {"big_up": "big_down", "big_down": "big_up", "lower_wick": "upper_wick", "upper_wick": "lower_wick"}
    return "・".join(sorted(JA[k if sign > 0 else swap.get(k, k)] for k in found)) or "特になし"


def reversal_in_zone(d, points, zone_lo, zone_hi):
    """CORE K40: 型の試しの足とその次の足のうち、帯の中で反転の形(ピンバー・包み足・大きい陽線)が出た足。
    無ければ None。帯に着いただけでは数えない。"""
    for p in sorted(set(points)):
        for t in (p, p + 1):
            if t >= len(d):
                continue
            found = kinds(d, t) & {"pin", "engulf", "big_up"}
            if found and zone_lo <= d.l.iat[t] <= zone_hi:
                return t, found
    return None


def confirm_candle(d, i):
    """CORE K42: 入る向きの実体が ATR×1.0 以上で、逆の長いひげが無い足か。"""
    o, h, c, a = (float(d[k].iat[i]) for k in ("o", "h", "c", "atr"))
    body = c - o
    return bool(body >= CONFIRM * a and not (h - max(o, c)) > AGAINST * abs(body))
