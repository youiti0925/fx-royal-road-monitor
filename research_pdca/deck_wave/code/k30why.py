"""K30(3つの根拠が2つ以上)が少ない原因を、作った側の決め方から調べる。3つの根拠を1つずつ記録し、資料で決まらない
決め方を1つずつ変えて数え直す。勝ち負けは計算しない。判断の足より後は見ない。元の一覧・ground.py は変えない。
基準の読みは core_rows の列 axis_a・axis_b・axis_c と全部の行で一致することを確かめてから数える。
出力: tables/k30why_*.csv、docs/research/round76/。

使い方: python k30why.py 元の一覧の出力(読むだけ) 5分→1分の出力(core_rows_lists.pkl と mainline2_lists.pkl)"""
import io
import sys
from multiprocessing import Pool
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd
from PIL import Image

import core_rows as C
import data as D
import ground as G
import mainline as ML
import mainline2 as M2
import pics70 as Q
import pics69 as Q9

BL = G.BL
OUT = D.REPO / "docs" / "research" / "round76"
SEED = 83
SMALL = C.SMALL5 + C.SMALL1
PIP = 0.01

# ---------------------------------------------------------------- 根拠A(フィボ)
A0 = dict(start="250", end="top", price="low", lo=0.5, hi=0.618, margin=0.0, frame="htf")
A_READINGS = (
    ("波の始まり: 上の足100本の一番安い所", dict(start="100")),
    ("波の始まり: 上の足500本の一番安い所", dict(start="500")),
    ("波の始まり: 上の足の向きが変わった所の端(M166の向き)", dict(start="flip")),
    ("波の始まり: 最後の確定した谷(最後の波)", dict(start="last")),
    ("波の端: 始まりから後の一番高い所(所有者「直近の端」)", dict(end="extreme")),
    ("来た値段: 入る値段", dict(price="entry")),
    ("来た値段: 50%まで届けば深くてもよい(上限なし)", dict(price="reached")),
    ("帯: 38.2〜61.8%", dict(lo=0.382)),
    ("帯: 50〜78.6%", dict(hi=0.786)),
    ("帯の少し外も可: ふつうの足0.5本ぶん(所有者「少し外でもよい」)", dict(margin=0.5)),
    ("帯の少し外も可: ふつうの足1本ぶん", dict(margin=1.0)),
    ("波を引く足: 4時間足", dict(frame="H4")),
    ("波を引く足: 日足", dict(frame="D")),
)
# ---------------------------------------------------------------- 根拠C(転換の線)
C0 = dict(frames=("htf",), same=0.5, brk=1.0, react=True, margin=0.5, price="low", own=False)
C_READINGS = (
    ("線の足: 上の足+入る足", dict(frames=("htf", "ltf"))),
    ("線の足: 上の足+4時間足+日足", dict(frames=("htf", "H4", "D"))),
    ("同じ高さの山とみなす幅 0.25本ぶん", dict(same=0.25)),
    ("同じ高さの山とみなす幅 1本ぶん", dict(same=1.0)),
    ("強く突破=終値が0.3本ぶん越え", dict(brk=0.3)),
    ("一度戻って反発した後でなくてよい(今の押しが1回目の戻り)", dict(react=False)),
    ("重なりの幅 0(線の帯の中だけ)", dict(margin=0.0)),
    ("重なりの幅 1本ぶん", dict(margin=1.0)),
    ("来た値段: 入る値段", dict(price="entry")),
    ("戻りの入りは、抜けた線そのものを転換の線に数える", dict(own=True)),
)
B_READINGS = ("same_bar", "raw_same_bar", "pullback_db", "owner_same_bar", "owner_pullback")
B_NAMES = dict(same_bar="基準: 二番底・三尊の入りが同じ足にある時だけ(利益2倍などを通った物)",
               raw_same_bar="利益2倍などを外れた型も、型は型として数える(同じ足)",
               pullback_db="同じ押しの中で、その時までに完成した二番底・三尊を数える",
               owner_same_bar="旗・三角・ウェッジも数える(所有者M162)。同じ足",
               owner_pullback="旗・三角・ウェッジも数える(所有者M162)+同じ押しで完成済み")


