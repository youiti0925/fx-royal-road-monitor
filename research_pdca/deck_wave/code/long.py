"""三角の辺のもう1つの引き方 `long`(点検 check/slant2 の後)。今の引き方 `near`(tri_slant.py)は変えない。
辺 = その側の直近6つの確定した山(谷)のどの2つを結んでもよい。1つ目の端の次の足から判断の足の前まで終値が線を
越えていない(first の読み)。所有者 M039 の言葉の通り: 端どうしが20本以上、端を除いて2回触れる(近ければよい)。
判断の足ごとに、各側の一番点の高い線を1本(点 = 触れた回数、同じなら端がより一番端の方、次に長い方)。
2本の収縮・抜け・戻り・K25・利益2倍は near と同じ。勝ち負けも、判断の足より後も計算しない。

読み(どれも決めない): 触れた幅 ATR×0.6 / ×0.3。M039 を両側に当てる(both)/ 抜けた側だけ(one。もう片側は生きている一番の線)。

使い方: python long.py run 出力フォルダ / python long.py tables 出力フォルダ 元の一覧 slantの出力 triの出力 bothの出力"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import both as B
import data as D
import filters as F
import scan as S
import slant as SL
import tables as T
import tri_slant as TS

SWINGS = 6                              # 直近いくつの山(谷)から選ぶか(依頼の数)
MIN_SPAN, MIN_TOUCH, GAP = 20, 2, 3     # M039: 端20本以上・端を除いて2回。GAP = 触れどうしを3本以上離す(AI)
WIDTHS = {"06": 0.6, "03": 0.3}         # 触れたとする幅 ATR×
NEEDS = {"both": "両側とも M039", "one": "抜けた側だけ M039"}
STAGES = ("1 M039を満たし生きている線(本)", "2 一番の線のまま終値で抜けた(K28と次の足)", "3 相手の側の線がある",
          "4 収縮して形が決まる", "5 抜けるまで中にいた・古すぎない・上の足が分かる")
CUTS = [("20本以上", "width_bars", 20), ("40本以上", "width_bars", 40), ("60本以上", "width_bars", 60),
        ("高さATR×3以上", "height_atr", 3), ("高さATR×5以上", "height_atr", 5)]


def pairs(c, a, val, piv, kp, width, swings=SWINGS, gap=GAP, margin=0.0):
    """上側の線の候補(下側は値段を逆にして渡す)。直近 swings 個の中で組める2点すべて。
    gap = 触れどうしを離す本数。margin = 終値が線+ATR×margin を越えたら死ぬ(long は 0)。
    戻り値: 1行=1本の線。start..end = 2点とも直近6つに入っている判断の足、death = 終値が初めて越えた足。"""
    n, m = len(c), len(piv)
    if m < 2:
        return pd.DataFrame(columns=["x1", "x2", "g", "start", "end", "death", "touches"])
    i = np.concatenate([np.arange(m - d) for d in range(1, swings) if m > d])
    j = np.concatenate([np.arange(m - d) + d for d in range(1, swings) if m > d])
    x1, x2 = piv[i], piv[j]
    y1 = val[x1]
    g = (val[x2] - y1) / (x2 - x1)
    later = np.where(i + swings < m, piv[np.minimum(i + swings, m - 1)] + kp, n - 1)
    start, end = piv[j] + kp + 1, np.minimum(later, n - 1)
    death = end + 1
    count, last = np.zeros(len(i), int), x1.copy()
    act = np.arange(len(i))[start <= end]
    t = 0
    while len(act):
        t += 1
        k = x1[act] + t
        line = y1[act] + g[act] * t
        live = k <= end[act]
        act, k, line = act[live], k[live], line[live]
        dead = c[k] > line + margin * a[k]
        death[act[dead]] = k[dead]
        near = (k <= x2[act]) & (val[k] >= line - width * a[k])
        hit = act[near]
        count[hit] += (k[near] - last[hit] >= gap)
        last[hit] = k[near]
        act = act[~dead]
    touches = np.maximum(count - 1, 0)          # 2つ目の端のまとまりは数えない(高値が線そのものなので必ず入る)
    p = pd.DataFrame(dict(x1=x1, x2=x2, g=g, y1=y1, start=start, end=end, death=death, touches=touches))
    return p[(p.death > p.x2) & (p.start <= p.end)].reset_index(drop=True)


def qualified(p):
    return (p.x2 - p.x1 >= MIN_SPAN) & (p.touches >= MIN_TOUCH)


def best(p, n, use, including):
    """足ごとの一番の線の行番号(-1 = 無し)。including=False は 1本前まで生きていた線(抜ける足を含む)、
    True はその足の終値も越えていない線。点: 触れた回数 > 端がより一番端 > 長い > 新しい(AI。K18 と M039 の読み)。"""
    out = np.full(n, -1)
    q = p[use]
    if not len(q):
        return out
    order = np.lexsort((q.x2.values, (q.x2 - q.x1).values, q.y1.values, q.touches.values))     # 点の低い順に塗る
    idx, lo = q.index.values[order], q.start.values[order]
    hi = np.minimum(q.death.values - (1 if including else 0), q.end.values)[order]
    for r, a, b in zip(idx.tolist(), lo.tolist(), hi.tolist()):
        if b >= a:
            out[a:b + 1] = r
    return out


def shape_at(L, up, dn, b, tol, shrink):
    """上の線 up・下の線 dn(値段の向きはそのまま)で、b の時に形があるか。戻り値: (理由, dict)。"""
    x1, x2, y1, y2 = up[0], up[1], dn[0], dn[1]
    if not (x1 < y2 and y1 < x2):
        return "cross", None
    conv, dhi, dlo, x0, w0, we = TS.geometry(L, x1, x2, y1, y2, tol, shrink)
    if not conv:
        return "shape", None
    gu, gd = (L.h[x2] - L.h[x1]) / (x2 - x1), (L.l[y2] - L.l[y1]) / (y2 - y1)
    line = lambda i: L.h[x1] + gu * (i - x1)
    under = lambda i: L.l[y1] + gd * (i - y1)
    return "", dict(dhi=float(dhi), dlo=float(dlo), s0=int(x0), xe=int(max(x2, y2)), w0=float(w0), we=float(we),
                    line=line, under=under)


class Long(TS.Tri):
    def lines(self, width):
        """向きを直した足で、上側・下側の線の候補。"""
        if not hasattr(self, "_lines"):
            self._lines = {}
        if width not in self._lines:
            L, kp = self.L, self.p["kp"]
            self._lines[width] = (pairs(L.c, L.a, L.h, self.ph, kp, width),
                                  pairs(-L.c, L.a, -L.l, self.pl, kp, width))
        return self._lines[width]

    def scan_long(self, width, need, funnel, first_bar=None, last_bar=None, shrink=TS.SHRINK):
        L, p = self.L, self.p
        m, n = p["margin"], len(L.c)
        up, dn = self.lines(width)
        qu, qd = qualified(up), qualified(dn)
        bu = best(up, n, qu, including=False)
        bd = best(dn, n, qd if need == "both" else np.ones(len(dn), bool), including=True)
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        first = first if first_bar is None else max(first, first_bar)
        last = n - 1 if last_bar is None else min(n - 1, last_bar)
        nxt = np.r_[(L.c[1:] > L.c[:-1]) & (L.c[1:] > L.o[1:]), False]
        funnel[0] += int((qu & (up.start < last) & (up.end >= first)).sum())
        U, Dn = up[["x1", "x2", "g"]].to_numpy(), dn[["x1", "x2"]].to_numpy()
        death = up.death.to_numpy()
        self.neg_l, self.neg_c = -L.l, -L.c
        rows, seen = [], set()
        for b in (np.nonzero(bu[first:last] >= 0)[0] + first).tolist():
            r = int(bu[b])
            a1, a2 = int(U[r, 0]), int(U[r, 1])
            if death[r] != b or not (nxt[b] and L.c[b] > L.h[a1] + U[r, 2] * (b - a1) + m * L.a[b]):
                continue
            funnel[1] += 1
            if bd[b] < 0:
                continue
            funnel[2] += 1
            c1, c2 = int(Dn[bd[b], 0]), int(Dn[bd[b], 1])
            tol = p["tol"] * L.a[b]
            why, sh = shape_at(L, (a1, a2), (c1, c2), b, tol, shrink)
            if why:
                continue
            kind = TS.kind_of(sh["dhi"], sh["dlo"], tol)
            line, under, s0, xe = sh["line"], sh["under"], sh["s0"], sh["xe"]
            if not kind or not line(b) > under(b):
                continue
            funnel[3] += 1
            st = int(self.st[self.j[b]])
            span = np.arange(s0, b)
            if st == 0 or (a1, a2, c1, c2) in seen or b - xe > p["ext"] * (xe - s0) \
                    or (L.c[span] > line(span) + m * L.a[span]).any() or (L.c[span] < under(span) - m * L.a[span]).any():
                continue
            seen.add((a1, a2, c1, c2))
            funnel[4] += 1
            rows += self.entries(st, b, kind, sh, (a1, a2, c1, c2), up.touches[r], dn.touches[int(bd[b])])
        return rows

    def entries(self, st, b, kind, sh, key, t_up, t_dn):
        L = self.L
        a1, a2, c1, c2 = key
        line, under, s0, xe = sh["line"], sh["under"], sh["s0"], sh["xe"]
        height = float(L.h[s0:b].max() - L.l[s0:b].min())
        hit = dict(pattern=kind, line=line, pts=dict(A=a1, N=a2, B1=c1, R=c2), bottom=L.l[c1:b + 1].min(),
                   stop_ref=min(under(b), L.l[c2:b + 1].min()), height=sh["w0"], width=xe - s0)
        more = dict(group="A" if st == 1 else "B", kind=kind, brk_i=b, break_time=str(pd.Timestamp(self.Lb.end[b])),
                    shrink_ratio=round(sh["we"] / sh["w0"], 3), width_bars=b - s0, height_atr=height / float(L.a[b]),
                    height_pips=height / D.pip_size(self.mk.pair), span_broken=a2 - a1, span_other=c2 - c1,
                    touches_broken=int(t_up), touches_other=int(t_dn),
                    wedge_dir="" if kind != "WEDGE" else ("上向き" if (sh["dhi"] > 0) == (self.s > 0) else "下向き"),
                    **{"q_" + k: int(v) for k, v in zip(("h1", "h2", "l1", "l2"), key)})
        out = []
        r = self.tri_row("break", b + 1, hit, b, more)
        if r:
            out.append(r)
        if st == 1:
            back = self.back_to_line(hit, b, st, more)
        else:
            back = self.back_against(hit, b, more)
        if back:
            out.append(back)
        return out

    def back_against(self, hit, b, more):
        """逆へ抜けた後の戻り。反発の時に上の足がまだ逆なら B、抜けた向きに変わっていれば C(K08 の組分けは slant と同じ)。"""
        L, p = self.L, self.p
        line, stop0 = hit["line"], hit["stop_ref"] - p["buf"] * L.a[b + 1]
        left = False
        for u in range(b + 1, min(b + int(max(p["rwait"] * hit["width"], 1)) + 1, len(L.c))):
            lv, a, st = line(u), L.a[u], int(self.st[self.j[u]])
            if L.l[u] <= stop0 or L.c[u] < lv - p["margin"] * a or st == 0:
                return None
            if left and u > b + 1 and L.l[u] <= lv + p["touch"] * a and L.c[u] > lv and L.c[u] > L.o[u] \
                    and L.c[u] > L.c[u - 1]:
                return self.tri_row("return", u, hit, b, dict(more, group="B" if st == -1 else "C"))
            if L.l[u] > lv + p["away"] * a:
                left = True
        return None

    def both_scenes(self, width, need, first_bar=None, last_bar=None, shrink=TS.SHRINK):
        """両側の予約(s=1 だけ)。2本とも生きていて、値段が中にある最初の足。"""
        L, p = self.L, self.p
        m, n = p["margin"], len(L.c)
        up, dn = self.lines(width)
        qu, qd = qualified(up), qualified(dn)
        sets = [(qu, qd)] if need == "both" else [(qu, np.ones(len(dn), bool)), (np.ones(len(up), bool), qd)]
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        first = first if first_bar is None else max(first, first_bar)
        last = n if last_bar is None else min(n, last_bar)
        U, Dn = up[["x1", "x2"]].to_numpy(), dn[["x1", "x2"]].to_numpy()
        found = {}
        for use_u, use_d in sets:
            bu, bd = best(up, n, use_u, True), best(dn, n, use_d, True)
            for b in (np.nonzero((bu[first:last] >= 0) & (bd[first:last] >= 0))[0] + first).tolist():
                key = (int(U[bu[b], 0]), int(U[bu[b], 1]), int(Dn[bd[b], 0]), int(Dn[bd[b], 1]))
                if key in found and found[key]["b"] <= b:
                    continue
                a1, a2, c1, c2 = key
                tol = p["tol"] * L.a[b]
                why, sh = shape_at(L, (a1, a2), (c1, c2), b, tol, shrink)
                if why:
                    continue
                dhi, dlo, s0, xe = sh["dhi"], sh["dlo"], sh["s0"], sh["xe"]
                sym, flat_h, flat_l = dhi < -tol and dlo > tol, abs(dhi) <= tol, abs(dlo) <= tol
                wedge = (dhi > tol and dlo > tol) or (dhi < -tol and dlo < -tol)
                kind = "SYM" if sym else "WEDGE" if wedge else "FLAT_TOP" if flat_h and dlo > tol else \
                    "FLAT_BOTTOM" if flat_l and dhi < -tol else ""
                u, v = sh["line"](b), sh["under"](b)
                span = np.arange(s0, b + 1)
                if not kind or not (u > v and v <= L.c[b] <= u) or b - xe > p["ext"] * (xe - s0) \
                        or (L.c[span] > sh["line"](span) + m * L.a[span]).any() \
                        or (L.c[span] < sh["under"](span) - m * L.a[span]).any():
                    continue
                found[key] = dict(kind=kind, b=b, s0=s0, upper=float(u), lower=float(v),
                                  high=float(L.h[s0:b + 1].max()), low=float(L.l[s0:b + 1].min()),
                                  q_h1=a1, q_h2=a2, q_l1=c1, q_l2=c2, touches_up=int(up.touches[bu[b]]),
                                  touches_down=int(dn.touches[bd[b]]), first_plain=1)
        return [found[k] for k in sorted(found, key=lambda k: (found[k]["b"], k))]


def name_of(w, need):
    return f"{w}_{need}"


def find(mk, htf, ltf, w, need, news=None, first_bar=None, last_bar=None):
    news = news or F.News(mk.pair)
    funnel, rows = [0] * len(STAGES), []
    for s in (1, -1):
        rows += Long(mk, htf, ltf, s, dict(S.P), news).scan_long(WIDTHS[w], need, funnel, first_bar, last_bar)
    d = pd.DataFrame(rows)
    if len(d):
        d = d.sort_values(["time", "side", "group", "etype"], kind="stable") \
             .drop_duplicates(["group", "etype", "side", "time"]).reset_index(drop=True)
    return d, funnel


def find_both(mk, htf, ltf, w, need, news=None, first_bar=None, last_bar=None):
    sh = Long(mk, htf, ltf, 1, dict(S.P), news or F.News(mk.pair))
    scenes = sh.both_scenes(WIDTHS[w], need, first_bar, last_bar)
    one = B.Both(mk, htf, ltf, 1, dict(S.P), sh.news)
    return pd.DataFrame([one.scene(g) for g in scenes])


def _job(a):
    out, htf, ltf = a
    mk, news = D.Market(), None
    news = F.News(mk.pair)
    sides = [Long(mk, htf, ltf, s, dict(S.P), news) for s in (1, -1)]      # 線の候補は幅ごとに1回だけ作る
    one = B.Both(mk, htf, ltf, 1, dict(S.P), news)
    for w in WIDTHS:
        for need in NEEDS:
            funnel, rows = [0] * len(STAGES), []
            for sh in sides:
                rows += sh.scan_long(WIDTHS[w], need, funnel)
            d = pd.DataFrame(rows)
            if len(d):
                d = d.sort_values(["time", "side", "group", "etype"], kind="stable") \
                     .drop_duplicates(["group", "etype", "side", "time"]).reset_index(drop=True)
            tag = f"USDJPY_{htf}-{ltf}_{name_of(w, need)}"
            d.to_pickle(Path(out) / f"{tag}.pkl")
            pd.Series(funnel, index=STAGES).to_pickle(Path(out) / f"{tag}_funnel.pkl")
            pd.DataFrame([one.scene(g) for g in sides[0].both_scenes(WIDTHS[w], need)]) \
                .to_pickle(Path(out) / f"{tag}_scenes.pkl")
    return f"{htf}-{ltf}"


def run(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    jobs = [(str(out), h, l) for h, l in SL.BIG + SL.SMALL]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 3))) as ex:
        for name in ex.map(_job, jobs):
            print(name, flush=True)


# ---------------------------------------------------------------- 表

def load(out, tag, what=""):
    parts = []
    for h, l in SL.BIG + SL.SMALL:
        x = pd.read_pickle(Path(out) / f"USDJPY_{h}-{l}_{tag}{what}.pkl")
        if len(x):
            parts.append(x.assign(ladder=f"{h}>{l}") if not what else x)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["ladder", "group", "kind"])


def passed(d):
    """A は元と同じ。B・C は型の高さで利益2倍(near の B と同じ)。"""
    if not len(d):
        return d
    a = T.gate(d[d.group == "A"], **T.BASE)
    b = T.gate(d[d.group != "A"], **dict(T.BASE, rr="rr_height", pull=False))
    return pd.concat([a, b], ignore_index=True)


GROUPS = {"A": "A 上の足の向きへ抜けた", "B": "B 逆へ抜けた(足さない)", "C": "C 逆へ抜けた後に上の足が変わった(足さない)"}
FRAMES = ("大: 4時間→15分", "大: 2組を合わせて", "小: 5分で入る2組を合わせて", "小: 3組を合わせて")


def funnel_once(per_ladder, rows):
    """段は入る足ごとに1回。1〜5段は入る足だけで決まるので、同じ入る足の足の組は先の1つ(15分は4時間、5分は1時間)。
    6・7段(行)は、同じ入る足の組を合わせて、同じ向き・時刻・入り方の行を1回。
    per_ladder: {足の組: 1〜5段の数}。rows: {段の名前: 行(ladder, side, time, etype)}。"""
    out = []
    for lt in dict.fromkeys(k.split(">")[1] for k in per_ladder):
        first = next(k for k in per_ladder if k.split(">")[1] == lt)
        r = dict(entry_frame=lt, **per_ladder[first])
        for name, x in rows.items():
            y = x[x.ladder.str.split(">").str[1] == lt] if len(x) else x
            r[name] = len(y.drop_duplicates(["side", "time", "etype"])) if len(y) else 0
        out.append(r)
    return out


def tables(out, cache_dir, slant_dir, tri_dir, both_dir):
    span = D.Market().span()
    base = TS.with_cont(cache_dir)
    sl = SL.passed(SL.load(slant_dir))
    sl = sl[(sl.period == SL.G.USE) & (sl.reading == "first") & (sl.group == "A")]
    tri = TS.passed(TS.load(tri_dir))
    tri = tri[(tri.group == "A") & (tri.first_plain == 1)]
    known = {k: pd.concat([base[k], sl[sl.ladder.map(SL.SIZE) == k], tri[tri.ladder.map(SL.SIZE) == k]],
                          ignore_index=True) for k in ("big", "small")}
    near_scenes = B.load(both_dir)
    near_scenes = near_scenes[near_scenes.kind.isin(B.TRIANGLES)]
    listed = {k: dict(base=base[k], slant_ret=sl[sl.ladder.map(SL.SIZE) == k], tri_slant=tri[tri.ladder.map(SL.SIZE) == k])
              for k in ("big", "small")}
    rows, funnel, sizes, both, entries = [], [], [], [], []
    for w in WIDTHS:
        for need, nname in NEEDS.items():
            tag = name_of(w, need)
            d = load(out, tag)
            keep = passed(d)
            entries.append(keep.assign(touch_width=w, need=need))
            per = {f"{h}>{l}": pd.read_pickle(Path(out) / f"USDJPY_{h}-{l}_{tag}_funnel.pkl").to_dict()
                   for h, l in SL.BIG + SL.SMALL}
            funnel += [dict(touch_width=w, need=nname, **r) for r in funnel_once(
                per, {"6 入りの行(全部の組)": d, "7 利益2倍と入らない決まりの後(全部の組)": keep})]
            sc = load(out, tag, "_scenes")
            for fname in FRAMES:
                ladders, size = SL.FRAME_SETS[fname]
                for g, gname in GROUPS.items():
                    x = keep[keep.ladder.isin(ladders) & (keep.group == g)] if len(keep) else keep
                    for kind in ("", *TS.KINDS):
                        y = x[x.kind == kind] if kind else x
                        lab = dict(touch_width=w, need=nname, frame=fname, group=gname,
                                   shape=TS.KINDS.get(kind, "3つ合わせて"))
                        rows.append(SL.numbers(y, span, size, known[size], **lab))
                    if g == "A" and len(x):
                        z = T.once_bar(x.assign(method="tri_long"))
                        q = {f"{c}_{t}": round(float(z[c].quantile(v)), 2)
                             for c in ("width_bars", "height_pips", "height_atr", "span_broken", "span_other")
                             for v, t in ((0.1, "p10"), (0.5, "median"), (0.9, "p90"))}
                        sizes.append(dict(touch_width=w, need=nname, frame=fname, cut="全部", scenes=len(z),
                                          per_week=round(len(z) / span[1], 2), per_day=round(len(z) / span[0], 3), **q))
                        for cut, col, lim in CUTS:
                            y = z[z[col] >= lim]
                            sizes.append(dict(touch_width=w, need=nname, frame=fname, cut=cut, scenes=len(y),
                                              per_week=round(len(y) / span[1], 2), per_day=round(len(y) / span[0], 3)))
                s = B.pick(sc, ladders, B.TRIANGLES) if len(sc) else sc
                r = dict(touch_width=w, need=nname, frame=fname, **B.stats(s, span, size, listed[size]))
                if len(s):
                    near = B.pick(near_scenes, ladders)
                    inside = np.zeros(len(s), bool)
                    for tf in s.ladder.str.split(">").str[1].unique():
                        mine = (s.ladder.str.split(">").str[1] == tf).to_numpy()
                        o = near[near.ladder.str.split(">").str[1] == tf]
                        a0, a1 = pd.to_datetime(o.shape_start).values, pd.to_datetime(o.time).values
                        b0, b1 = pd.to_datetime(s.shape_start).values, pd.to_datetime(s.time).values
                        inside[mine] = [bool(((a0 <= y) & (a1 >= x_)).any()) for x_, y in zip(b0[mine], b1[mine])]
                    r["overlaps_a_near_scene"] = int(inside.sum())
                    for kind, label in B.KINDS.items():
                        if kind in B.TRIANGLES:
                            r[f"scenes_{label}"] = int((s.kind == kind).sum())
                    r.update({f"{c}_median": round(float(s[c].median()), 2)
                              for c in ("width_bars", "height_pips", "height_atr")})
                both.append(r)
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    save(pd.DataFrame(rows), "long_counts.csv")
    save(pd.DataFrame(funnel), "long_funnel.csv")
    save(pd.DataFrame(sizes), "long_size.csv")
    save(pd.DataFrame(both), "long_both.csv")
    e = pd.concat([x for x in entries if len(x)], ignore_index=True)
    cols = ["touch_width", "need", "ladder", "group", "kind", "wedge_dir", "etype", "side", "time", "entry", "stop",
            "target", "rr_top", "rr_height", "line", "break_time", "width_bars", "height_pips", "height_atr",
            "span_broken", "span_other", "touches_broken", "touches_other", "opp"]
    save(e[cols], "long_entries.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        tables(*sys.argv[2:7])
