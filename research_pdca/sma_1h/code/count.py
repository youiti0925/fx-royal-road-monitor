"""python -B count.py  (rules: ../PREREG.md). EXPERIMENT counts; study_gate has not passed."""
from detect import *
from own import PIP

EXTRA, DRAWS = 0.5, 1000


class Book:
    def __init__(self):
        W = self.W = H1()
        K = own.Walk(W.D); self.N = len(W.D.t)
        self.spread = np.maximum(K.ask[3] - K.bid[3], 0.4 * PIP)
        self.fm = np.searchsorted(W.D.t, W.end)          # first minute of the next bar
        self.hour = pd.DatetimeIndex(W.start).hour.values
        self.M = {}
        for s in (1, -1):
            inn, out = (K.ask, K.bid) if s > 0 else (K.bid, K.ask)
            o, h, l, c = out
            x = W.S[s]
            # SMA20 of the last closed 1H bar, per minute
            j = np.searchsorted(W.end, W.D.t, side="right") - 1
            lvl = np.where(j >= 0, x["s20"][np.clip(j, 0, None)], -np.inf)
            below = x["c"] < x["s20"]
            self.M[s] = dict(fill=s * inn[0], o=s * o, h=s * (h if s > 0 else l), l=s * (l if s > 0 else h),
                             c=s * c, lvl=lvl, below=np.flatnonzero(below), above=np.flatnonzero(x["c"] > x["s20"]))
        self.cache = {}

    def first(self, i, stop_at, fn):
        a, step = i, 2000
        while a < stop_at:
            b = min(stop_at, a + step); m = fn(a, b)
            if m.any(): return a + int(np.argmax(m))
            a, step = b, step * 4
        return None

    def trade(self, s, j, stop, early):
        """entry after 1H bar j (buy form). None = no trade."""
        key = (s, j, round(float(stop), 5), early)
        if key in self.cache: return self.cache[key]
        X = self.M[s]; N = self.N; i = int(self.fm[j]); res = None
        if i < N and X["o"][i] > stop:
            px = X["fill"][i]; tg = px + (px - stop); end = N; how = "end"
            o, h, l = X["o"], X["h"], X["l"]
            if early == "close":
                up = X["above"]; k = np.searchsorted(up, j)          # first close on the trend side
                if k < len(up):
                    dn = X["below"]; m = np.searchsorted(dn, max(up[k], j + 1))
                    if m < len(dn) and self.fm[dn[m]] < N: end, how = int(self.fm[dn[m]]), "early"
            if early == "intrabar":
                armed = self.first(i, N, lambda a, b: l[a:b] > X["lvl"][a:b])
                if armed is not None:
                    k = self.first(armed, N, lambda a, b: l[a:b] <= X["lvl"][a:b])
                    if k is not None: end, how = k, "cross"
            k = self.first(i, end, lambda a, b: (l[a:b] <= stop + 1e-9) | (h[a:b] >= tg - 1e-9))
            if k is None and how == "cross":
                k, ex = end, min(o[end], X["lvl"][end])
                if l[k] <= stop + 1e-9: ex, how = min(o[k], stop), "stop"
            elif k is None:
                k, ex = (end, o[end]) if how == "early" else (N - 1, X["c"][N - 1])
            elif l[k] <= stop + 1e-9: ex, how = min(o[k], stop), "stop"
            else: ex, how = tg, "target"
            res = dict(pips=(ex - px) / PIP - EXTRA, k=k, how=how, width=(px - stop) / PIP, px=px)
        self.cache[key] = res
        return res

    def stop(self, s, j, mode, low):
        x = self.W.S[s]
        if mode == "S1": return low - .25 * (x["c"][j] - low)
        if mode == "S2":
            k = int(np.searchsorted(self.W.D.t, self.W.end[j])) - 1
            return x["l"][j] - (self.spread[k] + PIP)
        return x["s20"][j] - .5 * self.W.a[j]

    def row(self, kw, stop, early, filt, keep=None, state=None, cand=None, events=None):
        W = self.W
        kw = dict(kw)
        if not filt: kw["slope"] = 0
        P = dict(MID, **kw)
        E = W.signals(**kw) if events is None else events
        if keep: E = [e for e in E if keep(e)]
        T = []
        for e in E:
            r = self.trade(e["s"], e["i"], self.stop(e["s"], e["i"], stop, e["low"]), early)
            T.append((e, r))
        dirs = {s: W.dir_ok(s, P["slope"], P["order"]) & (W.year > 0) for s in (1, -1)}
        if state: dirs = {s: dirs[s] & state[s] for s in (1, -1)}
        pool = {}
        for s in (1, -1):
            for j in np.flatnonzero(dirs[s]):
                pool.setdefault((s, W.year[j], self.hour[j]), []).append(int(j))
        out = []
        for y in (1, 2):
            rng = np.random.default_rng(102 + y)
            got = [(e, r) for e, r in T if e["year"] == y and r is not None]
            no = sum(1 for e, r in T if e["year"] == y and r is None)
            tot = np.zeros((2, DRAWS)); wins = np.zeros((2, DRAWS))
            for e, r in got:
                s = e["s"]; c = pool[s, y, self.hour[e["i"]]]; L = e["L"]
                if cand: c = [j for j in c if cand(s, j, L)]
                wid = r["width"] * PIP / W.a[e["i"]]
                for v in (0, 1):
                    val = np.full(len(c), np.nan)
                    for n, j in enumerate(c):
                        if v == 0:
                            st = self.stop(s, j, stop, W.S[s]["l"][j-L+1:j+1].min())
                        else:
                            i = int(self.fm[j])
                            if i >= self.N: continue
                            st = self.M[s]["fill"][i] - wid * W.a[j]
                        q = self.trade(s, j, st, early)
                        if q is not None: val[n] = q["pips"]
                    val = val[~np.isnan(val)]
                    d = val[rng.integers(len(val), size=DRAWS)]
                    tot[v] += d; wins[v] += d > 0
            p = np.array([r["pips"] for _, r in got]); n = len(p)
            seq = np.array([r["pips"] for _, r in sorted(got, key=lambda t: t[1]["k"])])
            cum = np.r_[0, np.cumsum(seq)]
            w, lose = p[p > 0], p[p <= 0]
            aw, al = (w.mean() if len(w) else 0), (-lose.mean() if len(lose) else 0)
            a, b = own.YEARS[y]
            d = dict(year=y, entries=n, no_trade=no, wins=len(w), losses=len(lose),
                     win_pct=round(100 * len(w) / n, 1) if n else np.nan,
                     breakeven_pct=round(100 * al / (aw + al), 1) if n else np.nan,
                     pips=round(float(p.sum())), yen=round(float(p.sum()) * 100),
                     worst_pips=round(float(p.min())) if n else 0,
                     maxdd_pips=round(float((np.maximum.accumulate(cum) - cum).max())),
                     per_week=round(n / ((b - a).days / 7), 2),
                     median_width_pips=round(float(np.median([r["width"] for _, r in got])), 1) if n else np.nan,
                     early_exits=sum(r["how"] in ("early", "cross") for _, r in got),
                     open_at_end=sum(r["how"] == "end" for _, r in got))
            for v, tag in ((0, "rand"), (1, "randw")):
                d[f"{tag}_mean"] = round(float(tot[v].mean()))
                d[f"{tag}_p95"] = round(float(np.percentile(tot[v], 95)))
                d[f"{tag}_p"] = round(float((tot[v] >= p.sum() - 1e-9).mean()), 3)
                d[f"{tag}_win_pct"] = round(float(100 * wins[v].mean() / n), 1) if n else np.nan
            out.append(d)
        return out, T