def flip_pairs(d):
    """lines.flip_lines と同じ3段を、幅と突破の強さと反発の有無ごとに使えるように全部の組を返す。"""
    n = len(d)
    l, h, c, atr = d.l.values, d.h.values, d.c.values, d.atr.values
    hs = BL.swings(d)[0]
    hs = hs[hs >= max(0, n - BL.PERIOD)]
    out = []
    for x, a in enumerate(hs):
        for b in hs[x + 1:]:
            ref = atr[min(b + BL.K, n - 1)]
            diff = abs(h[a] - h[b]) / ref
            if not diff <= 1.0:
                continue
            zlo, zhi = min(h[a], h[b]), max(h[a], h[b])
            if (c[a:b + 1] > zhi).any():
                continue
            for brk in (1.0, 0.3):
                broke = np.nonzero(c[b + 1:n] >= zhi + brk * atr[b + 1:n])[0]
                if not len(broke):
                    continue
                m = b + 1 + int(broke[0])
                if (c[m + 1:n] < zlo).any():
                    continue
                react = bool(((l[m + 1:n] <= zhi + BL.SAME * atr[m + 1:n]) & (l[m + 1:n] >= zlo - BL.SAME * atr[m + 1:n])
                              & (c[m + 1:n] > zhi)).any())
                out.append((float(zlo), float(zhi), float(diff), brk, react))
    return out


