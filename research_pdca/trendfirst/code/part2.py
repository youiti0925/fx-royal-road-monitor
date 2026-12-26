"""`part2.py PAIR` -> out/p2_PAIR.pkl ; `part2.py report` -> tables."""
import pickle
import sys
from lib import *  # noqa: F403
import entries as E

N_RAND = 500
V2 = OUT / "v2"


def simulate(p, sigs):
    out = []
    for s in sigs:
        meta = {"type": s["type"], "bar": s["bar"], "signal_close": s["signal_close"], "info": s["info"]}
        for tg in ("1R", "WALL"):
            if tg == "WALL" and not np.isfinite(s["tph"]):
                continue
            d = {"signal_close": s["signal_close"], "side": s["side"], "stop": s["stop"], "min_rr": 0.0 if tg == "1R" else 1.3,
                 "deadline": s["signal_close"] + 96 * H, "timeout_h": 48, "meta": meta | {"tg": tg}}
            d |= {"target_r": 1} if tg == "1R" else {"target": s["tph"]}
            out.append(d)
    tr, sk = sim.simulate(p.mkt, out)
    if not len(tr):
        return tr, sk
    tr["R8"] = (tr.gross_pips - 0.8) / tr.risk_pips
    tr["period"] = tr.signal_close.map(period_of)
    tr["pair"] = p.pair
    return tr.dropna(subset=["period"]).reset_index(drop=True), sk


def baselines(p, cx, tr, windows):
    mkt = p.mkt
    ts = mkt.m1.index
    days = pd.DatetimeIndex(sorted(set(ts.normalize())))
    days = days[days.weekday < 5]
    # H1 closes for the trend-matched pools
    closes = p.h1.t_close
    ent = {}

    def entry(t):
        if t not in ent:
            ent[t] = mkt.entry_index(t)[0]
        return ent[t]

    per = np.array([period_of(x) for x in closes])
    fri = (closes.weekday == 4) & (closes.hour >= 12)
    cache = {}

    def pool_random(period, hour):
        k = ("r", period, hour)
        if k not in cache:
            a, b = (pd.Timestamp(x) for x in PERIODS[period])
            found = (entry(x + pd.Timedelta(hours=hour)) for x in days[(days >= a) & (days < b)])
            cache[k] = np.array([i for i in found if i is not None])
        return cache[k]

    def pool_matched(typ, period, hour, side):
        k = ("m", typ, period, hour if typ != "R" else None, side)
        if k not in cache:
            if typ == "R":  # any H1 close inside a post-break window of the same direction
                mask = np.zeros(len(closes), bool)
                for d, a, b in windows:
                    if d == side:
                        mask[a:b] = True
                mask &= cx.gd != -side
                mask &= (per == period) & ~fri
            else:  # any H1 close with the same gate direction and hour
                mask = (cx.gate == side) & (per == period) & (closes.hour.values == hour) & ~fri
            found = (entry(x) for x in closes[mask])
            cache[k] = np.array([i for i in found if i is not None])
        return cache[k]

    rng = np.random.default_rng(run_base.SEED)
    res = {"rand": np.zeros((len(tr), N_RAND)), "match": np.zeros((len(tr), N_RAND))}
    memo = {}
    for n, t in enumerate(tr.itertuples()):
        sd, td, side = abs(t.entry - t.stop), abs(t.target - t.entry), t.side
        for name, pool in (("rand", pool_random(t.period, t.entry_time.hour)),
                           ("match", pool_matched(t.type, t.period, t.signal_close.hour, side))):
            if not len(pool):
                res[name][n] = np.nan
                continue
            picks = pool[rng.integers(0, len(pool), N_RAND)]
            for j, i in enumerate(picks):
                e = mkt.ao[i] if side > 0 else mkt.bo[i]
                _, px, _ = mkt.run(i, side, e - side * sd, e + side * td, mkt.ts[i] + np.timedelta64(48, "h"))
                res[name][n, j] = (side * (px - e) / p.pip - 0.3) / (sd / p.pip)
    return res


def run(pair):
    p = Pair(pair)
    cx = E.Ctx(p)
    rv, windows = E.reversal(cx)
    rv_nod1, _ = E.reversal(cx, need_d1=False)
    for s in rv_nod1:
        s["type"] = "R0"
    sigs = E.pullback(cx) + E.break_retest(cx) + rv
    tr, sk = simulate(p, sigs)
    tr0, _ = simulate(p, rv_nod1)
    # rejected candidates are kept for the charts; accepted later duplicates of the same leg are dropped
    taken = {(s["type"], s["side"], s["info"].get("top_i", s["info"].get("rt_i"))) for s in sigs}
    rej = [s for k, s in cx.rejects.items() if k not in taken]
    print(pair, len(sigs), "signals", len(rej), "rejected", sk, flush=True)
    base = baselines(p, cx, tr, windows) if len(tr) else {"rand": np.zeros((0, N_RAND)), "match": np.zeros((0, N_RAND))}
    with open(V2 / f"p2_{pair}.pkl", "wb") as f:
        pickle.dump({"trades": tr, "r0": tr0, "base": base, "skips": sk, "rejects": rej,
                     "gate_share": [float((cx.gate == x).mean()) for x in (1, -1, 0)]}, f)
    print(pair, "done", flush=True)


