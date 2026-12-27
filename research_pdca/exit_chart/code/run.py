"""python -B run.py  (rules: ../PLAN.md). Entry = zone_year2/check/own.py, unchanged. Data < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own
from own import PIP

DELAY, EXTRA, DRAWS = 1, 0.5, 1000
STOPS, TARGETS = ("P1", "P2", "P3", "P1c", "P2c"), ("Q1", "Q2", "Q3", "Q4")
CELLS = [(s, t) for s in STOPS for t in TARGETS]
MIN = np.timedelta64(1, "m")


def push_lows(b):
    """own.direction() loop again: after each bar, the last confirmed swing low before the running high (up state)."""
    h, l, c = b["h"], b["l"], b["c"]
    st, _, lows, snap = own.direction(b)
    highs, s, ext, out, k = [], 0, 0, [], 5
    for i in range(len(c)):
        p = i - k
        if p >= k and h[p] > h[p-k:p].max() and h[p] >= h[p+1:i+1].max(): highs.append(p)
        lo = lows[:snap[i]]
        if s == 0:
            if highs and c[i] > h[highs[-1]]: s, ext = 1, i
            elif lo and c[i] < l[lo[-1]]: s, ext = -1, i
        elif s == 1:
            if h[i] > h[ext]: ext = i
            d = next((q for q in reversed(lo) if q < ext), None)
            if d is not None and c[i] < l[d]: s, ext = -1, ext + int(np.argmin(l[ext:i+1]))
        else:
            if l[i] < l[ext]: ext = i
            d = next((q for q in reversed(highs) if q < ext), None)
            if d is not None and c[i] > h[d]: s, ext = 1, ext + int(np.argmax(h[ext:i+1]))
        assert s == st[i]
        d = next((q for q in reversed(lo) if q < ext), None) if s == 1 else None
        out.append(np.nan if d is None else l[d])
    return np.array(out)


class Ctx:
    def __init__(self):
        D = self.D = own.Data(own.load())
        assert D.m.t.max() < pd.Timestamp("2024-02-01")
        self.vis = own.all_visits(D)
        self.byid = {id(v): v for v in self.vis}
        W = own.Walk(D)
        self.N = len(D.t)
        self.spread = np.maximum(W.ask[3] - W.bid[3], 0.4 * PIP)
        self.SIDE = {}
        for s in (1, -1):   # everything in "buy" form (price * s)
            inn, out = (W.ask, W.bid) if s > 0 else (W.bid, W.ask)
            o, h, l, c = out
            x = dict(fill=s * inn[0], o=s * o, h=s * (h if s > 0 else l), l=s * (l if s > 0 else h), c=s * c)
            B = own.mirror(D.B["M15"], s); hi = B["h"]
            x["M15"] = B
            x["sh"] = np.array([p for p in range(5, len(hi) - 5)
                                if hi[p] > hi[p-5:p].max() and hi[p] >= hi[p+1:p+6].max()])
            for htf in ("H1", "H4"):
                H = own.mirror(D.B[htf], s)
                x[htf] = dict(H, push=push_lows(H))
            self.SIDE[s] = x

    def minute(self, when):
        """First 1m index at/after when + 1 min."""
        return int(np.searchsorted(self.D.t, np.datetime64(when, "ns") + DELAY * MIN))

    def places(self, v, b):
        """All places known at the close of bar b (buy form)."""
        s, u = v["s"], b["u"]; X = self.SIDE[s]; B = X["M15"]
        a, z, C = b["a"], b["z"], B["c"][u]
        sig = B["end"][u]
        k = int(np.searchsorted(self.D.t, sig)) - 1
        buf = self.spread[k] + PIP
        line = z - 0.786 * (z - a)
        low = B["l"][v["u"]:u+1].min()
        # wave start bar on M15: last bar before u whose low is at/below a
        below = np.flatnonzero(B["l"][:u+1] <= a + 1e-9)
        ia = int(below[-1]) if len(below) else 0
        sw = X["sh"]
        sw = sw[(sw >= ia) & (sw <= u - 5)]
        near = B["h"][sw][(B["h"][sw] > C + 1e-9) & (B["h"][sw] < z - 1e-9)]
        q2 = near.min() if len(near) else z
        hard = dict(P1=line - buf, P2=a - buf, P3=low - buf, P1c=a - buf, P2c=None)
        close = dict(P1=None, P2=None, P3=None, P1c=line, P2c=a)
        place = dict(P1=line - buf, P2=a - buf, P3=low - buf, P1c=line - buf, P2c=a - buf)   # for skip rule / P2c risk
        return dict(a=a, z=z, C=C, sig=sig, buf=buf, line=line, low=low, q2=q2, ia=ia, hard=hard, close=close, place=place)

    def first(self, i, fn, stop_at=None):
        a, step, N = i, 3000, self.N if stop_at is None else min(self.N, stop_at)
        while a < N:
            b = min(N, a + step); m = fn(a, b)
            if m.any(): return a + int(np.argmax(m))
            a, step = b, step * 4
        return None

    def close_exit(self, s, htf, sig, level):
        """First 1m index where a close-beyond-level order (wave bar closing after sig) would fill."""
        H = self.SIDE[s][htf]
        j0 = int(np.searchsorted(H["end"], sig, side="right"))
        m = H["c"][j0:] < level - 1e-9
        if not m.any(): return self.N
        return min(self.N, self.minute(H["end"][j0 + int(np.argmax(m))]))

    def walk(self, s, i, hard, kc, target):
        """(exit price, minute, how). kc = minute of a pending close-based exit (N if none). Stop wins a shared minute."""
        X = self.SIDE[s]; o, h, l = X["o"], X["h"], X["l"]
        def hit(a, b):
            m = np.zeros(b - a, bool)
            if hard is not None: m |= l[a:b] <= hard + 1e-9
            if target is not None: m |= h[a:b] >= target - 1e-9
            return m
        k = self.first(i, hit, kc) if (hard is not None or target is not None) else None
        if k is None:
            if kc < self.N: return o[kc], kc, "close"
            return X["c"][self.N-1], self.N - 1, "end"
        if hard is not None and l[k] <= hard + 1e-9: return min(o[k], hard), k, "stop"
        return (max(o[k], target) if k == i else target), k, "target"

    def q4(self, s, htf, i, sig, hard, kc, z):
        X = self.SIDE[s]; H = X[htf]; N = self.N
        ex, k, how = self.walk(s, i, hard, kc, z)
        if how != "target": return ex, k, how
        j = int(np.searchsorted(H["start"], self.D.t[k], side="right")) - 1
        kd = min(N, self.minute(H["end"][j]))          # decision fill minute
        kk = self.first(k, lambda a, b: X["l"][a:b] <= hard + 1e-9, min(kc, kd)) if hard is not None else None
        if kk is not None: return min(X["o"][kk], hard), kk, "stop"
        if kc < kd: return X["o"][kc], kc, "close"
        if kd >= N: return X["c"][N-1], N - 1, "end"
        if not H["c"][j] > z + 1e-9: return X["o"][kd], kd, "take"
        lvl, kt = -np.inf, N
        for jj in range(j, len(H["c"])):
            if jj > j and H["c"][jj] < lvl - 1e-9:
                kt = min(N, self.minute(H["end"][jj])); break
            if np.isfinite(H["push"][jj]): lvl = max(lvl, H["push"][jj])
        ex, k, how = self.walk(s, kd, hard, min(kt, kc), None)
        return ex, k, "trail" if how == "close" else how

    def cells_at(self, v, b):
        """{cell: result dict} for an entry at bar b. Cells whose hard stop is already gone at the fill are absent."""
        s, htf = v["s"], v["htf"]; X = self.SIDE[s]; p = self.places(v, b); i = self.minute(p["sig"])
        out = {}
        if i >= self.N: return out
        px = X["fill"][i]; C, z, q2 = p["C"], p["z"], p["q2"]
        for S in STOPS:
            hard = p["hard"][S]
            if hard is not None and X["o"][i] <= hard: continue
            kc = self.N if p["close"][S] is None else self.close_exit(s, htf, p["sig"], p["close"][S])
            risk = px - (hard if hard is not None else p["place"][S])
            if risk <= 0: risk = np.nan
            r1 = self.walk(s, i, hard, kc, z)
            r2 = self.walk(s, i, hard, kc, q2) if q2 < z else r1
            r4 = self.q4(s, htf, i, p["sig"], hard, kc, z)
            for T in TARGETS:
                if T == "Q3":
                    gain = 0.5 * (r1[0] - px) + 0.5 * (r2[0] - px); k = max(r1[1], r2[1]); how = r2[2] + "+" + r1[2]
                    tdist = 0.5 * (q2 - C) + 0.5 * (z - C); ex = r1[0]
                else:
                    ex, k, how = {"Q1": r1, "Q2": r2, "Q4": r4}[T]
                    gain = ex - px; tdist = (q2 if T == "Q2" else z) - C
                pips = gain / PIP - EXTRA
                out[S, T] = dict(pips=pips, R=pips / (risk / PIP), k=k, how=how, risk=risk / PIP,
                                 hours=(self.D.t[k] - self.D.t[i]) / np.timedelta64(1, "h"),
                                 keep=bool(tdist >= 2 * (C - p["place"][S])), tpips=tdist / PIP,
                                 spips=(C - p["place"][S]) / PIP, q2_used=bool(q2 < z), price=s * ex)
        return out


def metrics(d):
    if not len(d): return dict(n=0, pips=0, R=0.0)
    P = d.pips.values; e = d.sort_values("k", kind="stable").pips.values
    c = np.r_[0, np.cumsum(e)]; run = best = 0
    for q in P > 0:
        run = 0 if q else run + 1; best = max(best, run)
    er = d.sort_values("k", kind="stable").R.values; cr = np.r_[0, np.cumsum(er)]
    L, S = d[d.s > 0], d[d.s < 0]
    return dict(n=len(d), win=round(100 * (P > 0).mean(), 1), pips=round(P.sum()), avg_pips=round(P.mean(), 1),
                worst=round(P.min()), maxdd_pips=round(float((np.maximum.accumulate(c) - c).max())), losing_run=best,
                R=round(d.R.sum(), 2), worstR=round(d.R.min(), 2), maxddR=round(float((np.maximum.accumulate(cr) - cr).max()), 2),
                med_hours=round(float(d.hours.median()), 1), pips_wo_best5=round(np.sort(P)[:-5].sum()),
                long_n=len(L), long_pips=round(L.pips.sum()), short_n=len(S), short_pips=round(S.pips.sum()),
                med_stop_pips=round(float(d.spips.median()), 1), med_target_pips=round(float(d.tpips.median()), 1),
                open_at_end=int(d.how.str.contains("end").sum()))


def main():
    X = Ctx()
    rows = own.rows_for(X.vis, "E2")
    weeks = {y: (b - a).days / 7 for y, (a, b) in own.YEARS.items()}
    print("entries", rows.groupby("year").size().to_dict(), flush=True)
    real, cache = [], {}
    rng = np.random.default_rng(3)
    READ = ("all", "skip")
    tot = {(rd, m, y): np.zeros((DRAWS, len(CELLS))) for rd in READ for m in ("pips", "R", "n") for y in (1, 2)}
    for r in rows.itertuples():
        v = X.byid[r.visit]; y = r.year
        b = next(x for x in v["bars"] if x["u"] == r.u)
        for (S, T), x in X.cells_at(v, b).items():
            real.append(dict(S=S, T=T, year=y, time=r.time, s=r.s, htf=r.htf, u=r.u, **x))
        bars = [x for x in v["bars"][1:] if x["ok"] and x["time"] < np.datetime64(own.YEARS[y][1])
                and own.entry_row(v, x) and X.minute(x["time"]) < X.N]
        M = {(rd, m): np.zeros((len(bars), len(CELLS))) for rd in READ for m in ("pips", "R", "n")}
        for n, x in enumerate(bars):
            if (id(v), x["u"]) not in cache: cache[id(v), x["u"]] = X.cells_at(v, x)
            res = cache[id(v), x["u"]]
            for j, c in enumerate(CELLS):
                if c not in res: continue
                q = res[c]
                for rd in READ:
                    if rd == "skip" and not q["keep"]: continue
                    M[rd, "pips"][n, j] = q["pips"]; M[rd, "R"][n, j] = np.nan_to_num(q["R"]); M[rd, "n"][n, j] = 1
        pick = rng.integers(len(bars), size=DRAWS)
        for (rd, m), A in M.items():
            tot[rd, m, y] += A[pick]
    print("random done, pool bars", len(cache), flush=True)
    real = pd.DataFrame(real).sort_values(["S", "T", "time"], kind="stable")
    real.drop(columns=["k", "u"]).round(3).to_csv(HERE / "tables/trades.csv", index=False)

    chance = []
    for rd in READ:
        table = []
        for j, (S, T) in enumerate(CELLS):
            for y in (1, 2):
                d = real[(real.S == S) & (real["T"] == T) & (real.year == y)]
                no_fill = int((rows.year == y).sum()) - len(d)
                if rd == "skip": d = d[d.keep]
                row = dict(S=S, T=T, year=y, **metrics(d), per_week=round(len(d) / weeks[y], 2), stop_gone_at_fill=no_fill)
                for m in ("pips", "R"):
                    a = tot[rd, m, y][:, j]
                    row.update({f"rand_{m}_mean": round(a.mean(), 1), f"rand_{m}_p95": round(np.quantile(a, .95), 1),
                                f"rand_{m}_p": round(float((a >= d[m].sum() - 1e-9).mean()), 3)})
                row["rand_n_mean"] = round(tot[rd, "n", y][:, j].mean(), 1)
                table.append(row)
        table = pd.DataFrame(table)
        table.to_csv(HERE / f"tables/cells_{rd}.csv", index=False)

        for m in ("pips", "R"):
            a1, a2 = tot[rd, m, 1], tot[rd, m, 2]
            m1, m2, q1, q2 = a1.mean(0), a2.mean(0), np.quantile(a1, .95, axis=0), np.quantile(a2, .95, axis=0)
            R1, R2 = (np.array([table[(table.S == S) & (table["T"] == T) & (table.year == y)][m].iloc[0]
                                for S, T in CELLS]) for y in (1, 2))
            def flags(x, y_):
                pos = (x > 0) & (y_ > 0)
                good = pos & (x > m1) & (y_ > m2)
                return dict(positive=pos, good=good, strong=good & (x >= q1) & (y_ >= q2))
            obs, sim = flags(R1, R2), flags(a1, a2)
            for grp, sel in (("main12", np.array([S in STOPS[:3] for S, _ in CELLS])),
                             ("close8", np.array([S in STOPS[3:] for S, _ in CELLS]))):
                for k in obs:
                    o = int(obs[k][sel].sum()); x = sim[k][:, sel].sum(1)
                    chance.append(dict(reading=rd, unit=m, group=grp, kind=k, observed=o,
                                       chance_mean=round(float(x.mean()), 2), chance_p95=float(np.quantile(x, .95)),
                                       p_at_least=round(float((x >= o).mean()), 3),
                                       cells=" ".join(S + T for (S, T), f, g in zip(CELLS, obs[k], sel) if f and g)))
    chance = pd.DataFrame(chance)
    chance.to_csv(HERE / "tables/chance.csv", index=False)

    pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200)
    for rd in READ:
        t = pd.read_csv(HERE / f"tables/cells_{rd}.csv")
        print("=====", rd)
        print(t[["S","T","year","n","per_week","win","pips","avg_pips","worst","maxdd_pips","losing_run","R","worstR","med_hours",
                 "pips_wo_best5","long_n","long_pips","short_n","short_pips","med_stop_pips","med_target_pips","stop_gone_at_fill","open_at_end"]].to_string(index=False))
        print(t[["S","T","year","pips","rand_pips_mean","rand_pips_p95","rand_pips_p","R","rand_R_mean","rand_R_p95","rand_R_p","rand_n_mean"]].to_string(index=False))
    print(chance.to_string(index=False))
    u = real[(real.S == "P2") & (real["T"] == "Q2")]
    print("q2 is a nearer swing:", u.groupby("year").q2_used.mean().round(2).to_dict())
    print(real.groupby(["S", "T", "how"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