class Work:
    def __init__(self, mk):
        self.mk, self.g, self.mem, self.fp = mk, G.Ground(mk), {}, {}

    def bars(self, tf, s):
        if (tf, s) not in self.mem:
            self.mem[tf, s] = D.mirror(self.mk.bars(tf), s)
        return self.mem[tf, s]

    def pairs(self, tf, s, n):
        if (tf, s, n) not in self.fp:
            d, _ = self.g.frame(s, tf, n)
            self.fp[tf, s, n] = flip_pairs(d) if len(d) and np.isfinite(d.atr.values[-1]) else []
        return self.fp[tf, s, n]

    def wave(self, r, s, p):
        """(始まりの値段, 端の値段, 比べる値段の戻り, 波の足の位置(始まり, 端))。引けなければ None。"""
        htf, ltf = r.ladder.split(">")
        tf = htf if p["frame"] == "htf" else p["frame"]
        F, L = self.bars(tf, s), self.bars(ltf, s)
        e, top_i, low_i = int(r.i), int(r.top_i), int(r.low_i)
        j = self.g.closed(tf, self.mk.bars(ltf).end[e]) - 1
        if j < 0:
            return None
        own = int(np.searchsorted(F.t, L.t[top_i], side="right")) - 1
        last = min(own, j)
        x = int(np.searchsorted(L.t, F.end[j]))
        tail = L.l[x:top_i + 1].min() if own > j and x <= top_i else np.inf
        if p["start"] == "flip":
            st, since = self.mk.state(tf, G.KD)
            if int(st[j]) * s != 1:
                return None
            i0 = int(since[j])
            a = F.l[i0]
        elif p["start"] == "last":
            pl = self.g.piv(tf)[1 if s > 0 else 0]
            pl = pl[(pl < own) & (pl <= j - G.KD)]
            if not len(pl):
                return None
            i0 = int(pl[-1])
            a = min(F.l[i0:last + 1].min(), tail)
        else:
            first = max(0, own - int(p["start"]) + 1)
            seg = F.l[first:last + 1]
            i0 = first + int(np.argmin(seg))
            a = min(seg.min(), tail)
        peak, pull, ix = L.h[top_i], L.l[low_i], last
        if p["end"] == "extreme" and i0 <= j:
            k = i0 + int(np.argmax(F.h[i0:j + 1]))
            y = int(np.searchsorted(L.t, F.end[j]))
            late = L.h[y:e + 1].max() if e >= y else -np.inf
            if max(F.h[k], late) > peak:                       # 押しの始まりより高い所が前にある
                if late > F.h[k]:
                    u = y + int(np.argmax(L.h[y:e + 1]))
                    peak, pull, ix = late, L.l[u:e + 1].min(), j
                else:
                    z = int(np.searchsorted(L.t, F.end[k]))
                    peak, pull, ix = F.h[k], L.l[z:e + 1].min() if e >= z else F.h[k], k
        if not peak > a:
            return None
        return float(a), float(peak), float(pull), (i0, ix)

    def fib(self, r, s, p):
        """(ある/なし, 帯まで(プラス=浅くて届かない、マイナス=深すぎて通り過ぎた。値段), 帯の下, 帯の上, 波)。"""
        w = self.wave(r, s, p)
        if w is None:
            return 0, np.nan, np.nan, np.nan, None
        a, z, pull, _ = w
        if p["price"] == "entry":
            pull = s * r.entry
        htf = r.ladder.split(">")[0]
        H = self.bars(htf, s)
        j = self.g.closed(htf, self.mk.bars(r.ladder.split(">")[1]).end[int(r.i)]) - 1
        m = p["margin"] * H.a[j]
        lo, hi = z - (z - a) * p["hi"], z - (z - a) * p["lo"]
        depth = (z - pull) / (z - a)
        if p["price"] == "reached":
            ok = pull <= hi + m
            gap = 0.0 if ok else pull - hi
        elif p["margin"] == 0:
            ok = p["lo"] <= depth <= p["hi"]
            gap = 0.0 if ok else pull - hi if depth < p["lo"] else pull - lo
        else:
            ok = lo - m <= pull <= hi + m
            gap = 0.0 if ok else pull - hi if pull > hi else pull - lo
        return int(ok), float(gap), float(lo), float(hi), w

    def flip(self, r, s, p):
        """(ある/なし, 一番近い転換の線までの離れ(値段、無ければ nan), 線の下, 線の上)。"""
        htf, ltf = r.ladder.split(">")
        L = self.bars(ltf, s)
        e = int(r.i)
        T = self.mk.bars(ltf).end[e]
        price = s * r.entry if p["price"] == "entry" else L.l[int(r.low_i)]
        best = None
        for f in p["frames"]:
            tf = htf if f == "htf" else ltf if f == "ltf" else f
            n = self.g.closed(tf, T)
            if not n:
                continue
            w = p["margin"] * self.bars(tf, s).a[n - 1]
            for zlo, zhi, diff, brk, react in self.pairs(tf, s, n):
                if diff > p["same"] or brk != p["brk"] or (p["react"] and not react):
                    continue
                d = max(zlo - price, price - zhi, 0.0)
                got = (max(d - w, 0.0), d, zlo, zhi)
                if best is None or got[:2] < best[:2]:
                    best = got
        ok = bool(best and best[0] == 0)
        if p["own"] and r.etype != "break":
            ok = True
        if best is None:
            return int(ok), np.nan, np.nan, np.nan
        return int(ok), float(best[1]), best[2], best[3]

    def level(self, r, s):
        """水平の線(上の足の左右3本の山と谷の値段、250本)までの一番近い離れ(値段)。"""
        htf, ltf = r.ladder.split(">")
        n = self.g.closed(htf, self.mk.bars(ltf).end[int(r.i)])
        d, _ = self.g.frame(s, htf, n)
        hs, ls = BL.swings(d)
        v = np.r_[d.h.values[hs], d.l.values[ls]]
        price = self.bars(ltf, s).l[int(r.low_i)]
        return float(np.abs(v - price).min()) if len(v) else np.nan


