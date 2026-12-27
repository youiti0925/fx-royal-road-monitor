"""三角の引き方 `long2`(点検 check/long の後)。`long`(long.py)は変えない。所有者の言葉にも資料にも無い手順を外した:
- 触れどうしを離すのは2本以上(long は3本)
- 相手の側の線は、順位の順に試して、収縮する物が出るまで探す(long は一番の1本だけ)
- 相手の線は、終値が ATR×0.3 以内なら越えていてもよい(long は1回も不可)。抜ける側の線は今まで通り1回も不可
- 山(谷)は直近10(long は6。**どちらも AI の仮定**)
- 平らな側の抜けも入れる
- 線の順は M039 の言葉の通り「傾きが急な方、端がより一番端の方」。読み `touch` は触れた回数が先(long の順)
- 収縮の幅は、2本の線がどちらもある所で測る(遅く始まる線を後ろへ延ばさない)。終わり÷始まりが 0.7 以下(読み 0.5 も)。
  これより大きい物(平行に近い)は外す
触れた幅は ATR×0.6。M039(端20本以上・端を除いて2回)を両側に当てる(both)/ 抜けた側だけ(one)の2つの読み。
勝ち負けも、判断の足より後も計算しない。

使い方: python long2.py run 出力フォルダ / python long2.py tables 出力フォルダ 元の一覧 slantの出力 triの出力"""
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
import long as G
import scan as S
import slant as SL
import tables as T
import tri_slant as TS

SWINGS, GAP, WIDTH = 10, 2, 0.6
NEEDS = G.NEEDS
RANKS = {"m039": "傾き・一番端(M039の言葉の順)", "touch": "触れた回数が先"}
RATIOS = {"07": 0.7, "05": 0.5}
KINDS = dict(TS.KINDS, FLATBREAK="平らな側の抜け")
STAGES = ("1 M039を満たし生きている線(本)", "2 一番の線のまま終値で抜けた(K28と次の足)", "3 相手の側の線がある",
          "4 収縮する相手がある", "5 古すぎない・上の足が分かる")
PARALLEL = "平行に近いので外した(後ろへ延ばせば通るが、2本がある所では通らない)"


def variant(need, rank, ratio):
    return f"{need}_{rank}_{ratio}"


def rank_order(p, rank):
    """点の低い順の行番号。p の y1 は「大きいほど端」(下の線は値段を逆にしてある)。"""
    span = (p.x2 - p.x1).values
    if rank == "m039":
        return np.lexsort((p.x2.values, span, p.y1.values, np.abs(p.g.values)))
    return np.lexsort((p.x2.values, span, p.y1.values, p.touches.values))


def best(p, n, use, order):
    """1本前まで生きていた線のうち一番の物(足ごと。-1=無し)。"""
    out = np.full(n, -1)
    ids = order[use[order]]
    lo = p.start.values[ids]
    hi = np.minimum(p.death.values, p.end.values)[ids]
    for r, a, b in zip(ids.tolist(), lo.tolist(), hi.tolist()):
        if b >= a:
            out[a:b + 1] = r
    return out


class Alive:
    """足 b の終値の時点でまだ生きている線を、順位の高い順に返す。"""

    def __init__(self, p, use, order):
        score = np.empty(len(p), int)
        score[order] = np.arange(len(p))
        ids = np.nonzero(use)[0]
        ids = ids[np.argsort(p.start.values[ids], kind="stable")]
        self.ids, self.start = ids, p.start.values[ids]
        self.lim = np.minimum(p.death.values - 1, p.end.values)[ids]
        self.score = score[ids]
        self.life = int(max((self.lim - self.start).max(), 0)) if len(ids) else 0

    def at(self, b):
        i, j = np.searchsorted(self.start, b - self.life), np.searchsorted(self.start, b, side="right")
        m = self.lim[i:j] >= b
        return self.ids[i:j][m][np.argsort(-self.score[i:j][m], kind="stable")]


