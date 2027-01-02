"""入る所を探す。(a)レジサポ転換の第2波 (b)グランビル買い3 (c)バンドウォーク+ダウ。
売りは値段の符号を反対にして同じ決まりを当てる。どの値も判断の足まで。勝ち負けも、利確・損切りに届いたかも計算しない。"""
import numpy as np
import pandas as pd

K = 5  # 山と谷は左右5本(所有者 M166)

# 数字はここだけ。根拠は ../ASSUMPTIONS.csv
P = dict(
    min_touch=2,     # (a) 線に必要な、止められた山の数
    level_tol=0.5,   # (a) 同じ高さとみなす幅(ATR)
    lookback=100,    # (a) 線の山を探す本数
    brk=0.3,         # 終値で抜けた/割れたとみなす幅(ATR)
    zone=0.3,        # 線・移動平均に「来た」とみなす幅(ATR)
    depart=0.5,      # (a) 1回目の接触の後、線から離れた高さ(ATR)
    wait=48,         # (a) 抜けてから入るまでの上限(本)
    bounce=3,        # 接触の足から反発の足までの上限(本)
    confirm="slides",  # slides(大陽線・ピンバー・包み足) / big(大陽線だけ) / prevhigh(前の足の高値を終値で超える)
    big=1.0,         # 大陽線の実体(ATR)
    touch_no=2,      # (a) 何回目の接触で入るか(スライド9の絵は2回目)
    ema=25,          # (b) スライド18
    slope=5,         # (b)(c) 線が上向きかを何本前と比べるか
    above=5,         # (b) 上から来た: 接触の前に、線より上にいた本数
    bb_n=20, bb_k=1.0, walk=5,  # (c)
    buf=0.1,         # 損切りを根拠の外へ出す幅(ATR)
    rr=2.0,          # スライド8・19
    target="higher",  # higher(上位足の、まだ終値で抜かれていない山) / entry(入る足の山) / all(上位足の直近の山と谷の全部)
    all_n=100,       # target=all の時に山と谷を探す上位足の本数
    clean=0,         # (a) 線の最初の山より前も、この本数は終値が線の上に無いこと(0 = 見ない)
    stop_b="pullback",  # (b) pullback(今の押しの安値) / dow(確定した押し安値)
)


def pivot_flags(h, l, k=K):
    n = len(h)
    hi, lo = np.ones(n, bool), np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return hi, lo


def low_first(d, m1):
    """山でも谷でもある足のうち、1分足で安値が先に付いた足。"""
    hi, lo = pivot_flags(d.h.values, d.l.values)
    t1 = m1.t.values
    out = set()
    for j in np.nonzero(hi & lo)[0]:
        a, b = np.searchsorted(t1, [d.t.values[j], d.end.values[j]])
        if b <= a:
            continue
        g = m1.iloc[a:b]
        ih, il = int(np.argmax(g.h.values)), int(np.argmin(g.l.values))
        if il < ih or (il == ih and g.c.values[il] >= g.o.values[il]):
            out.add(int(j))
    return out