def rows_of(job):
    d = job
    w = Work(D.Market())
    out = []
    for r in d.itertuples():
        s = 1 if r.side == "long" else -1
        htf, ltf = r.ladder.split(">")
        T = w.mk.bars(ltf).end[int(r.i)]
        ha = float(w.bars(htf, s).a[w.g.closed(htf, T) - 1])
        ea = float(w.bars(ltf, s).a[int(r.i)])
        row = dict(htf_atr=ha, ltf_atr=ea)
        for name, start in (("big", "250"), ("last", "last")):
            ok, gap, lo, hi, _ = w.fib(r, s, dict(A0, start=start))
            row.update({f"fib_{name}": ok, f"fib_{name}_gap_pips": gap / PIP, f"fib_{name}_gap_htfbars": gap / ha,
                        f"fib_{name}_gap_entrybars": gap / ea})
        ok, gap, lo, hi = w.flip(r, s, C0)
        row.update(flip=ok, flip_gap_pips=gap / PIP, flip_gap_htfbars=gap / ha, level_gap_pips=w.level(r, s) / PIP)
        row["level_gap_htfbars"] = row["level_gap_pips"] * PIP / ha
        for k, (_, ch) in enumerate(A_READINGS):
            row[f"A{k}"] = w.fib(r, s, dict(A0, **ch))[0]
        for k, (_, ch) in enumerate(C_READINGS):
            row[f"C{k}"] = w.flip(r, s, dict(C0, **ch))[0]
        for tag, ch in (("A_own", dict(end="extreme")), ("A_own05", dict(end="extreme", margin=0.5)),
                        ("A_own1", dict(end="extreme", margin=1.0)), ("A_flip1", dict(start="flip", end="extreme", margin=1.0))):
            row[tag] = w.fib(r, s, dict(A0, **ch))[0]
        w0 = w.wave(r, s, A0)
        w1 = w.wave(r, s, dict(A0, end="extreme"))
        row["end_not_extreme"] = int(bool(w0 and w1 and w1[1] > w0[1] + 1e-9))
        out.append(row)
    return pd.concat([d.reset_index(drop=True), pd.DataFrame(out)], axis=1)


# ---------------------------------------------------------------- 根拠B(反転の型)

def pattern_sets(cache, m51, lists):
    """型が完成した記録: (向き, 時刻, 押しの底の時刻)。raw=利益2倍などで落とす前の行。"""
    raw = []
    for lad in ML.LADDERS:
        h, l = lad.split(">")
        raw.append(pd.read_pickle(Path(cache) / f"USDJPY_{h}-{l}_base.pkl"))
    raw = pd.concat(raw, ignore_index=True)
    db = raw[(raw.method == "reversal")]
    flags = raw[raw.method == "cont_pull"]
    tri = pd.concat([lists[n] for n in ML.METHODS[2:]])
    cols = ["side", "time", "opp"]
    return dict(db=db[cols], owner=pd.concat([db[cols], flags[cols], tri[cols]], ignore_index=True))


def axis_b(d, gated, sets):
    same = lambda x: set(zip(x.side, x.time))
    first = {}
    for tag, x in sets.items():
        first[tag] = x.groupby(["side", "opp"]).time.min().to_dict()
    key = list(zip(d.side, d.time))
    done = lambda tag: np.array([first[tag].get((r.side, r.opp), "9999") <= r.time for r in d.itertuples()])
    at = lambda s: np.array([k in s for k in key])
    return dict(same_bar=at(gated), raw_same_bar=at(same(sets["db"])), pullback_db=at(same(sets["db"])) | done("db"),
                owner_same_bar=at(same(sets["owner"])) | at(gated),
                owner_pullback=at(same(sets["owner"])) | at(gated) | done("owner"))


# ---------------------------------------------------------------- 表

def numbers(x, span):
    big = ML.count(x[x.ladder.isin(C.BIG)], span, "big")
    s5 = ML.count(x[x.ladder.isin(C.SMALL5)], span, "small")
    s = ML.count(x[x.ladder.isin(SMALL)], span, "small")
    return dict(big_per_week=big["per_unit"], big_weeks_none=big["weeks_none"], small5_per_day=s5["per_unit"],
                small5and1_per_day=s["per_unit"], small_days_none=s["days_none"], goal_big="週1回(M202)",
                goal_small="1日数回(M200)", weeks=span[1], days=span[0])


