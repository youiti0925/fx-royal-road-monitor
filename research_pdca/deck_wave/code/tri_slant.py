"""tri_slant: 収縮する形(対称の三角・ウェッジ・片側が平らな三角の斜めの側)の斜めの線を抜けた所と、戻った所(所有者 M211・M212)。
別の方法。元の一覧と scan.py の数は変えない。片側が平らな三角の「平らな側」の抜けと旗は scan.py:continuation にあるので入れない。
勝ち負けも、判断の足より後も計算しない。

形は入る足の、確定した直近の山2つと谷2つ(左右 kp 本。scan と同じ)。2本の線の間では入らない(CORE K25)。
抜けは CORE K28。戻りは scan.Shapes.returns と同じ決まり(首の線の代わりに抜けた斜めの線)。
値段は「買いの向き」(売りは上下を逆)。組 A = 上の足の向きへ抜けた。組 B = 逆へ抜けた(足さない)。
利確と利益の決まり: A は上の足の押しが始まった所(元と同じ)。B には押しの始まりが無いので型の高さ(K57)。両方の利益も列に書く。

使い方: python tri_slant.py run 出力フォルダ / python tri_slant.py tables 出力フォルダ 元の一覧フォルダ slantの出力フォルダ"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import data as D
import filters as F
import scan as S
import slant as SL
import tables as T

SHRINK = 0.7            # 終わりの幅 / 始まりの幅 がこれ以下なら「収縮」(AI。scan の旗の幅の比の下限と同じ値)
VARY = dict(shrink=[0.5, 0.9, 1.0], tol=[0.3, 1.0], kp=[2, 5])
KINDS = {"SYM": "対称の三角", "WEDGE": "ウェッジ", "FLAT": "片側が平らな三角の斜めの側"}


def quads(L, kp, ph, pl):
    """足 t ごとに、t-1 までに確定した直近の山2つ・谷2つ。戻り値: (使える, 山1, 山2, 谷1, 谷2)。"""
    t = np.arange(len(L.c))
    nh = np.searchsorted(ph, t - 1 - kp, side="right")
    nl = np.searchsorted(pl, t - 1 - kp, side="right")
    ok = (nh >= 2) & (nl >= 2)
    pick = lambda a, n, back: a[np.clip(n - back, 0, len(a) - 1)]
    x1, x2, y1, y2 = pick(ph, nh, 2), pick(ph, nh, 1), pick(pl, nl, 2), pick(pl, nl, 1)
    ok &= ((x1 < y1) & (y1 < x2) & (x2 < y2)) | ((y1 < x1) & (x1 < y2) & (y2 < x2))   # 山と谷が交互
    return ok, x1, x2, y1, y2


def geometry(L, x1, x2, y1, y2, tol, shrink):
    """2本の線の傾き・幅。戻り値: (収縮している, 山の線の変化, 谷の線の変化, 始まりの位置, 始まりの幅, 終わりの幅)。"""
    up = (L.h[x2] - L.h[x1]) / np.maximum(x2 - x1, 1)
    dn = (L.l[y2] - L.l[y1]) / np.maximum(y2 - y1, 1)
    x0, xe = np.minimum(x1, y1), np.maximum(x2, y2)
    width = lambda i: L.h[x1] + up * (i - x1) - (L.l[y1] + dn * (i - y1))
    w0, we = width(x0), width(xe)
    good = (w0 > 0) & (we > 0) & (we <= shrink * w0)
    return good, L.h[x2] - L.h[x1], L.l[y2] - L.l[y1], x0, w0, we


def kind_of(dhi, dlo, tol):
    """買いの向きの2本の線の変化から形。上の線が斜めでない物(平らな側の抜け)は ""。"""
    if dhi < -tol and dlo > tol:
        return "SYM"
    if (dhi < -tol and dlo < -tol) or (dhi > tol and dlo > tol):
        return "WEDGE"
    if dhi < -tol and abs(dlo) <= tol:
        return "FLAT"
    return ""


def contacts(high, close, atr, line, start, end):
    """線に触れた回数(片側): 高値が線の ATR×0.3 以内に来て、終値は線+ATR×0.3 を越えない足のまとまりの数。"""
    i = np.arange(start, end + 1)
    near = (high[i] >= line(i) - S.P["touch"] * atr[i]) & (close[i] <= line(i) + S.P["margin"] * atr[i])
    return int((near & ~np.r_[False, near[:-1]]).sum())


MIN_BARS, MIN_ATR = (10, 20, 40), (1, 2, 3)
SIZE_SETS = ("大: 2組を合わせて", "小: 5分で入る2組を合わせて", "小: 3組を合わせて")


def sizes(d, span, touch_cols):
    """三角の大きさの分布と、下限の読みごとの数。どれも決めない。"""
    rows = []
    for fname in SIZE_SETS:
        x = d[d.ladder.isin(SL.FRAME_SETS[fname][0])]
        for reading in ("asis", "first"):
            y = x if reading == "asis" else x[x.first_plain == 1]
            if not len(y):
                continue
            few = y[list(touch_cols)].min(axis=1)
            cuts = [("全部", np.ones(len(y), bool))] + [(f"幅{n}本以上", y.width_bars >= n) for n in MIN_BARS] + \
                [(f"高さ ATR×{n}以上", y.height_atr >= n) for n in MIN_ATR] + \
                [("どちらかの側が2回以下", few <= 2), ("両側とも3回以上", few >= 3)]
            q = {f"{c}_{t}": round(float(y[c].quantile(v)), 2) for c in ("width_bars", "height_pips", "height_atr")
                 for v, t in ((0.1, "p10"), (0.5, "median"), (0.9, "p90"))}
            for name, m in cuts:
                z = y[np.asarray(m)]
                key = z[["side", "time"]] if "side" in z else z[["ladder", "time"]]          # 入りは同じ足を1回
                rows.append(dict(frame=fname, reading=reading, cut=name, scenes=len(key.drop_duplicates()),
                                 per_week=round(len(key.drop_duplicates()) / span[1], 2),
                                 per_day=round(len(key.drop_duplicates()) / span[0], 3),
                                 **(q if name == "全部" else {})))
    return pd.DataFrame(rows)


class Tri(S.Shapes):
    def row(self, method, etype, pattern, e, stop_ref, top_i, low_i, level, break_i, more):
        height = more.get("height", np.nan)
        r = super().row(method, etype, pattern, e, stop_ref, top_i, low_i, level, break_i, more)
        return r and SL.exact_rr(self, r, e, stop_ref, top_i, level, height)

    def scan(self, shrink, first_bar=None, last_bar=None):
        L, p = self.L, self.p
        kp, m, n = p["kp"], p["margin"], len(L.c)
        ok, x1, x2, y1, y2 = quads(L, kp, self.ph, self.pl)
        tol = p["tol"] * L.a
        conv, dhi, dlo, x0, w0, we = geometry(L, x1, x2, y1, y2, tol, shrink)
        t = np.arange(n)
        up = (L.h[x2] - L.h[x1]) / np.maximum(x2 - x1, 1)
        dn = (L.l[y2] - L.l[y1]) / np.maximum(y2 - y1, 1)
        top = lambda i: L.h[x1] + up * (i - x1)
        bot = lambda i: L.l[y1] + dn * (i - y1)
        nxt = np.r_[(L.c[1:] > L.c[:-1]) & (L.c[1:] > L.o[1:]), False]
        prev = np.r_[L.c[:1], L.c[:-1]]
        pa = np.r_[L.a[:1], L.a[:-1]]
        brk = ok & conv & nxt & (L.c > top(t) + m * L.a) & (prev <= top(t - 1) + m * pa) & (top(t) > bot(t))
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        first = first if first_bar is None else max(first, first_bar)
        last = n - 1 if last_bar is None else min(n - 1, last_bar)
        rows, seen = [], set()
        self.neg_l, self.neg_c = -L.l, -L.c
        for b in (np.nonzero(brk[first:last])[0] + first).tolist():
            a1, a2, c1, c2, s0 = int(x1[b]), int(x2[b]), int(y1[b]), int(y2[b]), int(x0[b])
            key = (a1, a2, c1, c2)
            kind = kind_of(dhi[b], dlo[b], tol[b])
            st = int(self.st[self.j[b]])
            if key in seen or not kind or st == 0:
                continue
            seen.add(key)
            line = lambda i, v=L.h[a1], x=a1, g=up[b]: v + g * (i - x)
            under = lambda i, v=L.l[c1], x=c1, g=dn[b]: v + g * (i - x)
            span = np.arange(s0, b)                                     # 抜けるまで2本の線の中(K25)
            if (L.c[span] > line(span) + m * L.a[span]).any() or (L.c[span] < under(span) - m * L.a[span]).any():
                continue
            xe = max(a2, c2)
            if b - xe > p["ext"] * (xe - s0):
                continue
            floor = min(under(b), L.l[c2:b + 1].min())
            i = np.arange(a1, b)
            height = float(L.h[s0:b].max() - L.l[s0:b].min())
            hit = dict(pattern=kind, line=line, pts=dict(A=a1, N=a2, B1=c1, R=c2), bottom=L.l[c1:b + 1].min(),
                       stop_ref=floor, height=float(w0[b]), width=xe - s0)
            e = b + 1
            more = dict(group="A" if st == 1 else "B", kind=kind, brk_i=b,
                        break_time=str(pd.Timestamp(self.Lb.end[b])), shrink_ratio=round(float(we[b] / w0[b]), 3),
                        first_plain=int(not (L.c[i] > line(i)).any()),       # 抜けた線を前に終値が越えていない
                        width_bars=b - s0, height_atr=height / float(L.a[b]),
                        height_pips=height / D.pip_size(self.mk.pair),
                        touches_broken=contacts(L.h, L.c, L.a, line, s0, b - 1),
                        touches_other=contacts(self.neg_l, self.neg_c, L.a, lambda j: -under(j), s0, b - 1),
                        **{f"{n}_{side}": SL.separate_touches(hh, L.a, ff, i1, i2, w)
                           for n, w in SL.SEP_W.items()
                           for side, hh, ff, i1, i2 in (("broken", L.h, line, a1, a2),
                                                        ("other", self.neg_l, lambda j: -under(j), c1, c2))},
                        sep_to_break_broken=SL.separate_touches(L.h, L.a, line, a1, a2, 0.6, (a1, b - 1)),
                        sep_to_break_other=SL.separate_touches(self.neg_l, L.a, lambda j: -under(j), c1, c2, 0.6,
                                                              (c1, b - 1)),
                        wedge_dir="" if kind != "WEDGE" else ("上向き" if (dhi[b] > 0) == (self.s > 0) else "下向き"),
                        **{"q_" + k: int(v) for k, v in zip(("h1", "h2", "l1", "l2"), key)})
            r = self.tri_row("break", e, hit, b, more)
            if r:
                rows.append(r)
            back = self.back_to_line(hit, b, st, more)
            if back:
                rows.append(back)
        return rows

    def tri_row(self, etype, e, hit, b, more):
        L, s0 = self.L, min(hit["pts"]["A"], hit["pts"]["B1"])
        if (L.l[hit["pts"]["R"] + 1:e + 1] <= hit["stop_ref"] - self.p["buf"] * L.a[e]).any():
            return None
        top = int(self.top[b]) if more["group"] == "A" else s0 + int(np.argmax(L.h[s0:b]))
        if top < 0 or e <= top:
            return None
        low = top + 1 + int(np.argmin(L.l[top + 1:e + 1]))
        return self.row("tri_slant", etype, hit["pattern"], e, hit["stop_ref"], top, low, hit["line"](b), b,
                        dict(more, height=hit["height"]))

    def back_to_line(self, hit, b, st, more):
        """scan.Shapes.returns と同じ(離れる away・戻る touch・向きの色で反発)。押しの一番先を超える終わりは A だけ。"""
        L, p = self.L, self.p
        line, stop0 = hit["line"], hit["stop_ref"] - p["buf"] * L.a[b + 1]
        left = False
        limit = b + int(max(p["rwait"] * hit["width"], 1))
        top = int(self.top[b])
        for u in range(b + 1, min(limit + 1, len(L.c))):
            lv, a = line(u), L.a[u]
            if L.l[u] <= stop0 or L.c[u] < lv - p["margin"] * a or self.st[self.j[u]] != st \
                    or (st == 1 and top >= 0 and L.h[u] > L.h[top]):
                return None
            if left and u > b + 1 and L.l[u] <= lv + p["touch"] * a and L.c[u] > lv and L.c[u] > L.o[u] \
                    and L.c[u] > L.c[u - 1]:
                return self.tri_row("return", u, hit, b, more)
            if L.l[u] > lv + p["away"] * a:
                left = True
        return None


def find(mk, htf, ltf, params=None, shrink=SHRINK, news=None, first_bar=None, last_bar=None):
    p = dict(S.P, **(params or {}))
    news = news or F.News(mk.pair)
    rows = []
    for s in (1, -1):
        rows += Tri(mk, htf, ltf, s, p, news).scan(shrink, first_bar, last_bar)
    d = pd.DataFrame(rows)
    if len(d):
        d = d.sort_values(["time", "side", "group", "etype"], kind="stable") \
             .drop_duplicates(["group", "etype", "side", "time"]).reset_index(drop=True)
    return d


def _job(a):
    out, htf, ltf, name, kw = a
    path = Path(out) / f"USDJPY_{htf}-{ltf}_{name}.pkl"
    if not path.exists():
        kw = dict(kw)
        shrink = kw.pop("shrink", SHRINK)
        find(D.Market(), htf, ltf, kw, shrink).to_pickle(path)
    return path.name


def run(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    names = [("base", {})] + [(f"{k}={v}", {k: v}) for k, vs in VARY.items() for v in vs]
    jobs = [(str(out), h, l, n, kw) for n, kw in names for h, l in SL.BIG + SL.SMALL]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 3))) as ex:
        for name in ex.map(_job, jobs):
            print(name, flush=True)


# ---------------------------------------------------------------- 表

GROUPS = {"A": "A 上の足の向きへ抜けた", "B": "B 逆へ抜けた(足さない)"}


def load(out, name="base"):
    parts = [pd.read_pickle(p).assign(ladder=f"{h}>{l}") for h, l in SL.BIG + SL.SMALL
             for p in [Path(out) / f"USDJPY_{h}-{l}_{name}.pkl"]]
    return pd.concat([x for x in parts if len(x)], ignore_index=True)


def passed(d, reward=True):
    """A は元と同じ。B は型の高さで利益2倍を見る(押しの始まりが無いので pull も見ない)。"""
    if not len(d):
        return d
    a = T.gate(d[d.group == "A"], **dict(T.BASE, rr="rr_top" if reward else None))
    b = T.gate(d[d.group == "B"], **dict(T.BASE, rr="rr_height" if reward else None, pull=False))
    return pd.concat([a, b], ignore_index=True)


def with_cont(cache_dir):
    """元の一覧に、平らな側の抜けと旗(継続の型)も足した物。重なりを見るためだけ。"""
    base = SL.base_lists(cache_dir)
    cache = T.Cache(cache_dir)
    lad = dict(big=("H4>M15", "H1>M15"), small=("H1>M5", "M15>M5", "M15>M1"))
    return {k: pd.concat([base[k], T.pick(cache, "USDJPY", v, "cont")], ignore_index=True) for k, v in lad.items()}


def tables(out, cache_dir, slant_dir):
    span = D.Market().span()
    base = with_cont(cache_dir)
    sl = SL.passed(SL.load(slant_dir))
    slb = {k: sl[sl.ladder.map(SL.SIZE) == k] for k in ("big", "small")}
    d = load(out)
    rows = []
    for fname, (ladders, size) in SL.FRAME_SETS.items():
        for g, gname in GROUPS.items():
            for kind in ("", *KINDS):
                for ename in ("", "break", "return"):
                    x = d[d.ladder.isin(ladders) & (d.group == g)]
                    x = x[(x.kind == kind) | (kind == "")]
                    x = x[(x.etype == ename) | (ename == "")]
                    for reading, reward in ((r_, w) for r_ in ("asis", "first") for w in (True, False)):
                        y = passed(x if reading == "asis" else x[x.first_plain == 1], reward)
                        lab = dict(frame=fname, group=gname, reading=reading, shape=KINDS.get(kind, "3つ合わせて"),
                                   entry=dict(break_="抜けで入る").get(ename) or
                                   {"": "両方", "break": "抜けで入る", "return": "戻りで入る"}[ename],
                                   reward="利益が損の2倍以上" if reward else "利益の決まり無し(参考)")
                        r = SL.numbers(y, span, size, base[size], **lab)
                        if len(y):
                            z = T.once_bar(y)
                            in_base = np.logical_or.reduce(SL.new_flags(z.assign(opp_ret=z.opp), base[size]))
                            in_sl = np.logical_or.reduce(SL.new_flags(z.assign(opp_ret=z.opp), slb[size]))
                            new = z[~(in_base | in_sl)]
                            r.update(entries_also_in_slant_ret=int(in_sl.sum()), new_vs_base_and_slant=len(new),
                                     new_opp_vs_base_and_slant=T.opps(new))
                        rows.append(r)
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    save(pd.DataFrame(rows), "tri_slant_counts.csv")

    var = []
    for name in ["base"] + [f"{k}={v}" for k, vs in VARY.items() for v in vs]:
        v = load(out, name)
        for fname in ("大: 2組を合わせて", "小: 3組を合わせて"):
            ladders, size = SL.FRAME_SETS[fname]
            for g, gname in GROUPS.items():
                x = passed(v[v.ladder.isin(ladders) & (v.group == g)])
                x = T.once_bar(x) if len(x) else x
                var.append(dict(change=name, frame=fname, group=gname, entries=len(x), opportunities=T.opps(x),
                                **{KINDS[k]: int((x.kind == k).sum()) if len(x) else 0 for k in KINDS}))
    save(pd.DataFrame(var), "tri_slant_sensitivity.csv")

    save(sizes(passed(d[d.group == "A"]), span, ("touches_broken", "touches_other")), "tri_slant_size.csv")

    two = lambda y, n: y[(y[f"{n}_broken"] >= 2) & (y[f"{n}_other"] >= 2)]
    cuts = (("今のまま", lambda y: y),
            ("抜けた側だけ 端の間で2回以上(0.6)", lambda y: y[y.sep_touches_broken >= 2]),
            ("両側とも 端の間で2回以上(0.6)", lambda y: two(y, "sep_touches")),
            ("両側とも 端の間で2回以上(0.3)", lambda y: two(y, "sep_touches_03")),
            ("抜けた側だけ 抜けの足の前まで2回以上(0.6)", lambda y: y[y.sep_to_break_broken >= 2]),
            ("両側とも 抜けの足の前まで2回以上(0.6)", lambda y: two(y, "sep_to_break")))
    f = passed(d[d.group == "A"])
    f = f[f.first_plain == 1]
    listed = SL.passed(SL.load(slant_dir))
    listed = listed[(listed.period == SL.G.USE) & (listed.reading == "first") & (listed.group == "A")]
    touch = []
    for fname in SIZE_SETS:
        ladders, size = SL.FRAME_SETS[fname]
        known = pd.concat([base[size], listed[listed.ladder.map(SL.SIZE) == size]], ignore_index=True)
        for cut, fn in cuts:
            touch.append(SL.numbers(fn(f[f.ladder.isin(ladders)]), span, size, known, frame=fname, cut=cut))
    save(pd.DataFrame(touch), "tri_slant_touches.csv")

    keep = passed(d)
    cols = ["sep_touches_broken", "sep_touches_other", "first_plain", "width_bars", "height_pips", "height_atr", "touches_broken", "touches_other", "ladder", "group", "kind", "wedge_dir", "etype", "side", "time", "entry", "stop", "target", "rr_top", "rr_height",
            "line", "break_time", "shrink_ratio", "opp", "top_time", "stop_pips"]
    save(keep[cols], "tri_slant_entries.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        tables(sys.argv[2], sys.argv[3], sys.argv[4])
