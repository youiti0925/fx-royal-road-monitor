"""both_sides: 収縮した所で、上と下の両方に予約の注文を置く場面を数える(所有者 M213)。
**王道の数には足さない。** CORE K08(上の足に逆らわない)と K27(抜けたから買う・売るは禁止)と違うため。
判断の足(形がそろった最初の足。値段はまだ形の中)より後は一切見ない。どちらが約定するかも、いつ約定するかも計算しない。

使い方: python both.py run 出力フォルダ / python both.py tables 出力フォルダ 元の一覧フォルダ slantの出力フォルダ triの出力フォルダ"""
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
import tri_slant as TS

# 数字は資料に無い(AI)。assumptions.py に書く
SQ_N, SQ_K = 20, 3.0            # もみ合い: 直近 SQ_N 本の高値−安値が ATR×SQ_K 以下
SQ_VARY = [(20, 2.0), (20, 4.0), (12, 3.0), (40, 3.0)]
FLAG_BAND = (0.7, 1.3)          # 旗・箱: 2本の線の幅の比(scan.continuation と同じ)
POOL_ATR = 1.0                  # 予約がたまる所の代わり: 線の先 ATR×1.0 以内の前の山谷・キリ番
ROUND = 1.0                     # キリ番(円)
READINGS = {"spread": "線+売値と買値の差", "atr03": "線±ATR×0.3(K28)", "widest": "形の一番大きい振れの外"}
KINDS = {"SYM": "対称の三角", "WEDGE": "ウェッジ", "FLAT_TOP": "上が平らな三角", "FLAT_BOTTOM": "下が平らな三角",
         "BOX": "箱(両方平ら)", "FLAG": "旗(棒あり)", "CHANNEL": "平行の帯(棒なし)", "SQUEEZE": "もみ合い(値幅が小さい)"}
TRIANGLES = ("SYM", "WEDGE", "FLAT_TOP", "FLAT_BOTTOM")
SETS = {"三角とウェッジ": TRIANGLES, **{v: (k,) for k, v in KINDS.items()}}


def buildup(low, high, piv_low, start, end, kp, a):
    """寄せ(K27 ①)。1つの読みを both と signs で使う。抜ける向きを上にした足で、直近2つの谷が切り上がる、かつ
    後半の値幅が前半より小さい、の両方で yes。戻り値: (まとめ, 切り上げ, 縮み, 谷の差ATR, 値幅の比)。"""
    lows = piv_low[(piv_low >= start) & (piv_low <= end - kp)]
    rising, step = "unknown", np.nan
    if len(lows) >= 2:
        step = float((low[lows[-1]] - low[lows[-2]]) / a)
        rising = "yes" if step > 0 else "no"
    shrink, ratio = "unknown", np.nan
    i = np.arange(start, end + 1)
    if len(i) >= 4:
        h1, h2 = np.array_split(i, 2)
        first = high[h1].max() - low[h1].min()
        if first > 0:
            ratio = float((high[h2].max() - low[h2].min()) / first)
            shrink = "yes" if ratio < 1 else "no"
    known = "unknown" not in (rising, shrink)
    both_yes = ("yes" if rising == shrink == "yes" else "no") if known else "unknown"
    return both_yes, rising, shrink, step, ratio


