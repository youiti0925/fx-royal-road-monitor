"""`python build.py PAIR`: original ORB/SWEEP trades with features, random-entry draws, day table, signals."""
import pickle
import sys

from mlib import *

H = pd.Timedelta(hours=1)
D60 = pd.Timedelta(days=60)


def draws(mkt, tr, span, last_end, n=1000, cost=0.3):
    """Same construction and seed as run_base.random_pct, but returns the (n, trades) matrix."""
    a, b = SPANS[span][0], min(SPANS[span][1], last_end)
    days = pd.DatetimeIndex(sorted(set(mkt.m1.index.normalize())))
    days = days[(days >= a) & (days < b) & (days.weekday < 5)]
    rng = np.random.default_rng(run_base.SEED)
    cache, out = {}, np.zeros((n, len(tr)))
    for col, t in enumerate(tr.itertuples(index=False)):
        hour, side = t.entry_time.hour, t.side
        sd, td = abs(t.entry - t.stop), abs(t.target - t.entry)
        if hour not in cache:
            found = (mkt.entry_index(d + pd.Timedelta(hours=hour))[0] for d in days)
            cache[hour] = [(i, pd.Timestamp(mkt.ts[i])) for i in found if i is not None]
        pool = cache[hour]
        picks = rng.integers(0, len(pool), n)
        res = np.full(len(pool), np.nan)
        for u in np.unique(picks):
            i, ts = pool[u]
            deadline = ts + pd.Timedelta(hours=24) if t.method == "SWEEP" else ts.normalize() + pd.Timedelta(hours=16)
            e = mkt.entry_price(i, side)
            _, px, _ = mkt.run(i, side, e - side * sd, e + side * td, deadline, None)
            res[u] = (side * (px - e) / sim.PIP - cost) / (sd / sim.PIP)
        out[:, col] = res[picks]
    return out


