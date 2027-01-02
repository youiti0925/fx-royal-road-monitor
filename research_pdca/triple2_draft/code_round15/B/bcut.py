"""打ち切りの確かめ: 元の1分足の csv を「判断の時より前」で切った写しから、足を作る所からやり直し、
その時までの場面の表が同じかを見る。8場面。 使い方: python bcut.py <0..7> / python bcut.py table。成績は計算しない。"""
import gzip
import io
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import bfind as B
import pandas as pd
import common

PICKS = [("L0", .15), ("L0", .5), ("L0", .9), ("L1", .2), ("L1", .55), ("L1", .85), ("L3", .3), ("L3", .75)]


def main(k):
    name, frac = PICKS[k]
    s = pd.read_csv(B.OUT / f"B_scenes_{name}.csv", encoding="utf-8-sig")
    r = s.iloc[int(frac * len(s))]
    until = pd.Timestamp(r.time)
    F = B.F
    with tempfile.TemporaryDirectory(dir=B.SCRATCH) as tmp:
        tmp = Path(tmp)
        (tmp / "data").mkdir()
        lim = until.strftime("%Y%m%d%H:%M:%S")
        for year in range(2022, 2026):
            src = common.DATA / f"USDJPY_m1_{year}.csv.gz"
            with gzip.open(src, "rt") as f, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
                g.write(f.readline())
                for line in f:
                    t = line[:19]                             # 月/日/年 時:分:秒
                    if t[6:10] + t[0:2] + t[3:5] + t[11:19] < lim:
                        g.write(line)
        common.DATA = F.DATA = tmp / "data"
        common.CACHE = F.CACHE = tmp / "cache"
        P = F.params()
        bars = F.all_bars(P)
        assert bars["M1"].t.max() < until and bars[F.LADDERS[name][1]].end.iloc[-1] == until, "切れていない"
        new = B.scenes(B.run(P, bars, name)[0], "25-75")
    want = s[s.i <= r.i].reset_index(drop=True)
    new = pd.read_csv(io.StringIO(new[want.columns].to_csv(index=False)))
    try:
        pd.testing.assert_frame_equal(new, want, check_dtype=False)
        same = True
    except AssertionError as e:
        same = False
        print(str(e)[:500])
    line = dict(pick=k, ladder=name, scene=int(r.scene), decision_utc=r.time, side=r.side, rows_until_then=len(want), rebuilt=len(new), same=same)
    print(line)
    pd.DataFrame([line]).to_csv(f"{B.SCRATCH}/r15B_cut_{k}.csv", index=False)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        t = pd.concat([pd.read_csv(f"{B.SCRATCH}/r15B_cut_{k}.csv") for k in range(8)])
        t.to_csv(B.OUT / "B_cut.csv", index=False)
        print(t.to_string(index=False))
    else:
        main(int(sys.argv[1]))
