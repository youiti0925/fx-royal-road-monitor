"""点検役の自分のコード(five.py を読み込まない)。15分足・5分足の走査を作り直し、数え方の穴を別々に数える。
成績は計算しない。判断の足より後は読まない。 python own.py -> own_moments.csv.gz, own_counts.csv"""
import bisect, sys
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
DATA = HERE.parents[3] / "data/ohlc/fxcm_m1"
A, B = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
K, TOL, W, LOOK, DIV = 5, .3, 5, 250, 60

def load():
    x = pd.concat([pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz") for y in (2022, 2023, 2024, 2025)])
    x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    x = x[(x.t >= A) & (x.t < B)].sort_values("t")
    return x.set_index("t")[["BidOpen", "BidHigh", "BidLow", "BidClose"]].set_axis(list("ohlc"), axis=1)

def agg(m, mins):
    if mins < 240:
        lab = m.index.floor(f"{mins}min"); end = lambda z: z + pd.Timedelta(minutes=mins)
    else:                                     # NY 17時区切り
        ny = m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
        lab = ny.floor("4h")
        end = lambda z: (z + pd.Timedelta(hours=4) - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    d = m.groupby(lab).agg(dict(o="first", h="max", l="min", c="last"))
    d["end"] = end(pd.DatetimeIndex(d.index)); d["start"] = d.index
    return d.reset_index(drop=True)

def tops(x):                                  # 左右5本。同値は先
    n = len(x); out = []
    for j in range(K, n - K):
        v = x[j]
        if v > x[j-K:j].max() and v >= x[j+1:j+K+1].max(): out.append(j)
    return out

def direction(d):                             # M166。交互の山谷、端より前の最後の谷を終値で割るまで
    h, l, c = d.h.values, d.l.values, d.c.values
    T, L = set(tops(h)), set(tops(-l)); z = []; st = 0; e = -1; out = []
    for i in range(len(c)):
        j = i - K
        for kind, S, p in ((1, T, h), (-1, L, -l)):
            if j in S:
                if z and z[-1][0] == kind:
                    if p[j] > p[z[-1][1]]: z[-1] = (kind, j)
                else: z.append((kind, j))
        if st == 0:
            H = [q for k, q in z if k == 1]; Lo = [q for k, q in z if k == -1]
            if H and c[i] > h[H[-1]]: st, e = 1, i
            elif Lo and c[i] < l[Lo[-1]]: st, e = -1, i
        else:
            if (h[i] > h[e]) if st == 1 else (l[i] < l[e]): e = i
            q = next((q for k, q in reversed(z) if k == -st and q < e), None)
            if q is not None and (c[i] < l[q] if st == 1 else c[i] > h[q]):
                e += int(np.argmin(l[e:i+1]) if st == 1 else np.argmax(h[e:i+1])); st = -st
        out.append(st)
    return np.array(out)

class S:
    def __init__(s, d, sg):
        s.o, s.c = sg * d.o.values, sg * d.c.values
        s.h, s.l = (d.h.values, d.l.values) if sg > 0 else (-d.l.values, -d.h.values)
        pc = np.r_[s.c[0], s.c[:-1]]; tr = np.maximum(s.h, pc) - np.minimum(s.l, pc)
        a = np.full(len(tr), np.nan); a[13] = tr[:14].mean()
        for i in range(14, len(a)): a[i] = (13 * a[i-1] + tr[i]) / 14
        s.a = a; f = lambda n: pd.Series(s.c).ewm(span=n, adjust=False).mean().values
        s.e = f(25); s.m = f(12) - f(26); s.H = tops(s.h); s.L = tops(-s.l)
        s.brk = {}
        for q in s.H:
            j = q + K + 1
            while j < len(s.c) and s.c[j] <= s.h[q]: j += 1
            s.brk[q] = j
    def line(s, p, i):
        t = TOL * s.a[i]; best = None
        for q in s.H[bisect.bisect_left(s.H, p-LOOK):bisect.bisect_left(s.H, p-K)]:
            v, b = s.h[q], s.brk[q]
            if b < p and abs(s.l[p]-v) <= t and s.c[i] > v and s.c[b:i+1].min() >= v-t and (best is None or abs(s.l[p]-v) < abs(s.l[p]-best[0])): best = (v, q, b)
        return best
    def anyline(s, p, i):                     # 前の谷の水平線・2つの谷の斜め線
        t = TOL * s.a[i]; L = s.L[bisect.bisect_left(s.L, p-LOOK):bisect.bisect_left(s.L, p-K)]
        for q in L:
            v = s.l[q]
            if abs(s.l[p]-v) <= t and s.c[i] > v and s.c[q:i+1].min() >= v-t: return True
        if len(L) > 1 and s.l[L[-1]] > s.l[L[-2]]:
            q1, q2 = L[-2:]; g = s.l[q2] + (s.l[q2]-s.l[q1])/(q2-q1)*np.arange(i-q2+1)
            return bool(abs(s.l[p]-g[p-q2]) <= t and s.c[i] > g[-1] and (s.c[q2:i+1]-g).min() >= -t)
        return False
    def shapes(s, j):
        o, h, l, c = s.o[j], s.h[j], s.l[j], s.c[j]; b = abs(c-o); dn = min(o, c)-l; up = h-max(o, c); r = set()
        if dn >= 2*b and dn > up: r.add("pin"); 
        if dn >= 2*b and dn > up and c > o: r.add("bullpin")
        if c > o and s.c[j-1] < s.o[j-1] and o <= s.c[j-1] and c >= s.o[j-1] and b > s.o[j-1]-s.c[j-1]: r.add("eng")
        if c > o and b >= s.a[j]: r.add("big")
        return r
    def pa(s, p, i, bull=False):
        if p > i: return False
        pin = {"bullpin"} if bull else {"pin"}
        r = s.shapes(p)
        if (r & pin) if bull else (r - {"bullpin"}): return True
        if not bull and p+1 <= i and (p+1 < i or s.l[i] <= s.l[p]+TOL*s.a[i]) and s.shapes(p+1) & {"eng", "big"}: return True
        r = s.shapes(i)
        return bool(s.l[i] <= s.l[p]+TOL*s.a[i] and ((r & pin) if bull else (r - {"bullpin"})))
    def ma(s, p, i): return bool(s.e[i] > s.e[i-1] and s.l[p] <= s.e[p]+TOL*s.a[i] and s.c[i] > s.e[i] and (s.l[p-W:p] > s.e[p-W:p]).any())
    def div(s, p):
        n = bisect.bisect_left(s.L, p-K)
        return bool(n and p-s.L[n-1] <= DIV and s.l[p] < s.l[s.L[n-1]] and s.m[p] > s.m[s.L[n-1]])

def scan(m, tf, hf):
    d, hb = agg(m, tf), agg(m, hf); st = direction(hb)
    n = np.searchsorted(hb.end.values, d.end.values, side="right") - 1; rows = []
    for sg in (1, -1):
        x = S(d, sg)
        for i in range(300, len(d)):
            if n[i] < 0 or st[n[i]] != sg: continue
            p = i-W+1+int(np.argmin(x.l[i-W+1:i+1])); L = x.line(p, i)
            f = (L is not None, x.ma(p, i), x.div(p), x.pa(p, i)); g = 1+sum(f)
            if g < 3: continue
            k = bisect.bisect_left(x.H, p-K); sw = x.H[k-1] if k else 0
            stop = x.l[p]-.5*x.a[p]; back = min(sw, L[2]+1) if L else sw   # 抜けの足そのものは線の下から来るので除く
            rows.append((sg, i, p, sw, sw+int(np.argmin(x.l[sw:i+1])), g, *f, x.l[sw:i+1].min() > stop, x.l[back:i+1].min() > stop,
                L is not None or x.anyline(p, i), x.pa(p, i, True), p-L[2] if L else -1, x.l[p] >= x.e[p]-TOL*x.a[i], x.e[i] > x.e[i-5],
                x.c[i] >= x.h[sw:i].max(), bool(L and not (x.c[L[2]-1] <= L[0] < x.c[L[2]])), (x.c[i]-x.l[p])/x.a[i], d.end[i]))
    return pd.DataFrame(rows, columns="side i p swing low n line ma osc pa clean clean_brk anyline bullpin brk_gap notpierced ma5 above_prev badbreak dist time".split())

def tab(x, name, tf, nd, nw):
    out = []
    for lab, y in (("5", x[x.n == 5]), ("4+", x[x.n >= 4]), ("3+", x[x.n >= 3])):
        e = y.drop_duplicates(["side", "p"]); o = len(e.drop_duplicates(["side", "swing"])); q = len(e.drop_duplicates(["side", "low"]))
        out.append(dict(足=tf, 条件=name, 根拠=lab, 入り=len(e), 機会_同じ前の山=o, 週=round(o/nw, 2), 一日=round(o/nd, 2), 機会_同じ押しの底=q, 底_週=round(q/nw, 2)))
    return out

if __name__ == "__main__":
    m = load(); c = pd.Series(m.index.normalize()).value_counts(); dd = pd.DatetimeIndex(c[c >= 600].index)
    nd, nw = len(dd), len(set(dd - pd.to_timedelta(dd.weekday, unit="D"))); print(nd, nw, m.index[-1]); rows = []; allx = []
    for tf, hf in ((15, 240), (5, 60)):
        x = scan(m, tf, hf); x["tf"] = tf; allx.append(x); print(tf, len(x), flush=True)
        rows += tab(x, "作った人と同じ決まり", tf, nd, nw)
        rows += tab(x[x.clean], "損切り未到達(前の山から)", tf, nd, nw)
        rows += tab(x[x.clean_brk], "損切り未到達(線の抜けから)", tf, nd, nw)
        z = x.assign(n=1+x.line.astype(int)+x.ma+x.osc+(x.pa & x.anyline)); rows += tab(z[z.clean_brk], "+値動きは線の上だけ", tf, nd, nw)
        z = x.assign(n=1+x.line.astype(int)+x.ma+x.osc+(x.bullpin & x.anyline)); rows += tab(z[z.clean_brk], "+値動きは線の上の下ヒゲ陽線だけ(18枚目の字)", tf, nd, nw)
        z = x.assign(n=1+(x.line & (x.brk_gap > 2)).astype(int)+x.ma+x.osc+(x.pa & x.anyline)); rows += tab(z[z.clean_brk], "+値動きは線の上+抜けてから3本以上後の戻り", tf, nd, nw)
        y = x[x.n >= 4]; print(tf, "bad break", x.badbreak.sum(), "gap<=2 of line", ((x.brk_gap <= 2) & x.line).sum(), x.line.sum(), "above prev 4+", y.above_prev.mean(), "4+ pa no line", (y.pa & ~y.anyline).mean())
        print(y.groupby(["line", "ma", "osc", "pa"]).size())
    X = pd.concat(allx); X.to_csv(HERE/"own_moments.csv.gz", index=False)
    r = pd.DataFrame(rows); r.to_csv(HERE/"own_counts.csv", index=False, encoding="utf-8-sig"); print(r.to_string())
    for g in (5, 4):
        a, b = [X[(X.tf == t) & (X.n >= g) & X.clean_brk].drop_duplicates(["side", "swing"]) for t in (15, 5)]
        dup = sum(((a.side == r.side) & ((a.time-r.time).abs() <= pd.Timedelta(hours=1))).any() for r in b.itertuples()); print("M5 opp with M15 opp same side within 1h", g, dup, len(b))
