"""候補の行に決まりを掛ける。どの値も判断の足まで。勝ち負けや、利確・損切りに届いたかは計算しない。
行は「買いの向き」の値(s 倍)で見る。決まりは軽い物から順に見て、落ちた所で止める(順番は結果を変えない)。"""
from types import SimpleNamespace

import numpy as np
import pandas as pd

import candidates as C
import data
import structure as S
import values as V

EPS = 1e-9


def direction_table(bars, tf):
    """(足が確定する時刻, 向き +1/-1/0)。向きは押し安値・戻り高値を終値で割るまで同じ。"""
    d = bars[tf].reset_index(drop=True)
    lf = S.low_first(d, bars["M1"], V.whole("A12"))
    v = S.push_states(d, V.whole("A12"), lf)[0]
    return d.end.values, np.array([{"up": 1, "down": -1}.get(x, 0) for x in v])


def wall_broken(x, atr, i, level, up):
    """日足・週足の壁(足 i の山谷)を、その後もう抜けたか。首の抜けと同じ K28: 終値で ATR×A17 以上先へ、次の足も同じ向き。
    A128 off は前の作り(終値が少しでも越えたら抜けた)。x.o・x.c は判断の時までに閉じた足だけ(買いの向き)。"""  # K28
    k = 1 if up else -1
    j = np.arange(i + 1, len(x.c))
    if not V.on("A128"):
        return bool((k * (x.c[j] - level) > 0).any())
    past = j[k * (x.c[j] - level) > V.num("A17") * atr[j]]
    return bool(len(C.valid_breaks(x, past, len(x.c) - 1, down=not up)))


