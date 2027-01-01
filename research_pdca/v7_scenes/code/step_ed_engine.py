"""実験。観測専用 / READY通知不可 / 売買未使用。手順ED(1): 2つ目の道具の直した版。
step_cn_engine.py を元に PREREG_ROYAL1.md の追記7・10・15 の文どおりにした(設計者の道具の写しではない)。本物の値動きは読まない。
入る所(e2・三角)は入れていない(入る時刻と値段は入力の表が持つ)。
読み(文に1つに決まらない所):
 - 降りる合図の次の始値が利確の外: 名前は「形」(追記7「値段は同じ」)、値段は利確の値段(追記7「始値がもう利確を越えていても利確の値段」)。
 - 入り直しの損切りの「直近の山谷」は、xB と同じで、右の2本が合図の5分足より前に終わった物。"""
import numpy as np

STOP, TARGET, OPEN, SHAPE = "損切り", "利確", "まだ", ("xB", "xC", "xD")
EPS = 1e-9        # 小数の誤差(追記7「ちょうど届いたら届いた」)
PIP = 0.01
END = np.datetime64("2024-02-01T00:00", "ns")        # 追記7: 期間の終わり


class Bars:
    """1分足。列 t, Bid/Ask の Open High Low Close。t は足の始まり。"""

    def __init__(self, df, end=END):
        df = df[df.t < end]
        self.t = df.t.values.astype("datetime64[ns]"); self.n = len(df)
        for s in ("Bid", "Ask"):
            for k in ("Open", "High", "Low", "Close"):
                setattr(self, (s[0] + k[0]).lower(), df[s + k].values.astype(float))

    def first_at(self, when):
        return int(np.searchsorted(self.t, np.datetime64(when, "ns"), "left"))

    def entry_index(self, when):
        """追記15: 入る時刻の1分足が無ければ、そこで止まる。"""
        i = self.first_at(when)
        if i >= self.n or self.t[i] != np.datetime64(when, "ns"): raise ValueError(f"入る時刻の1分足が無い: {when}")
        return i

    def entry_px(self, side, k):
        return getattr(self, ("a" if side > 0 else "b") + k)        # 買いは Ask で入る

    def exit_px(self, side, k):
        return getattr(self, ("b" if side > 0 else "a") + k)        # 買いは Bid で出る


def five(b):
    """1分足から5分足(Bid)。足の無い分は作らない。ATR は 14 本・ならし 1/14(追記15)。"""
    key = b.t.astype("datetime64[s]").astype(np.int64) // 300
    st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); en = np.r_[st[1:], b.n]
    h, l, c = np.maximum.reduceat(b.bh, st), np.minimum.reduceat(b.bl, st), b.bc[en - 1]
    prev = np.r_[c[0], c[:-1]]; tr = np.maximum.reduce([h - l, np.abs(h - prev), np.abs(l - prev)]); atr = np.empty(len(tr)); x = tr[0]
    for i, v in enumerate(tr):
        x += (v - x) / 14; atr[i] = x
    return dict(start=(key[st] * 300).astype("datetime64[s]").astype("datetime64[ns]"), end=((key[st] + 1) * 300).astype("datetime64[s]").astype("datetime64[ns]"),
                o=b.bo[st], h=h, l=l, c=c, atr=atr)


def hit(b, side, i, stop, target):
    """1分足 i で届いたか。-> (値段, 理由) か None。
    追記7: 始値が損切りの外なら始値(入った足も)。利確は窓でも利確の値段。同じ足で両方なら損切り。"""
    o = float(b.exit_px(side, "o")[i]); h, l = b.exit_px(side, "h")[i], b.exit_px(side, "l")[i]
    adverse, favor = (l, h) if side > 0 else (h, l)
    if side * (o - stop) <= EPS: return o, STOP
    if side * (adverse - stop) <= EPS: return float(stop), STOP
    if side * (favor - target) >= -EPS: return float(target), TARGET
    return None


def exit_xA(b, side, i0, stop, target):
    """持つ。時計では降りない。-> (足, 値段, 理由)。届かなければ (None, None, まだ)。"""
    adverse, favor = (b.exit_px(side, "l"), b.exit_px(side, "h")) if side > 0 else (b.exit_px(side, "h"), b.exit_px(side, "l"))
    a, step = i0, 4000
    while a < b.n:
        z = min(a + step, b.n); w = np.flatnonzero((side * (adverse[a:z] - stop) <= EPS) | (side * (favor[a:z] - target) >= -EPS))
        if len(w):
            i = a + int(w[0]); px, why = hit(b, side, i, stop, target); return i, px, why
        a = z
    return None, None, OPEN


