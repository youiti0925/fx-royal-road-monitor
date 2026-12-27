"""Line strength: does a line with more past bounces hold more often? (experiment; ../PLAN.md addendum)
usage: python lines_test.py <scratch dir>"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

if len(sys.argv) == 2:
    sys.argv = [sys.argv[0], "unused", sys.argv[1]]       # run.py reads argv[2] as scratch dir

import run

R = run.__dict__
LS, mk, FR, OUT = R["LS"], R["mk"], R["FR"], R["OUT"]
import data as D
import filters as F
import scan as S
import zonefirst as Z

K, DEPART, TOL, BREAK = 5, 1.0, 0.5, 0.3
PERIOD_H, PERIOD_S, APART = 250, 120, 20
FIB = (0.382, 0.5, 0.618)
FIBTOL = 0.5
PAIRS = (("H4", "M15", "big"), ("H1", "M15", "big"), ("M15", "M5", "small"))


class Side:
    def __init__(self, htf, ltf, s):
        self.s = s
        self.sh = S.Shapes(mk, htf, ltf, s, dict(S.P), F.News(mk.pair))
        self.H, self.L = self.sh.H, self.sh.L
        self.ok = Z.direction_ok(self.sh) & (self.L.end >= np.datetime64(LS.START))
        ph, pl = D.pivots(self.H.h, self.H.l, K)
        self.lows = pl
        piv = sorted([(int(p), float(self.H.h[p])) for p in ph] + [(int(p), float(self.H.l[p])) for p in pl])
        self.pi = np.array([p for p, _ in piv])
        self.pv = np.array([v for _, v in piv])
        self.w = Z.waves(self.sh, "turn")

    def bounces(self, j, at, idx, price):
        """separate bounces among swings idx/price (confirmed by line bar j) on the line at(i). Returns their bar indices."""
        H = self.H
        tol = TOL * H.a[j]
        hit = idx[np.abs(price - at(idx)) <= tol]
        out = []
        for i in hit:
            if not out:
                out.append(int(i))
                continue
            x = np.arange(out[-1] + 1, i)
            if len(x) and max((H.h[x] - at(x)).max(), (at(x) - H.l[x]).max()) >= DEPART * H.a[j]:
                out.append(int(i))
        return out

    def episodes(self, at, first, last_h, count, kind, rows):
        """walk the entry bars of one line. at(i) = line price at line-frame bar position i."""
        L, H, sh = self.L, self.H, self.sh
        start = int(np.searchsorted(L.t, H.end[first]))
        end = int(np.searchsorted(L.t, H.end[min(last_h, len(H.end) - 1)]))
        if end <= start:
            return
        j = sh.j[start:end]                                   # line bars closed at each entry bar
        v = at(j + 1)                                         # line price on the forming line bar
        aH = H.a[j]
        lo, hi, c = L.l[start:end], L.h[start:end], L.c[start:end]
        near = lo <= v + TOL * aH
        away = hi >= v + DEPART * aH
        broke = c < v - BREAK * L.a[start:end]
        departed = in_ep = False
        left = 0
        for k in range(end - start):
            if not in_ep:
                if departed and near[k]:
                    in_ep, departed = True, False
                else:
                    if away[k] and not departed:
                        departed, left = True, k
                    continue
            if broke[k]:
                in_ep = False
                continue
            e = start + k
            if c[k] > v[k] and self.ok[e] and LS.candle_ok(L, e):
                b = count(int(j[k]))
                if b:
                    rows.append(self.row(kind, e, float(v[k]), int(j[k]), b, float(L.h[start + left:e + 1].max()), lo, start))
                in_ep = False
            if away[k]:
                in_ep, departed, left = False, True, k

    def row(self, kind, e, v, j, b, target, lo, start):
        L, H, s, sh = self.L, self.H, self.s, self.sh
        entry = float(L.c[e])
        if kind == "horizontal":
            level, ctype = v - BREAK * L.a[e], 1
        else:
            level, ctype = v - 0.5 * L.a[e], 0
        a, z = self.w["start"][e], self.w["end"][e]
        fib = ""
        if np.isfinite(a) and z > a:
            near = [r for r in FIB if abs(z - r * (z - a) - v) <= FIBTOL * H.a[j]]
            fib = "/".join(f"{r * 100:g}" for r in near)
        low_i = max(start, e - 12) + int(np.argmin(L.l[max(start, e - 12):e + 1]))
        return dict(kind=kind, ladder=sh.name, s=s, e=e, time=pd.Timestamp(L.end[e]), entry=s * entry, line=s * v,
                    level=s * level, tp=s * target, ctype=ctype, bounces=len(b), fib=fib,
                    bounce_bars=";".join(map(str, b)), line_j=j,
                    rr=(target - entry) / (entry - level) if entry > level else np.nan,
                    block=LS.common(sh, e, entry), opp=str(mk.low_minute(sh.Lb, low_i, s)))

    def horizontal(self):
        rows = []
        for n, (p, v) in enumerate(zip(self.pi, self.pv)):
            first = p + K
            if first >= len(self.H.c) or self.H.end[min(p + PERIOD_H, len(self.H.end) - 1)] < np.datetime64(LS.START):
                continue
            at = lambda i, v=v: v + 0.0 * i

            def count(j, at=at, v=v):
                m = (self.pi + K <= j) & (self.pi >= j - PERIOD_H)
                return self.bounces(j, at, self.pi[m], self.pv[m]) if np.isfinite(self.H.a[j]) else []

            self.episodes(at, first, p + PERIOD_H, count, "horizontal", rows)
        return rows

    def slanted(self):
        H, pl = self.H, self.lows
        pairs = {}
        for j in range(PERIOD_S, len(H.c)):
            known = pl[(pl + K <= j) & (pl >= j - PERIOD_S)]
            if len(known) < 2:
                continue
            a = int(known[np.argmin(H.l[known])])
            for b in known[known >= a + APART]:
                pairs.setdefault((a, int(b)), set()).add(j)
        rows = []
        for (a, b), valid in pairs.items():
            j0, j1 = min(valid), max(valid)
            if H.end[min(j1 + 1, len(H.end) - 1)] < np.datetime64(LS.START):
                continue
            g = (H.l[b] - H.l[a]) / (b - a)
            at = lambda i, a=a, g=g: H.l[a] + g * (i - a)
            x = np.arange(a, b + 1)
            if (H.c[x] < at(x) - BREAK * H.a[x]).any():
                continue

            def count(j, at=at, a=a, valid=valid):
                if j not in valid:                             # not the period's line at that time
                    return []
                idx = pl[(pl >= a) & (pl + K <= j)]
                return self.bounces(j, at, idx, H.l[idx])

            self.episodes(at, j0, j1 + 1, count, "slanted", rows)
        return rows


def build():
    rows = []
    for htf, ltf, size in PAIRS:
        for s in (1, -1):
            x = Side(htf, ltf, s)
            for r in x.horizontal() + x.slanted():
                r["size"] = size
                rows.append(r)
            print("built", htf, ltf, s, len(rows), flush=True)
    d = pd.DataFrame(rows)
    d = d[(d.time >= LS.START) & (d.time < LS.CUT) & (d.block == "")]
    d = d[d.s * (d.entry - d.level) > 0]
    d = d[d.s * (d.tp - d.entry) > 0]
    d = d.sort_values(["time", "bounces"], ascending=[True, False], kind="stable")
    d = d.drop_duplicates(["kind", "size", "s", "opp"]).drop_duplicates(["kind", "size", "s", "time"])
    return d.reset_index(drop=True)


def edge_rerun():
    """edge_vs_random A 'original line(htf)' with the repaired code."""
    rows = []
    out = {}
    lads = dict(big=("H4>M15", "H1>M15"), small=("H1>M5", "M15>M5", "M15>M1", "M5>M1"))
    got = []
    for size, ls in lads.items():
        for lad in ls:
            h, l = lad.split(">")
            d = S.find(mk, h, l, methods=("line_htf",))
            d = d[d.method == "line_htf"]
            d["time"] = pd.to_datetime(d.time)
            d = d[(d.time >= LS.START) & (d.time < LS.CUT)]
            ok = (d.pull_over == 0) & (d.news == 0) & (d.fall == 0) & (d.band == 0)
            d = d[ok]
            s = np.where(d.side == "long", 1, -1)
            F_ = FR[l]
            e = np.searchsorted(F_.end, d.time.values.astype("datetime64[ns]"))
            st = {}
            for tf in ("D", "H4"):
                b = mk.bars(tf)
                j = np.searchsorted(b.end, d.time.values.astype("datetime64[ns]"), side="right") - 1
                st[tf] = mk.state(tf, 5)[0][np.clip(j, 0, None)]
            keep = (st["D"] == s) & (st["H4"] == s)
            cand = np.array([LS.candle_ok(D.mirror(mk.bars(l), si), i) for si, i in zip(s, e)])
            x = pd.DataFrame(dict(ladder=lad, size=size, s=s, e=e, time=d.time.values, opp=d.opp.values,
                                  entry=d.entry.values, line=d.line.values, wick=d.stop.values, tp=d.target.values,
                                  candle=cand))[keep]
            got.append(x)
            print("edge", lad, len(x), flush=True)
    a = pd.concat(got, ignore_index=True)
    atr = np.array([FR[l.split(">")[1]].a[i] for l, i in zip(a.ladder, a.e)])
    a["body"] = a.line - a.s * BREAK * atr
    return a


HOUR = {}


def hour_random(x, year, sym, seed):
    """random bars matched on side, daily+4h, and UTC hour"""
    rng = np.random.default_rng(seed)
    out = np.full((len(x), 1000), np.nan, np.float32)
    x = x.reset_index(drop=True)
    tfs = x.ladder.str.split(">").str[1]
    hours = [pd.Timestamp(FR[t].end[i]).hour for t, i in zip(tfs, x.e)]
    for (tf, s, hr), g in x.groupby([tfs, "s", pd.Series(hours, name="hr")]):
        F_ = FR[tf]
        if (tf, s, year) not in HOUR:
            pool = F_.pool[year, s]
            HOUR[tf, s, year] = (pool, pd.DatetimeIndex(F_.end[pool]).hour.values)
        pool, ph = HOUR[tf, s, year]
        for w in (0, 1, 3, 12):
            p = pool[np.minimum((ph - hr) % 24, (hr - ph) % 24) <= w]
            if len(p):
                break
        r = p[rng.integers(len(p), size=(len(g), 1000))].ravel()
        side = np.full(r.size, s)
        fill = R["fill_prices"](F_, r, side, False)
        dist = sym * F_.a[r]
        pips = R["walk"](F_, F_.start[r], side, np.zeros(r.size), fill - s * dist, fill + s * dist)[0]
        out[g.index.values] = pips.reshape(len(g), 1000)
    return out


def sym_stats(x, k, year, hour, seed):
    y = x.copy()
    for tf, g in x.groupby(x.ladder.str.split(">").str[1]):
        F_ = FR[tf]
        e = g.e.values.astype(int)
        f = R["fill_prices"](F_, e, g.s.values, False)
        y.loc[g.index, "level"] = f - g.s.values * k * F_.a[e]
        y.loc[g.index, "tp"] = f + g.s.values * k * F_.a[e]
    y["ctype"] = 0
    t = R["trades"](y)
    m = t.pips.notna().values
    if not m.sum():
        return {}
    z = hour_random(y, year, k, seed) if hour else R["randoms"](y, year, sym=k, seed=seed)
    z = z[m]
    w = (np.nan_to_num(z, nan=-1.0) > 0).sum(axis=0) / np.maximum(np.isfinite(z).sum(axis=0), 1) * 100
    obs = 100 * (t.pips[m] > 0).mean()
    tag = f"sym{k}" + ("_hour" if hour else "")
    return {tag: round(obs, 1), tag + "_random": round(w.mean(), 1), tag + "_p95": round(np.quantile(w, .95), 1),
            "p_" + tag: round((1 + int((w >= obs - 1e-9).sum())) / 1001, 3)}


def main():
    d = build()
    d.to_csv(OUT / "line_entries.csv", index=False, float_format="%.6g")
    rows, seed = [], 0

    def emit(label, x):
        nonlocal seed
        seed += 13
        for y, (p, q) in R["YEARS"].items():
            part = x[(x.time >= p) & (x.time < q)].reset_index(drop=True)
            r, _ = R["stats"](x.reset_index(drop=True), {}, seed=seed)
            r = r[y - 1]
            r.pop("sym2_win", None), r.pop("sym2_random", None), r.pop("p_sym2", None)
            if len(part):
                r.update(sym_stats(part, 2, y, False, seed + y))
            rows.append(dict(label, **r))

    for kind, classes in (("horizontal", (("1", 1, 1), ("2", 2, 2), ("3+", 3, 999))),
                          ("slanted", (("2", 2, 2), ("3", 3, 3), ("4+", 4, 999)))):
        for size in ("big", "small"):
            base = d[(d.kind == kind) & (d["size"] == size)]
            for name, a, b in classes:
                x = base[base.bounces.between(a, b)]
                emit(dict(table="bounces", kind=kind, size=size, bounces=name, fib="all"), x)
                emit(dict(table="bounces_2R", kind=kind, size=size, bounces=name, fib="all"), x[x.rr >= 2])
                emit(dict(table="fib", kind=kind, size=size, bounces=name, fib="with"), x[x.fib != ""])
                emit(dict(table="fib", kind=kind, size=size, bounces=name, fib="without"), x[x.fib == ""])
            emit(dict(table="fib", kind=kind, size=size, bounces="any", fib="with"), base[base.fib != ""])
            emit(dict(table="fib", kind=kind, size=size, bounces="any", fib="without"), base[base.fib == ""])
            print("done", kind, size, len(base), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "lines.csv", index=False)

    a = edge_rerun()
    rows = []
    for size in ("big", "small"):
        for name, cand, ctype, col in (("original (scan candle, wick stop)", False, 0, "wick"),
                                       ("repaired (K42 candle, body-close stop)", True, 1, "body")):
            x = a[(a["size"] == size)]
            if cand:
                x = x[x.candle]
            x = x.assign(level=x[col], ctype=ctype)
            x = x[(x.s * (x.entry - x.level) > 0) & (x.s * (x.tp - x.entry) >= 2 * x.s * (x.entry - x.level))]
            x = x.sort_values(["time", "ladder"]).drop_duplicates(["s", "opp"]).drop_duplicates(["s", "time"]).reset_index(drop=True)
            st, _ = R["stats"](x, dict(table="edge_line", size=size, version=name), seed=900)
            for y, (p, q) in R["YEARS"].items():
                part = x[(x.time >= p) & (x.time < q)].reset_index(drop=True)
                r = st[y - 1]
                if len(part):
                    for k in (1, 2):
                        r.update(sym_stats(part, k, y, False, 40 + y + k))
                    r.update(sym_stats(part, 1, y, True, 70 + y))
                rows.append(r)
            print("edge", size, name, len(x), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "edge_line_rerun.csv", index=False)


if __name__ == "__main__":
    main()