class Both(S.Shapes):
    def __init__(self, *a):
        super().__init__(*a)
        L = self.L
        self.pip = D.pip_size(self.mk.pair)
        self.neg_l, self.neg_h, self.neg_c = -L.l, -L.h, -L.c       # 鏡(毎回作らない)

    def shapes(self, shrink, first_bar, last_bar):
        """三角・ウェッジ・箱・旗: 4点目が確定した足で、抜けるまでずっと2本の線の中。"""
        L, p = self.L, self.p
        kp, m, n = p["kp"], p["margin"], len(L.c)
        ok, x1, x2, y1, y2 = TS.quads(L, kp, self.ph, self.pl)
        tol = p["tol"] * L.a
        conv, dhi, dlo, x0, w0, we = TS.geometry(L, x1, x2, y1, y2, tol, shrink)
        up = (L.h[x2] - L.h[x1]) / np.maximum(x2 - x1, 1)
        dn = (L.l[y2] - L.l[y1]) / np.maximum(y2 - y1, 1)
        t = np.arange(n)
        u, v = L.h[x1] + up * (t - x1), L.l[y1] + dn * (t - y1)
        ratio = np.divide(we, w0, out=np.full(n, np.nan), where=w0 > 0)
        flat_h, flat_l = np.abs(dhi) <= tol, np.abs(dlo) <= tol
        par = (ratio >= FLAG_BAND[0]) & (ratio <= FLAG_BAND[1]) & (we > 0) & \
              (((dhi > tol) & (dlo > tol)) | ((dhi < -tol) & (dlo < -tol)))
        sym = conv & (dhi < -tol) & (dlo > tol)
        wedge = conv & (((dhi > tol) & (dlo > tol)) | ((dhi < -tol) & (dlo < -tol)))
        top = conv & flat_h & (dlo > tol)
        bot = conv & flat_l & (dhi < -tol)
        box = flat_h & flat_l & (w0 > 0) & (we > 0)
        kind = np.select([sym, wedge, top, bot, box, par], ["SYM", "WEDGE", "FLAT_TOP", "FLAT_BOTTOM", "BOX", "PAR"], "")
        first = max(first_bar, 1)
        cand = np.nonzero((ok & (kind != "") & (u > v) & (L.c <= u) & (L.c >= v))[first:last_bar])[0] + first
        seen = set()
        for b in cand.tolist():
            key = (int(x1[b]), int(x2[b]), int(y1[b]), int(y2[b]))
            if key in seen:
                continue
            seen.add(key)
            s0, xe = int(x0[b]), max(key[1], key[3])
            if b - xe > p["ext"] * (xe - s0):
                continue
            span = np.arange(s0, b + 1)
            a1, a2, c1, c2 = key[:4]
            if (L.c[span] > L.h[a1] + up[b] * (span - a1) + m * L.a[span]).any() or \
               (L.c[span] < L.l[c1] + dn[b] * (span - c1) - m * L.a[span]).any():
                continue
            k = str(kind[b])
            if k == "PAR":                              # 旗は棒(下がる帯なら下から来た、上がる帯なら上から来た)が要る
                came = self.prior(s0, max(L.h[key[0]], L.h[key[1]]), min(L.l[key[2]], L.l[key[3]]))
                k = "FLAG" if came == ("below" if dhi[b] < 0 else "above") else "CHANNEL"
            line = lambda i: L.h[a1] + up[b] * (i - a1)
            under = lambda i: L.l[c1] + dn[b] * (i - c1)
            su, sl_ = np.arange(a1, b + 1), np.arange(c1, b + 1)
            yield dict(kind=k, b=b, s0=s0, upper=float(u[b]), lower=float(v[b]),
                       first_plain=int(not (L.c[su] > line(su)).any() and not (L.c[sl_] < under(sl_)).any()),
                       touches_up=TS.contacts(L.h, L.c, L.a, line, s0, b),
                       **{f"{n.replace('touches', side)}": SL.separate_touches(hh, L.a, ff, i1, i2, w)
                          for n, w in SL.SEP_W.items()
                          for side, hh, ff, i1, i2 in (("up", L.h, line, a1, a2),
                                                       ("down", self.neg_l, lambda i: -under(i), c1, c2))},
                       sep_up_to_now=SL.separate_touches(L.h, L.a, line, a1, a2, 0.6, (a1, b)),
                       sep_down_to_now=SL.separate_touches(self.neg_l, L.a, lambda i: -under(i), c1, c2, 0.6, (c1, b)),
                       touches_down=TS.contacts(self.neg_l, self.neg_c, L.a, lambda i: -under(i), s0, b),
                       high=float(L.h[s0:b + 1].max()), low=float(L.l[s0:b + 1].min()),
                       q_h1=key[0], q_h2=key[1], q_l1=key[2], q_l2=key[3])

    def squeezes(self, n_bars, k, first_bar, last_bar):
        """直近 n_bars 本の値幅が ATR×k 以下になった最初の足(中に確定した山2つ・谷2つ)。次は n_bars 本より後。"""
        L, kp = self.L, self.p["kp"]
        hi = pd.Series(L.h).rolling(n_bars).max().values
        lo = pd.Series(L.l).rolling(n_bars).min().values
        cond = hi - lo <= k * L.a
        start = cond & ~np.r_[False, cond[:-1]]
        t = np.arange(len(L.c))
        cnt = lambda piv: np.searchsorted(piv, t - kp, side="right") - np.searchsorted(piv, t - n_bars + 1, side="left")
        ready = cond & (cnt(self.ph) >= 2) & (cnt(self.pl) >= 2)
        run = np.cumsum(start)                                    # 連続した区間ごとに、条件がそろう最初の足
        ids = np.nonzero(ready)[0]
        _, first_of = np.unique(run[ids], return_index=True)
        last = -10 ** 9
        for b in ids[first_of].tolist():
            if b - last < n_bars:
                continue
            last = b
            if not first_bar <= b < last_bar:
                continue
            s0 = b - n_bars + 1
            yield dict(kind="SQUEEZE", b=b, s0=s0, upper=float(hi[b]), lower=float(lo[b]), high=float(hi[b]),
                       low=float(lo[b]), first_plain=1)

    def scene(self, g):
        """判断の足の値だけで、両側の注文・損切り・利確(3つの出し方と2つの損切り・2つの利確)。"""
        L, p, mk = self.L, self.p, self.mk
        b, s0 = g["b"], g["s0"]
        a = float(L.a[b])
        end = self.Lb.end[b]
        spread = mk.spread_at(end)
        when = pd.Timestamp(end)
        st = int(self.st[self.j[b]])
        height = g["high"] - g["low"]
        r = dict(g, ladder=self.name, time=str(when), shape_start=str(pd.Timestamp(self.Lb.t[s0])), hour_utc=when.hour,
                 news=int(self.news.near(when)), news_day_unknown=int(self.news.untimed_day(when)), htf_dir={1: "上", -1: "下", 0: "不明"}[st],
                 atr_pips=a / self.pip, width_now_atr=(g["upper"] - g["lower"]) / a,
                 width_now_pips=(g["upper"] - g["lower"]) / self.pip, height_atr=height / a, height_pips=height / self.pip,
                 spread_pips=spread / self.pip)
        mid = (g["upper"] + g["lower"]) / 2
        trig = dict(spread=(g["upper"] + spread, g["lower"]),
                    atr03=(g["upper"] + p["margin"] * a, g["lower"] - p["margin"] * a),
                    widest=(g["high"] + spread, g["low"]))
        for name, (buy, sell) in trig.items():
            for side, price, sgn, opp in (("buy", buy, 1, g["lower"]), ("sell", sell, -1, g["upper"])):
                k = f"{name}_{side}"
                r[k + "_trigger"] = price
                for stag, stop in (("opp", opp), ("mid", mid)):
                    risk = sgn * (price - stop)
                    r[f"{k}_stop_{stag}"] = stop
                    r[f"{k}_risk_{stag}_pips"] = risk / self.pip
                    r[f"{k}_spread_over_stop_{stag}"] = spread / risk if risk > 0 else np.nan
                    r[f"{k}_target_{stag}_height"] = price + sgn * height
                    r[f"{k}_rr_{stag}_height"] = height / risk if risk > 0 else np.nan
                    r[f"{k}_target_{stag}_2r"] = price + sgn * 2 * risk
        ph, pl = self.ph, self.pl
        r["width_bars"] = b - s0 + 1
        for side, got in (("buy", buildup(L.l, L.h, pl, s0, b, p["kp"], a)),
                          ("sell", buildup(self.neg_h, self.neg_l, ph, s0, b, p["kp"], a))):
            r[f"buildup_{side}"] = got[0]
        # K27 の3つ(側ごと)。予約の集まりのデータは無いので、前の山谷とキリ番で代える
        n0 = max(0, s0 - p["near"])
        for side, price, sgn, piv, val, shape_dir in (("buy", g["upper"], 1, self.ph, L.h, 1),
                                                      ("sell", g["lower"], -1, self.pl, L.l, -1)):
            ids = piv[(piv >= n0) & (piv < s0)]
            beyond = sgn * (val[ids] - price)
            prior = int(((beyond > 0) & (beyond <= POOL_ATR * a)).any())
            nxt = (np.floor(price / ROUND) + 1) * ROUND if sgn > 0 else (np.ceil(price / ROUND) - 1) * ROUND
            rnd = int(sgn * (nxt - price) <= POOL_ATR * a)
            same = int(st == shape_dir)
            build = int(r[f"buildup_{side}"] == "yes")
            r.update({f"k27_{side}_buildup": build, f"k27_{side}_same_way": same,
                      f"k27_{side}_prior_swing": prior, f"k27_{side}_round": rnd,
                      f"k27_{side}_three": int(build and same and (prior or rnd))})
        return r


