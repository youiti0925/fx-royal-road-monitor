"""帯を先に待つ探し方(資料の順。doctrine 292行: 50〜61.8%の帯で待ち、そこで反転の型と転換の線を探す)。
1. 日足・4時間足・波の足の向きが入る向き 2. 波(始まり→一番新しい端。始まりの読み3つ。混ぜない)
3. 帯に値段が入る(=訪問。新しい端が出るか、波の足の終値が78.6%を越えるまで) 4. 訪問の中で入る足の型を探す
5. 型+帯で1件、転換の線は別の印。利確=波の端、利益は損の2倍以上、ほかの入らない決まりは今まで通り。
勝ち負けは計算しない。判断の足より後は使わない(数える時に訪問の終わりの時刻を重なり外しに使うだけ)。
元の一覧・scan.py は変えない。

使い方: python zonefirst.py 元の一覧 slant以外の出力(tri) long2の出力 5分→1分の出力"""
import sys
from multiprocessing import Pool
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import data as D
import filters as F
import ground as G
import k30why as K
import long2 as N2
import mainline as ML
import scan as S

BL = G.BL
OUT = D.REPO / "docs" / "research" / "round77"
LADDERS = ("H4>M15", "H1>M15", "M15>M5", "M15>M1", "M5>M1")
GROUPS = (("大(4時間・1時間の波→15分)", ("H4>M15", "H1>M15"), "week", "週1回(M202)"),
          ("小5分(15分の波→5分)", ("M15>M5",), "day", "1日数回(M200)"),
          ("小1分(15分・5分の波→1分)", ("M15>M1", "M5>M1"), "day", "1日数回(M200)"),
          ("小 全部", ("M15>M5", "M15>M1", "M5>M1"), "day", "1日数回(M200)"))
WAVES = dict(push="始まり=向きを決めている押し安値(戻り高値)。左右5本",
             turn="始まり=向きが変わった所の端", swing="始まり=端の手前の最後の小さい谷(山)。左右2本")
ZONES = {"50-61.8": (0.5, 0.618), "38.2-61.8": (0.382, 0.618), "50-78.6": (0.5, 0.786)}
MARGINS = (0.0, 0.5)         # 波の足の ATR の何本ぶん外まで帯とみなすか(0.5 は M162「少し外でもよい」の1つの読み)
PLACES = dict(inzone="型の一番安い所が帯の中", after="帯に着いた後なら型の場所は問わない")
DEAD = 0.786                 # CORE K53
MICRO = 2                    # doctrine「micro(2-2)」
BASE_CFG = ("push", "50-61.8", 0.0, "inzone")


# ---------------------------------------------------------------- 波

def waves(sh, reading):
    """入る足ごとの(始まりの値段, 端の値段, 端の足, 端より後の一番安い足, 始まりの足(波の足))。買いの向き。無い所は nan / -1。"""
    H, L = sh.H, sh.L
    st, since = sh.mk.state(sh.htf, G.KD)
    st = st * sh.s
    k = MICRO if reading == "swing" else G.KD
    pl = D.pivots(H.h, H.l, k)[1]
    nH, n = len(H.c), len(L.c)
    inside = np.full(nH, -1)                                    # 波の足の中で一番高い入る足
    x, y = np.searchsorted(L.t, H.t), np.searchsorted(L.t, H.end)
    for i in range(nH):
        if y[i] > x[i]:
            inside[i] = x[i] + int(np.argmax(L.h[x[i]:y[i]]))
    before, latest = np.full(nH, -1), np.full(nH, -1)           # 端の手前の谷 / 一番新しい谷(閉じた波の足 j まで)
    ext = np.full(nH, -1)
    top = -1
    for j in range(nH):
        if st[j] != 1:
            top = -1
            continue
        if top < 0 or since[j] != since[j - 1]:
            top = int(since[j]) + int(np.argmax(H.h[since[j]:j + 1]))
        elif H.h[j] > H.h[top]:
            top = j
        m = int(np.searchsorted(pl, j - k, side="right"))       # 右に k 本そろった谷
        if reading == "turn":
            before[j] = latest[j] = since[j]
        else:
            latest[j] = pl[m - 1] if m else -1
            b = min(m, int(np.searchsorted(pl, top)))
            before[j] = pl[b - 1] if b else -1
        ext[j] = top
    start, end = np.full(n, np.nan), np.full(n, np.nan)
    top_i, low_i, start_j = np.full(n, -1), np.full(n, -1), np.full(n, -1)
    prevj, form, formh, t_prev, low = -2, -1, -np.inf, -1, -1
    first_form = np.searchsorted(L.t, H.end)
    cache = {}
    for u in range(n):
        j = int(sh.j[u])
        if j != prevj:                                          # 波の足が閉じた: まだ閉じていない分を数え直す
            prevj, form, formh = j, -1, -np.inf
            if j >= 0:
                s0 = int(first_form[j])
                if s0 < u:
                    form = s0 + int(np.argmax(L.h[s0:u]))
                    formh = L.h[form]
        if j < 0 or ext[j] < 0:
            t_prev = -1
            continue
        if u >= first_form[j] and L.h[u] > formh:
            form, formh = u, L.h[u]
        new = formh > H.h[ext[j]]                               # 閉じていない足が一番高い
        s_i = int(latest[j] if new else before[j])
        if s_i < 0:
            t_prev = -1
            continue
        if new:
            e_val, t = formh, form
        else:
            key = (s_i, j)
            if key not in cache:
                kk = s_i + int(np.argmax(H.h[s_i:j + 1]))
                cache[key] = (H.h[kk], int(inside[kk]))
            e_val, t = cache[key]
        a = H.l[s_i]
        if t < 0 or not e_val > a:
            t_prev = -1
            continue
        if t != t_prev:
            low = t + 1 + int(np.argmin(L.l[t + 1:u + 1])) if u > t else -1
            t_prev = t
        elif u > t and (low < 0 or L.l[u] < L.l[low]):
            low = u
        start[u], end[u], top_i[u], low_i[u], start_j[u] = a, e_val, t, low, s_i
    return dict(start=start, end=end, top=top_i, low=low_i, start_j=start_j)


