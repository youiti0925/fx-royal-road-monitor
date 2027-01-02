"""実験。観測専用 / READY通知不可 / 売買未使用。手順CN: 数える道具の2本目。PREREG_ROYAL1.md の文だけから書いた(行番号は同じ文書)。
本物の値動きでは動かさない(作り物の値動きだけ)。
xB・xC・xD・入り直し・e2 の中身は PREREG に無いので、SPEC_BJ_D65.md(22〜28行)と notes/step_bj.md(20・21・33・49行)の文から書いた(設計者の道具を開く前)。
文で決まらない所は下の「読み:」に書いた。"""
import numpy as np

STOP, TARGET, OPEN = "損切り", "利確", "まだ"
EPS = 1e-9   # 値段の小数の誤差


class Undetermined(NotImplementedError):
    """PREREG の文だけでは決まらない。"""


class Bars:
    """列: t, Bid/Ask の Open High Low Close(本物と同じ形)。t は足の始まりと読む(文に無い)。"""

    def __init__(self, df, end):
        """end: この時刻以後の足は使わない(12行「2022-02-11〜2024-01-31」。日の境の時差は文に無いので呼ぶ側が渡す)。"""
        df = df[df.t < end]
        self.t = df.t.values.astype("datetime64[ns]"); self.n = len(df)
        for s in ("Bid", "Ask"):
            for k in ("Open", "High", "Low", "Close"):
                setattr(self, (s[0] + k[0]).lower(), df[s + k].values.astype(float))

    def first_at(self, when):
        return int(np.searchsorted(self.t, np.datetime64(when, "ns"), "left"))

    def entry_px(self, side, k):
        """21行: 買いは Ask で入り、売りは逆。side=+1 買い、-1 売り。k は 'o','h','l','c'。"""
        return getattr(self, ("a" if side > 0 else "b") + k)

    def exit_px(self, side, k):
        return getattr(self, ("b" if side > 0 else "a") + k)


def exit_xA(b, side, i0, stop, target):
    """持つ(18・21行)。i0 = 入った足。戻り値 (足の番号, 値段, 理由)。届かなければ (None, None, まだ)。
    読み: 届く=ちょうども含む。窓(足の始値がもう越えている)は損切りも利確も始値。同じ足で両方なら損切り。時計・週末では降りない。"""
    o, h, l = (b.exit_px(side, k) for k in "ohl")
    for j in range(i0, b.n):
        adverse, favor = (l[j], h[j]) if side > 0 else (h[j], l[j])
        # 直し(設計者の道具と比べた後): 入った足でも、出る側の始値がもう損切りの外なら始値(19行の窓)
        if side * (o[j] - stop) <= EPS: return j, float(o[j]), STOP
        if j > i0 and side * (o[j] - target) >= -EPS: return j, float(o[j]), TARGET
        if side * (adverse - stop) <= EPS: return j, float(stop), STOP
        if side * (favor - target) >= -EPS: return j, float(target), TARGET
    return None, None, OPEN


def entry_c(b, side, break_close_time):
    """三角(21行): 終値で抜けた次の足で入る。break_close_time = 抜けた足が閉じた時刻(どの時間足かは呼ぶ側)。
    読み: 閉じた時刻以後の最初の1分足の始値(穴・週末なら明けの始値)。"""
    i = b.first_at(break_close_time)
    return (None, None) if i >= b.n else (i, float(b.entry_px(side, "o")[i]))


FIVE = np.timedelta64(5, "m"); ONE = np.timedelta64(1, "m"); PIP = 0.01


def five(b):
    """1分足から5分足(Bid)。読み: 足は時刻を5分で切る。足の無い分は作らない。終わり=始まり+5分。"""
    key = b.t.astype("datetime64[s]").astype(np.int64) // 300
    st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); en = np.r_[st[1:], b.n]
    return dict(start=(key[st] * 300).astype("datetime64[s]").astype("datetime64[ns]"), end=((key[st] + 1) * 300).astype("datetime64[s]").astype("datetime64[ns]"),
                o=b.bo[st], h=np.maximum.reduceat(b.bh, st), l=np.minimum.reduceat(b.bl, st), c=b.bc[en - 1])