def find(mk, htf, ltf, shrink=TS.SHRINK, sq=(SQ_N, SQ_K), shapes=True, first_bar=None, last_bar=None, news=None):
    """s=1 の向きだけ(両側を置くので鏡は要らない)。"""
    sh = Both(mk, htf, ltf, 1, dict(S.P), news or F.News(mk.pair))
    first = int(np.searchsorted(sh.L.t, np.datetime64(D.COUNT_FROM)))
    first = first if first_bar is None else max(first, first_bar)
    last = len(sh.L.c) if last_bar is None else min(len(sh.L.c), last_bar)
    found = list(sh.shapes(shrink, first, last)) if shapes else []
    found += list(sh.squeezes(*sq, first, last))
    d = pd.DataFrame([sh.scene(g) for g in found])
    if len(d):
        d = d.sort_values(["time", "kind"], kind="stable").reset_index(drop=True)
    return d


def _job(a):
    out, htf, ltf, name, kw = a
    path = Path(out) / f"USDJPY_{htf}-{ltf}_{name}.pkl"
    if not path.exists():
        find(D.Market(), htf, ltf, **kw).to_pickle(path)
    return path.name


def run(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    names = [("base", {})] + [(f"shrink={v}", dict(shrink=v)) for v in TS.VARY["shrink"]] + \
        [(f"squeeze={n},{k}", dict(sq=(n, k), shapes=False)) for n, k in SQ_VARY]
    jobs = [(str(out), h, l, n, kw) for n, kw in names for h, l in SL.BIG + SL.SMALL]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 3))) as ex:
        for name in ex.map(_job, jobs):
            print(name, flush=True)