def visits(sh, w, ok, zone, margin, dead_on="wave"):
    """(訪問の一覧, 入る足ごとの訪問の番号)。訪問 = 同じ端の間で、帯に初めて触れた足から、新しい端か78.6%越えまで。"""
    H, L = sh.H, sh.L
    lo_r, hi_r = ZONES[zone]
    top, start, end = w["top"], w["start"], w["end"]
    n = len(L.c)
    j = np.clip(sh.j, 0, None)
    m = margin * H.a[j]
    near = end - lo_r * (end - start) + m                       # 帯の手前の端
    line = end - DEAD * (end - start)
    topj = np.searchsorted(H.t, L.t[np.clip(top, 0, None)], side="right") - 1
    with np.errstate(invalid="ignore"):
        if dead_on == "wave":
            dead = (top >= 0) & (j > topj) & (H.c[j] < line)
        else:
            dead = (top >= 0) & (np.arange(n) > top) & (L.c < line)
        touch = (top >= 0) & (np.arange(n) > top) & (L.l <= near)
    of = np.full(n, -1)
    edges = np.flatnonzero(np.r_[True, top[1:] != top[:-1], True])
    first_bar = int(np.searchsorted(L.t, np.datetime64(ML.START)))
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        if top[a] < 0:
            continue
        hit = np.flatnonzero(touch[a:b])
        if not len(hit):
            continue
        u = a + int(hit[0])
        gone = np.flatnonzero(dead[a:b])
        stop = a + int(gone[0]) if len(gone) else b
        if u >= stop or u < first_bar or not ok[u]:
            continue
        of[u:stop] = len(out)
        out.append(dict(touch=u, stop=stop, top=int(top[a]), from_time=L.end[u], to_time=L.end[stop - 1]))
    return out, of


# ---------------------------------------------------------------- 型

def find_patterns(sh, w, mask):
    """帯の訪問の中の足 t で、今までの探し方(scan.py: 逆三尊 → 二番底、旗・三角)を、端と押しの底を渡して呼ぶ。"""
    L, out, memo = sh.L, {}, sh.memo
    cont = np.r_[(L.c[1:] > L.c[:-1]) & (L.c[1:] > L.o[1:]), False]
    for t in np.flatnonzero(mask & cont).tolist():
        top, low = int(w["top"][t]), int(w["low"][t])
        if top < 0 or low < 0 or not L.a[t] > 0:
            continue
        key = (t, top, low)
        if key not in memo:
            hit = None
            for find in (sh.inverse_hs, sh.double_bottoms, sh.continuation):
                hit = find(t, top, low)
                if hit:
                    break
            memo[key] = hit and dict(t=t, e=t + 1, stop=hit["stop_ref"] - sh.p["buf"] * L.a[t + 1], R=hit["pts"]["R"],
                                     bottom=float(hit["bottom"]), pattern=hit["pattern"], pts=hit["pts"],
                                     level=float(hit["line"](t)))
        if memo[key]:
            out[t + 1] = memo[key]
    return out


