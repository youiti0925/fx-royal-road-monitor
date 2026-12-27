"""抜けの場面に「本物の抜けと、だましを分ける印」を記録の列として付ける(所有者 M217)。
入る・入らないは変えない。どの値も判断の足の終わりまでのデータだけで決まる(発表の予定は前から決まっている)。
**抜けが失敗したか、勝ったか負けたかは計算しない。**

使い方: python signs.py run 出力フォルダ slantの出力 triの出力 bothの出力 元の一覧フォルダ / python signs.py tables 出力フォルダ"""
import sys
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

# 数字は assumptions.py に書く。印は記録だけ
KP = S.P["kp"]           # 寄せの山谷の左右の本数(型の山谷と同じ。AI)
KD = S.P["kd"]           # 上の足の線にする山の左右の本数(M166)
NEAR = S.P["near"]       # 前の山を探す本数(AI)
POOL_ATR = B.POOL_ATR    # 線の先 ATR×1.0 以内(AI)
TOUCH = S.P["touch"]     # 線に触れた(AI)
BIG_BODY = 1.0           # 大きい実体 ATR倍(CORE K42)


class Ctx:
    def __init__(self):
        self.mk = D.Market()
        self.news = F.News("USDJPY")
        self.mem = {}

    def bars(self, tf, s):
        if (tf, s) not in self.mem:
            b = D.mirror(self.mk.bars(tf), s)
            self.mem[tf, s] = (b, D.pivots(b.h, b.l, KP), D.pivots(b.h, b.l, KD)[0])
        return self.mem[tf, s]


def through(x1, y1, x2, y2):
    g = (y2 - y1) / (x2 - x1) if x2 != x1 else 0.0
    return lambda i: y1 + g * (i - x1)


def flat(v):
    return lambda i: v + 0.0 * i