# ---------------------------------------------------------------- 表

def load(out, name="base"):
    parts = [pd.read_pickle(Path(out) / f"USDJPY_{h}-{l}_{name}.pkl") for h, l in SL.BIG + SL.SMALL]
    return pd.concat([x for x in parts if len(x)], ignore_index=True)


def episodes(d):
    """形の期間が重なる場面は1つの収縮(足の組ごと)。戻り値: 数。"""
    n = 0
    for _, x in d.groupby("ladder"):
        start = pd.to_datetime(x.shape_start).values
        end = pd.to_datetime(x.time).values
        order = np.argsort(start)
        reach = np.maximum.accumulate(end[order])
        n += int(1 + (start[order][1:] >= reach[:-1]).sum())
    return n


PREF = {"H4>M15": 0, "H1>M15": 1, "H1>M5": 0, "M15>M5": 1, "M15>M1": 0}


def uniq(d):
    """場面は入る足だけで決まる(上の足は関係ない)。入る足・形がそろった足・形が同じ物は1回。
    上の足で変わる列(htf_dir など)は、表の先の組(15分は4時間、5分は1時間)の値を残す。"""
    if not len(d):
        return d
    x = d.assign(_tf=d.ladder.str.split(">").str[1], _p=d.ladder.map(PREF))
    return x.sort_values("_p", kind="stable").drop_duplicates(["_tf", "b", "kind"]).sort_index().drop(columns=["_tf", "_p"])


