"""`run_xpair.py ranges` then `run_xpair.py PAIR` (one process per pair) then report.py."""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

import xlib
from xlib import OUT, data, run_base, sim

LOCK = data.LOCK


def ranges():
    os.environ.pop("PDCA_OPEN_CONFIRM", None)
    res = {}
    for p in ["EURUSD", *xlib.NEW]:
        try:
            med, n = xlib.median_range_pips(p)
        except ValueError as e:
            print(p, "missing", e)
            continue
        res[p] = {"median_range_pips": med, "days": n}
    for p, v in res.items():
        v["k"] = v["median_range_pips"] / res["EURUSD"]["median_range_pips"]
    (OUT / "ranges.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def run(pair, opened, method_list, k):
    """opened: whether data from 2025-07-01 on is loaded at all."""
    if opened:
        os.environ["PDCA_OPEN_CONFIRM"] = "1"
    else:
        os.environ.pop("PDCA_OPEN_CONFIRM", None)
    xlib.use_pair(pair)
    mkt = sim.Market()
    ctx = xlib.methods.Context(mkt)
    last = pd.Timestamp(mkt.ts.max())
    if not opened:
        assert last < LOCK
    end = last.normalize() + pd.Timedelta(days=1) if opened else LOCK
    spans = {"full": (pd.Timestamp("2022-01-01"), end), "2022-23": data.PERIODS["TRAIN"],
             "2024-25H1": data.PERIODS["TEST"]}
    if opened:
        spans["2025H2-end"] = (LOCK, end)
    data.PERIODS.update(spans)
    res = {}
    for method in method_list:
        rules = ["original", "frozen"] + (["scaled"] if method == "SWEEP" and pair != "EURUSD" else [])
        for rule in rules:
            sig = xlib.signals(ctx, method, rule, k)
            for span in spans:
                tr, st = run_base.evaluate(mkt, sig, span)
                res[method, rule, span] = {"tr": tr.drop(columns=["i_entry", "i_exit"]), "st": st,
                                           "bounds": spans[span]}
                print(pair, method, rule, span, len(tr), st["mean R [month boot 95]"], flush=True)
            res[method, rule, "full"]["tr"].to_csv(OUT / f"trades_{pair}_{method}_{rule}.csv", index=False)
    return res, mkt, last


def gap_section(pair, mkt, last):
    m1, st = mkt.m1, data.load_stats()
    pip = xlib.pip_of(pair)
    day = mkt.day
    monday = day - pd.to_timedelta(day.weekday, unit="D")
    wk = m1.groupby(monday).size()
    exp = pd.date_range("2022-01-03", wk.index.max(), freq="W-MON")
    miss = [str(w.date()) for w in exp if w not in wk.index]
    thin = [f"{w.date()} ({v} min)" for w, v in wk.items() if v < 3000]
    lines = [f"## {pair} (pip {pip})", "", f"Rows used {len(m1):,}; first {m1.index[0]}; last {last}.", ""]
    lines += [f"- file {n}: rows {r:,}, already sorted={s}" for n, r, s in st["files"]]
    lines += [f"- {k}: {v:,}" for k, v in st.items() if k != "files"]
    lines += ["", f"Missing weeks ({len(miss)}): " + (", ".join(miss) or "none"),
              "", f"Near-empty weeks under 3000 min ({len(thin)}): " + (", ".join(thin) or "none"), ""]
    per = m1.groupby(day).size()
    per = per[per.index.weekday < 5]
    lines += ["| year | days | median min | p10 | min | days < 720 | days < 1200 | weekdays absent |", "|---|---|---|---|---|---|---|---|"]
    for y, g in per.groupby(per.index.year):
        bd = pd.bdate_range(f"{y}-01-01", min(pd.Timestamp(f"{y}-12-31"), last.normalize()))
        lines.append(f"| {y} | {len(g)} | {g.median():.0f} | {g.quantile(.1):.0f} | {g.min()} | {(g < 720).sum()} | "
                     f"{(g < 1200).sum()} | {len(bd.difference(g.index))} |")
    gaps = m1.index.to_series().diff()
    wk_of = pd.Series(np.asarray(monday), index=m1.index)
    big = gaps[(gaps > pd.Timedelta(minutes=15)) & (wk_of == wk_of.shift()).values]
    lines += ["", f"Holes over 15 min inside a trading week: {len(big)}. Longest 10:"]
    lines += [f"- {t - g} -> {t} ({g})" for t, g in big.sort_values(ascending=False).head(10).items()]
    spread = (m1.ac - m1.bc) / pip
    years = sorted(set(m1.index.year))
    lines += ["", "Spread by UTC hour, pips (1-minute close quotes): median / p90 / p99", "",
              "| hour | " + " | ".join(map(str, years)) + " |", "|---|" + "---|" * len(years)]
    q = spread.groupby([m1.index.hour, m1.index.year]).quantile([.5, .9, .99]).unstack()
    for h in range(24):
        lines.append(f"| {h:02d} | " + " | ".join("{:.2f} / {:.2f} / {:.2f}".format(*q.loc[(h, y)]) if (h, y) in q.index
                                                  else "-" for y in years) + " |")
    return "\n".join(lines) + "\n"


def main(pair):
    k = json.loads((OUT / "ranges.json").read_text())[pair]["k"]
    if pair == "EURUSD":
        # SWEEP: lock closed, data from 2025-07-01 never loaded.  ORB: CONFIRM already opened.
        res, _, _ = run(pair, False, ["SWEEP"], k)
        r2, _, _ = run(pair, True, ["ORB"], k)
        res |= r2
    else:
        res, mkt, last = run(pair, True, ["SWEEP", "ORB"], k)
        (OUT / f"gaps_{pair}.md").write_text(gap_section(pair, mkt, last))
    with open(OUT / f"res_{pair}.pkl", "wb") as f:
        pickle.dump(res, f)


if __name__ == "__main__":
    ranges() if sys.argv[1] == "ranges" else main(sys.argv[1])