def report():
    res = {p: pickle.load(open(V2 / f"p2_{p}.pkl", "rb")) for p in PAIRS}
    tr = pd.concat([res[p]["trades"] for p in PAIRS if len(res[p]["trades"])], ignore_index=True)
    B = {k: np.vstack([res[p]["base"][k] for p in PAIRS]) for k in ("rand", "match")}
    tr0 = pd.concat([res[p]["r0"] for p in PAIRS if len(res[p]["r0"])], ignore_index=True)
    last = tr.entry_time.max()
    spans = {"all": month_index("2022-01-01", "2027-01-01", last)} | {k: month_index(*v, last=last) for k, v in PERIODS.items()}
    ncell = [0]

    def row(x, typ, tg, per, base=True):
        ncell[0] += 1
        months = spans[per]
        head = [typ, tg, per, len(x)]
        if not len(x):
            return head + ["-"] * (10 if base else 7)
        x = x.sort_values("entry_time")
        w = x.pips > 0
        lo, hi = run_base.wilson(int(w.sum()), len(x))
        aw = x.R[w].mean() if w.any() else 0
        al = -x.R[~w].mean() if (~w).any() else 0
        ci = run_base.month_boot(x, "R", months)
        eq = np.r_[0, x.R.cumsum().values]
        mo = x.groupby(x.entry_time.dt.to_period("M")).R.sum().reindex(months, fill_value=0)
        out = head + [f"{len(x)/len(months):.1f}", f"{w.mean()*100:.1f} [{lo*100:.1f},{hi*100:.1f}] / {al/(aw+al)*100:.1f}",
                      f"{x.R.mean():+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}]", f"{x.R8.mean():+.3f}",
                      f"{(np.maximum.accumulate(eq)-eq).max():.1f}", f"{mo.min():+.1f} ({mo.idxmin()})",
                      f"{x.risk_pips.median():.0f} / {(abs(x.target-x.entry)/abs(x.entry-x.stop)).median():.2f}"]
        if base:
            for k in ("rand", "match"):
                dr = B[k][x.index.values]
                dr = dr[~np.isnan(dr[:, 0])]
                means = dr.mean(0)
                out.append(f"{means.mean():+.3f} / {(means < x.R.mean()).mean()*100:.0f}")
        return out

    head = ["type", "target", "period", "n", "/month", "win % [Wilson95] / break-even", "mean R [month boot 95]",
            "R @0.8", "max DD (R)", "worst month R", "median stop pips / RR"]
    bh = ["random: meanR / pctile", "trend-matched random: meanR / pctile"]
    rows = []
    for typ in ("P", "B", "R", "P+B+R"):
        for tg in ("1R", "WALL"):
            for per in spans:
                x = tr[(tr.tg == tg) & ((tr.type == typ) if typ != "P+B+R" else True)]
                rows.append(row(x if per == "all" else x[x.period == per], typ, tg, per))
    (V2 / "p2_pooled.md").write_text(md(head + bh, rows))
    rows = []
    for tg in ("1R", "WALL"):
        for per in spans:
            x = tr0[tr0.tg == tg]
            rows.append(row(x if per == "all" else x[x.period == per], "R (no D1 gate)", tg, per, base=False))
    (V2 / "p2_r0.md").write_text(md(head, rows))
    rows = []
    for typ in ("P", "B", "R"):
        for tg in ("1R", "WALL"):
            for p in PAIRS:
                x = tr[(tr.type == typ) & (tr.tg == tg) & (tr.pair == p)]
                ncell[0] += 1
                if not len(x):
                    rows.append([typ, tg, p, 0] + ["-"] * 5)
                    continue
                w = x.pips > 0
                aw, al = x.R[w].mean(), -x.R[~w].mean()
                ci = run_base.month_boot(x, "R", spans["all"]) if len(x) else (np.nan, np.nan)
                per = [f"{x[x.period == k].R.mean():+.3f} ({(x.period == k).sum()})" for k in PERIODS]
                rows.append([typ, tg, p, len(x), f"{w.mean()*100:.1f} / {al/(aw+al)*100:.1f}",
                             f"{x.R.mean():+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}]", *per])
    (V2 / "p2_pairs.md").write_text(md(["type", "target", "pair", "n", "win / BE %", "mean R [95]", *[f"{k}: R (n)" for k in PERIODS]], rows))
    (V2 / "p2_cells.txt").write_text(f"{ncell[0]}\n")
    tr.drop(columns=["i_entry", "i_exit"]).to_csv(V2 / "p2_trades.csv.gz", index=False)
    print("cells", ncell[0], {p: [round(v, 2) for v in res[p]["gate_share"]] for p in PAIRS}, {p: res[p]["skips"] for p in PAIRS})


if __name__ == "__main__":
    report() if sys.argv[1] == "report" else run(sys.argv[1])