def measure(c, ladder, s, frame_tf, e, b, start, line, lower=None, pending=False, etype=""):
    """1つの場面の印。s は抜ける向き。b=抜けの足(線の足の番号)。pending=予約の注文(まだ抜けていない。b は判断の足)。"""
    htf, ltf = ladder.split(">")
    A, (ph, pl), _ = c.bars(frame_tf, s)
    L = c.bars(ltf, s)[0]
    n_end = b if pending else b - 1                        # 寄せを見る最後の足
    start = int(max(0, min(start, n_end)))
    i = np.arange(start, n_end + 1)
    a = float(A.a[b])
    at_b = float(line(b))
    out = {}
    # ---- K27(1) 寄せ
    build, rising, shrink, step, ratio = B.buildup(A.l, A.h, pl, start, n_end, KP, a)
    out.update(k27_lows_toward_line=rising, k27_range_shrinking=shrink, k27_buildup=build,
               low_step_atr=step, range_second_over_first=ratio)
    # ---- K27(2) 上の足と同じ向き
    Hb = c.mk.bars(htf)
    j = int(np.searchsorted(Hb.end, L.end[e], side="right")) - 1
    st = int(c.mk.state(htf, KD)[0][j]) * s
    out["k27_same_way_htf"] = {1: "yes", -1: "no", 0: "unknown"}[st]
    # ---- K27(3) 線の先の予約(代わり)
    ids = ph[(ph >= start - NEAR) & (ph < start) & (ph <= n_end - KP)]     # both.py と同じ1つの読み: 形より前の山だけ
    beyond = A.h[ids] - at_b
    prior = bool(((beyond > 0) & (beyond <= POOL_ATR * a)).any())
    to_round = float(np.floor(at_b / B.ROUND) + 1) * B.ROUND - at_b
    rnd = to_round <= POOL_ATR * a
    out.update(k27_prior_swing_beyond="yes" if prior else "no", k27_round_beyond="yes" if rnd else "no",
               k27_stop_pool="yes" if prior or rnd else "no")
    three = [out["k27_buildup"], out["k27_same_way_htf"], out["k27_stop_pool"]]
    out["k27_all_three"] = "no" if "no" in three else "unknown" if "unknown" in three else "yes"
    # ---- K28・K42・K43(予約の注文は抜けの足がまだ無いので空)
    if not pending:
        o, h, lo, cl = A.o[b], A.h[b], A.l[b], A.c[b]
        body = float((cl - o) / A.a[b - 1])
        wick = float(h - max(o, cl))
        out.update(k28_close_beyond_atr=float((cl - at_b) / a),
                   k28_next_bar_continued="yes" if A.c[b + 1] > cl and A.c[b + 1] > A.o[b + 1] else "no",
                   k42_break_body_atr=body, k42_body_1atr="yes" if body >= BIG_BODY else "no",
                   k42_wick_against_atr=wick / float(A.a[b - 1]),
                   k42_wick_longer_than_body="yes" if wick > abs(cl - o) else "no",
                   k43_entry="breakout" if etype == "break" else "retest")
    # ---- 数えるだけの印
    near = (A.h[i] >= line(i) - TOUCH * A.a[i]) & (A.c[i] <= line(i))
    out["touches"] = int((near & ~np.r_[False, near[:-1]]).sum())
    out["length_bars"] = len(i)
    out["width_atr"] = float((line(n_end) - lower(n_end)) / a) if lower else np.nan
    out["height_atr"] = float((A.h[i].max() - A.l[i].min()) / a)
    u = np.arange(start, n_end)                             # 次の足が判断の時までに閉じている物だけ
    over = A.c[u] > line(u)
    cont = (A.c[u + 1] > A.c[u]) & (A.c[u + 1] > A.o[u + 1])
    out["earlier_closes_beyond"] = int(over.sum())
    out["earlier_failed_closes"] = int((over & ~cont).sum())
    # ---- 時刻・指標・差・次の節目
    end = L.end[e]
    when = np.datetime64(pd.Timestamp(end), "ns")
    t = c.news.t
    k = int(np.searchsorted(t, when))
    gaps = [abs((t[x] - when) / np.timedelta64(1, "m")) for x in (k - 1, k) if 0 <= x < len(t)]
    ae = float(L.a[e])
    out.update(hour_utc=pd.Timestamp(end).hour, news_minutes=float(min(gaps)) if gaps else np.nan,
               spread_atr=float(c.mk.spread_at(end) / ae), round_next_atr=to_round / ae)
    H, _, hk = c.bars(htf, s)
    level = max(at_b, float(L.c[e])) if not pending else at_b
    cand = hk[(hk >= j - NEAR) & (hk <= j - KD)]
    cand = cand[H.h[cand] > level]
    alive = [H.h[q] for q in cand if not (H.c[q + 1:j + 1] > H.h[q]).any()]   # 終値でまだ越えていない山だけ
    out["htf_line_next_atr"] = float((min(alive) - level) / ae) if alive else np.nan
    return out


def rows_slant(c, folder):
    d = SL.passed(SL.load(folder))
    d = d[d.period == 60]
    for r in d.itertuples():
        htf, ltf = r.ladder.split(">")
        s = 1 if r.side == "long" else -1
        tf = ltf if r.frame == "ltf" else htf
        line = through(r.a_i, s * r.y0, r.a_i + 1, s * (r.y0 + r.slope))
        base = dict(method="slant_ret", group=f"{r.group} {r.reading}", ladder=r.ladder, side=r.side, time=r.time,
                    opp=r.opp, kind="線")
        yield dict(base, **measure(c, r.ladder, s, tf, int(r.i), int(r.brk_i), int(r.a_i), line, etype="retest"))


