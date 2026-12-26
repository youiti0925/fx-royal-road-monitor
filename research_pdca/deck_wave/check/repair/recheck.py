"""直しの点検(頭の決まり・2回接触の線・回数・くじ)。study の code は import しない。
判断の足より後は見ない。勝ち負け・利確や損切りの到達は計算しない。CPU 1つ。
使い方: python recheck.py 一覧のフォルダ(c2)   出力は標準出力"""
import os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1"); sys.dont_write_bytecode = True
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent; STUDY = HERE.parents[1]; REPO = HERE.parents[3]
Z = pd.Timestamp("2025-07-01"); START = np.datetime64("2022-01-07")
LAD = ("H4>M15", "H1>M15", "H1>M5", "M15>M5")


class Bars: pass


def load():
    out = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(d[(d.t >= "2022-01-01") & (d.t < Z)])
    d = pd.concat(out).sort_values("t").reset_index(drop=True)
    d.columns = ["dt", "o", "h", "l", "c", "t"]
    return d


def frame(m, tf):
    if tf == "H4":
        loc = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
        key, dur = loc.dt.floor("4h"), pd.Timedelta("4h")
        utc = lambda x: (pd.DatetimeIndex(x) - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    else:
        f = dict(M5="5min", M15="15min", H1="1h")[tf]; key, dur, utc = m.t.dt.floor(f), pd.Timedelta(f), pd.DatetimeIndex
    g = m.groupby(key).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    b = Bars(); b.t = utc(g.index).values.astype("datetime64[ns]"); b.end = utc(g.index + dur).values.astype("datetime64[ns]")
    b.o, b.h, b.l, b.c = (g[k].values.astype(float) for k in "ohlc")
    a = np.full(len(g), np.nan); x = b.h[0] - b.l[0]
    for i in range(1, len(g)):
        x = x * 13 / 14 + (max(b.h[i], b.c[i - 1]) - min(b.l[i], b.c[i - 1])) / 14
        if i >= 13: a[i] = x
    b.a = a
    return b


def flip(b, s):
    if s > 0: return b
    x = Bars(); x.t, x.end, x.a = b.t, b.end, b.a; x.o, x.h, x.l, x.c = -b.o, -b.l, -b.h, -b.c
    return x


def is_peak(v, i, k):
    return i >= k and i + k < len(v) and all(v[i] > v[i - j] for j in range(1, k + 1)) and all(v[i] >= v[i + j] for j in range(1, k + 1))


def trend(b, k=5):
    n = len(b.c); st = np.zeros(n, int); s = ext = 0
    ph = [i for i in range(n) if is_peak(b.h, i, k)]; pl = [i for i in range(n) if is_peak(-b.l, i, k)]
    A, B = np.array(ph), np.array(pl)
    for i in range(n):
        lastp = lambda P, lim: (lambda q: P[q] if q >= 0 else None)(int(np.searchsorted(P, min(lim, i - k + 1))) - 1)
        if s == 0:
            H, L = lastp(A, n), lastp(B, n)
            if H is not None and b.c[i] > b.h[H]: s, ext = 1, i
            elif L is not None and b.c[i] < b.l[L]: s, ext = -1, i
        elif s == 1:
            if b.h[i] > b.h[ext]: ext = i
            q = lastp(B, ext)
            if q is not None and b.c[i] < b.l[q]: s, ext = -1, ext + int(np.argmin(b.l[ext:i + 1]))
        else:
            if b.l[i] < b.l[ext]: ext = i
            q = lastp(A, ext)
            if q is not None and b.c[i] > b.h[q]: s, ext = 1, ext + int(np.argmax(b.h[ext:i + 1]))
        st[i] = s
    return st


def news_times():
    c = pd.read_csv(STUDY / "data/calendar.csv", encoding="utf-8-sig", keep_default_na=False)
    c = c[(c.time_utc != "") & c.event.isin(["FOMC", "CPI", "PCE", "NFP", "GDP", "BOJ"])]
    return np.sort(pd.to_datetime(c.date_utc + " " + c.time_utc).values.astype("datetime64[ns]"))


def spike(b, i, n, s):
    return any(b.h[u] - b.l[u] >= 3 * b.a[u - 1] and s * (b.c[u] - b.o[u]) < 0 for u in range(max(1, i - n + 1), i + 1))


# ---------- 2回接触の線(自分の作り。1本ずつ素直に調べる)
def my_lines(A, need):
    """抜けた線: 左右5本の山の値段。i で終値が ATR0.3 上、次の足も続く。最初の接触から i まで別の抜けが無い。100本以内。"""
    pk = [q for q in range(len(A.h)) if is_peak(A.h, q, 5)]
    brk = lambda lv, u: A.c[u] > lv + .3 * A.a[u] and A.c[u - 1] <= lv + .3 * A.a[u - 1] and A.c[u + 1] > A.c[u] and A.c[u + 1] > A.o[u + 1]
    out = []; lo = 0
    for i in range(1, len(A.c) - 1):
        while lo < len(pk) and pk[lo] < i - 100: lo += 1
        if not np.isfinite(A.a[i]) or not (A.c[i + 1] > A.c[i] and A.c[i + 1] > A.o[i + 1]): continue
        win = []
        for q in pk[lo:]:
            if q + 5 > i: break
            win.append(q)
        best = None
        for q in win:
            lv = A.h[q]
            if not brk(lv, i): continue
            tc = [x for x in win if lv - .5 * A.a[i] <= A.h[x] <= lv]
            if len(tc) < need or any(brk(lv, u) for u in range(max(min(tc), 0) + 1, i)): continue
            if best is None or lv > best[1]: best = (i, lv, tc)
        if best: out.append(best)
    return out


def candle(L, i):
    o, h, l, c = L.o[i], L.h[i], L.l[i], L.c[i]
    if c <= o: return False
    b, up, dn = c - o, h - c, o - l
    return (dn >= 2 * b and up <= b) or (L.c[i - 1] < L.o[i - 1] and c >= L.o[i - 1] and o <= L.c[i - 1]) or (b >= L.a[i - 1] and up <= b)


def my_line_rows(H, L, st, s, need):
    A, B = flip(H, s), flip(L, s); J = np.searchsorted(A.end, B.end, side="right") - 1; rows = {}
    for i, lv, tc in my_lines(A, need):
        aH = A.a[i]; u0 = int(np.searchsorted(B.t, A.end[i + 1])); last = int(np.searchsorted(B.end, A.end[min(i + 49, len(A.end) - 1)], side="right"))
        x = int(np.searchsorted(B.t, A.t[i]))
        if u0 <= x or u0 >= len(B.c): continue
        top = x + int(np.argmax(B.h[x:u0])); away = A.h[i:i + 2].max() >= lv + aH; inside = False; no = 0
        for u in range(u0, min(last, len(B.c))):
            if B.c[u] < lv - .3 * aH: break
            near = B.l[u] <= lv + .3 * B.a[u]
            if not inside:
                if B.h[u] > B.h[top]: top = u
                if away and near: inside, done, lt, pt, no = True, False, u, top, no + 1
                elif B.h[u] >= lv + aH: away = True
            if not inside: continue
            if near: lt = u
            if B.h[u] > B.h[pt]: inside, away, top = False, True, u; continue
            if not done and no <= 2 and u - lt <= 3 and B.c[u] > lv and st[J[u]] == s and B.t[u] >= START and u > pt and candle(B, u):
                low = B.l[pt + 1:u + 1].min(); stop = min(low, lv) - .5 * B.a[u]
                k = (("long" if s > 0 else "short"), str(pd.Timestamp(B.end[u])), f"touch{no}")
                rows.setdefault(k, dict(entry=round(s * B.c[u], 5), stop=round(s * stop, 5), target=round(s * B.h[pt], 5), line=round(s * lv, 5), n=len(tc), tc=tc, i=i, s=s)); done = True
            if B.h[u] >= lv + aH and u != lt: inside, away = False, True
    return rows


def main():
    C = Path(sys.argv[1]); m = load(); F = {k: frame(m, k) for k in ("H4", "H1", "M15", "M5")}; ST = {k: trend(F[k]) for k in ("H4", "H1", "M15")}
    cal = news_times(); rd = lambda l, n: pd.read_pickle(C / f"USDJPY_{l.replace('>', '-')}_{n}.pkl")
    print("1分足の最後", m.t.iloc[-1])
    ok = {}
    print("\n[1a] 頭の決まり: 三尊の行を1分足から作った足で見る")
    for lad in LAD:
        ht, lt = lad.split(">"); L0 = F[lt]
        def facts(d):
            r = Counter(); viol = set(); keys = set()
            for x in d[(d.method == "reversal") & (d.pattern == "IHS")].itertuples():
                L = flip(L0, 1 if x.side == "long" else -1); A, N, H, N2, R, e = (int(v) for v in (x.p_A, x.p_N, x.p_Hd, x.p_N2, x.p_R, x.i))
                k = (x.side, x.time, x.etype); keys.add(k); r["n"] += 1
                r["order_bad"] += not A < N < H < N2 < R < e
                if L.l[N:N2 + 1].min() < L.l[H]: r["neck1-neck2 lower than head"] += 1; viol.add(k)
                r["A..e lower than head"] += L.l[A:e + 1].min() < L.l[H]
                r["head not .5ATR under shoulders"] += not (L.l[H] < L.l[A] - .5 * L.a[A] and L.l[H] < L.l[R] - .5 * L.a[R])
                r["head not swing"] += not is_peak(-L.l, H, 3)
                r["right shoulder not 2-bar swing by entry"] += not (R + 2 <= e and is_peak(-L.l, R, 2))
                r["head is not lowest since pull start"] += L.l[int(x.top_i) + 1:e + 1].min() < L.l[H]
            return r, viol, keys
        b, o = rd(lad, "base"), rd(lad, "s4")
        rb, vb, kb = facts(b); ro, vo, ko = facts(o)
        print(lad, "前", dict(ro)); print("   ", "後", dict(rb)); print("    前の違反", len(vo), "消えた行", len(ko - kb), "うち違反", len((ko - kb) & vo), "違反でないのに消えた", len((ko - kb) - vo), "新しく出た三尊", len(kb - ko), "違反だが別の点で残った", len(vo & kb))
        P = lambda d: {(x.side, x.time, x.etype): (x.p_A, x.p_N, x.p_Hd, x.p_N2, x.p_R) for x in d[(d.method == "reversal") & (d.pattern == "IHS")].itertuples()}
        pb, po = P(b), P(o); print("    残った行で点が変わった", sum(pb[k] != po[k] for k in pb if k in po), "うち前は違反", sum(pb[k] != po[k] and k in vo for k in pb if k in po))
        q = lambda d: {(x.side, x.time, x.etype) for x in d[(d.method == "reversal") & (d.pattern == "DB")].itertuples()}
        print("    二番底 前", len(q(o)), "後", len(q(b)), "| 三尊・二番底のほかの行が同じか", len(o[o.method != "reversal"]) == len(b[b.method != "reversal"]))
        # 決まりを自分で当て直す
        keep = []
        for x in b.itertuples():
            s = 1 if x.side == "long" else -1; H, L = flip(F[ht], s), flip(L0, s); e, top = int(x.i), int(x.top_i); T = L.end[e]
            j = int(np.searchsorted(H.end, T, side="right")) - 1; en, sp = L.c[e], s * x.stop; rr = (L.h[top] - en) / (en - sp)
            g = rr >= 1.9995 and not L.h[top + 1:e + 1].max() > L.h[top] and not (abs((cal - T) / np.timedelta64(1, "m")) <= 60).any() and not spike(F[lt], e, 4, s) and not spike(F[ht], j, 6, s) and not (s > 0 and 158 <= en <= 162)
            f = x.rr_top >= 2 and not (x.pull_over or x.news or x.fall or x.band)
            keep.append(g); ok.setdefault("diff", Counter())[lad] += g != f; ok.setdefault("basic", Counter())[lad] += str(pd.Timestamp(T)) != x.time or abs(s * en - x.entry) > 2e-5 or abs(s * L.h[top] - x.target) > 2e-5 or ST[ht][j] != s
        b = b.assign(keep=keep); ok[lad] = b
        # 頭の影響: しぼった後
        go = o[(o.rr_top >= 2) & (o.pull_over == 0) & (o.news == 0) & (o.fall == 0) & (o.band == 0) & (o.method == "reversal") & (o.pattern == "IHS")]
        gk = [(x.side, x.time, x.etype) for x in go.itertuples()]; print("    決まりを通った三尊 前", len(gk), "違反", sum(k in vo for k in gk), "後", int((b.keep & (b.method == "reversal") & (b.pattern == "IHS")).sum()))
    print("決まりを自分で当てた結果と違う行", dict(ok["diff"]), "| 時刻・値段・利確・向きが違う行", dict(ok["basic"]))

    print("\n[2] 回数。重なり: 同じ向き・同じ時刻は1件")
    wk = lambda t: ((pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")).normalize())
    d0 = wk(F["M15"].t[F["M15"].t >= START]); days = {x for x in d0 if x.weekday() < 5}; mon = lambda x: x - pd.Timedelta(days=x.weekday()); weeks = {mon(x) for x in days}
    print("平日", len(days), "週", len(weeks))
    for name, lads, meth in (("大4h", LAD[:1], ("reversal", "line_htf")), ("小の計", LAD[2:], ("reversal", "line_htf")), ("大4h 反転だけ", LAD[:1], ("reversal",)), ("小の計 反転だけ", LAD[2:], ("reversal",))):
        seen, opp, first, line2 = {}, set(), {}, 0
        for lad in lads:
            for x in ok[lad].itertuples():
                if x.keep and x.method in meth: seen.setdefault((x.side, x.time), x)
        W = Counter(); Dd = set()
        for (sd, t), x in sorted(seen.items(), key=lambda v: v[0][1]):
            L = F[x.ladder.split(">")[1]]; s = 1 if sd == "long" else -1; top, e = int(x.top_i), int(x.i); a = flip(L, s)
            low = top + 1 + int(np.argmin(a.l[top + 1:e + 1])); lo, hi = np.searchsorted(m.t.values, [L.t[low], L.end[low]])
            z = lo + int(np.argmin((m.l if s > 0 else -m.h).values[lo:hi])); opp.add((sd, m.t.values[z])); first.setdefault((sd, str(L.t[top])), t)
            q = wk([t])[0]; W[mon(q)] += 1; Dd.add(q)
        n, o_, f_ = len(seen), len(opp), len(first)
        print(name, "入り", n, "機会", o_, "最初だけ", f_, "| 週", round(o_ / len(weeks), 3), round(f_ / len(weeks), 3), "| 1日", round(o_ / len(days), 3), round(f_ / len(days), 3), "| 無い週", len(weeks - set(W)), "| 入りのある日", len(Dd))
    print("\n[1b] 2回接触の線: 自分で作った一覧と比べる(しぼる前)")
    for lad in LAD:
        ht, lt = lad.split(">"); b = ok[lad]; b = b[b.method == "line_htf"]; mine = {}
        for s in (1, -1): mine.update(my_line_rows(F[ht], F[lt], ST[ht], s, 2))
        their = {(x.side, x.time, x.etype): x for x in b.itertuples()}
        bad = sum(abs(mine[k][c] - getattr(their[k], c)) > 2e-5 for k in mine.keys() & their.keys() for c in ("entry", "stop", "target", "line")); bt = sum(mine[k]["n"] != their[k].touches for k in mine.keys() & their.keys())
        print(lad, "自分", len(mine), "一覧", len(their), "同じ", len(mine.keys() & their.keys()), "値段の違い", bad, "接触の数の違い", bt)
        r = Counter(); gap, dip, over = [], [], []
        for k, x in their.items():
            if not x.keep or k not in mine: continue
            v = mine[k]; A = flip(F[ht], v["s"]); tc, i, lv = v["tc"], v["i"], v["s"] * v["line"]; a = A.a[i]; r["通った"] += 1
            r["接触2回"] += len(tc) == 2; r["接触が抜けの時までに確定していない"] += max(tc) + 5 > i
            c = slice(tc[0], tc[-1] + 1); gap.append(tc[-1] - tc[0]); dip.append((lv - A.l[c].min()) / a)
            r["2つの接触の間が線からATR1未満しか離れない"] += dip[-1] < 1; r["接触の間隔が10本以下"] += gap[-1] <= 10
            r["抜けの前に終値が線の上に出た"] += bool((A.c[tc[0]:i] > lv).any()); r["抜けの前に高値が線を越えた"] += bool((A.h[tc[0]:i] > lv).any()); over.append((A.c[i] - lv) / a)
            r["線が3回以上抜かれた(K23 filter4)"] += x.prior_breaks >= 3
        print("    ", dict(r), "間隔の真ん中", np.median(gap), "離れATR真ん中", round(np.median(dip), 2), "抜けの終値ATR 下1割/真ん中", np.round(np.percentile(over, [10, 50]), 2))

    print("\n[3] くじを自分で引き直す")
    key = pd.read_csv(STUDY / "page/key.csv", encoding="utf-8-sig"); b, o = ok["H4>M15"], rd("H4>M15", "s4")
    g = lambda d: d[(d.rr_top >= 2) & (d.pull_over == 0) & (d.news == 0) & (d.fall == 0) & (d.band == 0)].drop_duplicates(["method", "side", "time", "entry", "stop"])
    o, b = g(o), g(b)
    sel = dict(A=lambda d: d[(d.method == "reversal") & (d.pattern == "IHS") & (d.break_over_neck2 == 1)], B=lambda d: d[(d.method == "reversal") & (d.pattern == "IHS") & (d.break_over_neck2 == 0)],
               C=lambda d: d[(d.method == "reversal") & (d.pattern == "DB")], D=lambda d: d[d.method == "cont_pull"], E=lambda d: d[d.method == "line_htf"])
    def draw(old, new):
        rng = np.random.default_rng(60); used, out, log = set(), [], []
        for q, n in zip("ABCDE", (3, 2, 2, 2, 1)):
            x = sel[q](old).sort_values(["time", "side", "etype"], kind="stable"); T = [(r.time, r.side, r.method, r.pattern, r.etype) for r in x.itertuples()]
            Y = {(r.time, r.side, r.method, r.pattern, r.etype): r for r in sel[q](new).itertuples()}; c = 0
            for k in rng.permutation(len(T)):
                if c == n: break
                r = Y.get(T[k])
                if r is None: log.append((q, *T[k], "今は無い")); continue
                if (r.side, r.opp) in used: log.append((q, *T[k], "同じ押し")); continue
                used.add((r.side, r.opp)); out.append(r); c += 1
        return [out[k] for k in rng.permutation(len(out))], log
    got, log = draw(o, b); print("飛ばした", log)
    print("10枚とも key.csv と同じ順", [r.time for r in got] == list(key.time), "| 値も同じ", all(abs(getattr(r, c) - k[c]) < 1e-9 for r, (_, k) in zip(got, key.iterrows()) for c in ("entry", "stop", "target")))
    print("直す前の一覧だけのくじ", [r.time for r in draw(o, o)[0]]); print("新しい一覧だけで引いた時", [r.time for r in draw(b, b)[0]])
    return m, F, ST, ok


if __name__ == "__main__":
    main()