def presence(d, a, b, c):
    out = []
    for name, lads in (("大", C.BIG), ("小5分", C.SMALL5), ("小1分", C.SMALL1)):
        m = d.ladder.isin(lads).values
        A, B, Cc = a[m], b[m], c[m]
        n = int(m.sum())
        for what, v in (("A フィボ", A), ("B 反転の型", B), ("C 転換の線", Cc), ("AとB", A & B), ("AとC", A & Cc), ("BとC", B & Cc),
                        ("3つとも", A & B & Cc), ("2つ以上", (A.astype(int) + B + Cc) >= 2), ("1つも無い", ~(A | B | Cc))):
            out.append(dict(size=name, ground=what, rows=n, present=int(v.sum()), share=round(float(v.mean()), 3)))
    return pd.DataFrame(out)


def reading_table(d, b, span):
    A = d.fib_big.values.astype(bool)
    B = b["same_bar"]
    Cc = d.flip.values.astype(bool)
    big = d.ladder.isin(C.BIG).values
    out = []

    def add(ground, name, a, bb, c):
        axes = a.astype(int) + bb.astype(int) + c.astype(int)
        for need in (2, 3):
            out.append(dict(ground=ground, reading=name, need=need, big_present_A=round(float(a[big].mean()), 3),
                            big_present_B=round(float(bb[big].mean()), 3), big_present_C=round(float(c[big].mean()), 3),
                            **numbers(d[axes >= need], span)))
    out.append(dict(ground="", reading="根拠の決まりを当てない(本筋のまま)", need=0, **numbers(d, span)))
    add("", "基準(今の作り)", A, B, Cc)
    for k, (name, _) in enumerate(A_READINGS):
        add("A", name, d[f"A{k}"].values.astype(bool), B, Cc)
    for k in B_READINGS[1:]:
        add("B", B_NAMES[k], A, b[k], Cc)
    for k, (name, _) in enumerate(C_READINGS):
        add("C", name, A, B, d[f"C{k}"].values.astype(bool))
    for col, tag in (("A_own", "端=一番高い所"), ("A_own05", "端=一番高い所+帯の外0.5本ぶん"), ("A_own1", "端=一番高い所+帯の外1本ぶん"),
                     ("A_flip1", "始まり=向きが変わった所+端=一番高い所+帯の外1本ぶん")):
        add("組合せ(所有者の決定に合わせる)", tag + " / B=M162+同じ押し", d[col].values.astype(bool), b["owner_pullback"], Cc)
    own = d["C%d" % (len(C_READINGS) - 1)].values.astype(bool)
    for col, tag in (("A_own05", "端=一番高い所+帯の外0.5本ぶん"), ("A_flip1", "始まり=向きが変わった所+端=一番高い所+帯の外1本ぶん")):
        add("組合せ(C=抜けた線も数える)", tag + " / B=M162+同じ押し", d[col].values.astype(bool), b["owner_pullback"], own)
    return pd.DataFrame(out)


# ---------------------------------------------------------------- 絵