def shape_at(L, up, dn, b, tol, shrink):
    """2本の形。幅は、2本ともある所(遅い方の1つ目の端)から遅い方の2つ目の端まで。
    戻り値: (理由, dict)。理由 "parallel" = 後ろへ延ばした測り方なら通るが、この測り方では通らない。"""
    (x1, x2), (y1, y2) = up, dn
    if not (x1 < y2 and y1 < x2):
        return "cross", None
    gu, gd = (L.h[x2] - L.h[x1]) / (x2 - x1), (L.l[y2] - L.l[y1]) / (y2 - y1)
    line = lambda i: L.h[x1] + gu * (i - x1)
    under = lambda i: L.l[y1] + gd * (i - y1)
    x0, xe = max(x1, y1), max(x2, y2)
    w0, we = line(x0) - under(x0), line(xe) - under(xe)
    dhi, dlo = L.h[x2] - L.h[x1], L.l[y2] - L.l[y1]
    kind = TS.kind_of(dhi, dlo, tol) or ("FLATBREAK" if abs(dhi) <= tol and dlo > tol else "")
    if not kind or not line(b) > under(b) or not (w0 > 0 and we > 0):
        return "shape", None
    if we > shrink * w0:
        first = min(x1, y1)
        old = line(first) - under(first)
        return ("parallel" if old > 0 and we <= shrink * old else "shape"), None
    return "", dict(kind=kind, dhi=float(dhi), dlo=float(dlo), s0=int(min(x1, y1)), xe=int(xe), w0=float(w0),
                    we=float(we), line=line, under=under)


class Long2(G.Long):
    def lines(self, margin):
        """margin=0 は抜ける側の線、0.3 は相手の線。"""
        if not hasattr(self, "_two"):
            self._two = {}
        if margin not in self._two:
            L, kp = self.L, self.p["kp"]
            kw = dict(width=WIDTH, swings=SWINGS, gap=GAP, margin=margin)
            self._two[margin] = (G.pairs(L.c, L.a, L.h, self.ph, kp, **kw),
                                 G.pairs(-L.c, L.a, -L.l, self.pl, kp, **kw))
        return self._two[margin]

    def scan2(self, need, rank, ratio, funnel, first_bar=None, last_bar=None):
        L, p = self.L, self.p
        m, n, shrink = p["margin"], len(L.c), RATIOS[ratio]
        up, dn = self.lines(0.0)[0], self.lines(m)[1]
        qu = G.qualified(up).to_numpy()
        qd = G.qualified(dn).to_numpy() if need == "both" else np.ones(len(dn), bool)
        bu = best(up, n, qu, rank_order(up, rank))
        partners = Alive(dn, qd, rank_order(dn, rank))
        first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
        first = first if first_bar is None else max(first, first_bar)
        last = n - 1 if last_bar is None else min(n - 1, last_bar)
        nxt = np.r_[(L.c[1:] > L.c[:-1]) & (L.c[1:] > L.o[1:]), False]
        funnel[STAGES[0]] += int((qu & (up.start.values < last) & (up.end.values >= first)).sum())
        U, Dn = up[["x1", "x2", "g"]].to_numpy(), dn[["x1", "x2"]].to_numpy()
        death = up.death.to_numpy()
        rows = []
        for b in (np.nonzero(bu[first:last] >= 0)[0] + first).tolist():
            r = int(bu[b])
            a1, a2 = int(U[r, 0]), int(U[r, 1])
            if death[r] != b or not (nxt[b] and L.c[b] > L.h[a1] + U[r, 2] * (b - a1) + m * L.a[b]):
                continue
            funnel[STAGES[1]] += 1
            found = partners.at(b)
            if not len(found):
                continue
            funnel[STAGES[2]] += 1
            tol, parallel, sh = p["tol"] * L.a[b], False, None
            for q in found.tolist():
                c1, c2 = int(Dn[q, 0]), int(Dn[q, 1])
                why, sh = shape_at(L, (a1, a2), (c1, c2), b, tol, shrink)
                if not why:
                    break
                parallel |= why == "parallel"
            if sh is None:
                funnel[PARALLEL] += int(parallel)
                continue
            funnel[STAGES[3]] += 1
            st = int(self.st[self.j[b]])
            if st == 0 or b - sh["xe"] > p["ext"] * (sh["xe"] - sh["s0"]):
                continue
            funnel[STAGES[4]] += 1
            got = self.entries(st, b, sh["kind"], sh, (a1, a2, c1, c2), up.touches[r], dn.touches[q])
            rows += got
        return rows