class Ctx:
    def __init__(self, bars):
        self.bars = bars
        self.ev = data.calendar()
        k = V.whole("A48")
        self.dow = {tf: S.dow_states(bars[tf], k) for tf in ("D", "W")}
        self.h4_end, self.h4_dir = direction_table(bars, V.text("A96"))          # 向きを見る上の足
        self.ind, self.line_cache, self.dow_cache = {}, {}, {}

    def dow_names(self, tf):
        """ダウの分類(山2つ・谷2つで 上・下・レンジ・不明)。左右の本数は波の足と同じ A12。"""  # K13
        if tf not in self.dow_cache:
            self.dow_cache[tf] = S.dow_states(self.bars[tf], V.whole("A12"))[0]
        return self.dow_cache[tf]

    def closed(self, tf, T):
        return int(np.searchsorted(self.bars[tf].end.values, T, side="right"))

    # ---- 向き
    def h4_direction(self, s, T):
        """上の足(A96 = 4時間足)の向き(押し安値を終値で割るまで同じ。M166)。+1 = 入る向きと同じ。"""  # K15
        n = self.closed(V.text("A96"), T)
        return int(self.h4_dir[n - 1]) * s if n else 0

    def higher(self, s, tf, T):
        """週足・日足のダウの向き。"""  # K07
        n = self.closed(tf, T)
        st = self.dow[tf][0][n - 1] if n else "unknown"
        return s * {"up": 1, "down": -1}.get(st, 0)

    # ---- 指標・介入・急変
    def near_release(self, T):
        """指標の発表の前後 A41 分。"""  # K02 K03
        return bool((np.abs((self.ev - T) / np.timedelta64(1, "m")) <= V.num("A41")).any())

    def intervention(self, s, entry_real):
        """円を売る側(買い)は A42 円の帯で入らない。"""  # K05
        lo, hi = V.nums("A42")
        return bool(data.PAIR == "USDJPY" and s > 0 and lo <= entry_real <= hi)      # 158〜162円はドル円の値段

    def crisis(self, entry_tf, T):
        """直近の足の値幅が ATR×A43 以上。"""  # K06
        mult = V.num("A43")

        def sharp(tf, k):
            n = self.closed(tf, T)
            d = self.bars[tf]
            rng = d.h.values[n - k:n] - d.l.values[n - k:n]
            return bool((rng >= mult * d.atr.values[n - k - 1:n - 1]).any())

        counts = [int(x) for x in V.nums("A52")]
        return any(sharp(tf, k) for tf, k in zip((entry_tf, "H1", "H4"), counts))

    # ---- すぐ先の大きな線
    def wall_price(self, s, T, entry):
        """日足・週足のまだ越えていない山谷と、キリ番(A50 円ごと)のうち一番近い物(買いの向きの値段)。"""  # K10
        step = V.num("A50")
        found = [(np.floor(entry / step) + 1) * step] if step > 0 else [np.inf]           # A50 = 0: キリ番を見ない(円でない通貨)
        for tf in ("D", "W"):
            n = self.closed(tf, T)
            if not n:
                continue
            d = self.bars[tf]
            x = SimpleNamespace(o=s * d.o.values[:n], c=s * d.c.values[:n])
            a = d.atr.values[:n]
            for kind, i, price in self.dow[tf][1][n - 1]:
                p = s * price
                if p > entry and not wall_broken(x, a, i, p, (kind == "H") == (s > 0)):
                    found.append(p)
        return min(found)

    # ---- 線(斜め線・水平線・レジサポ転換)
    def lines(self, s, tf, T):
        n = self.closed(tf, T)
        key = (s, tf, n)
        x = self.line_cache.get(key)
        if x is None:
            d = self.bars[tf].iloc[max(0, n - V.whole("A54")):n]
            d = d if s > 0 else S.mirror(d)
            h, l, c, a = (d[k].values for k in ("h", "l", "c", "atr"))
            hs, ls = S.pivots(h, l, V.whole("A55"))
            sup = slanted(h, l, a, hs, ls, "support")
            x = self.line_cache[key] = dict(o=d["o"].values, h=h, l=l, c=c, a=a, hs=hs, ls=ls, sup=sup,
                                            prices=np.r_[h[hs], l[ls]], atr=a[-1])
        return x

    def converging(self, s, T):
        """支えと抑えの線が狭まって、値段がその間。"""  # K25
        for tf in V.words("A53"):
            x = self.lines(s, tf, T)
            if "conv" not in x:
                res = slanted(x["h"], x["l"], x["a"], x["hs"], x["ls"], "resistance")
                sup = x["sup"]
                x["conv"] = bool(sup and res and sup[0] > res[0] and sup[1] < x["c"][-1] < res[1])
            if x["conv"]:
                return True
        return False

    def flips(self, s, tf, T):  # K36
        x = self.lines(s, tf, T)
        if "flip" not in x:
            x["flip"] = flips(x["h"], x["l"], x["c"], x["a"], x["hs"])
        return x["flip"]

    def indicators(self, tf):
        if tf not in self.ind:
            c = self.bars[tf].c
            fast, slow, sig = (int(v) for v in V.nums("A72"))
            ma = c.rolling(V.whole("A71")).mean()
            macd = c.ewm(span=fast, adjust=False).mean() - c.ewm(span=slow, adjust=False).mean()
            hist = macd - macd.ewm(span=sig, adjust=False).mean()
            self.ind[tf] = (np.sign(ma.diff().values), np.sign(macd.values), np.sign(hist.diff().values))
        return self.ind[tf]


def slanted_all(h, l, a, hs, ls, role):
    """所有者の斜め線の決まりに当てはまる線の全部: 期間の一番端から、A56 本以上離れた山谷へ引き、端の2点を数えないタッチが A57 回以上。"""  # K17
    n = len(h)
    price = l if role == "support" else h
    piv = ls if role == "support" else hs
    anchor = int(np.argmin(price) if role == "support" else np.argmax(price))
    tol, out = V.num("A58") * a[n - 1], []
    for b in piv[piv >= anchor + V.whole("A56")]:
        slope = (price[b] - price[anchor]) / (b - anchor)
        tj = piv[(piv > anchor) & (piv != b)]
        touch = tj[np.abs(price[tj] - (price[anchor] + slope * (tj - anchor))) <= tol]
        if len(touch) >= V.whole("A57"):
            out.append(dict(slope=slope, a=anchor, b=int(b), ya=price[anchor], touches=[int(j) for j in touch]))
    return out


