"""15回目の点検(作った人とは別)。勝ち負けは計算しない。判断の足より後の値は使わない。

元の1分足の csv を「判断の時より前」で切った写しを一時フォルダに作り、足を作る所から全部やり直す。
できた場面の表が、作った人の表の同じ時までの行と同じかを見る。作った人が確かめた時刻は選ばない。

使い方: python check_cut15.py B 0..7 / python check_cut15.py A 0..3 / python check_cut15.py table
"""
import gzip
import io
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "round15"
TMP = "/tmp/claude-0/s/297670254253/scratchpad"
# 案B: (段, 版, 時刻順の位置)
PICKS_B = [("L0", "25-75", .02), ("L0", "38-62", .4), ("L0", "first", .75), ("L1", "25-75", .05), ("L1", "first", .4),
           ("L1", "38-62", .97), ("L3", "25-75", .08), ("L3", "25-75", .55)]
# 案A: (段, 版, 時刻順の位置)。版は A_scenes_<段>.csv(全部)と _R2(戻りを待つだけ)
PICKS_A = [("L0", "all", .35), ("L1", "R2", .6), ("L1", "all", .95), ("L3", "all", .45)]


def cut_files(common, until, tmp):
    (tmp / "data").mkdir()
    lim = until.strftime("%Y%m%d%H:%M:%S")
    kept = 0
    for year in range(2022, 2026):
        src = common.DATA / f"USDJPY_m1_{year}.csv.gz"
        with gzip.open(src, "rt") as f, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
            g.write(f.readline())
            for line in f:
                t = line[:19]                     # 月/日/年 時:分:秒
                if t[6:10] + t[0:2] + t[3:5] + t[11:19] < lim:
                    g.write(line)
                    kept += 1
    return kept


def compare(new, want):
    new = pd.read_csv(io.StringIO(new[want.columns].to_csv(index=False)))
    try:
        pd.testing.assert_frame_equal(new, want, check_dtype=False)
        return True
    except AssertionError as e:
        print(str(e)[:400])
        return False


def main(which, k):
    name, v, frac = (PICKS_B if which == "B" else PICKS_A)[k]
    if which == "B":
        sys.path.insert(0, str(HERE / "B"))
        import bfind as B
        import common
        F = B.F
        s = pd.read_csv(OUT / (f"B_scenes_{name}.csv" if v == "25-75" else f"B_scenes_{name}_{v}.csv"), encoding="utf-8-sig")
        done = set(pd.read_csv(OUT / "B_cut.csv").decision_utc)
    else:
        sys.path.insert(0, str(HERE.parent / "code_round7"))
        sys.path.insert(0, str(HERE / "A"))
        import common
        import run as R
        F = R.F
        s = pd.read_csv(OUT / (f"A_scenes_{name}.csv" if v == "all" else f"A_scenes_{name}_{v}.csv"), encoding="utf-8-sig")
        done = set(pd.read_csv(OUT / "A_cut.csv").time)
    c = s[(s.index >= int(frac * len(s))) & ~s.time.isin(done)]
    r = c.iloc[0]
    until = pd.Timestamp(r.time)
    with tempfile.TemporaryDirectory(dir=TMP) as tmp:
        tmp = Path(tmp)
        kept = cut_files(common, until, tmp)
        common.DATA = F.DATA = tmp / "data"
        common.CACHE = F.CACHE = tmp / "cache"
        P = F.params()
        bars = F.all_bars(P)
        tf = F.LADDERS[name][1]
        assert bars["M1"].t.max() < until and bars[tf].end.iloc[-1] == until, "切れていない"
        if which == "B":
            new = B.scenes(B.run(P, bars, name)[0], v)
        else:
            key, h3, _ = R.VARIANTS[v]
            R.switch(key)
            new = R.chosen(F.run(P, F.context(P, bars, name), tf, 5)[0], h3).assign(ladder=name)
    want = s[s.i <= r.i].reset_index(drop=True)
    line = dict(method=which, ladder=name, version=v, decision_utc=r.time, side=r.side, m1_rows_kept=kept,
                last_m1_utc=str(bars["M1"].t.max()), rows_until_then=len(want), rebuilt=len(new), same=bool(compare(new, want)))
    print(line, flush=True)
    pd.DataFrame([line]).to_csv(Path(TMP) / f"r15_check_cut_{which}_{k}.csv", index=False)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        t = pd.concat([pd.read_csv(p) for p in sorted(Path(TMP).glob("r15_check_cut_[AB]_*.csv"))])
        t.to_csv(OUT / "check_cut.csv", index=False)
        print(t.to_string(index=False))
    else:
        main(sys.argv[1], int(sys.argv[2]))
