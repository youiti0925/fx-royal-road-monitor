"""Per-pair and pooled tables from the res_*.pkl files; writes tables.md, tables_full.md, gaps.md."""
import json
import pickle

import numpy as np
import pandas as pd

from xlib import NEW, OUT, run_base

SPANS = ["full", "2022-23", "2024-25H1", "2025H2-end"]
NAMES = {"full": "2022-end", "2022-23": "2022-23", "2024-25H1": "2024-01..2025-06", "2025H2-end": "2025-07..end"}
RULES = {"original": "orig", "frozen": "frozen", "scaled": "frozen-scaled"}
PAIRS = ["EURUSD", *NEW]
RES = {p: pickle.load(open(OUT / f"res_{p}.pkl", "rb")) for p in PAIRS if (OUT / f"res_{p}.pkl").exists()}
RANGES = json.loads((OUT / "ranges.json").read_text())
NEWP = [p for p in NEW if p in RES]
ROWS = {(m, r, s) for res in RES.values() for m, r, s in res}


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def label(pair, method, rule, span):
    s = NAMES[span]
    if pair == "EURUSD" and method == "SWEEP" and span == "full":
        s = "2022-01..2025-06"
    return f"{method} {RULES[rule]} {s}"


def per_pair(pair):
    res = RES[pair]
    main, extra, year = [], [], []
    for method in ("ORB", "SWEEP"):
        for rule in RULES:
            for span in SPANS:
                if (method, rule, span) not in res:
                    continue
                v = res[method, rule, span]
                s, tr = v["st"], v["tr"]
                side = [s[f"{n}: n, win %, mean R"].split(", ") for n in ("long", "short")]
                main.append([label(pair, method, rule, span), s["n"], s["trades/month"], s["win rate % [Wilson 95]"],
                             s["break-even win rate %"], s["mean R [month boot 95]"],
                             f"{tr.pips.mean():+.2f}", s["profit factor (pips) / (R)"].split(" / ")[1],
                             s["random entries: mean R / percentile of actual"].split(" / ")[1]])
                extra.append([label(pair, method, rule, span), s["max losing streak"], s["worst trade R"],
                              s["max drawdown R"], s["trades < -1.2R"], f"{side[0][0]} {side[0][2]}",
                              f"{side[1][0]} {side[1][2]}", s["cost 0.8: mean R / mean pips / win %"].split(" / ")[0],
                              s["median stop pips"]])
                if span == "full":
                    g = tr.groupby(tr.entry_time.dt.year).R
                    year.append([f"{method} {RULES[rule]}"] + [f"{g.mean()[y]:+.3f} ({g.size()[y]})" if y in g.size().index else "-"
                                                               for y in range(2022, 2027)])
    return "\n\n".join([
        f"### {pair}" + (" (reference: development pair; SWEEP never read after 2025-06-30)" if pair == "EURUSD" else ""),
        table(["rule and span", "n", "/month", "win % [Wilson95]", "break-even %", "mean R [month boot 95]", "mean pips", "PF(R)", "rand pctile"], main),
        table(["rule and span", "max lose streak", "worst R", "maxDD R", "<-1.2R", "long n meanR", "short n meanR", "meanR @0.8", "med stop pips"], extra),
        "Per-year mean R (n):\n\n" + table(["rule", "2022", "2023", "2024", "2025", "2026"], year)])


def collect(pairs, method, rule, span):
    parts = []
    for p in pairs:
        r = rule
        if rule == "scaled" and p == "EURUSD":
            r = "frozen"
        t = RES[p][method, r, span]["tr"].copy()
        t["pair"] = p
        parts.append(t)
    return pd.concat(parts, ignore_index=True)


def months_of(pairs, method, rule, span):
    a, b = RES[pairs[-1]][method, "frozen" if rule == "scaled" and pairs[-1] == "EURUSD" else rule, span]["bounds"]
    return pd.period_range(a, b - pd.Timedelta(days=1), freq="M")


