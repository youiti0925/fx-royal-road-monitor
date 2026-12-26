"""Confirm phase, ORB only, frozen rules and baseline.

`python run_confirm.py`                      TRAIN, TEST (lock closed); writes out/confirm_train_test.md
`PDCA_OPEN_CONFIRM=1 python run_confirm.py`  one-shot CONFIRM; refuses if out/confirm_tables.md exists
"""
import sys

import numpy as np
import pandas as pd

from data import LOCK, OUT, PERIODS, confirm_open
from methods import Context, orb_signals
from run_base import evaluate, md_table
from sim import Market

RULES = {"baseline": {}, "final": {"last_signal_hour": 10, "skip_monday": True}}
SAVED = {"baseline": "base_", "final": ""}


def main():
    opened = confirm_open()
    path = OUT / ("confirm_tables.md" if opened else "confirm_train_test.md")
    if opened and path.exists():
        sys.exit("CONFIRM already run")
    mkt = Market()
    ctx = Context(mkt)
    if opened:
        end = pd.Timestamp(mkt.ts.max()).normalize() + pd.Timedelta(days=1)
        PERIODS["CONFIRM"] = (LOCK, end)
        print("data end", pd.Timestamp(mkt.ts.max()))
    sections = []
    for name, params in RULES.items():
        signals = orb_signals(ctx, **params)
        cols = {}
        for period in PERIODS:
            tr, cols[period] = evaluate(mkt, signals, period)
            if period != "CONFIRM":  # TRAIN/TEST must reproduce the saved trades
                old = pd.read_csv(OUT / f"trades_ORB_{SAVED[name]}{period}.csv", parse_dates=["entry_time"])
                assert list(old.entry_time) == list(tr.entry_time), (name, period)
                assert np.allclose(old.post_R.values, tr.R.values, atol=1e-9), (name, period)
                print(f"reproduced {name} {period}: n {len(tr)}")
            else:
                tr.to_csv(OUT / f"confirm_trades_ORB_{name}.csv", index=False)
        sections.append(f"### ORB {name} (cost 0.3 pips unless stated)\n\n" + md_table(cols))
    if opened:
        day = mkt.day[(mkt.day >= LOCK) & (mkt.day.weekday < 5)]
        per = pd.Series(1, index=day).groupby(level=0).size()
        wk = per.groupby(per.index - pd.to_timedelta(per.index.weekday, unit="D")).sum()
        exp = pd.date_range("2025-07-07", wk.index.max(), freq="W-MON")
        miss = [str(w.date()) for w in exp if w not in wk.index]
        thin = [f"{w.date()} ({v} min)" for w, v in wk.items() if v < 3000]
        sections.append(f"CONFIRM coverage: {per.index.min().date()} to {per.index.max().date()}, "
                        f"{int((per >= 720).sum())} valid days; missing weeks: {', '.join(miss) or 'none'}; "
                        f"weeks under 3000 min: {', '.join(thin) or 'none'}")
    body = "\n\n".join(sections)
    path.write_text(body + "\n")
    print(body)


if __name__ == "__main__":
    main()
