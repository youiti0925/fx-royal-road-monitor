"""Experiment counts (rules: ../PREREG.md). Not a verification; study gate not passed."""
import sys
sys.dont_write_bytecode = True
from lib import *
from multiprocessing import Pool

DRAWS, PER, SEED = 1000, 150, 103


def rows_list():
    cfgs = [("middle", {})] + [(f"{k}={v}", {k: v}) for k, vs in ALT.items() for v in vs]
    out = [(n, w, dict(MID, **d, wall=w)) for n, d in cfgs for w in ("two", "off")]
    out.append(("wall=single", "single", dict(MID, wall="single")))
    return out


def trades(D, cfg):
    cs, chan = D.scenes(cfg)
    out, last, day, streak, skipped = [], -1, None, 0, 0
    for c in cs:
        i = c["i"]
        if i <= last: continue
        if D.day[i] != day: day, streak = D.day[i], 0
        if cfg["streak"] and streak >= cfg["streak"]: continue
        r = D.one(c, cfg, chan)
        if r is None: skipped += 1; continue
        last = r["k"]
        streak = streak + 1 if r["pips"] <= 0 else 0
        r["year"] = int(D.year[i]); r["time"] = D.t[i]
        out.append(r)
    return pd.DataFrame(out), skipped, chan


def pseudo(D, s, i, cfg):
    """random entry at minute i with the same stop/target construction."""
    H = D.side[s]["M5"]["h"]; n = D.n["M5"][i-1]
    p = n - 24 + int(np.argmax(H[n-24:n]))
    c = dict(s=s, i=int(i), p=p, H0=float(H[p]))
    if cfg["tp"] == "orange":
        if n - p < 3: return None
        q = np.arange(p + 1, n)
        sl = float(((H[q] - H[p]) / (q - p)).max())
        if sl >= 0: return None
        c["slope"] = sl
    return c


def strong_minutes(D, s, strength, chan):
    b = D.side[s]["M5"]; n = D.n["M5"][np.arange(D.N) - 1]
    H, L = pd.Series(b["h"]), b["l"]
    N = len(L); drop = np.full(N, np.nan)
    for k in range(24, N):                     # bars k-24..k-1 closed
        p = k - 24 + int(np.argmax(b["h"][k-24:k]))
        drop[k] = b["h"][p] - L[p:k].min()
    d = drop[n]
    if strength == "half": return d >= 0.5 * chan[s]["w"]
    return d >= float(strength[3:]) * D.side[s]["atr5"][n-1]


def baseline(D, T, cfg, chan):
    rng = np.random.default_rng(SEED)
    base = {}
    gap = np.r_[False, (D.t[1:] - D.t[:-1]) <= np.timedelta64(10, "m")]
    for s in (1, -1):
        C = chan[s]; o = D.side[s]["o"]
        ok = C["ok"] & (o >= C["low"]) & (o <= C["low"] + C["w"]) & gap & (D.year > 0)
        ok[:2000] = False
        if cfg["day"]: ok &= ~chan["stopday"]
        base[s] = (ok, ok & strong_minutes(D, s, cfg["strength"], chan))
    res = {}
    for v, name in ((0, "A"), (1, "B")):
        tot, stops, wins, cnt = np.zeros(DRAWS), 0.0, 0.0, 0
        yr = {1: np.zeros(DRAWS), 2: np.zeros(DRAWS)}
        for (y, s, hr), g in T.assign(hr=D.hour[T.i.values]).groupby(["year", "s", "hr"]):
            idx = rng.permutation(np.flatnonzero(base[s][v] & (D.year == y) & (D.hour == hr)))
            got = []
            for i in idx:
                if len(got) >= PER: break
                if D.walled(s, i, D.side[s]["o"][i], cfg["wall"]): continue
                c = pseudo(D, s, i, cfg)
                if c is None: continue
                r = D.one(c, cfg, chan)
                if r is not None: got.append((r["pips"], r["stop_pips"]))
            if not got:
                raise RuntimeError(f"empty pool {y} {s} {hr} {name}")
            a = np.array(got)
            pick = a[:, 0][rng.integers(len(a), size=(DRAWS, len(g)))]
            yr[y] += pick.sum(1)
            stops += a[:, 1].mean() * len(g); wins += (a[:, 0] > 0).mean() * len(g); cnt += len(g)
        res[name] = (yr, stops / cnt, 100 * wins / cnt)
    return res