def rows():
    R = []
    for kind in ("basic", "cluster"):
        for stop in ("S1", "S2", "S3"):
            for early in (None, "close"):
                for filt in (True, False):
                    R.append(("main", dict(kind=kind), stop, early, filt, ""))
    for name, kw in (("slope0.5", dict(slope=.5)), ("slope2.0", dict(slope=2.0)), ("order20over75", dict(order=True)),
                     ("near0", dict(near=0.)), ("near0.5", dict(near=.5)), ("window1", dict(window=1)), ("window6", dict(window=6)),
                     ("any_candle", dict(body=0.)), ("body1.5", dict(body=1.5)), ("break_prev_high", dict(broke="prev")),
                     ("break_prepullback_high", dict(broke="swing")), ("cluster4", dict(kind="cluster", cl_n=4, cl_h=1.5)),
                     ("cluster8", dict(kind="cluster", cl_n=8, cl_h=2.5))):
        R.append(("sens", dict(dict(kind="basic"), **kw), "S1", None, True, name))
    R.append(("sens", dict(kind="basic"), "S1", "intrabar", True, "early_intrabar"))
    return R


if __name__ == "__main__":
    from multiprocessing import Pool
    B = Book()

    def one(r):
        group, kw, stop, early, filt, name = r
        out, T = B.row(kw, stop, early, filt)
        meta = dict(group=group, change=name, entry=kw["kind"], stop=stop, early_exit=early or "no", flat_filter="on" if filt else "off")
        trades = []
        if group == "main" and filt:
            for e, q in T:
                if q: trades.append(dict(meta, year=e["year"], side=e["s"], signal_close=pd.Timestamp(B.W.end[e["i"]]),
                                         fill=abs(q["px"]), width_pips=round(q["width"], 1), pips=round(q["pips"], 1),
                                         exit=q["how"], exit_time=pd.Timestamp(B.W.D.t[q["k"]])))
        return [dict(meta, **d) for d in out], trades

    with Pool(2) as P:
        res = P.map(one, rows(), chunksize=1)
    tab = HERE / "tables"
    D = pd.DataFrame([d for a, _ in res for d in a]); D.to_csv(tab / "rows.csv", index=False)
    pd.DataFrame([d for _, b in res for d in b]).to_csv(tab / "trades_main_filter_on.csv", index=False)
    pd.set_option("display.width", 300)
    print(D[["change", "entry", "stop", "early_exit", "flat_filter", "year", "entries", "no_trade", "wins", "losses", "win_pct", "breakeven_pct", "pips",
             "worst_pips", "maxdd_pips", "per_week", "median_width_pips", "rand_mean", "rand_p95", "rand_p", "randw_mean", "randw_p", "rand_win_pct"]].to_string(index=False))