def pick(d, ladders, kinds=None):
    x = d[d.ladder.isin(ladders)]
    return uniq(x if kinds is None else x[x.kind.isin(kinds)])


def seen_before(d, entries):
    """形の始まりから判断の時までに、入りがすでにある(一覧の時刻が中にある)。判断の時より後は見ない。"""
    times = np.sort(pd.to_datetime(entries.time).values)
    a = np.searchsorted(times, pd.to_datetime(d.shape_start).values, side="left")
    b = np.searchsorted(times, pd.to_datetime(d.time).values, side="right")
    return b > a


def stats(d, span, size, listed):
    days, weeks = span
    n = len(d)
    assert n == len(uniq(d)), "同じ場面が2回入っている(uniq/pick を通す)"
    out = dict(scenes=n, contractions=episodes(d) if n else 0, owner_goal=T.GOAL[size])
    if not n:
        return dict(out, weeks_none=weeks)
    wk = T.week_of(d.time)
    out.update(scenes_per_week=round(n / weeks, 2), scenes_per_day=round(n / days, 3),
               contractions_per_week=round(out["contractions"] / weeks, 2),
               contractions_per_day=round(out["contractions"] / days, 3), weeks_none=weeks - wk.nunique(),
               scenes_outside_news=int((d.news == 0).sum()), per_week_outside_news=round((d.news == 0).sum() / weeks, 2),
               weeks_none_outside_news=weeks - (T.week_of(d[d.news == 0].time).nunique() if (d.news == 0).any() else 0))
    for name, x in listed.items():
        out[f"with_{name}_entry_inside"] = int(seen_before(d, x).sum())
    old = np.logical_or.reduce([seen_before(d, x) for x in listed.values()])
    out.update(no_listed_entry_inside=int((~old).sum()), no_listed_entry_inside_per_week=round((~old).sum() / weeks, 2))
    return out