def rows_tri(c, folder):
    d = TS.passed(TS.load(folder))
    for r in d.itertuples():
        s = 1 if r.side == "long" else -1
        A = c.bars(r.ladder.split(">")[1], s)[0]
        up = through(r.q_h1, A.h[r.q_h1], r.q_h2, A.h[r.q_h2])
        dn = through(r.q_l1, A.l[r.q_l1], r.q_l2, A.l[r.q_l2])
        base = dict(method="tri_slant", group=r.group, ladder=r.ladder, side=r.side, time=r.time, opp=r.opp,
                    kind=TS.KINDS[r.kind])
        yield dict(base, **measure(c, r.ladder, s, r.ladder.split(">")[1], int(r.i), int(r.brk_i),
                                   min(r.q_h1, r.q_l1), up, dn, etype=r.etype))


def rows_base(c, cache_dir):
    """元の一覧の「抜けで入る」(反転の型と、押しの終わりの旗・三角。抜けた線に戻るは抜けで入らない)。"""
    cache = T.Cache(cache_dir)
    for ladders in (("H4>M15",), ("H1>M15",), ("H1>M5",), ("M15>M5",), ("M15>M1",)):
        d = T.base_rows(cache, ladders, ("reversal", "cont_pull"))
        d = T.once_bar(d[d.etype == "break"])
        for r in d.itertuples():
            s = 1 if r.side == "long" else -1
            ltf = r.ladder.split(">")[1]
            A = c.bars(ltf, s)[0]
            start, lower = int(r.p_A), None
            if r.pattern == "IHS":
                line = through(r.p_N, A.h[int(r.p_N)], r.p_N2, A.h[int(r.p_N2)])
            elif r.pattern == "DB":
                line = flat(A.h[int(r.p_N)])
            else:
                line = through(r.p_A, A.h[int(r.p_A)], r.p_N, A.h[int(r.p_N)])
                lower = through(r.p_B1, A.l[int(r.p_B1)], r.p_R, A.l[int(r.p_R)])
            base = dict(method="元の一覧の抜け", group=r.method, ladder=r.ladder, side=r.side, time=r.time, opp=r.opp,
                        kind=r.pattern)
            yield dict(base, **measure(c, r.ladder, s, ltf, int(r.i), int(r.break_i), start, line, lower, etype="break"))


def rows_both(c, folder):
    d = B.load(folder)
    d = B.uniq(d[d.kind.isin((*B.TRIANGLES, "SQUEEZE"))])       # 同じ場面は入る足ごとに1回
    for r in d.to_dict("records"):
        ltf = r["ladder"].split(">")[1]
        b, s0 = int(r["b"]), int(r["s0"])
        sq = r["kind"] == "SQUEEZE"
        for s, side in ((1, "上(買い)"), (-1, "下(売り)")):
            A = c.bars(ltf, s)[0]
            if sq:
                up = flat(s * (r["upper"] if s > 0 else r["lower"]))
                dn = flat(s * (r["lower"] if s > 0 else r["upper"]))
            else:
                h1, h2, l1, l2 = (int(r[k]) for k in ("q_h1", "q_h2", "q_l1", "q_l2"))
                if s < 0:                                   # 鏡にすると谷が山になる
                    h1, h2, l1, l2 = l1, l2, h1, h2
                up = through(h1, A.h[h1], h2, A.h[h2])
                dn = through(l1, A.l[l1], l2, A.l[l2])
            base = dict(method="both_sides", group=side, ladder=r["ladder"], side=side, time=r["time"], opp="",
                        kind=B.KINDS[r["kind"]])
            yield dict(base, **measure(c, r["ladder"], s, ltf, b, b, s0, up, dn, pending=True))


def run(out, slant_dir, tri_dir, both_dir, cache_dir):
    Path(out).mkdir(parents=True, exist_ok=True)
    c = Ctx()
    for name, rows in (("slant", rows_slant(c, slant_dir)), ("tri", rows_tri(c, tri_dir)),
                       ("base", rows_base(c, cache_dir)), ("both", rows_both(c, both_dir))):
        d = pd.DataFrame(list(rows))
        d.to_pickle(Path(out) / f"{name}.pkl")
        print(name, len(d), flush=True)


