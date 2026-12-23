"""`part1.py PAIR` tags every old trade with the causal Dow states; `part1.py report` builds the tables."""
import sys
from lib import *  # noqa: F403


def old_trades(pair):
    r = pd.read_csv(ROOT / "research_pdca/recog/out/trades_real.csv.gz", parse_dates=["signal_close", "entry_time"])
    r = r[(r.pair == pair) & (r.group == 0) & (r.tg == "1R")]
    o = pd.read_csv(ROOT / f"research_pdca/out/xpair/trades_{pair}_ORB_original.csv", parse_dates=["signal_close", "entry_time"])
    o["pair"], o["trigger"] = pair, "ORB"
    cols = ["pair", "trigger", "signal_close", "entry_time", "side", "pips", "R", "risk_pips"]
    return pd.concat([r[cols], o[cols]], ignore_index=True)


def tag(pair):
    p = Pair(pair)
    t = old_trades(pair)
    for nm, tf, a, raw in (("H4", p.h4, p.s4, p.s4raw), ("D1", p.d1, p.sd, p.sdraw), ("H1", p.h1, p.s1, p.s1raw)):
        for suf, arr in (("", a), ("raw", raw)):
            st = np.array([p.state(tf, arr, x) for x in t.signal_close])
            t[nm + suf] = np.where(st == 0, "MIXED", np.where(st == t.side, "WITH", "AGAINST"))
    t.to_csv(OUT / f"p1_{pair}.csv", index=False)
    print(pair, len(t), t.H4.value_counts().to_dict(), flush=True)


def cell(x, months):
    if not len(x):
        return "n=0"
    w = x.pips > 0
    aw = x.R[w].mean() if w.any() else 0
    al = -x.R[~w].mean() if (~w).any() else 0
    ci = run_base.month_boot(x, "R", months)
    return f"{len(x)}; {w.mean()*100:.1f}/{al/(aw+al)*100:.1f}; {x.R.mean():+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}]"


def row(x, tf, months, pairs=True):
    n = len(x)
    g = {k: x[x[tf] == k] for k in ("WITH", "AGAINST", "MIXED")}
    w, a = g["WITH"], g["AGAINST"]
    d = w.R.mean() - a.R.mean()
    lo, hi = boot_diff(w, a, months)
    out = ["/".join(f"{len(g[k])/n*100:.0f}" for k in g)] + [cell(g[k], months) for k in g] + [f"{d:+.3f} [{lo:+.3f},{hi:+.3f}]"]
    if pairs:
        agree = sum(np.sign(w[w.pair == p].R.mean() - a[a.pair == p].R.mean()) == np.sign(d) for p in PAIRS)
        out.append(f"{agree}/5")
    return out


def report():
    t = pd.concat([pd.read_csv(OUT / f"p1_{p}.csv", parse_dates=["signal_close", "entry_time"]) for p in PAIRS])
    t["period"] = t.signal_close.map(period_of)
    t = t.dropna(subset=["period"])
    trigs = ["LEVEL_REJECT", "LEVEL_BREAK_RETEST", "LINE_TOUCH", "LINE_BREAK_RETEST", "PATTERN_NECK"]
    groups = [(k, t[t.trigger == k]) for k in trigs] + [("RECOG pooled", t[t.trigger.isin(trigs)]), ("ORB", t[t.trigger == "ORB"])]
    months = {k: month_index(*v, last=t.entry_time.max()) for k, v in PERIODS.items()}
    months["all"] = month_index("2022-01-01", "2027-01-01", last=t.entry_time.max())
    head = ["trigger", "n", "H4 with/against/mixed %", "D1 w/a/m %", "H1(top) w/a/m %", "H4 AND D1 both against %", "any of H4/D1 against %"]
    rows = []
    for k, x in groups:
        sh = lambda c: "/".join(f"{(x[c] == s).mean()*100:.1f}" for s in ("WITH", "AGAINST", "MIXED"))
        rows.append([k, len(x), sh("H4"), sh("D1"), sh("H1"), f"{((x.H4=='AGAINST')&(x.D1=='AGAINST')).mean()*100:.1f}",
                     f"{((x.H4=='AGAINST')|(x.D1=='AGAINST')).mean()*100:.1f}"])
    (OUT / "p1_shares.md").write_text(md(head, rows))
    head = ["trigger", "period", "share w/a/m %", "WITH: n; win/BE %; mean R [95]", "AGAINST: n; win/BE; R", "MIXED: n; win/BE; R", "with-against R [95]", "pairs same sign"]
    for tf in ("H4", "D1", "H1"):
        rows = [[k, per] + row(x if per == "all" else x[x.period == per], tf, months[per])
                for k, x in groups for per in ["all", *PERIODS]]
        (OUT / f"p1_{tf}.md").write_text(md(head, rows))
    rows = []
    for k, x in groups[-2:]:
        for tf in ("H4", "D1"):
            for p in PAIRS:
                rows.append([k, tf, p] + row(x[x.pair == p], tf, months["all"], pairs=False))
    (OUT / "p1_pairs.md").write_text(md(["set", "trend", "pair", "share w/a/m %", "WITH", "AGAINST", "MIXED", "with-against R [95]"], rows))
    rows = []
    for k, x in groups[-2:]:
        for tf in ("H4raw", "D1raw", "H1raw"):
            rows.append([k, tf] + row(x, tf, months["all"]))
    (OUT / "p1_strict.md").write_text(md(["set", "trend (no break rule)", "share w/a/m %", "WITH", "AGAINST", "MIXED", "with-against R [95]", "pairs"], rows))


if __name__ == "__main__":
    report() if sys.argv[1] == "report" else tag(sys.argv[1])