def outside(sh, dirs):
    """三角・ウェッジ(tri_slant と long2 が前に見つけた抜け)。{入る足: 型}。"""
    tri, lg, m51 = map(Path, dirs)
    stem = f"USDJPY_{sh.htf}-{sh.ltf}"
    mine = sh.name == "M5>M1"
    files = (m51 / f"{stem}_tri.pkl" if mine else tri / f"{stem}_base.pkl",
             m51 / f"{stem}_long2.pkl" if mine else lg / f"{stem}_{N2.variant('both', 'm039', '07')}.pkl")
    L, out = sh.L, {}
    for f in files:
        d = pd.read_pickle(f)
        if not len(d):
            continue
        d = d[(d.etype == "break") & (d.group == "A") & (d.side == ("long" if sh.s > 0 else "short"))]
        for r in d.itertuples():
            b, e = int(r.brk_i), int(r.i)
            q = [int(r.q_h1), int(r.q_h2), int(r.q_l1), int(r.q_l2)]
            slope = (L.h[q[1]] - L.h[q[0]]) / max(q[1] - q[0], 1)
            out.setdefault(e, dict(t=b, e=e, stop=sh.s * r.stop, R=q[3], bottom=float(L.l[min(q):b + 1].min()),
                                   pattern=r.pattern, pts=dict(h1=q[0], h2=q[1], l1=q[2], l2=q[3]),
                                   level=float(L.h[q[0]] + slope * (b - q[0]))))
    return out


# ---------------------------------------------------------------- 1つの足の組・向き

class Flips:
    def __init__(self, sh):
        self.sh, self.g, self.mem = sh, G.Ground(sh.mk), {}

    def at(self, n, lo, hi, react):
        """閉じた波の足 n 本の転換の線が、帯 [lo, hi] に重なるか。"""
        if n not in self.mem:
            d, _ = self.g.frame(self.sh.s, self.sh.htf, n)
            self.mem[n] = K.flip_pairs(d) if len(d) and np.isfinite(d.atr.values[-1]) else []
        for zlo, zhi, diff, brk, seen in self.mem[n]:
            if diff <= BL.SAME and brk == 1.0 and (seen or not react) and zlo <= hi and zhi >= lo:
                return (zlo, zhi)
        return None


def direction_ok(sh):
    L, ok = sh.L, sh.st[np.clip(sh.j, 0, None)] == 1
    ok &= sh.j >= 0
    for tf in ("D", "H4"):
        b = sh.mk.bars(tf)
        n = np.searchsorted(b.end, L.end, side="right") - 1
        ok &= (n >= 0) & (sh.mk.state(tf, sh.p["kd"])[0][np.clip(n, 0, None)] * sh.s == 1)
    return ok


def gates(sh, e, entry, stop, target, R):
    """今までと同じ入らない決まり。戻り値: 落ちた理由(空なら通る)。"""
    L, s = sh.L, sh.s
    if not entry > stop or (L.l[R + 1:e + 1] <= stop).any():
        return "損切りに先に届いた"
    if not (target - entry) / (entry - stop) >= 2:
        return "利益が2倍未満"
    when = pd.Timestamp(sh.Lb.end[e])
    if sh.news.near(when):
        return "指標"
    j = int(sh.j[e])
    if F.sharp(sh.Lb, e, F.FALL_BARS, s) or F.sharp(sh.Hb, j, F.FALL_HBARS, s):
        return "急な値動き"
    if F.in_band(sh.mk.pair, s, s * entry):
        return "158円帯"
    return ""