def band_panel(mk, w, r, note):
    """上の足: 波の始まりと端、50〜61.8%の帯、転換の線、今の押し。"""
    s = 1 if r.side == "long" else -1
    htf, ltf = r.ladder.split(">")
    H = mk.bars(htf)
    T = mk.bars(ltf).end[int(r.i)]
    j = w.g.closed(htf, T) - 1
    ok, gap, lo, hi, wave = w.fib(r, s, A0)
    a, z, pull, (i0, _) = wave
    top = int(np.searchsorted(H.t, mk.bars(ltf).t[int(r.top_i)], side="right")) - 1
    first = max(0, i0 - 10)
    fig = Q.plt.figure(figsize=(Q.M.W, 3.9), dpi=Q.M.DPI)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.87])
    ax.set_xticks([])
    ax.set_yticks([])
    x = np.arange(first, j + 1)
    width = float(np.clip(200 / (len(x) * 1.4), 0.5, 4.0))
    ax.vlines(x, H.l[first:j + 1], H.h[first:j + 1], color="#b0b0b0", lw=max(width * 0.3, 0.4))
    ax.vlines(x, np.minimum(H.o[x], H.c[x]), np.maximum(H.o[x], H.c[x]), color="#666666", lw=width)
    n = j - first
    ax.set_xlim(first - 0.02 * n, j + 0.25 * n)
    ax.axhspan(*sorted((s * lo, s * hi)), color="#ffd54f", alpha=0.6, zorder=0)
    ax.text(j + 0.02 * n, s * (lo + hi) / 2, "半値の帯", fontsize=11, va="center")
    fok, _, flo, fhi = w.flip(r, s, C0)
    if flo == flo:
        ax.axhspan(*sorted((s * flo, s * fhi + s * 1e-4)), color="#1457c8", alpha=0.35, zorder=1)
        ax.text(first, s * fhi, "転換の線", fontsize=11, color="#1457c8", va="bottom")
    ax.plot([max(i0, first), top], [s * a, s * z], color="#2e7d32", ls=(0, (3, 2)), lw=1.6)
    ax.plot([max(i0, first), top], [s * a, s * z], "o", color="#2e7d32", ms=7)
    ax.plot([j + 0.5], [s * pull], "o", color="#ef6c00", ms=9, zorder=9)
    fig.text(0.03, 0.975, f"{dict(H4='4時間足', H1='1時間足')[htf]}：{note}", fontsize=14, va="top", weight="bold")
    return Q.M.png(fig)


def entry_panel(mk, w, r, full):
    s = 1 if r.side == "long" else -1
    L = mk.bars("M15")
    e = int(r.i)
    lines, s0 = Q.shape_lines(mk, full)
    a = max(0, min(int(s0) - 20, int(r.top_i) - 10, e - 80))
    ok, gap, lo, hi, _ = w.fib(r, s, A0)
    _, _, flo, fhi = w.flip(r, s, C0)
    fig = Q.plt.figure(figsize=(Q.M.W, 3.9), dpi=Q.M.DPI)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.87])
    ax.set_xticks([])
    ax.set_yticks([])
    x = np.arange(a, e + 1)
    width = float(np.clip(190 / (len(x) * 1.4), 0.5, 4.0))
    ax.vlines(x, L.l[a:e + 1], L.h[a:e + 1], color="#b0b0b0", lw=max(width * 0.3, 0.4))
    ax.vlines(x, np.minimum(L.o[x], L.c[x]), np.maximum(L.o[x], L.c[x]), color="#666666", lw=width)
    bot, top = min(L.l[a:e + 1].min(), r.stop), max(L.h[a:e + 1].max(), r.stop)
    pad = 0.35 * (top - bot)
    bot, top = bot - pad, top + pad
    ax.set_ylim(bot, top)
    ax.set_xlim(a - 0.02 * (e - a), e + 0.25 * (e - a))
    for lohi, color, alpha, word in ((sorted((s * lo, s * hi)), "#ffd54f", 0.6, "半値の帯"),
                                     (sorted((s * flo, s * fhi)) if flo == flo else None, "#1457c8", 0.35, "転換の線")):
        if lohi is None:
            continue
        if lohi[1] < bot or lohi[0] > top:
            down = lohi[1] < bot
            edge = lohi[1] if down else lohi[0]
            pips = abs(edge - (bot + pad if down else top - pad)) / PIP
            ax.text(a, bot + 0.02 * (top - bot) if down else top - 0.02 * (top - bot),
                    f"{word}は絵の{'下' if down else '上'}({pips:.0f}pipsより先)" + (" ↓" if down else " ↑"),
                    fontsize=11, va="bottom" if down else "top")
            continue
        ax.axhspan(lohi[0], max(lohi[1], lohi[0] + 0.004 * (top - bot)), color=color, alpha=alpha, zorder=0)
        ax.text(a, min(max(lohi[1], bot), top), word, fontsize=11, va="bottom")
    for xs, ys in lines:
        keep = [(u, v) for u, v in zip(xs, ys)]
        ax.plot(*zip(*keep), color="#1457c8", lw=2.6, zorder=4)
    for v, word, col in ((r.entry, "入る", "black"), (r.stop, "損切り", "#c62828")):
        ax.plot([e - 0.25 * (e - a), e + 0.05 * (e - a)], [v, v], color=col, ls=(0, (4, 2)), lw=1.5)
        ax.text(e + 0.07 * (e - a), v, word, color=col, fontsize=12, va="center")
    ax.plot([e], [r.entry], "o", color="black", ms=7, zorder=8)
    fig.text(0.03, 0.975, "15分足：" + ("ここで買う" if s > 0 else "ここで売る"), fontsize=14, va="top", weight="bold")
    return Q.M.png(fig)