def steepest(cands):
    """同じ期間に何本も引ける時は、一番急な1本(同じ傾きなら2点目が早い物)。"""  # K18
    return max(cands, key=lambda x: (abs(x["slope"]), -x["b"])) if cands else None


def slanted(h, l, a, hs, ls, role):
    """残す1本の (傾き, 今の足での値)。無ければ None。"""  # K22
    x = steepest(slanted_all(h, l, a, hs, ls, role))
    return None if x is None else (x["slope"], x["ya"] + x["slope"] * (len(h) - 1 - x["a"]))


def line_counts(ctx, s, T):
    """線を見る足(A64)ごとに、所有者の決まりだけの本数 → 残した本数。落とした本数の合計も返す(落とすのは K18 の一番急な1本以外だけ)。"""  # K20
    text, lost = [], 0
    for tf in V.words("A64"):
        x = ctx.lines(s, tf, T)
        for role in ("support", "resistance"):
            n = len(slanted_all(x["h"], x["l"], x["a"], x["hs"], x["ls"], role))
            kept = int(n > 0)
            lost += n - kept
            name = "支え" if (role == "support") == (s > 0) else "抑え"
            text.append(f"{tf}{name}{n}→{kept}")
    return " ".join(text), lost


# K36
def flips(h, l, c, atr, hs):
    """天井が床に変わった線: 2回抑え → ATR×A60 抜け → 戻って触れて上で閉じる。帯の一覧。"""  # K36
    return [(x["lo"], x["hi"]) for x in flip_moments(h, l, c, atr, hs)]


def flip_moments(h, l, c, atr, hs):
    """帯と、3つの時点の足の番号(a・b=2回抑えた山、m=突破した足、r=役目が逆になって反発した最初の足)。"""  # K36
    n = len(h)
    same, brk, band = V.num("A59"), V.num("A60"), V.num("A61")
    out = []
    for x, a in enumerate(hs):
        for b in hs[x + 1:]:
            if not abs(h[a] - h[b]) <= same * atr[min(b + V.whole("A55"), n - 1)]:
                continue
            zlo, zhi = min(h[a], h[b]), max(h[a], h[b])
            if (c[a:b + 1] > zhi).any():
                continue
            over = np.nonzero(c[b + 1:n] >= zhi + brk * atr[b + 1:n])[0]
            if not len(over):
                continue
            m = b + 1 + int(over[0])
            if (c[m + 1:n] < zlo).any():
                continue
            tail = slice(m + 1, n)
            react = np.nonzero((l[tail] <= zhi + band * atr[tail]) & (l[tail] >= zlo - band * atr[tail]) & (c[tail] > zhi))[0]
            if len(react):
                out.append(dict(lo=zlo, hi=zhi, a=int(a), b=int(b), m=int(m), r=int(m + 1 + react[0])))
    return out


def candle_kind(D, i):
    """反転の足: ピンバー(下ひげが実体の A65 倍以上) / 包み足 / 実体 ATR×A66 以上の大きい足。"""  # K41
    o, h, l, c, a = D.o, D.h, D.l, D.c, D.a
    po, pc = o[i - 1], c[i - 1]
    body, up, down = abs(c[i] - o[i]), h[i] - max(o[i], c[i]), min(o[i], c[i]) - l[i]
    if down >= V.num("A65") * body and down > up:
        return "pin"
    if c[i] > o[i] and pc < po and min(o[i], c[i]) <= min(po, pc) and max(o[i], c[i]) >= max(po, pc) and body > abs(pc - po):
        return "engulf"
    if c[i] > o[i] and body >= V.num("A66") * a[i]:
        return "big"
    return None


CANDLES = dict(pin="ピンバー", engulf="包み足", harami="はらみ足", big_up="大陽線", big_down="大陰線", lower_wick="長い下ひげ", upper_wick="長い上ひげ")