def one(mk, htf, ltf, s, dirs, configs=None):
    """1つの足の組・向きの 訪問と入りの候補。"""
    sh = S.Shapes(mk, htf, ltf, s, dict(S.P), F.News(mk.pair))
    sh.memo = {}
    L, H = sh.L, sh.H
    ok = direction_ok(sh)
    extra = outside(sh, dirs) if dirs else {}
    flips = Flips(sh)
    V, E = [], []
    for reading in WAVES:
        w = waves(sh, reading)
        todo = [c for c in (configs or [(z, m, "wave") for z in ZONES for m in MARGINS] + [("50-61.8", 0.0, "entry")])]
        got = {c: visits(sh, w, ok, *c) for c in todo}
        mask = np.zeros(len(L.c), bool)
        for _, of in got.values():
            mask |= of >= 0
        pats = find_patterns(sh, w, mask)
        for e, h in extra.items():
            if e < len(L.c) and mask[e]:
                pats.setdefault(e, h)
        for (zone, margin, dead_on), (vs, of) in got.items():
            tag = dict(ladder=sh.name, side="long" if s > 0 else "short", wave=reading, zone=zone, margin=margin,
                       dead_on=dead_on)
            for k, v in enumerate(vs):
                V.append(dict(tag, visit=k, from_time=v["from_time"], to_time=v["to_time"]))
            lo_r, hi_r = ZONES[zone]
            for e, h in sorted(pats.items()):
                if e >= len(L.c) or of[e] < 0 or not ok[e]:
                    continue
                v = vs[of[e]]
                if h["t"] < v["touch"] or min(h["pts"].values()) < w["top"][e]:   # 型の点はすべて波の端より後(戻りの中)
                    continue
                j = int(sh.j[e])
                a, z = float(w["start"][e]), float(w["end"][e])
                m = margin * H.a[j]
                zlo, zhi = z - hi_r * (z - a), z - lo_r * (z - a)
                entry = float(L.c[e])
                why = gates(sh, e, entry, h["stop"], z, h["R"])
                band = (zlo - 0.5 * H.a[j], zhi + 0.5 * H.a[j])
                fl = flips.at(j + 1, *band, True)
                low = int(w["low"][e])
                val = lambda x: round(float(s * x), 5)
                E.append(dict(tag, visit=of[e], time=str(pd.Timestamp(sh.Lb.end[e])), i=e, t=h["t"], pattern=h["pattern"],
                              inzone=int(zlo - m <= h["bottom"] <= zhi + m), entry=val(entry), stop=val(h["stop"]),
                              target=val(z), rr=round(float((z - entry) / (entry - h["stop"])), 2) if entry > h["stop"] else np.nan,
                              blocked=why, flip=int(fl is not None), flip_noreact=int(flips.at(j + 1, *band, False) is not None),
                              wave_start=val(a), wave_start_j=int(w["start_j"][e]), top_i=int(w["top"][e]),
                              zone_lo=val(zlo), zone_hi=val(zhi), level=val(h["level"]),
                              flip_lo=val(fl[0]) if fl else np.nan, flip_hi=val(fl[1]) if fl else np.nan,
                              opp=str(mk.low_minute(sh.Lb, low, s)), pts=";".join(f"{k}:{v_}" for k, v_ in h["pts"].items())))
    return V, E


def _job(a):
    htf, ltf, s, dirs = a
    return one(D.Market(), htf, ltf, s, dirs)


# ---------------------------------------------------------------- 回数

def merged(v):
    """同じ向きで時間が重なる訪問は1つ(4時間足と1時間足の波が同じ場面を指す分)。戻り値: まとめた始まりの時刻。"""
    out = []
    for _, x in v.groupby("side"):
        x = x.sort_values("from_time", kind="stable")
        end = None
        for a, b in zip(x.from_time.values, x.to_time.values):
            if end is None or a > end:
                out.append(a)
                end = b
            else:
                end = max(end, b)
    return pd.to_datetime(pd.Series(out, dtype="datetime64[ns]"))


def per(times, n, span, unit):
    days, weeks = span
    day = pd.Series(ML.days_of(times)) if len(times) else pd.Series([], dtype="datetime64[ns]")
    day = day[day.dt.weekday < 5] if len(day) else day
    week = day - pd.to_timedelta(day.dt.weekday, unit="D") if len(day) else day
    return dict(count=n, per=round(n / (weeks if unit == "week" else days), 2), unit=unit,
                weeks_none=weeks - week.nunique(), days_none=days - day.nunique())


def cut(V, E, wave, zone, margin, lads, dead_on="wave"):
    pick = lambda d: d[(d.wave == wave) & (d.zone == zone) & (d.margin == margin) & (d.dead_on == dead_on) & d.ladder.isin(lads)]
    return pick(V), pick(E)