def dow_states(d, m1):
    """向き: 押し安値(戻り高値)を終値で割るまで同じ(M166)。small_wave/code/structure.py push_states と同じ決まり。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l)
    lf = low_first(d, m1)
    seq, st, ext = [], 0, -1
    out = np.zeros(len(d), int)
    for i in range(len(d)):
        j = i - K
        if j >= 0:
            todo = [("H", hi, h), ("L", lo, l)]
            if j in lf:
                todo.reverse()
            for kind, flag, price in todo:
                if not flag[j]:
                    continue
                if seq and seq[-1][0] == kind:
                    if (price[j] > seq[-1][2]) if kind == "H" else (price[j] < seq[-1][2]):
                        seq[-1] = (kind, j, price[j])
                else:
                    seq.append((kind, j, price[j]))
        if st == 0:
            ph = next((x for x in reversed(seq) if x[0] == "H"), None)
            pl = next((x for x in reversed(seq) if x[0] == "L"), None)
            if ph and c[i] > ph[2]:
                st, ext = 1, i
            elif pl and c[i] < pl[2]:
                st, ext = -1, i
        elif st == 1:
            if h[i] > h[ext]:
                ext = i
            p = next((x for x in reversed(seq) if x[0] == "L" and x[1] < ext), None)
            if p is not None and c[i] < p[2]:
                st, ext = -1, ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((x for x in reversed(seq) if x[0] == "H" and x[1] < ext), None)
            if p is not None and c[i] > p[2]:
                st, ext = 1, ext + int(np.argmax(h[ext:i + 1]))
        out[i] = st
    return out


class Arr:
    """買いの向きにそろえた配列。s=-1 は上下を逆。"""

    def __init__(self, d, s):
        self.s = s
        self.o, self.c, self.a = s * d.o.values, s * d.c.values, d.atr.values
        self.h = d.h.values if s > 0 else -d.l.values
        self.l = d.l.values if s > 0 else -d.h.values
        self.t, self.end = d.t.values, d.end.values
        self.hi, self.lo = pivot_flags(self.h, self.l)


def live_highs(A, times):
    """判断の時刻ごとに、確定していて、その後その足の終値が上に抜けていない山(値段と足の番号)の一覧を返す関数。
    times は小さい順。"""
    state = dict(j=0, live=[])

    def at(when):
        n = int(np.searchsorted(A.end, when, side="right"))
        while state["j"] < n:
            j = state["j"]
            c = A.c[j]
            live = [x for x in state["live"] if not c > x[0]]
            p = j - K
            if p >= 0 and A.hi[p] and not (A.c[p + 1:j + 1] > A.h[p]).any():
                live.append((A.h[p], p))
            state["live"] = live
            state["j"] += 1
        return state["live"]

    return at


def all_levels(A, n_back):
    """抜かれた後の線(役割が入れ替わった線)も含めた、直近の山と谷の一覧を返す関数。"""
    hs, ls = np.nonzero(A.hi)[0], np.nonzero(A.lo)[0]

    def at(when):
        last = int(np.searchsorted(A.end, when, side="right")) - 1
        out = []
        for idx, price in ((hs, A.h), (ls, A.l)):
            a, b = np.searchsorted(idx, [last - n_back, last - K], side="left")[0], np.searchsorted(idx, last - K, side="right")
            out += [(price[j], int(j)) for j in idx[a:b]]
        return out

    return at


def confirm_kind(A, t, p):
    o, h, l, c = A.o[t], A.h[t], A.l[t], A.c[t]
    if p["confirm"] == "prevhigh":
        return "前の高値超え" if c > o and c > A.h[t - 1] else ""
    body = c - o
    if not body > 0:
        return ""
    up, dn = h - c, o - l
    if body >= p["big"] * A.a[t - 1] and up <= body:
        return "大陽線"
    if p["confirm"] == "big":
        return ""
    if dn >= 2 * body and up <= body:
        return "ピンバー"
    if A.c[t - 1] < A.o[t - 1] and c >= A.o[t - 1] and o <= A.c[t - 1]:
        return "包み足"
    return ""


def find_a(A, p):
    """スライド9: 抜ける → 線まで戻る → 反発。絵のとおり2回目の接触で入る。"""
    n = len(A.c)
    swings, active, setups = [], [], []
    out = []
    for i in range(K, n):
        a = A.a[i]
        j = i - K
        if A.hi[j]:
            swings.append(j)
            active.append(j)
        if not np.isfinite(a):
            continue
        # 1. 進行中の場面
        keep = []
        for u in setups:
            L, b = u["L"], u["b"]
            if A.c[i] < L - p["brk"] * a or i - b > p["wait"]:
                continue
            if i == b + 1:
                if A.c[i] > A.c[b]:  # K28 次の足も同じ向き
                    keep.append(u)
                continue
            in_zone = A.l[i] <= L + p["zone"] * a
            if in_zone:
                if u["n"] == 0:
                    u["n"], u["t1"] = 1, i
                elif u["left"]:
                    u["n"], u["t2"], u["left"] = u["n"] + 1, i, False
                u["last"] = i
            elif u["n"] and A.h[i] >= L + p["depart"] * a:
                u["left"] = True
            if u["n"] >= p["touch_no"] and i - u["last"] <= p["bounce"] and A.c[i] > L:
                kind = confirm_kind(A, i, p)
                if kind:
                    low = b + 1 + int(np.argmin(A.l[b + 1:i + 1]))
                    stop = min(A.l[low], L - p["brk"] * a) - p["buf"] * a
                    out.append(dict(i=i, stop=stop, low=low, level=L, brk=b, touch1=u["t1"],
                                    touch2=u.get("t2", -1), first=u["first"], touches=u["touches"], kind=kind))
                    continue
            keep.append(u)
        setups = keep
        # 2. 新しい抜け
        broken = [q for q in active if A.c[i] > A.h[q] + p["brk"] * a]
        active = [q for q in active if not A.c[i] > A.h[q] + p["brk"] * a and i - q <= p["lookback"]]
        best = None
        for q in broken:
            L = A.h[q]
            if i - q > p["lookback"] or not A.c[i - 1] <= L + p["brk"] * a:
                continue  # この足で線を越えていない
            tch = []
            for x in reversed(swings):
                if i - x > p["lookback"]:
                    break
                if L - p["level_tol"] * a <= A.h[x] <= L:
                    tch.append(x)
            if len(tch) < p["min_touch"] or (A.c[max(0, min(tch) - p["clean"]):i] > L + p["brk"] * a).any():
                continue  # 山の数が足りない、または線はもう抜けていた
            if best is None or L > best["L"]:
                best = dict(L=L, b=i, n=0, left=False, last=-99, first=min(tch), touches=len(tch), t1=-1)
        if best:
            setups.append(best)
    return out


def ema(c, n):
    return pd.Series(c).ewm(span=n, adjust=False).mean().values


def find_b(A, p):
    """スライド12: 上向きの移動平均線に上から近づき、反発した所。"""
    n = len(A.c)
    e = ema(A.c, p["ema"])
    out = []
    run, start, u = 0, -1, None
    for i in range(max(p["ema"] * 4, p["slope"] + 1), n):
        a = A.a[i]
        if not np.isfinite(a):
            continue
        above = A.l[i] > e[i] + p["zone"] * a
        if u is not None:
            if A.c[i] < e[i] - p["brk"] * a or i - u["touch"] > p["bounce"]:
                u = None
        if u is None and not above and run >= p["above"] and e[i] > e[i - p["slope"]] and A.c[i] >= e[i] - p["brk"] * a:
            u = dict(touch=i, run=start)
        if u is not None and A.c[i] > e[i]:
            kind = confirm_kind(A, i, p)
            if kind:
                top = u["run"] + int(np.argmax(A.h[u["run"]:i + 1]))
                low = top + int(np.argmin(A.l[top:i + 1]))
                out.append(dict(i=i, stop=A.l[low] - p["buf"] * a, low=low, level=e[i], touch1=u["touch"], first=u["run"], kind=kind))
                u = None
        if above:
            if run == 0:
                start = i
            run += 1
        else:
            run = 0
    if p["stop_b"] == "dow":
        out = dow_stop(A, out, p)
    return out


def dow_stop(A, rows, p):
    """損切りを、確定している直近の谷(押し安値)の外にする。その後に触れていたら使わない。"""
    lows = np.nonzero(A.lo)[0]
    res = []
    for r in rows:
        i = r["i"]
        m = int(np.searchsorted(lows, i - K, side="right"))
        if not m:
            continue
        q = int(lows[m - 1])
        stop = A.l[q] - p["buf"] * A.a[i]
        if A.l[q + 1:i + 1].min() <= stop or A.c[i] <= stop:
            continue
        res.append(dict(r, stop=stop, low=q))
    return res


def find_c(A, p, dow):
    """スライド13: バンドウォーク + ダウ理論のトレンド。"""
    s = pd.Series(A.c)
    mid = s.rolling(p["bb_n"]).mean().values
    sd = s.rolling(p["bb_n"]).std(ddof=0).values
    ride = A.c >= mid + p["bb_k"] * sd
    out = []
    count, fired = 0, False
    for i in range(p["bb_n"] + p["slope"], len(A.c)):
        if A.c[i] < mid[i]:
            fired = False
        count = count + 1 if ride[i] else 0
        if not fired and count >= p["walk"] and mid[i] > mid[i - p["slope"]] and dow[i] * A.s == 1 and np.isfinite(A.a[i]):
            fired = True  # 1回の歩きで1回
            out.append(dict(i=i, level=mid[i] + p["bb_k"] * sd[i], first=i - count + 1, kind="バンドウォーク"))
    return dow_stop(A, out, p)


class Ladder:
    """上位足と入る足の組。向きの計算は1回だけ。"""

    def __init__(self, bars, higher, entry):
        self.higher, self.entry = higher, entry
        self.H, self.E = bars[higher], bars[entry]
        self.hdir = dow_states(self.H, bars["M1"])
        self.edir = dow_states(self.E, bars["M1"])
        n = np.searchsorted(self.H.end.values, self.E.end.values, side="right")
        self.hdir_at = np.where(n > 0, self.hdir[np.maximum(n - 1, 0)], 0)
        self.arr = {(tf, s): Arr(d, s) for s in (1, -1) for tf, d in (("H", self.H), ("E", self.E))}

    def run(self, type_, p):
        """(入る行の表, 段ごとの数)。"""
        rows, funnel = [], dict(found=0, higher_ok=0, target_found=0, rr_ok=0)
        for s in (1, -1):
            A = self.arr["E", s]
            found = find_a(A, p) if type_ == "a" else find_b(A, p) if type_ == "b" else find_c(A, p, self.edir)
            funnel["found"] += len({r["i"] for r in found})
            T = A if p["target"] == "entry" else self.arr["H", s]
            highs = all_levels(T, p["all_n"]) if p["target"] == "all" else live_highs(T, A.end)
            e = ema(A.c, p["ema"])
            seen = set()
            H = self.arr["H", s]
            hlows = np.nonzero(H.lo)[0]
            for r in sorted(found, key=lambda r: (r["i"], -r.get("level", 0))):
                i = r["i"]
                if i in seen or self.hdir_at[i] != s:
                    continue
                seen.add(i)
                funnel["higher_ok"] += 1
                price = A.c[i]
                above = [x for x in highs(A.end[i]) if x[0] > price]
                if not above:
                    continue
                funnel["target_found"] += 1
                tgt, q = min(above)
                risk = price - r["stop"]
                if not risk > 0 or (tgt - price) / risk < p["rr"]:
                    continue
                funnel["rr_ok"] += 1
                first = int(r["first"])
                nh = int(np.searchsorted(H.end, A.end[i], side="right"))  # 閉じた上位足の本数
                m = int(np.searchsorted(hlows, nh - 1 - K, side="right"))
                hlow = str(pd.Timestamp(H.t[hlows[m - 1]])) if m else ""
                row = dict(type=type_, side="買い" if s > 0 else "売り", decision_time=str(pd.Timestamp(A.end[i])),
                           bar_start=str(pd.Timestamp(A.t[i])), price=round(s * price, 5), stop=round(s * r["stop"], 5),
                           target=round(s * tgt, 5), rr=round((tgt - price) / risk, 2), target_bar=str(pd.Timestamp(T.t[q])),
                           line=round(s * r["level"], 5), signal=r["kind"],
                           pullback_low_time=str(pd.Timestamp(A.t[r["low"]])), higher_pullback_low_time=hlow,
                           entry_tf_dow_agrees=int(self.edir[i] == s),
                           ema25_supports=int(e[i] > e[i - p["slope"]]),
                           _s=s, _i=i, _low=int(r["low"]), _first=first, _brk=int(r.get("brk", -1)),
                           _touch1=int(r.get("touch1", -1)), _touch2=int(r.get("touch2", -1)), _q=int(q),
                           touches=r.get("touches", ""))
                rows.append(row)
        rows.sort(key=lambda r: (r["decision_time"], r["side"]))
        return rows, funnel


def opportunities(rows):
    return len({(r["side"], r["pullback_low_time"]) for r in rows})
