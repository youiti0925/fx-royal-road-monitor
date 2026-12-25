"""打ち切りの確かめ: 元の1分足のファイルを判断の時より前で切り、足から作り直して同じ行になるか。python check18.py 0..7 / table"""
import gzip
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import legwave as W
import run18 as R
import common

import pandas as pd

F = W.F
PICKS = [("S1", .1), ("S1", .5), ("S1", .9), ("S2", .2), ("S2", .8), ("S3", .15), ("S3", .5), ("S3", .85)]


def cut(k):
    name, frac = PICKS[k]
    f = W.firsts(W.chosen(R.load(name)[0]))
    r = f.iloc[int(frac * len(f))]
    until = pd.Timestamp(r.time)
    lim = until.strftime("%Y%m%d%H:%M:%S")
    with tempfile.TemporaryDirectory(dir=W.SCRATCH) as tmp:
        tmp = Path(tmp)
        (tmp / "data").mkdir()
        for year in range(2022, 2026):
            src = common.DATA / f"USDJPY_m1_{year}.csv.gz"
            with gzip.open(src, "rt") as a, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
                g.write(a.readline())
                for line in a:
                    t = line[:19]
                    if t[6:10] + t[0:2] + t[3:5] + t[11:19] < lim:
                        g.write(line)
        common.DATA = F.DATA = tmp / "data"
        common.CACHE = F.CACHE = tmp / "cache"
        P = F.params()
        bars = F.all_bars(P)
        tf = W.LADDERS[name][1]
        assert bars["M1"].t.max() < until and bars[tf].end.iloc[-1] == until, "切れていない"
        new = W.chosen(W.run(P, bars, name, 5)[0])
        rr = new[(new.time == r.time) & (new.side == r.side) & (new.kind == r.kind)]
        assert len(rr) == 1, (name, r.time, len(rr))
        # scene(通し番号)は後の場面の数に依らないはず。値は全部比べる
        diff = [c for c in r.index if not (rr.iloc[0][c] == r[c] or abs(float(rr.iloc[0][c]) - float(r[c])) < 1e-9)]
        out = dict(k=k, ladder=name, time_utc=r.time, side=r.side, kind=r.kind, last_minute_after_cut=str(bars["M1"].t.max()),
                   columns_compared=len(r.index), same=not diff, differs=";".join(diff))
    pd.DataFrame([out]).to_csv(Path(W.SCRATCH) / f"cut18_{k}.csv", index=False)
    print(out)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        t = pd.concat([pd.read_csv(Path(W.SCRATCH) / f"cut18_{k}.csv") for k in range(len(PICKS))])
        t.to_csv(W.OUT / "check_cut.csv", index=False, encoding="utf-8-sig")
        print(int(t.same.sum()), "/", len(t))
    else:
        cut(int(sys.argv[1]))
