"""python -B outcomes.py BIG|SMALL : +1R / +2R / X3 of every signal, random baselines (../PREREG.md). 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "scripts")]
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)                    # first: no outcome without the item count
import signals as S                                       # noqa: E402
from signals import np, pd, gen, broad                    # noqa: E402

TAB = HERE / "tables"
HEAD = f"# {BANNER}\n# 実験(王道の検証ではない)。study_gate 不合格のまま。観測専用 / READY通知不可 / 売買未使用。開発の2年(何十回も使った数字)。\n"
DAYS = dict(BIG=10, SMALL=3)
HOLE = (np.datetime64("2023-06-30T20:59"), np.datetime64("2023-07-09T21:16"))
Y2 = np.datetime64("2023-02-01")
FLOOR, COST, NDRAW, SEED = .004, .5, 1000, 20261229
EX = ("R1", "R2", "X3")


def save(df, name):
    with open(TAB / name, "w", encoding="utf-8") as f:
        f.write(HEAD); df.to_csv(f, index=False)


class Market:
    """vectorised 'first minute at/after i0 that reaches a level' with doubling tables."""
    def __init__(self, m1, days):
        self.t = m1.t.values; n = len(self.t); self.n = n
        bid = {k: m1[f"Bid{k}"].values for k in ("Open", "High", "Low", "Close")}
        ask = {k: np.maximum(m1[f"Ask{k}"].values, bid[k] + FLOOR) for k in bid}
        self.bid, self.ask = bid, ask
        self.tab = {}
        for name, v, fn in (("bl", bid["Low"], np.minimum), ("bh", bid["High"], np.maximum), ("al", ask["Low"], np.minimum), ("ah", ask["High"], np.maximum)):
            T = [v]
            for k in range(1, 20):
                p = T[-1]; h = 1 << (k - 1); q = p.copy(); q[:-h] = fn(p[:-h], p[h:]); T.append(q)
            self.tab[name] = T
        # time limit: same clock time N weekdays later on the New York 17:00 boundary
        u = pd.DatetimeIndex(self.t)
        ny = u.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        day = ny.normalize()
        d = np.busday_offset(day.values.astype("datetime64[D]"), days, roll="forward")
        z = pd.DatetimeIndex(d.astype("datetime64[ns]")) + (ny - day) - pd.Timedelta("7h")
        dl = z.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None).values
        self.dl = dl; self.i1 = np.searchsorted(self.t, dl, "left")

    def first(self, name, i0, level):
        """-> first index >= i0 with value <= level (l tables) or >= level (h tables); n if none. level nan -> n."""
        T = self.tab[name]; low = name[1] == "l"; pos = i0.copy(); n = self.n
        for k in range(19, -1, -1):
            step = 1 << k
            ok = pos + step <= n
            v = T[k][np.minimum(pos, n - 1)]
            miss = (v > level) if low else (v < level)
            pos = np.where(ok & (miss | np.isnan(level)), pos + step, pos)
        v = T[0][np.minimum(pos, n - 1)]
        hit = (pos < n) & ((v <= level) if low else (v >= level))
        return np.where(hit, pos, n)


def run(M, T, sg, stop=None, risk=None, t1=None, t2=None):
    """T: signal-bar end times. stop given (signals) or risk given (random: stop = entry - sg*risk).
    -> dict of net pips per exit (nan = left out), plus entry and risk. All prices signed (x sg)."""
    n = M.n
    i0 = np.searchsorted(M.t, T, "left"); inside = i0 < n; i0 = np.minimum(i0, n - 1)
    buy = sg > 0
    e = np.where(buy, M.ask["Open"][i0], M.bid["Open"][i0]) * sg
    st = stop * sg if stop is not None else e - risk
    R = e - st
    i1 = M.i1[i0]; last = i1 - 1
    bad = ~inside | (R <= 1e-9) | ((M.t[i0] < HOLE[1]) & (M.dl[i0] > HOLE[0])) | ((T >= HOLE[0]) & (T < HOLE[1]))

    def adv(start, lvl):            # lvl signed: first minute the exit side reaches down to lvl
        a = np.where(buy, M.first("bl", start, lvl + 1e-9), M.first("ah", start, -lvl - 1e-9))
        return np.where(a < i1, a, n)

    def fav(start, lvl):
        a = np.where(buy, M.first("bh", start, lvl - 1e-9), M.first("al", start, -lvl + 1e-9))
        return np.where(a < i1, a, n)

    def opx(i):                     # signed exit-side open
        i = np.minimum(i, n - 1)
        return np.where(buy, M.bid["Open"][i], M.ask["Open"][i]) * sg
    close = np.where(buy, M.bid["Close"][last], M.ask["Close"][last]) * sg
    a = adv(i0, st); stop_fill = np.minimum(st, opx(a))
    pips = lambda x: 100 * (x - e) - COST
    out = dict(risk=100 * R, entry=e * sg, bad=bad)
    for tag, k in (("R1", 1.0), ("R2", 2.0)):
        tg = e + k * R; b = fav(i0, tg)
        px = np.where((a < n) & (a <= b), stop_fill, np.where(b < n, tg, close))
        out[tag] = np.where(bad, np.nan, pips(px))
    g1, g2 = t1 * sg, t2 * sg
    ok1 = np.isfinite(g1) & (g1 > e + 1e-9); ok2 = np.isfinite(g2) & (g2 > e + 1e-9)
    g1 = np.where(ok1, g1, np.nan); g2 = np.where(ok2, g2, np.nan)
    b1 = np.where(ok1, fav(i0, g1), n); b2 = np.where(ok2, fav(i0, g2), n)

    def one(g, b):
        return np.where((a < n) & (a <= b), stop_fill, np.where(b < n, g, close))
    o1, o2 = one(g1, b1), one(g2, b2)
    be = np.maximum(st, e)
    start = np.minimum(b1 + 1, n - 1)
    a2 = adv(start, be); c2 = np.where(ok2, fav(start, g2), n)
    a2 = np.where(b1 + 1 < n, a2, n); c2 = np.where(b1 + 1 < n, c2, n)
    half = np.where((a2 < n) & (a2 <= c2), np.minimum(be, opx(a2)), np.where(c2 < n, g2, close))
    stopped_first = (a < n) & (a <= np.minimum(b1, b2))
    t1_first = b1 < a
    both = np.where(stopped_first, stop_fill,
           np.where(t1_first, np.where((b2 <= b1) & (b2 < n), (g1 + g2) / 2, (g1 + half) / 2),
           np.where(b2 < a, (o1 + g2) / 2, (o1 + o2) / 2)))
    px = np.where(ok1 & ok2, both, np.where(ok2, o2, np.where(ok1, o1, np.nan)))
    out["X3"] = np.where(bad | ~(ok1 | ok2), np.nan, pips(px))
    return out


def stats(p):
    p = p[np.isfinite(p)]
    w, l = p[p > 0], p[p <= 0]
    aw = w.mean() if len(w) else 0.; al = -l.mean() if len(l) else 0.
    return dict(trades=len(p), wins=len(w), losses=len(l), win_rate=round(100 * len(w) / len(p), 1) if len(p) else np.nan,
                breakeven=round(100 * al / (aw + al), 1) if aw + al > 0 else np.nan, net_pips=round(float(p.sum()), 1),
                yen=int(round(float(p.sum()) * 100)), avg_pips=round(float(p.mean()), 2) if len(p) else np.nan,
                net_without_best5=round(float(np.sort(p)[:-5].sum()), 1) if len(p) > 5 else np.nan)


def main(size):
    m1 = gen.load_m1(); assert m1.t.max() < pd.Timestamp("2024-02-01")
    X = S.prepare(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    E, ep, T = S.detect(X, size)
    M = Market(m1, DAYS[size])
    ttf = S.SIG[size]; x = X[ttf]
    bars = np.flatnonzero(ep["armed"])
    tg = np.array([T(b, int(ep["side"][b]), int(ep["nd"][b]), int(ep["pbi"][b])) for b in bars], float)
    bt = x.end.values[bars]; bsg = ep["side"][bars].astype(float); bep = ep["ep"][bars]; byr = np.where(bt < Y2, 1, 2)
    print(size, "armed bars", len(bars), "episodes", len(np.unique(bep)), flush=True)
    by_ep = {}
    for k, e in enumerate(bep): by_ep.setdefault(int(e), []).append(k)
    pool2 = {(s, y): np.flatnonzero((bsg == s) & (byr == y)) for s in (1, -1) for y in (1, 2)}
    res, trades, info = [], [], []
    # ---- S0 check against broad_scenes' stored list
    sc = pd.read_csv(ROOT / f"research_pdca/broad_scenes/tables/scenes_{size}.csv")
    s0 = E["S0"]
    same_t = len(sc) == len(s0) and all(str(pd.Timestamp(r["time_utc"])) == v for r, v in zip(s0, sc.time_utc))
    same_tg = same_t and all(np.allclose([r[f"t{k}"] for r in s0], sc[f"target{k}"].values, atol=1e-3, equal_nan=True) for k in (1, 2))
    info.append(dict(size=size, thing="S0 list equals broad_scenes (time / targets)", value=f"{same_t} / {same_tg} ({len(s0)} vs {len(sc)})"))
    for sig in S.SIGNALS:
        rows = E[sig]
        Tm = np.array([r["time_utc"] for r in rows], "datetime64[ns]"); sg = np.array([r["sg"] for r in rows], float)
        o = run(M, Tm, sg, stop=np.array([r["stop"] for r in rows]), t1=np.array([r["t1"] for r in rows]), t2=np.array([r["t2"] for r in rows]))
        year = np.where(Tm < Y2, 1, 2); ok = ~o["bad"]
        info.append(dict(size=size, thing=f"{sig} left out (data hole / entry beyond stop)", value=int(o["bad"].sum())))
        info.append(dict(size=size, thing=f"{sig} median stop distance pips", value=round(float(np.median(o['risk'][ok])), 1)))
        if "kind" in rows[0]:
            info.append(dict(size=size, thing=f"{sig} double / head-and-shoulders", value=f"{sum(r['kind']=='double' for r in rows)} / {sum(r['kind']=='ihs' for r in rows)}"))
        for k, r in enumerate(rows):
            trades.append(dict(size=size, signal=sig, time_utc=r["time_utc"], side="buy" if r["sg"] > 0 else "sell", year=int(year[k]),
                               entry=round(float(o["entry"][k]), 3), stop=round(r["stop"], 3), risk_pips=round(float(o["risk"][k]), 1),
                               target1=r["t1"], target2=r["t2"], kind=r.get("kind", ""), candle=r.get("candle", ""), left_out=int(o["bad"][k]),
                               plus1R_pips=round(float(o["R1"][k]), 2), plus2R_pips=round(float(o["R2"][k]), 2), x3_pips=round(float(o["X3"][k]), 2)))
        # ---- random baselines
        rng = np.random.default_rng([SEED, S.SIGNALS.index(sig), size == "BIG"])
        use = np.flatnonzero(ok); nk = len(use)
        rnd = {}; fallback = 0
        for name in ("same", "any"):
            pick = np.empty((nk, NDRAW), int)
            for j, k in enumerate(use):
                pool = by_ep.get(rows[k]["ep"]) if name == "same" else None
                if pool is None or bsg[pool[0]] != sg[k]:
                    fallback += name == "same"; pool = pool2[(int(sg[k]), int(year[k]))]
                pick[j] = np.asarray(pool)[rng.integers(0, len(pool), NDRAW)]
            acc = {q: [] for q in EX}
            for a0 in range(0, nk, 300):
                q = pick[a0:a0 + 300].ravel(); m = len(q)
                z = run(M, bt[q], bsg[q], risk=np.repeat(o["risk"][use[a0:a0 + 300]] / 100, NDRAW), t1=tg[q, 0], t2=tg[q, 1])
                for ex in EX: acc[ex].append(z[ex].reshape(-1, NDRAW))
            rnd[name] = {q: np.vstack(v) for q, v in acc.items()}
        info.append(dict(size=size, thing=f"{sig} entries with no same-pullback armed bar (any-pullback used)", value=int(fallback)))
        for ex in EX:
            for yr in ("all", 1, 2):
                m = ok if yr == "all" else ok & (year == yr)
                st = stats(o[ex][m])
                weeks = {"all": 102.7, 1: 50.9, 2: 51.9}[yr]
                days = int(np.busday_count(*{"all": ("2022-02-11", "2024-02-01"), 1: ("2022-02-11", "2023-02-01"), 2: ("2023-02-01", "2024-02-01")}[yr]))
                row = dict(size=size, signal=sig, exit={"R1": "+1R", "R2": "+2R", "X3": "X3"}[ex], year=yr, **st,
                           per_week=round(int(m.sum()) / weeks, 2), per_weekday=round(int(m.sum()) / days, 2))
                sub = m[use]
                real = o[ex][use][sub]; fin = np.isfinite(real)
                for name in ("same", "any"):
                    v = rnd[name][ex][sub]
                    cnt = np.isfinite(v).sum(0); avg = np.nansum(v, 0) / cnt; wr = 100 * np.nansum(v > 0, 0) / cnt
                    row.update({f"rand_{name}_avg_pips": round(float(avg.mean()), 2), f"rand_{name}_win_rate": round(float(wr.mean()), 1),
                                f"p_{name}_pips": round((1 + int((avg >= real[fin].mean() - 1e-9).sum())) / (NDRAW + 1), 4),
                                f"p_{name}_win": round((1 + int((wr >= 100 * (real[fin] > 0).mean() - 1e-9).sum())) / (NDRAW + 1), 4)})
                res.append(row)
        print(size, sig, len(rows), "done", flush=True)
    save(pd.DataFrame(res), f"results_{size}.csv"); save(pd.DataFrame(trades), f"trades_{size}.csv"); save(pd.DataFrame(info), f"info_{size}.csv")


if __name__ == "__main__":
    main(sys.argv[1])