def swings(x, low, wing=2):
    """左右2本の谷(low=True)か山の番号。読み: 左は必ず高い(低い)、右は同じも可(notes 49行の山の形を谷にも)。"""
    y = x if low else -x
    return [p for p in range(wing, len(y) - wing) if all(y[p - k] > y[p] for k in (1, 2)) and all(y[p + k] >= y[p] for k in (1, 2))]


def last_swing(F, side, j):
    """5分足 j の終値の時点で右2本が終わっている一番新しい押し安値(売りは戻り高値)。無ければ None。"""
    x = F["l"] if side > 0 else F["h"]; y = side * x
    for p in range(j - 2, 1, -1):
        if y[p - 1] > y[p] and y[p - 2] > y[p] and y[p + 1] >= y[p] and y[p + 2] >= y[p]: return float(x[p])
    return None


def signal(b, F, side, mode, i0, line, atr5):
    """降りる合図が最初に立つ5分足の番号を順に返す。読み: 終わりが入った足の始まりより後の5分足を全部見る。
    line・atr5 = 5分足ごとの線の値段と5分ATR(呼ぶ側が渡す。三角は抜けた線)。xC の平均は今の足を含む終値20本。"""
    first = int(np.searchsorted(F["end"], b.t[i0], "right")); c = F["c"]
    ma = lambda j: None if j < 19 else float(c[j - 19:j + 1].mean())
    armed = True
    if mode == "xC":                      # 読み: 「入った時」= 入った足の前に終わった最後の5分足の終値と平均
        k = int(np.searchsorted(F["end"], b.t[i0], "right")) - 1
        if k >= 19 and side * (c[k] - ma(k)) < 0: armed = False
    for j in range(first, len(c)):
        if mode == "xB":
            v = last_swing(F, side, j)
            if v is not None and side * (c[j] - v) < 0: yield j
        elif mode == "xC":
            m = ma(j)
            if m is None: continue
            if armed and side * (c[j] - m) < 0: yield j
            elif side * (c[j] - m) > 0: armed = True
        elif mode == "xD":                # 帯 = ±0.25×5分ATR。読み: ちょうど帯の端は「外」に数えない
            if side * (c[j] - line[j]) < -0.25 * atr5[j]: yield j
        else:
            raise ValueError(mode)


def touched(b, side, j, stop, target):
    """足 j(窓を含む)で当たったか。当たれば (値段, 理由)。"""
    o, h, l = b.exit_px(side, "o"), b.exit_px(side, "h"), b.exit_px(side, "l")
    adverse, favor = (l[j], h[j]) if side > 0 else (h[j], l[j])
    if side * (o[j] - stop) <= EPS: return float(o[j]), STOP
    if side * (o[j] - target) >= -EPS: return float(o[j]), TARGET
    if side * (adverse - stop) <= EPS: return float(stop), STOP
    if side * (favor - target) >= -EPS: return float(target), TARGET
    return None


def run(b, F, side, mode, i0, stop, target, line, atr5):
    """降り方 mode(xA〜xD)で1回分。(足, 値段, 理由, 合図の5分足)。損切り・利確が先ならそれ。合図の次の1分足の始値で降りる。"""
    e = exit_xA(b, side, i0, stop, target)
    if mode != "xA":
        for j in signal(b, F, side, mode, i0, line, atr5):
            k = b.first_at(F["end"][j])
            if k >= b.n: break                              # 次の1分足が無い
            if e[0] is not None and e[0] < k: break         # 先に損切り・利確
            o = float(b.exit_px(side, "o")[k])
            if side * (o - stop) <= EPS: return k, o, STOP, j
            if side * (o - target) >= -EPS: return k, o, TARGET, j
            return k, o, mode, j
    return (*e, None)