class Extra:
    """Pair-neutral versions of the distances and the additional context features.  Uses only past data."""

    def __init__(self, fb):
        self.fb, ctx = fb, fb.ctx
        P = sim.PIP
        h1, d1, m1 = ctx.h1, ctx.d1, fb.mkt.m1
        self.h1r = (h1.bh - h1.bl) / P
        r = (d1.h - d1.l) / P
        self.adr20 = r.rolling(20, min_periods=15).mean()  # value at label D includes D: read it strictly before
        self.body = (d1.c - d1.o) / (d1.h - d1.l).replace(0, np.nan)
        dirs = np.sign(d1.c.diff())
        ok = d1.index.to_series().diff() <= pd.Timedelta(days=4)
        run, cur, prev = [], 0, 0
        for s, good in zip(dirs.values, ok.values):
            if not good or not (s == 1 or s == -1):
                cur, prev = 0, 0
            else:
                cur = cur + 1 if s == prev else 1
                prev = s
            run.append(cur * (prev if cur else 0))
        self.streak = pd.Series(run, index=d1.index)  # signed
        # daily realised variance from H1 closes
        ret2 = h1.bc.diff().where(h1.index.to_series().diff() == H) ** 2
        rv = ret2.groupby(h1.day).sum()
        self.rv = rv.reindex(d1.index)
        # distance-to-SMA histories
        self.sma = {}
        for name, c in (("h4", fb.h4.bc), ("d1", d1.c)):
            s20 = c.rolling(20).mean()
            self.sma[name] = {"sma20_slope": (s20 - s20.shift(3)).abs() / P, "vs_sma20": (c - s20).abs() / P,
                              "vs_sma75": (c - c.rolling(75).mean()).abs() / P}
        r30 = np.sqrt((m1.bc.diff() ** 2).resample("30min").sum(min_count=20)) / P
        self.r30 = {h: g for h, g in r30.dropna().groupby(r30.dropna().index.hour)}

    @staticmethod
    def window(s, t):
        a, b = s.index.searchsorted(t - D60), s.index.searchsorted(t)
        return s.values[a:b]

    def add(self, t, f):
        fb, ctx, P = self.fb, self.fb.ctx, sim.PIP
        i, side = t.i_entry, t.side
        day = fb.mkt.day[i]
        date = t.entry_time.normalize()
        bar = ctx.h1.loc[t.signal_bar]
        atr, prange, asia = f["atr14_pips"], f["prev_range_pips"], f["asia_width_pips"]
        h1hist = self.window(self.h1r, t.signal_bar)
        d1p = self.d1_before(day)
        adr = self.adr20.iloc[d1p - 1] if d1p else np.nan
        g = {}
        brk = side if t.method == "ORB" else -side
        g["break_close_beyond_pips"] = brk * (bar.bc - t.level) / P  # SWEEP: negative = back inside
        g["spread_at_entry_pips"] = f["spread_pips"]
        asia_dist = ["pierce_pips", "close_back_inside_pips", "break_close_beyond_pips", "sig_range_pips", "stop_pips",
                     "target_pips", "round50_dist_entry_pips", "round50_dist_level_pips", "week_gap_pips", "rv30_pips",
                     "spread_at_entry_pips", "atr14_pips", "prev_range_pips", "asia_width_pips"]
        asia_dist += [f"{n}_{k}" for n in ("h4", "d1") for k in ("sma20_slope", "vs_sma20", "vs_sma75")]
        for k in asia_dist:
            v = f.get(k, g.get(k, np.nan))
            base = k[:-5] if k.endswith("_pips") else k
            g[f"{base}_atr"] = v / atr if atr > 0 else np.nan
            g[f"{base}_prevr"] = v / prange if prange > 0 else np.nan
            g[f"{base}_asiar"] = v / asia if asia > 0 else np.nan
            # percentile (0-100) of |distance| in the pair's trailing 60 days of the matching quantity
            if k == "atr14_pips":
                pc = f["atr14_pctile"]
            elif k == "prev_range_pips":
                pc = f["prev_range_pctile"]
            elif k == "asia_width_pips":
                pc = f["asia_width_pctile"]
            elif k == "spread_at_entry_pips":
                hs = fb.hour_spread[t.entry_time.hour]
                pc = features.pct(hs[(hs.index < date) & (hs.index >= date - D60)].values, v)
            elif k == "rv30_pips":
                s = self.r30.get((t.entry_time - pd.Timedelta(minutes=30)).hour)
                pc = features.pct(s[(s.index < date) & (s.index >= date - D60)].values, v)
            elif k[:3] in ("h4_", "d1_"):
                s = self.sma[k[:2]][k[3:]]
                cut = t.signal_close - 4 * H if k[:2] == "h4" else day - pd.Timedelta(days=1)
                pc = features.pct(s[(s.index <= cut) & (s.index >= cut - D60)].values, abs(v))
            else:  # trade geometry: against the trailing H1 bar ranges
                pc = features.pct(h1hist, abs(v))
            g[f"{base}_pctl60"] = pc
        del g["break_close_beyond_pips"], g["spread_at_entry_pips"]
        g["break_close_beyond_pips"] = brk * (bar.bc - t.level) / P
        g["adr20_pips"] = adr
        g["asia_over_adr"] = asia / adr
        g["prev_range_over_adr"] = prange / adr
        g["stop_over_adr"] = t.risk_pips / adr
        g["spread_over_stop"] = f["spread_pips"] / t.risk_pips
        if d1p:
            body = self.body.iloc[d1p - 1]
            st = self.streak.iloc[d1p - 1]
        else:
            body = st = np.nan
        g |= {"prev_body_frac": abs(body), "prev_body_align": body * side,
              "consec_days_same_dir": abs(st), "consec_days_align": st * side}
        w = ctx.d1.iloc[max(0, d1p - 20):d1p]
        if len(w) >= 15:
            pos = (t.entry - w.l.min()) / (w.h.max() - w.l.min())
        else:
            pos = np.nan
        g |= {"pos_in_20d": pos, "pos_in_20d_trade": pos if side > 0 else 1 - pos}
        rv = self.rv.iloc[:d1p].values
        g["rv_ratio_5_60"] = float(np.sqrt(rv[-5:].mean() / rv[-60:].mean())) if len(rv) >= 40 else np.nan
        return g

    def d1_before(self, day):
        return int(self.fb.ctx.d1.index.searchsorted(day))