def candle_kinds(D, i):
    """足 i の形を全部(足 i と i-1 だけで決まる)。買いの向きの配列。big_wave/code/candles.py の kinds と同じ決め方。"""  # K41
    o, h, l, c, a = (x[i] for x in (D.o, D.h, D.l, D.c, D.a))
    po, pc = D.o[i - 1], D.c[i - 1]
    body, up, down = abs(c - o), h - max(o, c), min(o, c) - l
    found = []
    if down >= V.num("A65") * body and down > up:
        found.append("pin")
    if c > o and pc < po and min(o, c) <= min(po, pc) and max(o, c) >= max(po, pc) and body > abs(pc - po):
        found.append("engulf")
    if max(o, c) <= max(po, pc) and min(o, c) >= min(po, pc):
        found.append("harami")
    if body >= V.num("A66") * a:
        found.append("big_up" if c > o else "big_down")
    if down > body:
        found.append("lower_wick")
    if up > body:
        found.append("upper_wick")
    return found


def candle_names(D, i, sign):
    """実際の値段の向きの名前(売りは陽線と陰線、上ひげと下ひげが入れ替わる)。"""  # K41
    swap = dict(big_up="big_down", big_down="big_up", lower_wick="upper_wick", upper_wick="lower_wick")
    return "・".join(CANDLES[k if sign > 0 else swap.get(k, k)] for k in candle_kinds(D, i)) or "特になし"


def eight_items(x, D, t):
    """入る前の8項目を 賛成(+1)・反対(-1)・不明(0) で記録する。決め方は AI(A124。big_wave の N36 と同じ形)。見送りには使わない(K48)。"""  # K47
    higher = [x["dir_w"], x["dir_d"], x["dir_h4"]]
    ind = x["ma"] + x["osc"]
    out = dict(
        eight_higher=-1 if -1 in higher else (1 if 1 in higher else 0),
        eight_dow=x["dir_h4"],
        eight_level=-1 if x["wall_atr"] <= V.num("A49") else (1 if x["axis_c"] else 0),
        eight_shape=1 if (x["axis_b"] or not V.on("A131")) else 0,             # A131: 根拠B の形が無ければ「不明」
        eight_candle=1 if (x["rev_i"] is not None or x["confirm"]) else (-1 if "upper_wick" in candle_kinds(D, t) else 0),
        eight_indicator=int(np.sign(ind)),
        eight_fund=0,
        eight_stop=1 if x["rr"] >= V.num("A87") - EPS else -1)
    out["eight_against"] = sum(v == -1 for v in out.values())
    return out


def reversal_bar(D, r):
    """形の端の近くの足のうち、帯の中にある反転の足(帯に着くだけでは入らない)。"""  # K24 K40
    lo, hi = V.num("A33"), V.num("A34")
    s = r["s"]
    end, start = s * r["wave_end"], s * r["wave_start"]
    x, y = end - hi * (end - start), end - lo * (end - start)
    L = r["low_i"]
    pts = [r["ref_i"], r["ref_i"] + 1, L, L + 1] + ([r["low3_i"], r["low3_i"] + 1] if r["low3_i"] >= 0 else [])
    for i in pts:
        if i <= r["i"] and x <= D.l[i] <= y:
            kind = candle_kind(D, i)
            if kind:
                return i, kind
    return None


def confirm_bar(D, t):
    """判断の足が、実体 ATR×A67 以上で、反対向きのひげが実体より長くない。"""  # K42
    body = D.c[t] - D.o[t]
    long_wick = V.on("A68") and (D.h[t] - max(D.o[t], D.c[t])) > abs(body)
    return bool(body >= V.num("A67") * D.a[t] and not long_wick)


def buildup(D, b):
    """抜けの足 b の直前(b より前の足だけ)の「ため」。戻り値: (小さい谷2つが切り上がっている, 値幅が縮んでいる)。
    資料「ブレイク直前に安値切り上げ/高値切り下げ + エネルギー蓄積」。縮みの測り方(A105)は AI の仮定。"""  # K27
    w = V.whole("A69")
    a = max(0, b - w)
    lo = S.pivot_flags(D.h[a:b], D.l[a:b], V.whole("A70"))[1]
    q = np.nonzero(lo)[0][-2:] + a
    near, before = (int(x) for x in V.nums("A105"))
    rng = D.h[max(0, b - near - before):b] - D.l[max(0, b - near - before):b]
    return bool(len(q) == 2 and D.l[q[1]] > D.l[q[0]]), bool(len(rng) == near + before and rng[-near:].mean() < rng[:-near].mean())


