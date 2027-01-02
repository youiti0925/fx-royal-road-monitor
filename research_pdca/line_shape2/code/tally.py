"""python -B tally.py : reproduction, totals, K56 subset, retest reasons. EXPERIMENT. Rules: ../PREREG.md"""
from ls2 import *

T0, T1 = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")
COLS = ["side", "i", "j", "entry", "exit", "pips", "how", "stop", "target", "stopd", "line", "sig"]
OLD = [f"LS{'' if tf == 'M15' else '-H1'}-{b}-{x}" for tf in ("M15", "H1") for b in ("all", "noagainst") for x in ("hold", "tp")]
NEW = [(k, tf, b) for tf in ("M15", "H1") for b in ("all", "noagainst") for k in ("Q7", "retest-mm", "retest-Q7")]


def main():
    W = W2(); m, t = W.B["M15"], W.t
    rng = np.random.default_rng(123)
    opens = np.unique(np.searchsorted(t, m["start"])); opens = opens[opens < len(t)]
    ends = [(np.searchsorted(t, a), np.searchsorted(t, b)) for a, b in ((T0, L0.MID_Y), (L0.MID_Y, T1))]
    weeks = [(t[hi - 1] - t[int(W.fills("H4", y)[1][0])]) / np.timedelta64(7, "D") for y, (lo, hi) in enumerate(ends, 1)]
    for p, want in (("hold", (12, 0, -923)), ("tp", (12, 9, 69))):
        x = [u for lo, hi in ends for u in W.lstrades("M15", "all", p, lo, hi)]
        got = (len(x), sum(u["pips"] > 0 for u in x), round(sum(u["pips"] for u in x)))
        print("reproduce LS-all-" + p, got); assert got == want
    print("LS cut-off check identical for", W.check_cutoff_ls(), "| retest prefix check identical for", W.check_cut_retest())

    def random_totals(d, lo, hi, draws=1000):
        if not len(d): return np.zeros(draws)
        o = opens[(opens >= lo) & (opens < hi)]; N = len(o)
        k = lambda x: np.searchsorted(o, x, side="right") - 1
        dur = np.clip(k(d.j.values) - k(d.i.values), 1, N)
        a = (rng.random((draws, len(d))) * (N - dur + 1)).astype(int)
        bid = np.r_[W.bo[o], W.bc[hi - 1]]; ask = np.r_[W.ao[o], W.ac[hi - 1]]
        return (np.where(d.side.values > 0, bid[a + dur] - ask[a], bid[a] - ask[a + dur]) / L0.PIP - 0.5).sum(axis=1)

    def stats(d, wk):
        P = d.pips.values.astype(float); n = len(P); win, loss = P[P > 0], P[P <= 0]
        rr = d.rr.dropna()
        r2 = d[d.rr >= 2]
        return dict(trades=n, wins=len(win), losses=len(loss), win_pct=round(100 * len(win) / n, 1) if n else np.nan,
                    pips=round(P.sum()), yen=round(P.sum() * 100), avg_win=round(win.mean(), 1) if len(win) else np.nan,
                    avg_loss=round(loss.mean(), 1) if len(loss) else np.nan,
                    median_stop=round(float(d.stopd.median()), 1) if n else np.nan,
                    median_rr=round(float(rr.median()), 2) if len(rr) else np.nan, per_week=round(n / wk, 2),
                    rr2_trades=len(r2), rr2_wins=int((r2.pips > 0).sum()), rr2_losses=int((r2.pips <= 0).sum()), rr2_pips=round(r2.pips.sum()))

    def frame(trades, hold):
        d = pd.DataFrame(trades, columns=COLS) if not trades else pd.DataFrame(trades)
        d["rr"] = np.nan if (hold or not len(d)) else d.side * (d.target - d.entry) / (d.side * (d.entry - d.stop))
        return d

    rows, keep = [], {}
    variants = [(v, None) for v in OLD] + [(f"LS{'' if tf == 'M15' else '-H1'}-{b}-{k}", (k, tf, b)) for k, tf, b in NEW]
    for name, spec in variants:
        D, R = [], 0
        for y in (1, 2):
            lo, hi = ends[y - 1]
            if spec is None:
                p = name.split("-"); tf = "H1" if p[1] == "H1" else "M15"
                d = frame(W.lstrades(tf, p[-2], p[-1], lo, hi), p[-1] == "hold")
            else:
                d = frame(W.run(*spec, lo, hi), False)
            D.append(d); r = random_totals(d, lo, hi); R = R + r
            rows.append(dict(var=name, year=str(y), **stats(d, weeks[y - 1]), rand_mean=round(float(r.mean())), p=round(float((r >= d.pips.sum() - 1e-9).mean()), 3)))
        d = pd.concat([x for x in D if len(x)], ignore_index=True) if any(len(x) for x in D) else D[0]
        rows.append(dict(var=name, year="1+2", **stats(d, sum(weeks)), rand_mean=round(float(R.mean())), p=round(float((R >= d.pips.sum() - 1e-9).mean()), 3)))
        keep[name] = (d, spec)
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/rows.csv", index=False)

    # per trade
    per = []
    for name, (d, spec) in keep.items():
        tf = "H1" if "-H1-" in name else "M15"
        for x in d.itertuples():
            s = x.sig
            mm, line = W.both_targets(s, x.entry, x.i)
            per.append(dict(var=name, shape=s.get("k", next(k for k, q in enumerate(W.ls[tf]) if q["t"] == s["t"] and q["side"] == s["side"] and q["i1"] == s["i1"])),
                            side=x.side, entry_time_jst=str(pd.Timestamp(t[x.i]) + pd.Timedelta("9h")), entry=round(x.entry, 3), exit=round(x.exit, 3),
                            how=x.how, pips=round(x.pips, 1), stop=round(x.stop, 3), stop_pips=round(x.stopd, 1), target=x.target, rr=x.rr,
                            measured=mm, line=line, neck=s["neck"], height_pips=round(abs(s["meas"] - s["neck"]) / L0.PIP, 1),
                            entry_beyond_neck_pips=round(x.side * (x.entry - s["neck"]) / L0.PIP, 1),
                            depth_atr=s.get("depth"), dip_atr=s.get("dip"), returns=s.get("returns")))
    pd.DataFrame(per).round(3).to_csv(HERE / "tables/trades.csv", index=False)

    print(r[r["var"].str.startswith("LS-all") & ~r["var"].str.contains("H1")].to_string(index=False))
    print(r[r.year == "1+2"].to_string(index=False))

    # retest reasons and what the breakout entry did on them
    for tf in ("M15", "H1"):
        why = W.why[tf]
        print(tf, "signals", len(W.ls[tf]), pd.Series(list(why.values())).value_counts().to_dict())
    P = pd.DataFrame(per)
    for v in ("LS-all-tp", "LS-all-Q7"):
        d = P[P["var"] == v]
        for st, g in d.groupby(d["shape"].map(W.why["M15"])):
            print("breakout", v, "shape retest status", st, "n", len(g), "wins", int((g.pips > 0).sum()), "pips", round(g.pips.sum()))
    print(P[P["var"].isin(["LS-all-tp", "LS-all-Q7", "LS-all-retest-mm", "LS-all-retest-Q7", "LS-H1-all-retest-mm", "LS-H1-all-retest-Q7", "LS-H1-all-Q7"])].drop(columns=["measured"]).round(2).to_string(index=False))
    print("weeks", [round(float(w), 1) for w in weeks])


if __name__ == "__main__":
    main()