def metrics(D, d, y):
    days = len(np.unique(D.day[D.year == y] if y else D.day[D.year > 0]))
    if y: d = d[d.year == y]
    if not len(d): return dict(entries=0, wins=0, losses=0, pips=0, yen_10k=0)
    P = d.pips.values; w, l = P[P > 0], P[P <= 0]
    e = d.sort_values("k", kind="stable").pips.values; c = np.r_[0, np.cumsum(e)]
    per_day = d.groupby(D.day[d.i.values]).size()
    return dict(entries=len(d), wins=len(w), losses=len(l), win_pct=round(100 * len(w) / len(d), 1),
                pips=round(P.sum()), yen_10k=round(P.sum() * 100), avg_win=round(w.mean(), 1) if len(w) else 0,
                avg_loss=round(l.mean(), 1) if len(l) else 0,
                breakeven_win_pct=round(100 * -l.mean() / (w.mean() - l.mean()), 1) if len(w) and len(l) else np.nan,
                worst_pips=round(P.min(), 1), max_dd_pips=round(float((np.maximum.accumulate(c) - c).max())),
                per_day=round(len(d) / days, 2), per_week=round(len(d) / days * 5, 1),
                days_2plus_pct=round(100 * (per_day >= 2).sum() / days, 1),
                stop_pips=round(d.stop_pips.mean(), 1), tp_pips=round(d.tp_pips.mean(), 1),
                tp_median=round(d.tp_pips.median(), 1),
                spread_pips=round(d.spread.mean(), 2), cost_pips=round(d.spread.mean() + EXTRA, 2),
                pips_before_cost=round(P.sum() + (d.spread + EXTRA).sum()),
                tp_below_cost_pct=round(100 * (d.tp_pips < d.spread + EXTRA).mean(), 1),
                exit_target=int((d.how == "target").sum()), exit_stop=int((d.how == "stop").sum()),
                exit_broke=int((d.how == "broke").sum()), exit_end=int((d.how == "end").sum()),
                hold_min_median=round(float(np.median(d.k - d.i))), hold_min_max=int((d.k - d.i).max()))


D = None

def one_row(args):
    name, wall, cfg = args
    T, skipped, chan = trades(D, cfg)
    R = baseline(D, T, cfg, chan)
    out = []
    for y in (1, 2, 0):
        row = dict(reading=name, wall=wall, year=y or "both", **metrics(D, T, y), skipped=skipped if not y else "")
        for k, (yr, stop, win) in R.items():
            x = yr[y] if y else yr[1] + yr[2]
            row[f"rand{k}_mean"] = round(float(x.mean())); row[f"rand{k}_p95"] = round(float(np.percentile(x, 95)))
            row[f"rand{k}_p"] = round(float((x >= row["pips"]).mean()), 3)
            if not y: row[f"rand{k}_stop_pips"] = round(stop, 1); row[f"rand{k}_win_pct"] = round(win, 1)
        out.append(row)
    if name == "middle":
        T.assign(time=T.time.astype(str)).round(3).to_csv(HERE / f"tables/trades_middle_{wall}.csv", index=False)
    print(name, wall, "done", flush=True)
    return out


if __name__ == "__main__":
    D = Data()
    with Pool(2) as pool:                    # fork: D is shared
        res = pool.map(one_row, rows_list(), chunksize=1)
    pd.DataFrame([r for rr in res for r in rr]).to_csv(HERE / "tables/main.csv", index=False)