def runs(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def pooled(pairs, method, rule, span):
    tr = collect(pairs, method, rule, span)
    months = months_of(pairs, method, rule, span)
    ci = run_base.month_boot(tr, "R", months)
    ci8 = tr.assign(R8=(tr.gross_pips - 0.8) / tr.risk_pips)
    win = tr.pips > 0
    lo, hi = run_base.wilson(int(win.sum()), len(tr))
    aw, al = tr.R[win].mean(), -tr.R[~win].mean()
    py = tr.groupby(["pair", tr.entry_time.dt.year]).R.sum()
    eq = np.r_[0, tr.sort_values(["exit_time", "entry_time"], kind="stable").R.cumsum().values]
    mr = tr.groupby(tr.entry_time.dt.to_period("M")).R.sum().reindex(months, fill_value=0)
    rnd = sum(float(RES[p][method, "frozen" if rule == "scaled" and p == "EURUSD" else rule, span]["st"]
                    ["random entries: mean R / percentile of actual"].split(" / ")[0]) * int((tr.pair == p).sum()) for p in pairs) / len(tr)
    a = [f"{method} {RULES[rule]} {NAMES[span]}", len(tr), f"{len(tr) / len(months):.1f}",
         f"{win.mean() * 100:.1f} [{lo * 100:.1f}, {hi * 100:.1f}]", f"{al / (aw + al) * 100:.1f}",
         f"{tr.R.mean():+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]", f"{ci8.R8.mean():+.3f}", f"{rnd:+.3f}", f"{int((py > 0).sum())}/{len(py)}"]
    b = [a[0], f"{tr.R.sum():+.1f}", f"{tr.R[tr.R > 0].sum() / -tr.R[tr.R <= 0].sum():.2f}",
         f"{(np.maximum.accumulate(eq) - eq).max():.1f}", f"{mr.min():+.1f} ({mr.idxmin()})",
         runs(mr.values < 0), f"{int((mr > 0).sum())}/{len(mr)}", f"{tr.R.min():.2f}", int((tr.R < -1.2).sum()),
         runs(~(tr.sort_values('entry_time').pips > 0).values)]
    return a, b


def pooled_block(title, pairs, methods_):
    A, B = [], []
    for method in methods_:
        for rule in RULES:
            if rule == "scaled" and method == "ORB":
                continue
            for span in SPANS:
                a, b = pooled(pairs, method, rule, span)
                A.append(a)
                B.append(b)
    return "\n\n".join([f"### {title}",
                        table(["rule and span", "total n", "/month", "win % [Wilson95]", "break-even %", "mean R [joint month boot 95]", "meanR @0.8", "random meanR", "pair-years >0"], A),
                        table(["rule and span", "total R", "PF(R)", "portfolio maxDD R", "worst month R", "longest losing run (months)", "months >0", "worst trade R", "<-1.2R", "max lose streak (trades)"], B)])


def corr(pairs, method, rule):
    tr = collect(pairs, method, rule, "full")
    months = months_of(pairs, method, rule, "full")
    m = tr.groupby([tr.entry_time.dt.to_period("M"), "pair"]).R.sum().unstack().reindex(columns=pairs)
    m = m.reindex(months).dropna(how="all").fillna(0)  # months with no trade in any pair (data holes) left out
    c = m.corr()
    off = c.values[~np.eye(len(pairs), dtype=bool)]
    return (f"{method} {RULES[rule]}, {len(m)} months, mean off-diagonal {off.mean():+.2f}\n\n"
            + table(["", *pairs], [[p] + [f"{c.loc[p, q]:+.2f}" for q in pairs] for p in pairs]))


scale = table(["pair", "median daily range 2022-23 (pips)", "k", "pierce", "buffer", "min stop"],
              [[p, f"{v['median_range_pips']:.1f}", f"{v['k']:.3f}", f"{1.2 * v['k']:.2f}", f"{2 * v['k']:.2f}", f"{12 * v['k']:.2f}"]
               for p, v in RANGES.items()])
new_name = f"POOLED: {len(NEWP)} new pairs ({', '.join(NEWP)})"
blocks = ["### Scale factors (frozen-scaled SWEEP only; ORB has no pip threshold, so ORB scaled = ORB frozen)\n\n" + scale]
blocks += [per_pair(p) for p in NEWP + ["EURUSD"]]
blocks.append(pooled_block(new_name, NEWP, ["ORB", "SWEEP"]))
blocks.append(pooled_block("POOLED ORB: all five pairs (EURUSD 2022-2025H1 is development data)", PAIRS, ["ORB"]))
blocks.append("### Correlation of monthly total R between pairs (2022-end)\n\n" + "\n\n".join(
    [corr(PAIRS, "ORB", r) for r in ("original", "frozen")] + [corr(NEWP, "SWEEP", r) for r in ("original", "frozen", "scaled")]))
body = "\n\n".join(blocks) + "\n"
(OUT / "tables.md").write_text(body)
(OUT / "tables_full.md").write_text("\n\n".join(
    f"### {p} {m}\n\n" + run_base.md_table({f"{RULES[r]} {NAMES[s]}": RES[p][m, r, s]["st"] for r in RULES for s in SPANS if (m, r, s) in RES[p]})
    for p in RES for m in ("ORB", "SWEEP")) + "\n")
(OUT / "gaps.md").write_text("# Gap audit, cross-pair 1-minute data (FXCM bid/ask)\n\nSame cleaning as data.py. All years read (2022 to last row).\n\n"
                             + "\n".join((OUT / f"gaps_{p}.md").read_text() for p in NEWP))
print(body)
