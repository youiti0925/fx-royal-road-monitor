"""打ち切り試験: 1分足を判断の時で切って最初から作り直し、その入りの行と、そこまでの入りの一覧が同じかを比べる。
主の足の組の入りから、種 20261227 で6件(①と②を3件ずつ)。成績は見ない。"""
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import zoom as Z

SEED, N = 20261227, 6
# 足の番号は切っても変わらない(始まりが同じ)ので、全部の列を比べる


def main():
    full = Z.find(Z.Market(), Z.MAIN)
    rng = random.Random(SEED)
    picks = sorted(rng.sample(list(full.index[full.etype == 1]), N // 2) + rng.sample(list(full.index[full.etype == 2]), N // 2))
    rows = []
    for i in picks:
        r = full.loc[i]
        mk = Z.Market(cut=r.time)
        assert mk.m1.t.max() < pd.Timestamp(r.time)
        d = Z.find(mk, Z.MAIN)
        want = full[full.time <= r.time].reset_index(drop=True)
        got = d.reindex(columns=want.columns).reset_index(drop=True)
        same_list = len(want) == len(got) and all(
            (np.allclose(want[c].astype(float), got[c].astype(float), equal_nan=True) if want[c].dtype.kind == "f"
             else (want[c].fillna(-1).astype(str).str.replace(r"\.0$", "", regex=True)
                   == got[c].fillna(-1).astype(str).str.replace(r"\.0$", "", regex=True)).all()) for c in want.columns)
        has = bool(((d.ladder == r.ladder) & (d.time == r.time) & (d.side == r.side) & (d.etype == r.etype)).any())
        rows.append(dict(ladder=r.ladder, side=r.side, etype=r.etype, pattern=r.pattern, time=r.time, row_present=has,
                         list_up_to_time_same=bool(same_list), n_full=len(want), n_cut=len(got)))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(Z.ZOOM / "tables/truncation.csv", index=False)


if __name__ == "__main__":
    main()