def collect(sides, need, rank, ratio, first_bar=None, last_bar=None):
    funnel = dict.fromkeys(STAGES + (PARALLEL,), 0)
    rows = []
    for sh in sides:
        rows += sh.scan2(need, rank, ratio, funnel, first_bar, last_bar)
    d = pd.DataFrame(rows)
    if len(d):
        d = d.sort_values(["time", "side", "group", "etype"], kind="stable") \
             .drop_duplicates(["group", "etype", "side", "time"]).reset_index(drop=True)
    return d, funnel


def make_sides(mk, htf, ltf, news=None):
    news = news or F.News(mk.pair)
    return [Long2(mk, htf, ltf, s, dict(S.P), news) for s in (1, -1)]


def find(mk, htf, ltf, need, rank, ratio, first_bar=None, last_bar=None):
    return collect(make_sides(mk, htf, ltf), need, rank, ratio, first_bar, last_bar)


def _job(a):
    out, htf, ltf = a
    sides = make_sides(D.Market(), htf, ltf)
    for need in NEEDS:
        for rank in RANKS:
            for ratio in RATIOS:
                d, funnel = collect(sides, need, rank, ratio)
                tag = f"USDJPY_{htf}-{ltf}_{variant(need, rank, ratio)}"
                d.to_pickle(Path(out) / f"{tag}.pkl")
                pd.Series(funnel).to_pickle(Path(out) / f"{tag}_funnel.pkl")
    return f"{htf}-{ltf}"


def run(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 3))) as ex:
        for name in ex.map(_job, [(str(out), h, l) for h, l in SL.BIG + SL.SMALL]):
            print(name, flush=True)


# ---------------------------------------------------------------- 表

TOTAL_FRAMES = (("大: 4時間→15分だけ", ("H4>M15",), "big"), ("大: 2組を合わせて", ("H4>M15", "H1>M15"), "big"),
                ("小: 5分で入る2組", ("H1>M5", "M15>M5"), "small"),
                ("小: 1分も入れて3組", ("H1>M5", "M15>M5", "M15>M1"), "small"))


def linked(d):
    """底が同じ(押しの底か、戻りの底)入りをつないで1つの場面にする。check/slant/total.py の数え方そのまま。"""
    par = {}

    def find(z):
        par.setdefault(z, z)
        while par[z] != z:
            par[z] = par[par[z]]
            z = par[z]
        return z

    for side, a, b in zip(d.side, d.opp, d.opp_ret):
        par[find((side, a))] = find((side, b))
    return len({find((side, a)) for side, a in zip(d.side, d.opp)})


def totals(cache_dir, slant_dir, tri_dir, long2, span):
    """点検役 check/slant/total.py と同じ数え方: 同じ向き・時刻は1回、同じ底でつながる場面は1つ。組Aだけ。"""
    ok = lambda d: T.gate(d, **T.BASE)
    sl = SL.load(slant_dir)
    sl = ok(sl[(sl.period == SL.G.USE) & (sl.reading == "first") & (sl.group == "A")])
    tri = TS.load(tri_dir)
    tri = ok(tri[(tri.group == "A") & (tri.first_plain == 1)]).assign(opp_ret=lambda x: x.opp)
    base = {}
    for h, l in SL.BIG + SL.SMALL:
        x = pd.read_pickle(Path(cache_dir) / f"USDJPY_{h}-{l}_base.pkl")
        base[f"{h}>{l}"] = x.assign(ladder=f"{h}>{l}", opp_ret=x.opp)
    rows = []
    for fname, lads, size in TOTAL_FRAMES:
        for flags, methods in (("旗なし", ("reversal", "line_htf")), ("旗あり", ("reversal", "line_htf", "cont_pull"))):
            b = [ok(base[k][base[k].method.isin(methods)]) for k in lads]
            s_ = sl[sl.ladder.isin(lads)]
            near = tri[tri.ladder.isin(lads)]
            mixes = [("元だけ", b), ("元+slant", b + [s_]), ("元+slant+near三角", b + [s_, near])]
            for tag, y in long2.items():
                new = y[y.ladder.isin(lads)]
                mixes += [(f"元+slant+long2[{tag}]", b + [s_, new]), (f"元+slant+near+long2[{tag}]", b + [s_, near, new])]
            for mix, parts in mixes:
                d = pd.concat([x for x in parts if len(x)], ignore_index=True)
                u = d.sort_values("time", kind="stable").drop_duplicates(["side", "time"])
                n = linked(u)
                rows.append(dict(frame=fname, flags=flags, mix=mix, entries=len(u), scenes=n,
                                 per_week=round(n / span[1], 2), per_day=round(n / span[0], 3),
                                 weeks_none=T.weeks_none(u, span)))
    return pd.DataFrame(rows)


