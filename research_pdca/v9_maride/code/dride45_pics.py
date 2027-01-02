"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride44_exits.csv の 128 回(読むのは KEY の列だけ)のうち、dride44_key.csv の 48 回にない残り 80 回を、RandomState(45) で並べ替えて描く。
絵の形は dride44_pics.py と同じ(dride41_pics.draw。入る足まで)。出口・結果の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride45_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride44_pics as prev  # noqa: E402  (scripts/ も sys.path に入る)

base, KEY = prev.base, prev.KEY
base.DOC = prev.ROOT / "docs/research/v9_maride/dride45"


def keys(f):
    return pd.read_csv(base.TAB / f, comment="#", usecols=KEY, parse_dates=["entry_utc"])[KEY]


def select():
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#", usecols=base.COLS, parse_dates=["entry_utc"])
    t = t[t.rr >= 2].sort_values(["entry_utc", "row", "N"])
    a, b = (t[t.rng_rule == r].drop_duplicates(prev.SAME) for r in (40, 60))
    used = set(map(tuple, a[prev.SAME].to_numpy().tolist()))
    rest = b[[tuple(v) not in used for v in b[prev.SAME].to_numpy().tolist()]]
    all_, done = keys("dride44_exits.csv"), keys("dride44_key.csv")
    assert len(rest.merge(all_, on=KEY)) == len(rest) == len(all_) == 128
    p = rest.merge(done, on=KEY, how="left", indicator=True)
    p = p[p._merge == "left_only"].drop(columns="_merge")
    assert len(done) == 48 and len(p) == 80
    p = p.iloc[np.random.RandomState(45).permutation(len(p))].copy()
    p.insert(0, "name", [f"J{i + 1:02d}" for i in range(len(p))])
    return p


def main():
    base.DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        base.draw(q, m1)
    with open(base.TAB / "dride45_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry_utc. The 80 of the 128 entries of "
                 "dride44_exits.csv that are not in dride44_key.csv, shuffled with RandomState(45). "
                 "Join on row,N,rng_rule,side,entry_utc.\n")
        p[["name"] + KEY].to_csv(fh, index=False)
    files = list(base.DOC.glob("J*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