YESNO = ["k27_buildup", "k27_lows_toward_line", "k27_range_shrinking", "k27_same_way_htf", "k27_stop_pool",
         "k27_prior_swing_beyond", "k27_round_beyond", "k27_all_three", "k28_next_bar_continued", "k42_body_1atr",
         "k42_wick_longer_than_body", "k43_entry"]
NUMBERS = ["low_step_atr", "range_second_over_first", "k28_close_beyond_atr", "k42_break_body_atr",
           "k42_wick_against_atr", "touches", "length_bars", "width_atr", "height_atr", "earlier_closes_beyond",
           "earlier_failed_closes", "hour_utc", "news_minutes", "spread_atr", "round_next_atr", "htf_line_next_atr"]
SPLITS = {"touches": lambda x: np.select([x <= 1, x == 2], ["1回以下", "2回"], "3回以上"),
          "earlier_failed_closes": lambda x: np.select([x == 0, x == 1], ["0回", "1回"], "2回以上"),
          "news_minutes": lambda x: np.where(x <= F.NEWS_MIN, "60分以内", "60分より先")}


def fixed(method, group, sign):
    """入りの作りでいつも同じになる印には、その理由を書く。"""
    if method == "both_sides":
        return "抜ける前なので空" if sign.startswith(("k28", "k42", "k43")) else ""
    if sign == "k28_next_bar_continued":
        return "抜けの条件(K28)そのものなので必ず yes"
    if sign == "k27_same_way_htf" and (method == "元の一覧の抜け" or group.startswith("A")):
        return "上の足の向きが入りの条件なので必ず yes"
    if sign == "k27_same_way_htf" and group.startswith("B"):
        return "組 B は逆向きが条件なので必ず no"
    if sign == "news_minutes":
        return "指標の60分内は元から入らないので必ず60分より先"
    return ""


def tables(out):
    span = D.Market().span()
    d = pd.concat([pd.read_pickle(Path(out) / f"{n}.pkl") for n in ("slant", "tri", "base", "both")], ignore_index=True)
    d["size"] = d.ladder.map(SL.SIZE)
    d.loc[d.method == "both_sides", "kind_group"] = np.where(d.kind[d.method == "both_sides"] == B.KINDS["SQUEEZE"],
                                                            "もみ合い", "三角とウェッジ")
    d["kind_group"] = d["kind_group"].fillna("")
    filt, dist = [], []
    for (method, size, group, kg), x in d.groupby(["method", "size", "group", "kind_group"]):
        lab = dict(method=method, size=size, group=group, shapes=kg)
        x = x if method == "both_sides" else x.drop_duplicates(["side", "time"])
        total = len(x)

        def add(sign, value, y):
            wk = T.week_of(y.time).nunique() if len(y) else 0
            filt.append(dict(lab, sign=sign, value=value, by_construction=fixed(method, group, sign), scenes=len(y), share=round(len(y) / total, 3),
                             opportunities="" if method == "both_sides" else T.opps(y),
                             per_week=round(len(y) / span[1], 2), per_day=round(len(y) / span[0], 3),
                             weeks_none=span[1] - wk))

        add("全部", "", x)
        for col in YESNO:
            if col in x and x[col].notna().any():
                for v, y in x.groupby(x[col].fillna("空")):
                    add(col, v, y)
        for col, cut in SPLITS.items():
            v = x[col]
            names = pd.Series(cut(v.values), index=x.index).where(v.notna(), "unknown")
            for k, y in x.groupby(names):
                add(col, k, y)
        for col in NUMBERS:
            v = x[col].dropna() if col in x else pd.Series(dtype=float)
            if len(v):
                q = v.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(3).values
                dist.append(dict(lab, sign=col, n=len(v), unknown=total - len(v), p10=q[0], p25=q[1], median=q[2],
                                 p75=q[3], p90=q[4]))
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    save(pd.DataFrame(filt), "signs_counts.csv")
    save(pd.DataFrame(dist), "signs_distribution.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(*sys.argv[2:7])
    else:
        tables(sys.argv[2])
