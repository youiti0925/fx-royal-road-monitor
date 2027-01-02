"""20件を引く。round44 の entries_main.csv だけ読む(値動きは読まない)。  python pick45.py"""
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261226
LAD = ["1h->5m", "1h->1m", "30m->5m", "15m->5m", "15m->1m", "5m->1m", "1h->15m"]      # tab44.py の LADDERS の順
FIVE = ["1h->5m", "30m->5m", "15m->5m", "15m->1m", "5m->1m"]


def spaced_rows(d, hours, key="side"):                                               # tab44.py の写し
    keep = []
    for _, g in d.groupby(key):
        g = g.sort_values("time")
        last = None
        for i, t in zip(g.index, pd.to_datetime(g.time)):
            if last is None or t - last > pd.Timedelta(hours=hours):
                keep.append(i)
                last = t
    return d.loc[keep].sort_values("time")


def pool():
    d = pd.read_csv(ROOT / "round44/entries_main.csv", encoding="utf-8-sig")
    d = d[d.currency == "USDJPY"].copy()
    d = pd.concat([d[d.ladder == n] for n in LAD], ignore_index=True)                 # tab44 の連結の順に戻す
    d["time"] = d.decision_utc
    return spaced_rows(d, 1)


def pick():
    p = pool()
    assert len(p) == 333, len(p)
    rng = random.Random(SEED)
    got = []
    for n in FIVE:
        g = p[p.ladder == n].sort_values(["decision_utc", "side"]).reset_index(drop=True)
        got += [g.iloc[i] for i in sorted(rng.sample(range(len(g)), 4))]
    rng.shuffle(got)
    out = pd.DataFrame(got).drop(columns="time").reset_index(drop=True)
    out.insert(0, "no", range(1, 21))
    return p, out


if __name__ == "__main__":
    p, out = pick()
    out.to_csv(ROOT / "round45/picks.csv", index=False, encoding="utf-8-sig")
    print(len(p), p.ladder.value_counts().to_dict())
    print(out[["no", "ladder", "side", "etype", "form", "decision_utc", "stop_pips", "target_pips"]].to_string(index=False))
