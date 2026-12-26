"""損の幅が売値と買値の差の何倍あるかで、機会の数を数える。勝ち負けは計算しない。 python cost_room.py 作業フォルダ"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

import data as D
import tables as T

FLAT = 0.5  # pips。データの差の真ん中。所有者の口座の値ではない
FRAMES = {"小 1時間→5分": "H1>M5", "小 15分→5分": "M15>M5", "15分→1分": "M15>M1", "5分→1分": "M5>M1", "大 4時間→15分": "H4>M15"}


def main(folder):
    cache, days = T.Cache(folder), D.Market().span()[0]
    per_day = lambda e: round(e.groupby("side").opp.nunique().sum() / days, 2)
    out = []
    for name, lad in FRAMES.items():
        d = cache.get("USDJPY", (lad,), "base")
        d = T.once_bar(pd.concat([T.once(T.gate(d[d.method == m], **T.BASE)) for m in T.MAIN]))
        for label, k in (("差は一律0.5pips", d.stop_pips / FLAT), ("差は入る時のデータの値", d.stop_over_spread)):
            out.append(dict(frame=name, spread=label, entries=len(d), opportunities=d.groupby("side").opp.nunique().sum(),
                            stop_median=round(d.stop_pips.median(), 2),
                            **{f"{x}倍以上_1日": per_day(d[k >= x]) for x in (5, 10, 20, 30)}))
    pd.DataFrame(out).to_csv(T.T / "m1_cost_room.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(out).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