def buildup_ok(D, r):
    """抜けの入りに「ため」があるか。形の種類で自動の合格はしない(A92=lows)。auto は前の回の決まり(数を比べるためだけ)。"""  # K27
    mode = V.text("A92")
    if mode == "off" or r["etype"] != "抜け":
        return True
    if mode == "auto":
        return r["form"] in ("SH", "C3", "HS") or buildup(D, r["i"])[0]
    lows, squeeze = buildup(D, r["i"] - 1)                       # 入るのは抜けた次の足。抜けた足は i-1
    return lows and (squeeze or mode == "lows")


def shape_name(D, r):
    """形の名前。底の数は、押しの底と同じ高さ(ATR×A22 以内)で、間に山がはさまる谷の数。3つ以上で初めて「三回の底」。"""  # K38
    up = r["s"] > 0
    if r["form"] == "HS":
        return "逆三尊" if up else "三尊"
    if r["form"] == "SH":
        return {"flag": "旗", "tri_flat": "三角(片側が平ら)", "tri_sym": "三角(両側)", "wedge": "くさび"}[r["shape"]]
    L, t = r["low_i"], r["i"]
    tol = V.num("A22") * D.a[t]
    pts = {int(i) for i in D.sl if r["end_i"] < i <= t - V.whole("A19") and abs(D.l[i] - D.l[L]) <= tol} | {L}
    n, last = 0, None
    for i in sorted(pts):
        if last is None or ((D.sh > last) & (D.sh < i)).any():
            n, last = n + 1, i
    word = "底" if up else "天井"
    if not axis_b(D, r):
        return f"{word}が1つ" if r["form"] == "C2" else f"{word}と高さの違う2つ目"
    return f"三回の{word}" if n >= 3 else f"二番{word}"


def second_bottom(D, r):
    """C2 の手前の底(頭と同じ高さ ATR×A22 以内)。無ければ None。"""  # K34
    L = r["low_i"]
    x = [int(i) for i in D.sl if r["end_i"] < i < r["a1"] and abs(D.l[i] - D.l[L]) <= V.num("A22") * D.a[r["i"]]]
    return x[-1] if x else None


def axis_b(D, r):
    """根拠B(反転の形)。旗・三角・くさび(所有者 M162)と三尊はあり。底の形(C2・C3)は底の高さがそろう時だけ。"""  # K33 K38
    if r["form"] in ("SH", "HS"):
        return True
    if r["form"] == "C3":
        return bool(abs(D.l[r["low3_i"]] - D.l[r["low_i"]]) <= V.num("A22") * D.a[r["i"]])
    return second_bottom(D, r) is not None


def neck_broken_before(D, r):
    """46回目の Bc: 2つの底の間で、終値が首を一度 ATR×A17 抜けていた形は使わない。"""  # K33
    if r["form"] == "C3":
        first, last = r["low_i"], r["low3_i"]
    else:
        first, last = second_bottom(D, r), r["low_i"]
        if first is None:
            return False
    neck = r["a1"]
    if not D.h[first:last + 1].max() > D.h[neck] + EPS:
        return False
    x = np.arange(first, last + 1)
    x = x[x != neck]
    over = x[D.c[x] > D.h[neck] + V.num("A17") * D.a[x]]
    if V.text("A129") == "valid":                       # K28 と同じ抜けの数え方
        over = C.valid_breaks(D, over, r["i"])
    return bool(len(over))


def hs_shaped(P, r):
    """三尊の形ができている時は、1点の首の線(C2・C3)の抜けでは入らない(44回目の直し)。"""  # K33
    s, t = r["s"], r["i"] - 1 if r["etype"] == "抜け" else r["break_i"]
    w = P.recs[s].get(t)
    return bool(w and w.low == r["low_i"] and C.hs_points(P.D[s], w, t) is not None)