def tables(out, cache_dir, slant_dir, tri_dir):
    span = D.Market().span()
    d = load(out)
    base = TS.with_cont(cache_dir)
    sl, tri = SL.passed(SL.load(slant_dir)), TS.passed(TS.load(tri_dir))
    listed = {k: dict(base=base[k], slant_ret=sl[sl.ladder.map(SL.SIZE) == k], tri_slant=tri[tri.ladder.map(SL.SIZE) == k])
              for k in ("big", "small")}
    rows, read, k27 = [], [], []
    for fname, (ladders, size) in SL.FRAME_SETS.items():
        for sname, kinds in SETS.items():
            x = pick(d, ladders, kinds)
            lab = dict(frame=fname, shape=sname)
            rows.append(dict(lab, reading="asis", **stats(x, span, size, listed[size])))
            rows.append(dict(lab, reading="first", **stats(x[x.first_plain == 1], span, size, listed[size])))
            if not len(x):
                continue
            med = lambda c: round(float(x[c].median()), 3)
            for name, rname in READINGS.items():
                for side in ("buy", "sell"):
                    for stag, stop_name in (("opp", "反対の線"), ("mid", "形の真ん中")):
                        k = f"{name}_{side}"
                        rr = x[f"{k}_rr_{stag}_height"]
                        read.append(dict(lab, trigger=rname, side=dict(buy="上(買い)", sell="下(売り)")[side], stop=stop_name,
                                         scenes=len(x), stop_pips_median=med(f"{k}_risk_{stag}_pips"),
                                         spread_over_stop_median=med(f"{k}_spread_over_stop_{stag}"),
                                         height_target_rr_median=round(float(rr.median()), 2),
                                         height_target_rr_2_or_more=int((rr >= 2).sum()),
                                         twice_risk_target_pips_median=round(2 * med(f"{k}_risk_{stag}_pips"), 1)))
            for side in ("buy", "sell"):
                k27.append(dict(lab, side=dict(buy="上(買い)", sell="下(売り)")[side], scenes=len(x),
                                **{c: int(x[f"k27_{side}_{c}"].sum())
                                   for c in ("buildup", "same_way", "prior_swing", "round", "three")},
                                width_now_atr_median=med("width_now_atr"), width_now_pips_median=med("width_now_pips"),
                                height_pips_median=med("height_pips"), spread_pips_median=med("spread_pips"),
                                htf_up=int((x.htf_dir == "上").sum()), htf_down=int((x.htf_dir == "下").sum()),
                                htf_unknown=int((x.htf_dir == "不明").sum()), news_within_60=int(x.news.sum())))
    save = lambda t, n: t.to_csv(D.STUDY / "tables" / n, index=False, encoding="utf-8-sig")
    save(pd.DataFrame(rows), "both_counts.csv")
    save(pd.DataFrame(read), "both_readings.csv")
    save(pd.DataFrame(k27), "both_k27.csv")
    touch = []
    for fname in TS.SIZE_SETS:
        ladders, size = SL.FRAME_SETS[fname]
        x = pick(d, ladders, TRIANGLES)
        x = x[x.first_plain == 1]
        for cut, y in (("今のまま", x),
                       ("両側とも 端の間で2回以上(0.6)", x[(x.sep_up >= 2) & (x.sep_down >= 2)]),
                       ("両側とも 端の間で2回以上(0.3)", x[(x.sep_up_03 >= 2) & (x.sep_down_03 >= 2)]),
                       ("両側とも 判断の足まで2回以上(0.6)", x[(x.sep_up_to_now >= 2) & (x.sep_down_to_now >= 2)])):
            touch.append(dict(frame=fname, cut=cut, **stats(y, span, size, listed[size])))
    save(pd.DataFrame(touch), "both_touches.csv")
    save(TS.sizes(uniq(d[d.kind.isin(TRIANGLES)]), span, ("touches_up", "touches_down")), "both_size.csv")

    var = []
    for name in ["base"] + [f"shrink={v}" for v in TS.VARY["shrink"]] + [f"squeeze={n},{k}" for n, k in SQ_VARY]:
        v = load(out, name)
        for fname in ("大: 2組を合わせて", "小: 3組を合わせて"):
            ladders, size = SL.FRAME_SETS[fname]
            x = pick(v, ladders)
            for sname in ("三角とウェッジ", KINDS["SQUEEZE"]):
                y = x[x.kind.isin(SETS[sname])]
                if name.startswith("squeeze") and sname == "三角とウェッジ":
                    continue
                if name.startswith("shrink") and sname != "三角とウェッジ":
                    continue
                var.append(dict(change=name, frame=fname, shape=sname, scenes=len(y), contractions=episodes(y) if len(y) else 0,
                                per_week=round(len(y) / span[1], 2), per_day=round(len(y) / span[0], 3)))
    save(pd.DataFrame(var), "both_sensitivity.csv")

    hours = uniq(d[d.kind.isin(TRIANGLES)]).assign(size=lambda x: x.ladder.map(SL.SIZE))
    save(hours.groupby(["size", "hour_utc"]).size().reset_index(name="triangle_scenes"), "both_hours.csv")
    cols = ["ladder", "kind", "time", "shape_start", "hour_utc", "news", "htf_dir", "width_now_atr", "width_now_pips",
            "height_pips", "spread_pips", "upper", "lower", "high", "low", "width_bars", "first_plain",
            "touches_up", "touches_down", "sep_up", "sep_down"] + \
        [f"{r}_{s}_trigger" for r in READINGS for s in ("buy", "sell")] + \
        [f"k27_{s}_{c}" for s in ("buy", "sell") for c in ("buildup", "same_way", "prior_swing", "round")]
    big = uniq(d[d.ladder.map(SL.SIZE) == "big"])[cols].round(3)     # 一覧は大きい波だけ(小は行が多いので数だけ)
    save(big, "both_scenes_big.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        tables(*sys.argv[2:6])
