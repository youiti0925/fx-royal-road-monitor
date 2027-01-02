"""切って作り直す確かめ: 1分足を判断の時で切り、空のキャッシュで最初から作り直して、
入りの行と記録が同じか、そこまでの入りの一覧が同じかを比べる(版1の全部の入りから同じ間隔で8回)。成績は見ない。
使い方: python truncate.py [番号 ...]   (番号を省くと同じ間隔の8回)"""
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True
os.environ["TRIPLE2_CACHE"] = tempfile.mkdtemp(prefix="big_wave_cut_")

import numpy as np
import pandas as pd

import rules as Q

PICK = 8                                    # 番号を指定しない時に、入りの全体から同じ間隔で取る数


def dump(x):
    return json.dumps(x, sort_keys=True, default=lambda v: v.item() if hasattr(v, "item") else str(v))


def row(r):
    return {k: getattr(r, k) for k in ("side", "time", "kind", "i", "entry", "stop", "g1", "end_i", "wave_start", "neck", "low", "retrace", "rr", "near_high", "near_low", "fig_wave_end", "entry_retrace", "retrace_lastleg", "pattern_retrace", "flip_retrace")}


def main():
    judge = Q.load()
    full = {s: judge.choose(s) for s in (False, True)}
    rows = list(full[False].itertuples())
    picks = [int(a) for a in sys.argv[1:]] or sorted({1 + round(k * (len(rows) - 1) / (PICK - 1)) for k in range(PICK)})
    want = {n: (dump(row(rows[n - 1])), dump(judge.record(rows[n - 1]))) for n in picks}
    bad = 0
    for n in picks:
        r = rows[n - 1]
        cut = Q.load(end=r.time)
        assert cut.book.bars["M1"].t.max() < pd.Timestamp(r.time)
        assert cut.book.bars["E"].end.max() <= np.datetime64(pd.Timestamp(r.time))
        same = {}
        for s in (False, True):
            d = cut.choose(s)
            until = full[s][full[s].i <= r.i]
            same[s] = [dump(row(x)) for x in d.itertuples()] == [dump(row(x)) for x in until.itertuples()]
        got = [c for c in cut.choose(False).itertuples() if (c.side, c.time) == (r.side, r.time)]
        same_row = bool(got) and dump(row(got[0])) == want[n][0]
        same_rec = bool(got) and dump(cut.record(got[0])) == want[n][1]
        bad += not (same_row and same_rec and all(same.values()))
        print(f"{n}番 {r.kind} {r.time}: 行 {same_row} 記録 {same_rec} それまでの一覧 版1 {same[False]} 版2 {same[True]}", flush=True)
    print("違い", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