def day_table(mkt, ctx):
    """One row per weekday trading day, inputs of the regime tables."""
    P = sim.PIP
    m1, d1 = mkt.m1, ctx.d1
    day = mkt.day
    t = pd.DataFrame({"range": (d1.h - d1.l) / P, "close": d1.c})
    t["range_bp"] = (d1.h - d1.l) / d1.c * 1e4
    lab = d1.index.to_series()
    cons = lab.diff() <= pd.Timedelta(days=4)
    t["dir"] = np.sign(d1.c.diff()).where(cons)
    t["dir_prev"] = t.dir.shift().where(cons)
    gap = (d1.o - d1.c.shift()).abs() / P
    am7 = m1[(m1.index.hour >= 7) & (m1.index.hour < 12)]
    o7 = am7.groupby(am7.index.normalize()).bo.first().reindex(t.index)
    t["gap_night"] = ((o7 - d1.c.shift()).abs() / P).where(cons)  # previous 17:00 NY close -> 07:00 UTC
    t["gap_weekend"] = gap.where(lab.diff() == pd.Timedelta(days=3))
    a = ctx.asia
    asia = ((a.hi - a.lo) / P).where(a.bars >= 5)
    t["asia"] = asia.reindex(t.index)
    t["asia_ratio"] = t.asia / t.range
    lon = m1[(m1.index.hour >= 7) & (m1.index.hour < 16)]
    lon_day = lon.index.normalize()
    t["spread"] = ((lon.ac - lon.bc) / P).groupby(lon_day).median().reindex(t.index)
    am = m1[(m1.index.hour >= 7) & (m1.index.hour < 12)]
    g = am.groupby(am.index.normalize())
    move = np.sign(g.bc.last() - g.bo.first()).where(g.size() >= 150)
    pdir = ctx.prev.pdir.reindex(t.index)
    m = move.reindex(t.index)
    t["london_cont"] = (m == pdir).astype(float).where(m.notna() & (m != 0) & pdir.isin([1, -1]))
    # Asian-range breaks (every first H1 close outside, 07-11, no direction filter): 1R before the midpoint?
    h1 = ctx.h1
    win = h1[(h1.index.hour >= 7) & (h1.index.hour <= 11)]
    res = {}
    for date, bars in win.groupby(win.index.normalize()):
        if date not in a.index or a.at[date, "bars"] < 5 or date not in t.index:
            continue
        hi, lo = a.at[date, "hi"], a.at[date, "lo"]
        brk = bars[(bars.bc > hi + 1e-9) | (bars.bc < lo - 1e-9)]
        if not len(brk):
            res[date] = (0, np.nan, np.nan, np.nan)
            continue
        side = 1 if brk.iloc[0].bc > hi else -1
        i = mkt.entry_index(brk.index[0] + H)[0]
        if i is None:
            continue
        entry, mid = mkt.bo[i], (hi + lo) / 2
        risk = side * (entry - mid)
        if risk <= 1e-9:
            continue
        j = int(np.searchsorted(mkt.ts, np.datetime64(date + 16 * H, "ns")))
        fav = (mkt.bh[i:j] >= entry + risk - 1e-9) if side > 0 else (mkt.bl[i:j] <= entry - risk + 1e-9)
        adv = (mkt.bl[i:j] <= mid + 1e-9) if side > 0 else (mkt.bh[i:j] >= mid - 1e-9)
        kf = int(fav.argmax()) if fav.any() else 10**9
        ka = int(adv.argmax()) if adv.any() else 10**9
        won = float(kf < ka)
        res[date] = (1, won, float(ka < 10**9 and ka <= kf), won if ctx.prev.pdir.get(date, np.nan) == side else np.nan)
    br = pd.DataFrame.from_dict(res, orient="index", columns=["has_break", "brk_1r", "brk_back", "brk_1r_withpdir"])
    return t.join(br)


def main(pair):
    xlib.use_pair(pair)
    mkt = sim.Market()
    ctx = methods.Context(mkt)
    fb = features.FeatureBuilder(ctx)
    ex = Extra(fb)
    last_end = pd.Timestamp(mkt.ts.max()).normalize() + pd.Timedelta(days=1)
    res = {"last": pd.Timestamp(mkt.ts.max()), "days": day_table(mkt, ctx)}
    for name in METHODS:
        sig = methods.METHODS[name](ctx)
        res[name, "signals"] = pd.DataFrame([{"signal_close": s["signal_close"], "side": s["side"]} for s in sig])
        rows, mats = [], []
        for span, (a, b) in SPANS.items():
            tr, skips = sim.simulate(mkt, [s for s in sig if a <= s["signal_close"] < b])
            for t, base in zip(tr.itertuples(index=False), fb.table(tr).to_dict("records")):
                known = {k: v for k, v in base.items() if not k.startswith("post_")}
                post = {k: v for k, v in base.items() if k.startswith("post_")}
                rows.append({"pair": pair, "period": span, "signal_close": t.signal_close} | known | ex.add(t, known)
                            | {"gross_pips": t.gross_pips, "risk_pips": t.risk_pips} | post)
            mats.append(draws(mkt, tr, span, last_end))
            print(pair, name, span, len(tr), round(tr.R.mean(), 3), skips, flush=True)
        res[name, "trades"] = pd.DataFrame(rows)
        res[name, "draws"] = np.concatenate(mats, axis=1)
    with open(OUT / f"build_{pair}.pkl", "wb") as f:
        pickle.dump(res, f)


if __name__ == "__main__":
    main(sys.argv[1])
