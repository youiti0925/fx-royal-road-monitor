"""実験。観測専用 / READY通知不可 / 売買未使用。手順HN: 表し方 H1〜H9(入る時)。HINT_PLAN.md。勝ち負け・入った後の値動きは読まない。
全部、入る時刻 T までに閉じた1分足(始まり+1分 <= T)だけを使う。区切りは AI の仮。列の意味は notes/step_hn.md。
python3 -B step_hn_build.py build [秒] / cut 30"""
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/hn")
OUT = TAB / "step_hn_ways.csv.gz"
UNK = "分からない"
RAW = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
YEN = ("EURJPY", "GBPJPY", "AUDJPY")          # ドル円を除いた円の組
DOL = ("EURUSD", "GBPUSD", "AUDUSD")          # ドル円を除いたドルの組(符号は逆にする)
MINS = lambda s: int(np.datetime64(str(s)[:16], "m").astype(np.int64))
STAMP = lambda m: str(np.datetime64(int(m), "m"))
HOLE_END = MINS("2022-02-11T00:00")


def load_raw():
    return {p: dict(np.load(WORK / f"{p}.npz")) for p in RAW}


def cross(x, y):
    """x(対ドル) × y(ドル円)。同じ分に両方の足がある所だけ。終値だけ使う。"""
    t, i, j = np.intersect1d(x["t"], y["t"], assume_unique=True, return_indices=True)
    return dict(t=t, c=x["c"][i] * y["c"][j])


def cut_raw(raw, T, days=75):
    """T より後の足(始まり >= T)と、使わない昔を消した写し。"""
    out = {}
    for p, x in raw.items():
        a, b = np.searchsorted(x["t"], [T - days * 1440, T])
        out[p] = {k: v[a:b].copy() for k, v in x.items()}
    return out