def broken_now(x, level, start):
    """線(level: 値段か配列。買いの向きの支え)が、今も割れたままか。終値で ATR×A17 以上下へ抜けたら割れた、上へ抜け直したら戻った。
    どちらの抜けも、A128 の時は次の足が同じ向きに続いた物だけ(K28)。x の足は判断の時までに閉じた足だけ。"""  # K28 K23
    o, c, a = x["o"], x["c"], x["a"]
    n = len(c)
    y, m = np.broadcast_to(level, n), V.num("A17") * a
    last = {}
    for k, out in ((-1, c < y - m), (1, c > y + m)):
        if V.on("A128"):                                       # 次の足が同じ向きに続いた抜けだけ
            past = c[:-1] if V.text("A97") == "beyond" else o[1:]
            out = out[:-1] & (k * c[1:] > k * past) & (k * c[1:] > k * o[1:])
        got = np.nonzero(out[start:])[0]
        last[k] = got[-1] if len(got) else -1
    return bool(last[-1] > last[1])


def counted_lines(ctx, D, r, T):
    """根拠の線に数える物の一覧(絵と共通)。(時間足, 種類, 中身)。種類: flip(役目が逆の帯) / slant(斜めの支え) / level(3回以上止まった値段)。
    A130 on: 入る値段の逆側にある物と、割れたままの物は数えない。"""  # K22 K23 K29 K36
    s, t = r["s"], r["i"]
    a, entry = D.a[t], D.c[t]
    lev = s * r["level"]
    ref = min(D.l[r["low_i"]], D.l[r["ref_i"]])
    band = V.num("A61")
    sift = V.on("A130")
    out = []
    for tf in V.words("A64"):
        x = ctx.lines(s, tf, T)
        flip_all = flip_moments(x["h"], x["l"], x["c"], x["a"], x["hs"]) if sift else [dict(lo=lo, hi=hi) for lo, hi in ctx.flips(s, tf, T)]
        for z in flip_all:
            if z["lo"] <= lev + band * a and z["hi"] >= ref - band * a:
                if sift and (z["lo"] > entry or broken_now(x, z["lo"], z["m"] + 1)):
                    continue
                out.append((tf, "flip", z))
        if x["sup"] and x["sup"][1] <= entry:
            ln = steepest(slanted_all(x["h"], x["l"], x["a"], x["hs"], x["ls"], "support"))
            y = ln["ya"] + ln["slope"] * (np.arange(len(x["c"])) - ln["a"])
            if not (sift and broken_now(x, y, ln["b"])):
                out.append((tf, "slant", ln))
        near = np.abs(x["prices"] - s * r["stop"]) <= V.num("A63") * x["atr"]
        if near.sum() >= V.whole("A62"):
            level = float(np.median(x["prices"][near]))
            if not (sift and (level > entry or broken_now(x, level, 0))):
                out.append((tf, "level", dict(level=level, touches=int(near.sum()), near=V.num("A63") * float(x["atr"]), stop=s * r["stop"])))
    return out


def line_support(ctx, D, r, T):
    """(レジサポ転換がこの形の所にあるか、根拠の線があるか)。"""  # K23 K29 K36
    got = counted_lines(ctx, D, r, T)
    return any(k == "flip" for _, k, _ in got), bool(got)


def five_axes(ctx, P, r, T, line_ok, price_action):
    """5軸: 波の向き(ダウ)・線・移動平均・MACD・値動き。割り当ては AI の仮定。"""  # K49
    s, t = r["s"], r["i"]
    ms, zero, chg = ctx.indicators(P.entry)
    ma = int(s * ms[t])
    osc = int(s * zero[t]) if zero[t] == chg[t] else 0
    dow = int(P.wave_dir(s, T) == 1)
    use_ind = V.on("A73")
    five = dow + int(line_ok) + int(use_ind and ma == 1) + int(use_ind and osc == 1) + int(price_action)
    return five, dow, ma, osc


