"""期間内の入る一覧を作る(値動きは読まない)。使い方: python entries.py mainline_lists.pkl と mainline2_lists.pkl がある所"""
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
DECK = STUDY.parent / "deck_wave/tables"
START, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2023-02-01")
COLS = ["source", "ladder", "side", "time", "etype", "pattern", "entry", "stop", "target", "opp", "signs",
        "last_depth", "neck_tilt"]
KEY = ["source", "ladder", "side", "time", "etype", "pattern"]


def main_line(d):
    d = d[pd.to_datetime(d.time) >= START]
    return d[d.daily_same & (d.dir_H4 == np.where(d.side == "long", "上", "下"))]


def as_csv(d):
    return pd.read_csv(io.StringIO(d.to_csv(index=False)))


def window(d):
    t = pd.to_datetime(d.time)
    return d[(t >= START) & (t < END)]


def main(m51):
    one, two = (pd.read_pickle(Path(m51) / f"{n}.pkl") for n in ("mainline_lists", "mainline2_lists"))
    big = pd.read_csv(DECK / "mainline_entries_big.csv", encoding="utf-8-sig")
    again = pd.concat([main_line(d[d.ladder.str.endswith("M15")]) for d in one.values()], ignore_index=True)
    pd.testing.assert_frame_equal(as_csv(again[list(big.columns)]), big, check_dtype=False)
    tilt = pd.read_csv(DECK / "mainline2_entries_big.csv", encoding="utf-8-sig")[KEY + ["neck_tilt"]]
    n = len(big)
    big = big.merge(tilt, on=KEY, how="left", validate="one_to_one")
    assert len(big) == n
    small = []
    for name, d in one.items():
        x = main_line(d[d.ladder.str.endswith(("M5", "M1"))])
        e = two[name]
        assert (e.loc[x.index, ["ladder", "side", "time"]] == x[["ladder", "side", "time"]]).all().all()
        small.append(x.assign(neck_tilt=e.loc[x.index, "neck_tilt"]))
    small = pd.concat(small, ignore_index=True)
    for d, f in ((big, "entries_big_window.csv"), (small, "entries_small_window.csv")):
        window(d)[COLS].to_csv(STUDY / "tables" / f, index=False, encoding="utf-8-sig")
        print(f, len(window(d)))


if __name__ == "__main__":
    main(sys.argv[1])