def stages(v, e, place, span, unit):
    """じょうご: 訪問 → 型あり → 決まりを通る入り → +転換の線。入りは訪問1回につき最初の1件。"""
    e = e if place == "after" else e[e.inzone == 1]
    key = ["ladder", "side", "visit"]
    with_pat = v.merge(e[key].drop_duplicates(), on=key)
    passed = e[e.blocked == ""].sort_values(["time", "ladder"], kind="stable")
    rows = [("1 帯の訪問(上限)", len(merged(v)), merged(v)), ("2 訪問の中に型がある", len(merged(with_pat)), merged(with_pat))]
    for name, x in (("3 型+決まり(利益2倍など)", passed), ("4 型+決まり+転換の線", passed[passed.flip == 1]),
                    ("4' 同(今の戻りが3段目でもよい線)", passed[passed.flip_noreact == 1])):
        all_ = x.drop_duplicates(["side", "time"])
        first = x.drop_duplicates(key).drop_duplicates(["side", "time"])
        rows.append((name + "(訪問ごとに1件)", N2.linked(first.assign(opp_ret=first.opp)) if len(first) else 0, first.time))
        rows.append((name + "(全部の入り)", N2.linked(all_.assign(opp_ret=all_.opp)) if len(all_) else 0, all_.time))
    return [dict(stage=n, **per(t, c, span, unit)) for n, c, t in rows]


def funnel(V, E, span):
    out = []
    cfgs = [(w, z, m, p, "wave") for w in WAVES for z in ZONES for m in MARGINS for p in PLACES]
    cfgs += [(w, "50-61.8", 0.0, p, "entry") for w in WAVES for p in PLACES]
    for wave, zone, margin, place, dead_on in cfgs:
        for name, lads, unit, goal in GROUPS:
            v, e = cut(V, E, wave, zone, margin, lads, dead_on)
            for row in stages(v, e, place, span, unit):
                out.append(dict(wave=wave, zone=zone, margin=margin, place=place, dead_on=dead_on, group=name, goal=goal,
                                **row))
    return pd.DataFrame(out)


def compare(V, E, old, span):
    """元の本筋(同じ足の組)と、同じ入り(向き・時刻)/同じ押し(向き・底の1分)がいくつあるか。"""
    out = []
    for wave in WAVES:
        for place in PLACES:
            for name, lads, unit, goal in GROUPS:
                _, e = cut(V, E, wave, "50-61.8", 0.0, lads)
                e = e if place == "after" else e[e.inzone == 1]
                e = e[e.blocked == ""].drop_duplicates(["side", "time"])
                o = old[old.ladder.isin(lads)].drop_duplicates(["side", "time"])
                same = e.merge(o[["side", "time"]], on=["side", "time"])
                pull = e.merge(o[["side", "opp"]].drop_duplicates(), on=["side", "opp"])
                out.append(dict(wave=wave, place=place, group=name, new_entries=len(e), old_entries=len(o),
                                same_bar=len(same), same_pullback=len(pull)))
    return pd.DataFrame(out)


def build(dirs, workers=3):
    jobs = [(*lad.split(">"), s, dirs) for lad in LADDERS for s in (1, -1)]
    with Pool(workers) as p:
        got = p.map(_job, jobs, chunksize=1)
    V = pd.DataFrame([r for v, _ in got for r in v])
    E = pd.DataFrame([r for _, e in got for r in e])
    E = E[pd.to_datetime(E.time) >= ML.START]
    return V, E


def main(cache, tri, lg, m51):
    V, E = build((tri, lg, m51))
    pd.to_pickle((V, E), Path(m51) / "zonefirst.pkl")
    mk = D.Market()
    span = ML.span(mk)
    T = D.STUDY / "tables"
    save = lambda t, n: t.to_csv(T / n, index=False, encoding="utf-8-sig")
    f = funnel(V, E, span)
    save(f, "zonefirst_funnel.csv")
    got = pd.read_pickle(Path(m51) / "core_rows_lists.pkl")
    old = pd.concat([got[n] for n in ML.METHODS], ignore_index=True)
    save(compare(V, E, old, span), "zonefirst_compare.csv")
    base = E[(E.zone == "50-61.8") & (E.margin == 0) & (E.dead_on == "wave") & E.ladder.isin(GROUPS[0][1])]
    save(base.drop(columns=["pts"]), "zonefirst_entries_big.csv")
    pd.set_option("display.width", 250)
    x = f[(f.zone == "50-61.8") & (f.margin == 0) & (f.dead_on == "wave") & (f["place"] == "inzone")]
    print("span", span)
    print(x[["wave", "group", "stage", "count", "per", "weeks_none", "days_none"]].to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:5])