def pictures(mk, d, full):
    """大きい波の入り(基準の読み)。惜しい=帯まで一番近い6つ(押しは別)。帯の中=くじ83で6つ。"""
    OUT.mkdir(parents=True, exist_ok=True)
    w = Work(mk)
    big = d[d.ladder.isin(C.BIG)].sort_values(["time", "ladder"], kind="stable").drop_duplicates(["side", "time"])
    miss = big[(big.fib_big == 0) & big.fib_big_gap_htfbars.notna()]
    miss = miss.assign(g=miss.fib_big_gap_htfbars.abs()).sort_values("g", kind="stable") \
        .drop_duplicates(["side", "opp"]).head(6)
    have = big[big.fib_big == 1]
    have_n = len(have.drop_duplicates(["side", "opp"]))
    picked = Q.P.draw([(lambda r: True, min(6, have_n))], have, SEED, lambda r: (r.side, r.opp))
    info = []
    for tag, rows in (("miss", list(miss.itertuples())), ("in", picked)):
        paths = []
        for k, r in enumerate(rows, 1):
            word = "帯の中" if tag == "in" else (f"帯まであと{r.fib_big_gap_pips:.0f}pips" if r.fib_big_gap_pips > 0
                                             else f"帯を{-r.fib_big_gap_pips:.0f}pips通り過ぎ")
            act = "買い" if r.side == "long" else "売り"
            when = mk.bars("M15").end[int(r.i)]
            head = Q.plt.figure(figsize=(Q.M.W, 0.45), dpi=Q.M.DPI)
            head.text(0.03, 0.5, f"{k}番　{act}　{word}", fontsize=15, va="center", weight="bold")
            pngs = [Q.M.png(head), Q9.panel(mk, "D", when, act)[0], band_panel(mk, w, r, word), entry_panel(mk, w, r, full.loc[r.key])]
            paths.append(OUT / f"{tag}_{k}.png")
            Q.P.stack(paths[-1], *pngs)
            info.append(dict(set=tag, n=k, ladder=r.ladder, side=r.side, time=r.time, gap_pips=round(r.fib_big_gap_pips, 1),
                             gap_htfbars=round(r.fib_big_gap_htfbars, 2), flip=r.flip))
        ims = [Image.open(p).convert("RGB") for p in paths]
        W, H = max(i.width for i in ims), max(i.height for i in ims)
        pic = Image.new("RGB", (W * 3 + 60, H * ((len(ims) + 2) // 3) + 30), "#dddddd")
        for n, im in enumerate(ims):
            pic.paste(im, ((n % 3) * (W + 30), (n // 3) * (H + 30)))
        pic.save(OUT / f"{'missed' if tag == 'miss' else 'present'}.png")
    return pd.DataFrame(info)


def main(cache, m51, only_pics=False):
    mk = D.Market()
    T = D.STUDY / "tables"
    save = lambda t, n: t.to_csv(T / n, index=False, encoding="utf-8-sig")
    saved = Path(m51) / "k30why_rows.pkl"
    got = pd.read_pickle(Path(m51) / "core_rows_lists.pkl")
    all_ = pd.concat([got[n] for n in ML.METHODS], ignore_index=True)
    if only_pics:
        d = pd.read_pickle(saved)
    else:
        parts = []
        for lads in (C.BIG + C.SMALL5, ("M15>M1",), ("M5>M1",)):
            x = all_[all_.ladder.isin(lads)]
            parts.append(x[["source", "ladder", "side", "time", "etype", "pattern", "i", "top_i", "low_i", "entry", "stop",
                            "opp", "opp_ret", "top_time", "leg_end", "line", "break_i",
                            "axis_a", "axis_b", "axis_c"]].assign(key=x.index))
        with Pool(3) as p:
            d = pd.concat(p.map(rows_of, parts, chunksize=1), ignore_index=True).sort_values("key").reset_index(drop=True)
        pd.to_pickle(d, saved)
    lists = pd.read_pickle(Path(m51) / "mainline2_lists.pkl")
    b = axis_b(d, C.shapes_of(lists), pattern_sets(cache, m51, lists))
    # 基準の読みが今の列と同じこと
    for name, new, old in (("A", d.fib_big, d.axis_a), ("B", b["same_bar"], d.axis_b), ("C", d.flip, d.axis_c)):
        bad = int((np.asarray(new).astype(int) != old.values.astype(int)).sum())
        print("check", name, "differ", bad)
        assert bad == 0, name
    span = ML.span(mk)
    a, c = d.fib_big.values.astype(bool), d.flip.values.astype(bool)
    save(presence(d, a, b["same_bar"], c), "k30why_presence.csv")
    save(reading_table(d, b, span), "k30why_readings.csv")
    cols = ["source", "ladder", "side", "time", "etype", "pattern", "axis_a", "axis_b", "axis_c", "fib_big", "fib_big_gap_pips",
            "fib_big_gap_htfbars", "fib_big_gap_entrybars", "fib_last", "fib_last_gap_pips", "fib_last_gap_htfbars",
            "fib_last_gap_entrybars", "flip_gap_pips", "flip_gap_htfbars", "level_gap_pips", "level_gap_htfbars",
            "end_not_extreme"]
    save(d[cols].round(3), "k30why_entries.csv")
    dist = []
    for name, lads in (("大", C.BIG), ("小5分", C.SMALL5), ("小1分", C.SMALL1)):
        x = d[d.ladder.isin(lads)]
        for tag, ok, col in (("A 大きい波の帯", x.fib_big, "fib_big_gap"), ("A 最後の波の帯", x.fib_last, "fib_last_gap"),
                             ("C 転換の線", x.flip, "flip_gap"), ("水平の線(山谷)", None, "level_gap")):
            y = x if ok is None else x[ok == 0]
            p, h = y[col + "_pips"], y[col + "_htfbars"]
            dist.append(dict(size=name, what=tag, absent=len(y), no_line_or_wave=int(p.isna().sum()),
                             too_shallow=int((p > 0).sum()) if "帯" in tag else np.nan,
                             too_deep=int((p < 0).sum()) if "帯" in tag else np.nan,
                             median_pips=round(float(p.abs().median()), 1), p25_pips=round(float(p.abs().quantile(0.25)), 1),
                             median_htfbars=round(float(h.abs().median()), 2), within_1_htfbar=int((h.abs() <= 1).sum())))
        dist.append(dict(size=name, what="波の端が押しの始まりでない(前にもっと高い所がある)", absent=int(x.end_not_extreme.sum())))
    save(pd.DataFrame(dist), "k30why_distance.csv")
    info = pictures(mk, d, all_)
    save(info, "k30why_cards.csv")
    pd.set_option("display.width", 250)
    for n in ("presence", "distance", "readings", "cards"):
        print(pd.read_csv(T / f"k30why_{n}.csv").drop(columns=["goal_big", "goal_small", "weeks", "days"], errors="ignore")
              .to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--pics" in sys.argv)
