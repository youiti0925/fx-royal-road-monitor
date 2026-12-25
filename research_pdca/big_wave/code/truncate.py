"""切って作り直す確かめ: 1分足を判断の時で切り、最初から作り直して、入る行と記録が同じかを比べる(6回分)。
使い方: python truncate.py"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import common
import finder as F
import run16 as R
import record as Rc

FULL_PARAMS = F.params
PICK = (0, 2, 5, 7, 10, 13)          # 14回の中から間を空けて6回
ROW = ["scene", "time", "side", "kind", "i", "entry", "stop", "stop3", "g1", "neck", "low", "retrace", "rr1"]


def build(end):
    """end より前の1分足だけで全部作り直す(空のキャッシュ)。"""
    cache = Path(tempfile.mkdtemp(prefix="big_wave_cut_"))
    common.CACHE = F.CACHE = cache

    def params():
        P = FULL_PARAMS()
        if end:
            P.end = end
        return P

    F.params = params
    with contextlib.redirect_stdout(io.StringIO()):
        return Rc.load()


def dump(x):
    return json.dumps(x, sort_keys=True, default=lambda v: v.item() if hasattr(v, "item") else str(v))


def main():
    book, _, full = build(None)
    full_rec = [(r, dump(Rc.one(book, r))) for r in full.itertuples()]
    bad = 0
    for k in PICK:
        r, want = full_rec[k]
        cut_book, _, cut = build(r.time)
        assert cut_book.bars["M15"].end.max() <= np.datetime64(pd.Timestamp(r.time))
        got = [c for c in cut.itertuples() if (c.side, c.kind, c.i) == (r.side, r.kind, r.i)]
        same_row = bool(got) and all(getattr(got[0], n) == getattr(r, n) for n in ROW if n != "scene")
        same_rec = bool(got) and dump(Rc.one(cut_book, got[0])) == want
        bad += not (same_row and same_rec)
        print(f"場面{r.scene} {r.kind} {r.time}: 切った後の行 同じ={same_row} 記録 同じ={same_rec} 記録の字数={len(want)}")
    print("違い", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