def trade(b, F, side, mode, i0, entry, stop, target, line, atr5, reentry):
    """reentry: None(入り直さない)/'hold'(入り直した後は持つ)/'same'(同じ降り方)。回の一覧を返す(1か2回)。
    入り直し(SPEC 28行): 元の利確・損切りに届く前に、5分足の終値が入ってから降りるまでの一番高い終値を越えたら次の1分足の始値。
    読み: 一番高い終値は入った後に終わる5分足から降りる合図の足まで。届いたかは降りた足から合図の足の終わりまで出る側の値段で見る。"""
    k, px, why, j = run(b, F, side, mode, i0, stop, target, line, atr5)
    legs = [dict(i_in=i0, px_in=entry, stop=stop, target=target, i_out=k, px_out=px, why=why)]
    if reentry is None or why not in ("xB", "xC", "xD"): return legs
    first = int(np.searchsorted(F["end"], b.t[i0], "right")); best = max(side * F["c"][first:j + 1]); m = k
    for g in range(j + 1, len(F["c"])):
        while m < b.n and b.t[m] < F["end"][g]:
            if touched(b, side, m, stop, target): return legs
            m += 1
        if side * F["c"][g] > best:
            n = b.first_at(F["end"][g])
            if n >= b.n: return legs
            new = float(b.entry_px(side, "o")[n]); sw = last_swing(F, side, g)
            if sw is None: return legs
            ns = sw - side * PIP
            if side * (new - ns) <= 0 or side * (target - new) <= 0 or side * (target - new) < 2 * side * (new - ns) - 1e-9: return legs
            k2, px2, why2, _ = run(b, F, side, "xA" if reentry == "hold" else mode, n, ns, target, line, atr5)
            legs.append(dict(i_in=n, px_in=new, stop=ns, target=target, i_out=k2, px_out=px2, why=why2))
            return legs
    return legs


def entry_e2(b, F, side, touch_start, e0_time, line, wait=np.timedelta64(30, "m")):
    """線(PREREG 5行 + notes/step_bj.md 49行)。(入る足, 値段) か (None, 理由)。形は Bid。越える=1分足の終値、入る=次の1分足の始値。
    読み: 底 = touch_start から今までの一番安い1分足。山と押しは左右2本。山は「底より高い押し」が後に確定した物のうち一番新しく、
    押しの前に終値で越えられていない物。e0 より前にそろった形は、その後 e0 まで底が更新されなければ e0 で入る。
    待つ30分は e0 から。e0 の後に底を割る・線の元の側へ5分足の終値が戻る(line を越えて戻る)と入らない。"""
    lo, hi = (b.bl, b.bh) if side > 0 else (-b.bh, -b.bl); c = side * b.bc
    s = b.first_at(touch_start); i0 = b.first_at(e0_time); end = b.first_at(e0_time + wait)
    bottom = s; tops, lows = [], []; done = None
    for j in range(s, min(b.n, end)):
        if lo[j] < lo[bottom]:
            if j >= i0: return None, "底を割った"
            bottom = j; tops, lows, done = [], [], None
        p = j - 2
        if p > bottom and p - 2 >= s:
            if hi[p - 1] < hi[p] and hi[p - 2] < hi[p] and hi[p + 1] <= hi[p] and hi[p + 2] <= hi[p]: tops.append(p)
            if lo[p - 1] > lo[p] and lo[p - 2] > lo[p] and lo[p + 1] >= lo[p] and lo[p + 2] >= lo[p]: lows.append(p)
        if done is None:
            for t in reversed(tops):
                after = [q for q in lows if q > t and lo[q] > lo[bottom]]
                if not after or (c[t + 1:after[0]] > hi[t]).any(): continue
                if j >= after[0] + 2 and c[j] > hi[t]: done = j
                break
        if done is not None and j + 1 >= i0:
            n = j + 1
            return (n, float(b.entry_px(side, "o")[n])) if n < b.n else (None, "足が無い")
        if j >= i0:
            g = int(np.searchsorted(F["end"], b.t[j] + ONE, "right")) - 1
            if F["end"][g] == b.t[j] + ONE and side * (F["c"][g] - line[g]) < 0: return None, "戻された"
    return None, "来ない"