def last_swing(F, side, j):
    """追記7: 左右2本で決まり、右の2本が合図の足 j より前に終わった、一番新しい押し安値(売りは戻り高値)。同じ値は右側だけ許す。"""
    x = F["l"] if side > 0 else F["h"]; y = side * x
    for p in range(j - 3, 1, -1):
        if y[p - 1] > y[p] and y[p - 2] > y[p] and y[p + 1] >= y[p] and y[p + 2] >= y[p]: return float(x[p])
    return None


def signal(b, F, side, mode, i0, line):
    """降りる合図が立つ5分足の番号を順に返す。終わりが入った足の始まりより後の足を見る。line = 5分足ごとの線の値段(xD)。"""
    first = int(np.searchsorted(F["end"], b.t[i0], "right")); c = F["c"]
    gap = lambda j: side * (c[j] - float(c[j - 19:j + 1].mean()))                        # 20本平均線との差(正=正しい側)
    armed = True
    if mode == "xC" and first >= 20: armed = gap(first - 1) >= -1e-6                      # 入った時にもう反対側なら、一度戻ってから
    for j in range(first, len(c)):
        if mode == "xB":
            v = last_swing(F, side, j)
            if v is not None and side * (c[j] - v) < -EPS: yield j
        elif mode == "xC":
            if j < 19: continue
            if gap(j) >= -1e-6: armed = True                                             # 追記15: 同じ値はまだ反対側に出ていない
            elif armed: yield j
        elif mode == "xD":                                                               # 追記7: 線の反対側へ ATR の 0.25 倍より深く
            if side * (c[j] - line[j]) < -0.25 * F["atr"][j] - EPS: yield j
        else:
            raise ValueError(mode)


def run(b, F, side, mode, i0, stop, target, line):
    """降り方 mode で1回分。-> (足, 値段, 理由, 合図の5分足)。合図の次の1分足の始値で降りる。"""
    e = exit_xA(b, side, i0, stop, target)
    if mode != "xA":
        for j in signal(b, F, side, mode, i0, line):
            k = b.first_at(F["end"][j])
            if k >= b.n or (e[0] is not None and e[0] < k): break
            o = float(b.exit_px(side, "o")[k])
            if side * (o - target) >= -EPS: o = float(target)        # 利確は利確の値段
            return k, o, mode, j                                    # 追記7: 始値が損切り・利確の外でも「形で降りた」
    return (*e, None)


def leg(b, side, i_in, px_in, stop, target, out):
    k, px, why = out[:3]
    o = None if k is None else float(b.exit_px(side, "o")[k])
    return dict(i_in=i_in, px_in=px_in, stop=stop, target=target, i_out=k, px_out=px, why=why,
                飛んだ=bool(k is not None and px == float(target) and side * (o - target) > EPS), 出た足の始値=o,
                入った瞬間に損切りの外=bool(side * (float(b.exit_px(side, "o")[i_in]) - stop) <= EPS))


def trade(b, F, side, mode, i0, entry, stop, target, line=None, reentry=None):
    """reentry: None(入り直さない)/'hold'(入り直した後は持つ)/'same'(同じ降り方)。-> 回の一覧(1か2回)。
    追記7: 形で降りた後、入ってから降りるまでの一番良い終値を5分足の終値が越えたら1回だけ。元の損切り・利確に先に届いたら終わり。"""
    out = run(b, F, side, mode, i0, stop, target, line); k, _px, why, j = out
    legs = [leg(b, side, i0, entry, stop, target, out)]
    if reentry is None or why not in SHAPE: return legs
    first = int(np.searchsorted(F["end"], b.t[i0], "right")); best = max(side * F["c"][first:j + 1]); m = k
    for g in range(j + 1, len(F["c"])):
        while m < b.n and b.t[m] < F["end"][g]:
            if hit(b, side, m, stop, target): return legs
            m += 1
        if side * F["c"][g] <= best + EPS: continue
        n = b.first_at(F["end"][g])
        if n >= b.n: return legs
        new = float(b.entry_px(side, "o")[n]); sw = last_swing(F, side, g)
        if sw is None: return legs
        ns = sw - side * PIP; risk, gain = side * (new - ns), side * (target - new)
        if not risk > EPS or not gain > EPS or gain < 2 * risk - EPS: return legs
        legs.append(leg(b, side, n, new, round(ns, 3), target, run(b, F, side, "xA" if reentry == "hold" else mode, n, ns, target, line)))
        return legs
    return legs
