"""組Aの入り1つずつに、判断の時の「逆らい方」を記録して、読みごとの回数を出す(所有者 M223・M224)。
どの読みも決めない。元の一覧と scan.py は変えない。勝ち負けも、判断の足より後も計算しない。

記録(どれも判断の時までに閉じた足だけ):
- 向き: 1時間・4時間・日足・週足を study の決まりで(data.states。押し安値/戻り高値を終値で割るまで同じ。kd=5)
- 押しの深さ: 前の波 = 向きを決めている線(押し安値/戻り高値。data.states が次に見る山谷)から、
  その向きで一番伸びた所まで(上の足の閉じた足)。深さ = (波の端 − 端の後の一番深いひげ) ÷ 波の高さ。
  1.0 = 全部戻した。今の深さ(判断の足の終値)も残す。上の足が逆・不明の時は測らない(空)。
- 押しの長さ ÷ 波の長さ: 上の足の本数(端から今まで ÷ 線の山谷から端まで)。
- 25EMA(本数は study の記録と同じ 25。AI)の向きの側か: 入る値段が、閉じた最後の足の EMA より向きの側。

使い方: python against.py 元の一覧 slantの出力 triの出力 long2の出力"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import data as D
import long2 as N
import scan as S
import slant as SL
import tables as T
import tri_slant as TS

KD, EMA_N = S.P["kd"], 25
TFS = ("H1", "H4", "D", "W")
CUTS = (0.5, 0.618, 0.786, 1.0)
BIG_FRAMES = (("大: 4時間→15分だけ", ("H4>M15",)), ("大: 2組を合わせて", ("H4>M15", "H1>M15")))
SMALL_FRAMES = (("小: 5分で入る2組", ("H1>M5", "M15>M5")), ("小: 1分も入れて3組", ("H1>M5", "M15>M5", "M15>M1")))


def lists(cache_dir, slant_dir, tri_dir, long_dir):
    """組Aの入り。{名前: 行}。"""
    ok = lambda d: T.gate(d, **T.BASE)
    lads = [f"{h}>{l}" for h, l in SL.BIG + SL.SMALL]
    parts = []
    for h, l in SL.BIG + SL.SMALL:
        x = pd.read_pickle(Path(cache_dir) / f"USDJPY_{h}-{l}_base.pkl")
        parts.append(x[x.method.isin(("reversal", "line_htf", "cont_pull"))].assign(ladder=f"{h}>{l}"))
    base = ok(pd.concat(parts, ignore_index=True))
    sl = SL.load(slant_dir)
    sl = ok(sl[(sl.period == SL.G.USE) & (sl.reading == "first") & (sl.group == "A")])
    tri = TS.load(tri_dir)
    tri = ok(tri[(tri.group == "A") & (tri.first_plain == 1)])
    out = {"元の一覧": base, "斜めの線(first)": sl, "三角 near": tri}
    for need, name in (("both", "三角 long2 両側"), ("one", "三角 long2 抜けた側")):
        d = N.G.load(long_dir, N.variant(need, "m039", "07"))
        out[name] = ok(d[d.group == "A"])
    out = {k: v[v.ladder.isin(lads)].assign(opp_ret=lambda x: x.opp_ret if "opp_ret" in x else x.opp)
           for k, v in out.items()}
    out["元+斜め+near"] = pd.concat([out["元の一覧"], out["斜めの線(first)"], out["三角 near"]], ignore_index=True)
    out["元+斜め+near+long2両側"] = pd.concat([out["元+斜め+near"], out["三角 long2 両側"]], ignore_index=True)
    return out


def trace(b, k=KD):
    """data.states と同じ順にたどり、足ごとに (向き, 線の山谷の位置, 波の端の足の位置) を残す。
    線の山谷 = 次に割る/超えるを見る押し安値(戻り高値)。足 i の値は i までの足だけで決まる。無い時は -1。"""
    ph, pl = D.pivots(b.h, b.l, k)
    size = len(b.c)
    st, at, far = np.zeros(size, int), np.full(size, -1), np.full(size, -1)
    v, ext, nh, nl = 0, 0, 0, 0
    for i in range(size):
        while nh < len(ph) and ph[nh] + k <= i:
            nh += 1
        while nl < len(pl) and pl[nl] + k <= i:
            nl += 1
        if v == 0:
            if nh and b.c[i] > b.h[ph[nh - 1]]:
                v, ext = 1, i
            elif nl and b.c[i] < b.l[pl[nl - 1]]:
                v, ext = -1, i
        elif v == 1:
            if b.h[i] > b.h[ext]:
                ext = i
            x = np.searchsorted(pl[:nl], ext) - 1
            if x >= 0 and b.c[i] < b.l[pl[x]]:
                v, ext = -1, ext + int(np.argmin(b.l[ext:i + 1]))
        else:
            if b.l[i] < b.l[ext]:
                ext = i
            x = np.searchsorted(ph[:nh], ext) - 1
            if x >= 0 and b.c[i] > b.h[ph[x]]:
                v, ext = 1, ext + int(np.argmax(b.h[ext:i + 1]))
        if v:
            piv, m = (pl, nl) if v > 0 else (ph, nh)
            x = int(np.searchsorted(piv[:m], ext)) - 1
            st[i], far[i], at[i] = v, ext, (piv[x] if x >= 0 else -1)
    return st, at, far


def deciding(b, tr, n):
    """閉じた足 n 本の時の (向き, 線の足の位置, 線の値段, 波の端の足の位置)。tr = trace(b)。"""
    v, at, ext = (int(x[n - 1]) for x in tr)
    if v == 0:
        return 0, None, None, None
    if at < 0:
        return v, None, None, ext
    return v, at, float(b.l[at] if v > 0 else b.h[at]), ext


class Frames:
    def __init__(self, mk):
        self.mk, self.cache = mk, {}

    def get(self, tf):
        if tf not in self.cache:
            b = self.mk.bars(tf)
            self.cache[tf] = (b, self.mk.state(tf, KD)[0], S.ema(b.c, EMA_N))
        return self.cache[tf]

    def leg(self, tf, n):
        if (tf, "t") not in self.cache:
            b, st, _ = self.get(tf)
            self.cache[tf, "t"] = trace(b)
            assert (self.cache[tf, "t"][0] == st).all()                       # data.states と同じ向き
        return deciding(self.get(tf)[0], self.cache[tf, "t"], n)


def record(fr, r):
    htf, ltf = r.ladder.split(">")
    s = 1 if r.side == "long" else -1
    L = fr.mk.bars(ltf)
    e = int(r.i)
    when, close = L.end[e], L.c[e]
    out = {}
    for tf in dict.fromkeys(TFS + (htf,)):                                    # 15分が上の足の組は M15 も
        b, st, em = fr.get(tf)
        n = int(np.searchsorted(b.end, when, side="right"))
        out[f"dir_{tf}_same"] = int(st[n - 1]) * s if n else 0                # 1=同じ向き -1=逆 0=不明
        out[f"ema_{tf}_side"] = int(n > 0 and s * (close - em[n - 1]) > 0)
    out.update(htf_ema_side=out[f"ema_{htf}_side"], leg_start=np.nan, leg_end=np.nan, leg_start_time="",
               leg_end_time="", depth=np.nan, depth_now=np.nan, time_ratio=np.nan)
    H = fr.get(htf)[0]
    n = int(np.searchsorted(H.end, when, side="right"))
    if not n or out[f"dir_{htf}_same"] != 1:                                  # 上の足が逆・不明なら波は測らない
        return out
    _, at, start, ext = fr.leg(htf, n)
    if at is None:
        return out
    end = H.h[ext] if s > 0 else H.l[ext]
    height = s * (end - start)
    if not height > 0:
        return out
    x, y = np.searchsorted(L.t, [H.t[ext], H.end[ext]])                       # 端の足の中の、端を付けた下の足
    inside = L.h[x:y] if s > 0 else -L.l[x:y]
    top = x + int(np.argmax(inside))
    after = (L.l if s > 0 else L.h)[top + 1:e + 1]
    deep = (after.min() if s > 0 else after.max()) if len(after) else close
    now_bar = int(np.searchsorted(H.t, L.t[e], side="right")) - 1
    out.update(leg_start=float(start), leg_end=float(end), leg_start_time=str(pd.Timestamp(H.t[at])),
               leg_end_time=str(pd.Timestamp(H.t[ext])), depth=float(s * (end - deep) / height),
               depth_now=float(s * (end - close) / height), time_ratio=float((now_bar - ext) / max(ext - at, 1)))
    return out


def readings():
    """(名前, 出どころ, 絞り方)。どれも決めない。"""
    no = lambda d: d.dir_D_same != -1
    out = [("今のまま", "—", lambda d: np.ones(len(d), bool)),
           ("日足が逆でない", "資料 K08・K07(日足を上の足に数えるかは K12 で所有者に未確認)", no),
           ("日足と4時間が同じ向き", "資料 K08・K07(食い違いの扱いは K12・K11 で所有者に未確認)",
            lambda d: (d.dir_D_same == 1) & (d.dir_H4_same == 1)),
           ("日足と週足が同じ向き", "資料 K07(週足も見る)。条件にするのは AI の仮定",
            lambda d: (d.dir_D_same == 1) & (d.dir_W_same == 1))]
    src = {0.5: "資料 K31(フィボ 50-61.8%。元のスライド2つには無い)。上限にする読みは AI",
           0.618: "資料 K31。上限にする読みは AI", 0.786: "資料 K53(78.6% は損切りの場所)・所有者 M176。上限にする読みは AI",
           1.0: "資料 K14(押し安値を割るまで続く)に近い。上限にする読みは AI"}
    for c in CUTS:
        out.append((f"戻し {c * 100:g}%以下", src[c], lambda d, c=c: d.depth <= c))
    out.append(("押しが波より短い(本数)", "AI の仮定(資料に無い)", lambda d: d.time_ratio < 1))
    out.append(("上の足の 25EMA の向きの側", "資料 K50(移動平均がトレンドの側を支える)。25本は AI",
                lambda d: d.htf_ema_side == 1))
    for c in CUTS:
        out.append((f"日足が逆でない + 戻し {c * 100:g}%以下", "上の2つの組み合わせ", lambda d, c=c: no(d) & (d.depth <= c)))
    return out


def count(d, span):
    u = d.sort_values("time", kind="stable").drop_duplicates(["side", "time"])
    n = N.linked(u) if len(u) else 0
    return dict(entries=len(u), opportunities=n, per_week=round(n / span[1], 2), per_day=round(n / span[0], 3),
                weeks_none=T.weeks_none(u, span))


def main(cache_dir, slant_dir, tri_dir, long_dir):
    mk = D.Market()
    span, fr = mk.span(), Frames(mk)
    got = lists(cache_dir, slant_dir, tri_dir, long_dir)
    seen = {}
    for name, d in got.items():
        rec = []
        for r in d.itertuples():
            key = (r.ladder, r.side, r.time, r.i)
            if key not in seen:
                seen[key] = record(fr, r)
            rec.append(seen[key])
        got[name] = pd.concat([d.reset_index(drop=True), pd.DataFrame(rec)], axis=1)
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    for tag, frames, goal in (("big", BIG_FRAMES, "週1回(M202)"), ("small", SMALL_FRAMES, "1日数回(M200)")):
        rows, dist = [], []
        for name, d in got.items():
            for fname, lads in frames:
                x = d[d.ladder.isin(lads)]
                for rname, source, keep in readings():
                    y = x[np.asarray(keep(x), bool)] if len(x) else x
                    rows.append(dict(set=name, frame=fname, owner_goal=goal, reading=rname, source=source,
                                     **count(y, span)))
                if len(x):
                    u = x.drop_duplicates(["side", "time"])
                    share = lambda m: round(float(np.mean(m)), 3)
                    r = dict(set=name, frame=fname, entries=len(u))
                    for tf in TFS:
                        v = u[f"dir_{tf}_same"]
                        r.update({f"{tf}_same": share(v == 1), f"{tf}_against": share(v == -1),
                                  f"{tf}_unknown": share(v == 0), f"{tf}_ema_side": share(u[f"ema_{tf}_side"] == 1)})
                    r.update(depth_median=round(float(u.depth.median()), 3),
                             depth_over_618=share(u.depth > 0.618), depth_over_786=share(u.depth > 0.786),
                             depth_over_100=share(u.depth > 1.0), depth_unknown=share(u.depth.isna()),
                             time_ratio_median=round(float(u.time_ratio.median()), 2),
                             pull_longer_than_leg=share(u.time_ratio >= 1))
                    dist.append(r)
        save(pd.DataFrame(rows), f"against_{tag}.csv")
        save(pd.DataFrame(dist), f"against_{tag}_share.csv")
        cols = ["set", "ladder", "side", "time", "entry", "leg_start", "leg_start_time", "leg_end", "leg_end_time", "depth",
                "depth_now", "time_ratio", "htf_ema_side"] + [f"dir_{t}_same" for t in TFS] + \
               [f"ema_{t}_side" for t in TFS]
        if tag == "big":
            all_ = pd.concat([d.assign(set=k) for k, d in got.items() if not k.startswith("元+")], ignore_index=True)
            save(all_[all_.ladder.map(SL.SIZE) == "big"][cols], "against_entries_big.csv")
    base = got["元の一覧"]
    b = base[base.ladder == "H4>M15"]
    for label, m in (("4h>15m 元の一覧", b.dir_D_same > -2), ("日足が逆でない", b.dir_D_same != -1),
                     ("日足と週足が同じ", (b.dir_D_same == 1) & (b.dir_W_same == 1))):
        print(label, "機会(底で数える)", T.opps(b[m]), "つないで", count(b[m], span)["opportunities"])


if __name__ == "__main__":
    main(*sys.argv[1:5])