def tables(out, cache_dir, slant_dir, tri_dir):
    span = D.Market().span()
    base = TS.with_cont(cache_dir)
    sl = SL.passed(SL.load(slant_dir))
    sl = sl[(sl.period == SL.G.USE) & (sl.reading == "first") & (sl.group == "A")]
    tri = TS.passed(TS.load(tri_dir))
    tri = tri[(tri.group == "A") & (tri.first_plain == 1)]
    known = {k: pd.concat([base[k], sl[sl.ladder.map(SL.SIZE) == k], tri[tri.ladder.map(SL.SIZE) == k]],
                          ignore_index=True) for k in ("big", "small")}
    rows, funnel, entries, in_total = [], [], [], {}
    for need, nname in NEEDS.items():
        for rank, rname in RANKS.items():
            for ratio, limit in RATIOS.items():
                tag = variant(need, rank, ratio)
                d = G.load(out, tag)
                keep = G.passed(d)
                lab = dict(need=nname, rank=rname, ratio_limit=limit)
                per = {f"{h}>{l}": pd.read_pickle(Path(out) / f"USDJPY_{h}-{l}_{tag}_funnel.pkl").to_dict()
                       for h, l in SL.BIG + SL.SMALL}
                funnel += [dict(lab, **r) for r in G.funnel_once(
                    per, {"6 入りの行(全部の組)": d, "7 利益2倍と入らない決まりの後(全部の組)": keep})]
                entries.append(keep.assign(need=need, rank=rank, ratio_limit=limit))
                for fname in G.FRAMES:
                    ladders, size = SL.FRAME_SETS[fname]
                    for g, gname in G.GROUPS.items():
                        x = keep[keep.ladder.isin(ladders) & (keep.group == g)] if len(keep) else keep
                        for kind in ("", *KINDS):
                            y = x[x.kind == kind] if kind else x
                            r = SL.numbers(y, span, size, known[size], **lab, frame=fname, group=gname,
                                           shape=KINDS.get(kind, "全部"))
                            if len(y) and not kind:
                                z = T.once_bar(y.assign(method="long2"))
                                r.update({f"{c}_median": round(float(z[c].median()), 2)
                                          for c in ("width_bars", "height_pips", "height_atr", "shrink_ratio")})
                            rows.append(r)
                if ratio == "07":
                    a = keep[keep.group == "A"]
                    in_total[f"{need}_{rank}"] = a.assign(opp_ret=a.opp)
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    save(pd.DataFrame(rows), "long2_counts.csv")
    save(pd.DataFrame(funnel), "long2_funnel.csv")
    save(totals(cache_dir, slant_dir, tri_dir, in_total, span), "long2_total.csv")
    e = pd.concat([x for x in entries if len(x)], ignore_index=True)
    cols = ["need", "rank", "ratio_limit", "ladder", "group", "kind", "etype", "side", "time", "entry", "stop",
            "target", "rr_top", "rr_height", "line", "break_time", "width_bars", "height_pips", "height_atr",
            "shrink_ratio", "span_broken", "span_other", "touches_broken", "touches_other", "opp"]
    save(e[(e.ratio_limit == RATIOS["07"]) & (e.ladder.map(SL.SIZE) == "big")][cols], "long2_entries_big.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        tables(*sys.argv[2:6])