class Book:
    def __init__(self, raw):
        self.S = dict(raw)
        self.S["GBPJPY"] = cross(raw["GBPUSD"], raw["USDJPY"]); self.S["AUDJPY"] = cross(raw["AUDUSD"], raw["USDJPY"])
        t = raw["USDJPY"]["t"]
        d, n = np.unique(t // 1440, return_counts=True)
        self.days = d[n >= 600]                # 1分足が600本以上ある日(日曜の夜だけの日は数えない)
        self.cache = {}

    def moves(self, p, L):
        """各足の「L分前からの動き」。L分前の足が3分より離れていれば nan。"""
        k = (p, L)
        if k not in self.cache:
            t, c = self.S[p]["t"], self.S[p]["c"]
            j = np.searchsorted(t, t - L, "right") - 1
            ok = (j >= 0) & (t - L - t[np.maximum(j, 0)] <= 3)
            self.cache[k] = np.where(ok, c - c[np.maximum(j, 0)], np.nan)
        return self.cache[k]

    def base_days(self, T):
        """入る日より前の直前20日。45日より昔までさかのぼる時は足りない。"""
        d = self.days[self.days < T // 1440][-20:]
        return d if len(d) == 20 and T // 1440 - d[0] <= 45 else None

    def last(self, p, T):
        """T までに閉じた最後の足の番号。3分より古ければ None。"""
        t = self.S[p]["t"]; k = int(np.searchsorted(t, T - 1, "right")) - 1
        return k if k >= 0 and T - 1 - t[k] <= 3 else None

    def span(self, p, T, L):
        """-> (j, k): L分の窓の前の足と今の足。足が足りなければ None。"""
        k = self.last(p, T)
        if k is None: return None
        t = self.S[p]["t"]; j = int(np.searchsorted(t, t[k] - L, "right")) - 1
        if j < 0 or t[k] - L - t[j] > 3 or k - j < 0.8 * L: return None
        return j, k

    def strength(self, p, T, L):
        """動き ÷ ふだんの大きさ(直前20日の、同じ長さの動きの大きさのまん中)。-> (値, 理由)"""
        s = self.span(p, T, L)
        if s is None: return None, f"{p}の直前{L}分の足が足りない"
        bd = self.base_days(T)
        if bd is None: return None, "直前20日が足りない"
        t, c = self.S[p]["t"], self.S[p]["c"]
        key = (p, L, T // 1440)                  # ふだんの大きさは入る日だけで決まる
        if key not in self.cache:
            a, b = np.searchsorted(t, [bd[0] * 1440, (bd[-1] + 1) * 1440])
            day = t[a:b] // 1440; m = np.abs(self.moves(p, L)[a:b][np.isin(day, bd)]); good = m[~np.isnan(m)]
            self.cache[key] = np.median(good) if len(good) >= 20 * 600 * 0.8 else None
        med = self.cache[key]
        if med is None: return None, f"{p}の直前20日の足が足りない"
        if not med > 0: return None, f"{p}のふだんの大きさが0"
        return float((c[s[1]] - c[s[0]]) / med), ""


def h1(bk, T, sg, o, why):
    for L in (5, 15, 30, 60):
        v = {}; bad = {}
        for p in ("USDJPY",) + YEN + DOL:
            v[p], e = bk.strength(p, T, L)
            if e: bad[p] = e
        for name, ps in (("円", YEN), ("ドル", DOL)):
            for inc, tag in ((False, ""), (True, "_ドル円込み")):
                use = (("USDJPY",) if inc else ()) + ps
                if any(p in bad for p in use):
                    o[f"H1_{name}_{L}分{tag}"] = UNK
                    if L == 15 and not inc: why.append("H1:" + next(bad[p] for p in use if p in bad))
                    continue
                s = [(-1 if name == "ドル" and p != "USDJPY" else 1) * v[p] for p in use]
                o[f"H1_{name}_{L}分{tag}"] = round(sg * float(np.mean(s)), 3)
        for tag in ("", "_ドル円込み"):
            y, d = o[f"H1_円_{L}分{tag}"], o[f"H1_ドル_{L}分{tag}"]
            if UNK in (y, d): kind = who = UNK
            else:
                n = (y > 0) + (d > 0)
                kind = {2: "両方", 1: "片方", 0: "どちらも逆"}[n]
                who = "両方" if n == 2 else "どちらも逆" if n == 0 else "円だけ" if y > 0 else "ドルだけ"
            if L == 15 and not tag: o["H1"] = kind
            else: o[f"H1_分け_{L}分{tag}"] = kind
            if L == 15 and not tag: o["H1_内訳"] = who
        o[f"H1_ドル円_{L}分"] = UNK if "USDJPY" in bad else round(sg * v["USDJPY"], 3)


def new_ext(x, i, sg, L=60):
    """足 i の終値が、その前 L 分の終値の端を入る向きに更新したか。前の足が足りなければ None。"""
    t, c = x["t"], x["c"]
    a = int(np.searchsorted(t, t[i] - L, "left"))
    if i - a < 0.8 * L: return None
    return bool(sg * c[i] > np.max(sg * c[a:i]) + 1e-9)


def h2(bk, T, sg, o, why):
    u = bk.S["USDJPY"]; k = bk.last("USDJPY", T)
    for c in ("H2", "H2_同じ分", "H2_入る時まで", "H2_ドル円の更新から分", "H2_付いてきた組", "H2_ドル円180分内", "H2_ドル円180分内_更新から分"): o[c] = UNK
    if k is None: why.append("H2:ドル円の今の足が無い"); return
    def find(back):
        a = int(np.searchsorted(u["t"], T - back, "left"))
        for i in range(k, a - 1, -1):
            r = new_ext(u, i, sg)
            if r: return i, ""
            if r is None: return None, "ドル円の前60分の足が足りない"
        return None, f"ドル円が直前{back}分に60分の端を更新していない"

    def count(i):
        tu = u["t"][i]; got = {"5": [], "0": [], "T": []}
        for p in YEN:
            x = bk.S[p]
            for key, lo, hi in (("5", tu - 5, tu), ("0", tu, tu), ("T", tu - 5, T - 1)):
                a, b = np.searchsorted(x["t"], [lo, hi + 1])
                rs = [new_ext(x, q, sg) for q in range(a, b)]
                if not rs or None in rs: return None, f"{p}に足が無い"
                if any(rs): got[key].append(p)
        return got, ""

    i, e = find(60)
    if i is None: why.append("H2:" + e)
    else:
        got, e = count(i)
        if got is None: why.append("H2:" + e)
        else:
            o.update({"H2": len(got["5"]), "H2_同じ分": len(got["0"]), "H2_入る時まで": len(got["T"]), "H2_付いてきた組": "・".join(got["5"]) or "なし",
                      "H2_ドル円の更新から分": int(T - 1 - u["t"][i])})
    i, e = find(180)
    if i is not None:
        got, e = count(i)
        if got is not None: o.update({"H2_ドル円180分内": len(got["5"]), "H2_ドル円180分内_更新から分": int(T - 1 - u["t"][i])})


def h3(bk, T, o, why):
    for c in ("H3", "H3_差pips", "H3_ふだんpips", "H3_前後15分", "H3_直前5分の差"): o[c] = UNK
    x = bk.S["USDJPY"]; k = bk.last("USDJPY", T); bd = bk.base_days(T)
    if k is None: why.append("H3:ドル円の今の足が無い"); return
    now = 100 * (x["a"][k] - x["c"][k]); o["H3_差pips"] = round(float(now), 2)
    if bd is None: why.append("H3:直前20日が足りない"); return
    mod = x["t"][k] % 1440; same = []; wide = []
    for d in bd:
        m = d * 1440 + mod
        i = int(np.searchsorted(x["t"], m))
        if i < len(x["t"]) and x["t"][i] == m: same.append(100 * (x["a"][i] - x["c"][i]))
        a, b = np.searchsorted(x["t"], [m - 15, m + 16]); wide += list(100 * (x["a"][a:b] - x["c"][a:b]))
    if len(same) < 15: why.append("H3:同じ時刻の足が20日のうち15日に足りない"); return
    med = float(np.median(same)); o["H3_ふだんpips"] = round(med, 2)
    if not med > 1e-9: why.append("H3:ふだんの差が0"); return
    o["H3"] = round(float(now) / med, 3)
    if np.median(wide) > 1e-9:
        o["H3_前後15分"] = round(float(now / np.median(wide)), 3)
        o["H3_直前5分の差"] = round(float(np.median(100 * (x["a"][k - 4:k + 1] - x["c"][k - 4:k + 1])) / np.median(wide)), 3)


def updates(t, c, sg, s, k):
    """足 s の終値を起点に、s+1..k で入る向きの端を終値で更新した時刻。"""
    v = sg * c[s:k + 1]
    before = np.maximum.accumulate(v)[:-1]
    return t[s + 1:k + 1][v[1:] > before + 1e-9]


def ratio_h4(times):
    if len(times) < 3: return None
    g = np.diff(times)
    return float(g[-1] / np.median(g[:-1]))


def h4(bk, T, sg, kind, start_t, o, why):
    """kind='C': start_t は C の5分足の終わり。'抜け': start_t は抜けの5分足の終わり。"""
    x = bk.S["USDJPY"]; t, c = x["t"], x["c"]; k = bk.last("USDJPY", T)
    for col in ("H4", "H4_起点込み", "H4_C足の始まりから", "H4_直前60分", "H4_更新の回数", "H4_最後の間隔分", "H4_前の間隔のまん中分", "H4_今の間の比", "H4_起点の時刻"): o[col] = UNK
    o["H4_起点の種類"] = kind
    late = start_t > T          # 表の抜けの時刻が入る時刻より後(BL の2行)。後の足は使わない
    if k is None: why.append("H4:ドル円の今の足が無い"); return
    a60 = int(np.searchsorted(t, T - 60, "left")); r = ratio_h4(updates(t, c, sg, a60, k)) if k - a60 >= 48 else None
    if r is not None: o["H4_直前60分"] = round(r, 3)
    if late: why.append("H4:表の抜けの時刻が入る時刻より後"); return
    a, b = np.searchsorted(t, [start_t - 5, start_t])
    b = min(b, k + 1)
    if b <= a: why.append(f"H4:{kind}の5分足の中の1分足が無い"); return
    if kind == "C":
        s = int(a + (np.argmin(x["l"][a:b]) if sg > 0 else np.argmax(x["h"][a:b])))      # 返した端の分
        s0 = int(a)
    else:
        s = s0 = int(b - 1)                                                               # 抜けた時刻に閉じた分
    o["H4_起点の時刻"] = STAMP(t[s])
    if t[k] - t[s] > (k - s) + 10: why.append("H4:起点から入る時刻までに10分を超える穴"); return
    r0 = ratio_h4(updates(t, c, sg, s0, k))
    if r0 is not None: o["H4_C足の始まりから"] = round(r0, 3)
    up = updates(t, c, sg, s, k); o["H4_更新の回数"] = len(up)
    r1 = ratio_h4(np.r_[t[s], up])
    if r1 is not None: o["H4_起点込み"] = round(r1, 3)
    if len(up) >= 2:
        g = np.diff(up); o["H4_今の間の比"] = round(float((T - 1 - up[-1]) / np.median(g)), 3); o["H4_最後の間隔分"] = int(g[-1])
    r = ratio_h4(up)
    if r is None: why.append(f"H4:{kind}からの端の更新が3回に足りない"); return
    o["H4"] = round(r, 3); o["H4_前の間隔のまん中分"] = float(np.median(np.diff(up)[:-1]))


def h56(bk, T, sg, o, why):
    x = bk.S["USDJPY"]
    for L in (30, 15, 60):
        tag = "" if L == 30 else f"_{L}分"
        o["H5" + tag] = o["H6" + tag] = o[f"H6{tag}_前"] = UNK      # H6=進む足1本の大きさ÷戻す足1本の大きさ。_前=実体の割合(H5と同じ中身だった)
        if L == 30: o["H6_本数"] = UNK
        s = bk.span("USDJPY", T, L)
        if s is None:
            if L == 30: why += [f"H5:直前{L}分の足が足りない", f"H6:直前{L}分の足が足りない"]
            continue
        j, k = s; c = x["c"][j:k + 1]; path = float(np.abs(np.diff(c)).sum())
        if path > 1e-9: o["H5" + tag] = round(float(sg * (c[-1] - c[0]) / path), 3)
        elif L == 30: why.append("H5:動きが0")
        body = sg * (x["c"][j + 1:k + 1] - x["o"][j + 1:k + 1]); tot = float(np.abs(body).sum())
        if tot > 1e-9: o[f"H6{tag}_前"] = round(float(body[body > 0].sum()) / tot, 3)
        up, dn = body[body > 1e-9], -body[body < -1e-9]
        if len(up) and len(dn): o["H6" + tag] = round(float(up.mean() / dn.mean()), 3)
        elif L == 30: why.append("H6:進む足か戻す足が1本も無い")
        if L == 30 and len(up) + len(dn): o["H6_本数"] = round(len(up) / (len(up) + len(dn)), 3)


def atr5(x, T, n=14):
    """T までに閉じた5分足(1分足から作る)の、直前14本の値幅(TR)の平均。"""
    a, b = np.searchsorted(x["t"], [T - 600, (T // 5) * 5])
    if b - a < n * 5: return None
    g = x["t"][a:b] // 5; st = np.r_[0, np.flatnonzero(np.diff(g)) + 1]
    if len(st) < n + 1: return None
    H = np.maximum.reduceat(x["h"][a:b], st); L = np.minimum.reduceat(x["l"][a:b], st); C = x["c"][a:b][np.r_[st[1:], b - a] - 1]
    tr = np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])
    return float(tr[-n:].mean())


def bricks(c, step):
    level = c[0]; out = []
    for v in c[1:]:
        while v - level >= step - 1e-9: level += step; out.append(1)
        while level - v >= step - 1e-9: level -= step; out.append(-1)
    return out


def h7(bk, T, sg, o, why):
    for c in ("H7", "H7_並び", "H7_刻みpips", "H7_12個中", "H7_48時間から"): o[c] = UNK
    x = bk.S["USDJPY"]; k = bk.last("USDJPY", T); a = atr5(x, T) if k is not None else None
    if a is None or not a > 0: why.append("H7:5分足ATRが作れない"); return
    step = a / 2; o["H7_刻みpips"] = round(100 * step, 2)
    for hours in (24, 48):
        i = int(np.searchsorted(x["t"], T - hours * 60))
        b = [sg * v for v in bricks(x["c"][i:k + 1], step)]
        if len(b) < 6:
            if hours == 24: why.append("H7:直前24時間の刻みが6つに足りない")
            continue
        if hours == 48: o["H7_48時間から"] = sum(v > 0 for v in b[-6:]); continue
        o["H7"] = sum(v > 0 for v in b[-6:]); o["H7_並び"] = "".join("順" if v > 0 else "逆" for v in b[-6:])
        if len(b) >= 12: o["H7_12個中"] = sum(v > 0 for v in b[-12:])


def h8(bk, T, sg, E, stop, target, o, why):
    for c in ("H8", "H8_利確側の分", "H8_損切り側の分", "H8_利確側の割合", "H8_足の数", "H8_直前1440本"): o[c] = UNK
    x = bk.S["USDJPY"]; k = bk.last("USDJPY", T)
    if k is None: why.append("H8:ドル円の今の足が無い"); return
    G = sg * (target - E); R = sg * (E - stop)
    assert G > 0 and R > 0
    def one(c):
        d = np.round(sg * (c - E), 6)
        return int(((d > 0) & (d <= round(G, 6))).sum()), int(((d < 0) & (d >= -round(R, 6))).sum())
    if k >= 1439:
        nt, ns = one(x["c"][k - 1439:k + 1])
        if ns: o["H8_直前1440本"] = round((nt / G) / (ns / R), 3)
    i = int(np.searchsorted(x["t"], T - 1440)); n = k + 1 - i; o["H8_足の数"] = n
    if n < 600: why.append("H8:直前24時間の足が600本に足りない(週明けや穴)"); return
    nt, ns = one(x["c"][i:k + 1]); o["H8_利確側の分"] = nt; o["H8_損切り側の分"] = ns
    dt, ds = nt / (100 * G), ns / (100 * R)
    if nt + ns: o["H8_利確側の割合"] = round(dt / (dt + ds), 3)
    if not ns: why.append("H8:損切り側に1分もいない(比が作れない)"); return
    o["H8"] = round(dt / ds, 3)


def h9(bk, T, o, why):
    o["H9"] = o["H9_平均"] = UNK
    x = bk.S["USDJPY"]; k = bk.last("USDJPY", T)
    if k is None: why.append("H9:ドル円の今の足が無い"); return
    i = int(np.searchsorted(x["t"], T - 15)); j = int(np.searchsorted(x["t"], T - 240))
    if k + 1 - i < 12 or k + 1 - j < 192: why.append("H9:直前15分か4時間の足が足りない"); return
    w = x["h"][j:k + 1] - x["l"][j:k + 1]; s = w[i - j:]
    if np.median(w) > 1e-9:
        o["H9"] = round(float(np.median(s) / np.median(w)), 3); o["H9_平均"] = round(float(s.mean() / w.mean()), 3)
    else: why.append("H9:4時間の幅が0")


# ---- 直し1(HINT_PLAN.md。絵を見た後、勝ち負けを開く前)。H1 H2 H3 H4 H8 の新しい主の列。前の列は _前 ----
CCY = (("JPY", "USDJPY", -1), ("EUR", "EURUSD", 1), ("GBP", "GBPUSD", 1), ("AUD", "AUDUSD", 1))     # 値はドルで測った各通貨(対数)


def parts(bk, T, L):
    """-> (ドルの分, 円の分, ドル円の動き)。対数の差。通貨の強さ = その通貨の動き − 5通貨の平均。理由の時は (None, 理由)。"""
    d = {"USD": 0.0}
    for ccy, p, sign in CCY:
        w = bk.span(p, T, L)
        if w is None: return None, f"{p}の直前{L}分の足が足りない"
        c = bk.S[p]["c"]; d[ccy] = sign * float(np.log(c[w[1]] / c[w[0]]))
    mean = sum(d.values()) / 5
    usd, yen, move = d["USD"] - mean, -(d["JPY"] - mean), -d["JPY"]      # 円の分は + が円安(ドル円を上げる)
    assert abs(usd + yen - move) < 1e-9
    return (usd, yen, move), ""


def n1(bk, T, sg, E, o, why):
    k = sg * E * 100          # 対数の差 → およその pips(入る値段を掛ける)。向きは入る向きが +
    for L in (15, 5, 30, 60):
        v, e = parts(bk, T, L)
        cols = [f"H1_ドルの分_{L}分", f"H1_円の分_{L}分", f"H1_ドル円の動き_{L}分", f"H1_円の分の割合_{L}分"]
        kind_col = "H1" if L == 15 else f"H1_分け_{L}分"
        if v is None:
            for c in cols + [kind_col]: o[c] = UNK
            if L == 15: why.append("H1:" + e); o["H1_内訳"] = UNK
            continue
        usd, yen, move = v
        a, b = sg * usd > 1e-12, sg * yen > 1e-12
        kind = "両方" if a and b else "ドルだけ" if a else "円だけ" if b else "どちらも逆"
        o[kind_col] = kind
        if L == 15: o["H1_内訳"] = kind
        o[cols[0]], o[cols[1]], o[cols[2]] = (round(k * x, 4) for x in v)
        o[cols[3]] = round(yen / move, 3) if abs(move) > 1e-7 else UNK


def b_point(bk, T, sg, start, end):
    """[start, end) の1分足の中で、入る向きに一番先のひげの足の番号。"""
    x = bk.S["USDJPY"]; a, b = np.searchsorted(x["t"], [start, min(end, T)])
    if b <= a: return None
    return int(a + (np.argmax(x["h"][a:b]) if sg > 0 else np.argmin(x["l"][a:b])))


def n2(bk, T, sg, b_from, b_to, o, why):
    for c in ("H2", "H2_付いてきた組", "H2_Bの時刻", "H2_Bから入る時刻まで分", "H2_Bの後を切った"): o[c] = UNK
    i = b_point(bk, T, sg, b_from, b_to)
    if i is None: why.append("H2:B の足が無い"); return
    tb = int(bk.S["USDJPY"]["t"][i]); assert tb < T
    o["H2_Bの時刻"] = STAMP(tb); o["H2_Bから入る時刻まで分"] = T - 1 - tb; o["H2_Bの後を切った"] = "○" if tb + 15 > T - 1 else "×"
    got = []
    for p in YEN:
        x = bk.S[p]; a, b = np.searchsorted(x["t"], [tb - 15, min(tb + 15, T - 1) + 1])
        rs = [new_ext(x, q, sg) for q in range(a, b)]
        need = min(tb + 15, T - 1) - (tb - 15) + 1
        if len(rs) < 0.8 * need or None in rs: why.append(f"H2:{p}の足が足りない"); return
        if any(rs): got.append(p)
    o["H2"] = len(got); o["H2_付いてきた組"] = "・".join(got) or "なし"


def mean_spread(x, end):
    """[end-15, end) の1分足の(売値−買値)の平均 pips。12本に足りなければ None。"""
    a, b = np.searchsorted(x["t"], [end - 15, end])
    return float(np.mean(100 * (x["a"][a:b] - x["c"][a:b]))) if b - a >= 12 else None


def n3(bk, T, o, why):
    for c in ("H3", "H3_差pips", "H3_ふだんpips"): o[c] = UNK
    x = bk.S["USDJPY"]; now = mean_spread(x, T) if bk.last("USDJPY", T) is not None else None
    if now is None: why.append("H3:直前15分の足が足りない"); return
    o["H3_差pips"] = round(now, 3)
    bd = bk.base_days(T)
    if bd is None: why.append("H3:直前20日が足りない"); return
    v = [mean_spread(x, d * 1440 + T % 1440) for d in bd]; v = [q for q in v if q is not None]
    if len(v) < 15: why.append("H3:同じ15分の足が20日のうち15日に足りない"); return
    med = float(np.median(v)); o["H3_ふだんpips"] = round(med, 3)
    if not med > 1e-9: why.append("H3:ふだんの差が0"); return
    o["H3"] = round(now / med, 3)


def n4(bk, T, sg, start, o, why):
    """start = C の5分足の終わり(三角は抜けの足の終わり)。一番長い足踏み ÷ start から入る時刻までの時間。"""
    for c in ("H4", "H4_一番長い足踏み分", "H4_起点から分", "H4_今の足踏み分", "H4_更新の回数", "H4_起点の時刻"): o[c] = UNK
    if start > T: why.append("H4:表の抜けの時刻が入る時刻より後"); return
    o["H4_起点の時刻"] = STAMP(start); o["H4_起点から分"] = T - start
    if T - start < 3: why.append("H4:起点から入るまでが3分未満"); return
    x = bk.S["USDJPY"]; t = x["t"]; k = bk.last("USDJPY", T); s = int(np.searchsorted(t, start - 1, "right")) - 1      # 起点の時刻に閉じた足
    if k is None or s < 0 or start - 1 - t[s] > 3: why.append("H4:ドル円の足が無い"); return
    if (T - start) - (k - s) > 10: why.append("H4:起点から入る時刻までに10分を超える穴"); return
    up = updates(t, x["c"], sg, s, k) + 1          # 更新した足が閉じた時刻
    g = np.diff(np.r_[start, up, T])
    o["H4"] = round(float(g.max()) / (T - start), 3); o["H4_一番長い足踏み分"] = int(g.max()); o["H4_今の足踏み分"] = int(g[-1]); o["H4_更新の回数"] = len(up)


def n8(bk, T, sg, E, stop, target, o, why):
    for c in ("H8", "H8_利確側の分", "H8_損切り側の分", "H8_利確側の割合", "H8_並びの長さ日"): o[c] = UNK
    x = bk.S["USDJPY"]; k = bk.last("USDJPY", T)
    if k is None or k < 1439: why.append("H8:直前1440本が無い"); return
    days = (x["t"][k] - x["t"][k - 1439]) / 1440; o["H8_並びの長さ日"] = round(float(days), 2)
    if days > 5: why.append("H8:1440本が5日を超えてまたぐ(データの穴)"); return
    G = sg * (target - E); R = sg * (E - stop)
    d = np.round(sg * (x["c"][k - 1439:k + 1] - E), 6)
    nt = int(((d > 0) & (d <= round(G, 6))).sum()); ns = int(((d < 0) & (d >= -round(R, 6))).sum())
    o["H8_利確側の分"] = nt; o["H8_損切り側の分"] = ns
    dt, ds = nt / (100 * G), ns / (100 * R)
    if nt + ns: o["H8_利確側の割合"] = round(dt / (dt + ds), 3)
    if not ns: why.append("H8:損切り側に1分もいない(比が作れない)"); return
    o["H8"] = round(dt / ds, 3)


def one(bk, r):
    T = MINS(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
    o = {k: r[k] for k in ("id", "形", "向き", "組_合わせ", "入る時刻_utc")}
    E, stop, target = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
    # 前の形(_前)
    old = {}; why_old = []
    h1(bk, T, sg, old, why_old); h2(bk, T, sg, old, why_old); h3(bk, T, old, why_old)
    assert r["形"] == "c_cf" or MINS(r["start_t"]) <= T, (r["id"], r["start_t"])
    h4(bk, T, sg, r["start_kind"], MINS(r["start_t"]), old, why_old); h8(bk, T, sg, E, stop, target, old, why_old)
    old.pop("H8_直前1440本")
    # 今の形
    why = []
    n1(bk, T, sg, E, o, why)
    if r["形"] == "e2": b_from, b_to = MINS(r["b_t"]) - 5, MINS(r["b_t"])          # B の5分足の中
    else: b_from, b_to = MINS(r["start_t"]) - int(r["tf_min"]), T                   # 抜けの足の始まり〜入る時刻
    assert r["形"] != "e2" or b_to <= T, r["id"]
    n2(bk, T, sg, b_from, b_to, o, why); n3(bk, T, o, why)
    o["H4_起点の種類"] = r["start_kind"]
    n4(bk, T, sg, MINS(r["start_t"]), o, why); n8(bk, T, sg, E, stop, target, o, why)
    both = []
    h56(bk, T, sg, o, both); h7(bk, T, sg, o, both); h9(bk, T, o, both); why += both; why_old += both
    o.update({k + "_前": v for k, v in old.items()})
    bd = bk.base_days(T)
    o["20日に2022-02-11より前が入る"] = UNK if bd is None else ("○" if bd[0] * 1440 < HOLE_END else "×")
    o["分からない理由"] = " / ".join(why); o["分からない理由_前"] = " / ".join(why_old)
    return o


def rows():
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    M = rd("step_dw6_main.csv.gz")
    P = rd("step_co_points.csv.gz"); C = P[P.src == "行"].set_index("id").C_t
    B = rd("step_bl_tri.csv.gz").set_index("id").c_break_t
    e2 = M["形"] == "e2"
    M["start_kind"] = np.where(e2, "C", "抜け")
    M["start_t"] = [C[i] if f == "e2" else B[i.replace("_cf", "")] for i, f in zip(M.id, M["形"])]
    assert (M.start_t != "").all()
    bt = P[P.src == "行"].set_index("id").B_t
    M["b_t"] = [bt[i] if f == "e2" else "" for i, f in zip(M.id, M["形"])]
    tf = rd("step_bl_tri.csv.gz").set_index("id").tf
    M["tf_min"] = [0 if f == "e2" else {"M5": 5, "M15": 15, "H1": 60}[tf[i.replace("_cf", "")]] for i, f in zip(M.id, M["形"])]
    return M


ORDER = ["id", "形", "向き", "組_合わせ", "入る時刻_utc", "H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9"]


def build(budget):
    t0 = time.time(); M = rows(); p = WORK / "ways.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}
    bk = Book(load_raw())
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > budget: break
        done[r["id"]] = one(bk, r)
    p.write_bytes(pickle.dumps(done)); print("作った", len(done), "/", len(M), f"{time.time() - t0:.0f}秒")
    if len(done) == len(M):
        X = pd.DataFrame([done[i] for i in M.id])
        X = X[ORDER + [c for c in X.columns if c not in ORDER]]
        X.to_csv(OUT, index=False, compression="gzip"); print("書いた", OUT.name, X.shape)


def cut(n):
    """入る時刻から後の足を全部消して、n 行を作り直す。"""
    M = rows().set_index("id", drop=False); X = pd.read_csv(OUT, dtype=str, keep_default_na=False).set_index("id")
    p = WORK / "cut.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    rs = np.random.RandomState(3101); pick = list(rs.choice(X.index.values, n, replace=False))
    raw = load_raw(); t0 = time.time()
    for i in pick:
        if i in done: continue
        if time.time() - t0 > 35: break
        T = MINS(M.at[i, "入る時刻_utc"]); few = cut_raw(raw, T)
        assert all(v["t"].max() < T for v in few.values())
        o = one(Book(few), M.loc[i].to_dict())
        a = pd.DataFrame([o]).to_csv(index=False); b = pd.read_csv(__import__("io").StringIO(a), dtype=str, keep_default_na=False).iloc[0]
        done[i] = [c for c in X.columns if b[c] != X.at[i, c] and not same_num(b[c], X.at[i, c])]
    p.write_bytes(pickle.dumps(done))
    print("後の足を消して作り直し", len(done), "/", n, "行、違う行", sum(bool(v) for v in done.values()), {k: v for k, v in done.items() if v})


def same_num(a, b):
    try: return float(a) == float(b)
    except ValueError: return False


if __name__ == "__main__":
    if sys.argv[1] == "build": build(float(sys.argv[2]) if len(sys.argv) > 2 else 40)
    else: cut(int(sys.argv[2]))