def judge(ctx, P, r, explain=False):
    """決まりを順に見る。落ちた決まりの名前(全部通れば None)。explain=True なら、通った行の記録も返す。"""  # K08 K30 K56
    s, t = r["s"], r["i"]
    D = P.D[s]
    entry, stop = s * r["entry"], s * r["stop"]
    end, start = s * r["wave_end"], s * r["wave_start"]
    lo, hi = V.num("A33"), V.num("A34")
    info = {}

    def out(name):
        return (name, None) if explain else name

    if V.on("A86") and r["dead0"]:
        return out("dead")
    if not (entry - stop > 0 and (end - entry) / (entry - stop) >= V.num("A87") - EPS):
        return out("rr")
    brk_ret = r.get("brk_retrace", r["retrace"])
    # K09: 波の足(上の足)の戻り帯に来た形だけ(下の足の形だけでは理由にしない)
    if not (lo <= r["retrace"] <= hi and lo <= brk_ret <= hi):
        return out("depth")
    if V.text("A35") != "off":
        frac = float((end - D.l[r["low_i"] if r["form"] == "HS" else r["ref_i"]]) / (end - start))
        if not (lo - EPS <= frac <= float(V.text("A35")) + EPS):
            return out("pattern_band")
    T = np.datetime64(pd.Timestamp(r["time"]))
    h4 = ctx.h4_direction(s, T)
    mode = V.text("A47")
    dirok = h4 == 1 if mode == "same" else (h4 != -1 if mode == "not_opposite" else True)
    if not dirok:
        return out("h4")
    if V.text("A84") != "off" and r["etype"] == "戻り":
        no, d_lo, d_hi = V.nums("A84")
        if not (r["ret_no"] <= no and d_lo <= r["depth_atr"] <= d_hi):
            return out("retest_limits")
    if ctx.near_release(T):
        return out("k03")
    if ctx.intervention(s, s * entry):
        return out("k05")
    if ctx.crisis(P.entry, T):
        return out("k06")
    dw = {tf: ctx.higher(s, tf, T) for tf in ("W", "D")}
    if V.on("A88") and (dw["W"] == -1 or dw["D"] == -1):
        return out("k08")
    if ctx.wall_price(s, T, D.c[t]) - D.c[t] <= V.num("A49") * D.a[t]:
        return out("k10")
    if V.on("A89") and ctx.converging(s, T):
        return out("k25")
    if V.on("A90") and r["form"] in ("C2", "C3") and hs_shaped(P, r):
        return out("hs_shaped")
    if V.on("A91") and r["form"] in ("C2", "C3") and neck_broken_before(D, r):
        return out("neck_broken")
    rev = reversal_bar(D, r)
    confirm = confirm_bar(D, t)
    if V.on("A85") and rev is None:
        return out("k40")
    if not buildup_ok(D, r):
        return out("k27")
    flip, line = line_support(ctx, D, r, T)
    line = line or (V.on("A100") and r["form"] == "SH")                                       # 旗・三角はその線を根拠の線と数える
    a_ax = bool(r["retrace"] >= V.num("A76"))
    b_ax = axis_b(D, r)
    axes = int(a_ax) + int(b_ax) + int(flip)
    if axes < V.whole("A75"):
        return out("k30")
    wall_free = not (ctx.wall_price(s, T, D.c[t]) - D.c[t] <= V.num("A49") * D.a[t])
    five, dow, ma, osc = five_axes(ctx, P, r, T, line and wall_free, rev is not None or confirm)
    if five < V.whole("A74"):
        return out("k49")
    if V.on("A93") and not line:
        return out("no_line")
    if not (rev is not None or confirm or flip):
        return out("no_price_action")
    if not explain:
        return None
    info.update(axes=axes, axis_a=a_ax, axis_b=b_ax, axis_c=bool(flip), five=five, line=line, dow_wave=dow, ma=ma, osc=osc,
                confirm=confirm, rev_i=None if rev is None else int(rev[0]), rev_kind="" if rev is None else rev[1],
                dir_h4=h4, dir_w=dw["W"], dir_d=dw["D"])
    return None, info
