"""12回目の点検(作った人とは別)。勝ち負けは計算しない。判断の足より後の値は使わない。

元の1分足の csv を「判断の時より前」で切った写しを一時フォルダに作り、DATA をそこへ向けて、
足を作る所から全部やり直す。できた行が、作った人の表(round12/scenes_<段>.csv)の同じ時までの行と同じかを見る。
作った人の確かめ(run.py cut)は read_csv を差し替える。こちらはファイルそのものを切る。場面も別の物を選ぶ。

使い方: python check_cut.py L0 0     (段, 0〜3)
        python check_cut.py table    -> round12/check_cut.csv
"""
import gzip
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "round12"
TMP = "/tmp/claude-0/s/297670254253/scratchpad"
FRACS = (0.20, 0.45, 0.70, 0.95)
COLS = ["side", "kind", "i", "time", "retrace", "wave_start", "wave_end", "low", "neck", "entry", "stop", "g1", "rr1",
        "stop_pips", "end_i", "low_i", "neck_i", "brk_i", "window", "scene"]


def pick(name, k):
    """時刻順の決まった位置。そこから後ろで最初の「戻ってから」(①が効く所)。15分足の組の2番目は窓を広げた入り(②が効く所)。"""
    s = pd.read_csv(OUT / f"scenes_{name}.csv", encoding="utf-8-sig")
    start = int(FRACS[k] * len(s))
    if name == "L3" and k == 1:
        c = s[(s.index >= start) & (s.window > 250)]
    else:
        c = s[(s.index >= start) & (s.kind == "B")]
    return s, (c.iloc[0] if len(c) else s.iloc[start])


def main(name, k):
    s, r = pick(name, k)
    until = pd.Timestamp(r.time)
    with tempfile.TemporaryDirectory(dir=TMP) as tmp:
        tmp = Path(tmp)
        (tmp / "data").mkdir()
        import run as R0         # noqa: 12回目の run を先に読む
        import common
        kept = 0
        for src in sorted(common.DATA.glob("USDJPY_m1_*.csv.gz")):
            year = int(src.name.split("_")[2][:4])
            if not 2022 <= year <= 2025:
                continue
            with gzip.open(src, "rt") as f, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
                g.write(f.readline())
                for line in f:
                    t = line[:19]                     # 月/日/年 時:分:秒
                    stamp = t[6:10] + t[0:2] + t[3:5] + t[11:19]
                    if stamp < until.strftime("%Y%m%d%H:%M:%S"):
                        g.write(line)
                        kept += 1
        common.DATA = tmp / "data"
        common.CACHE = tmp / "cache"
        import run as R          # 先に読む(finder が code_round7 を道の先頭に足すため)
        import finder as F
        F.DATA, F.CACHE = common.DATA, common.CACHE
        P = F.params()
        bars = F.all_bars(P)
        tf = F.LADDERS[name][1]
        assert bars["M1"].t.max() < until, "切れていない"
        assert bars[tf].end.iloc[-1] == until
        R.switch("all")
        ctx = F.context(P, bars, name)
        ev = F.run(P, ctx, tf, 5)[0]
        d = R.chosen(ctx, tf, ev, True)
    want = s[s.i <= r.i].reset_index(drop=True)
    same = len(want) == len(d)
    if same:
        for c in COLS:
            x, y = want[c], d[c]
            ok = ((x - y).abs() < 1e-9).all() if pd.api.types.is_numeric_dtype(x) else (x.astype(str) == y.astype(str)).all()
            same &= bool(ok)
    line = dict(ladder=name, pick=k, decision_utc=r.time, side=r.side, kind=r.kind, window=int(r.window), m1_rows_kept=kept,
                last_m1_utc=str(bars["M1"].t.max()), entries_until_then=len(want), rebuilt_entries=len(d), same=bool(same))
    print(line, flush=True)
    pd.DataFrame([line]).to_csv(Path(TMP) / f"check_cut_{name}_{k}.csv", index=False)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent / "code_round7"))
    sys.path.insert(0, str(HERE))
    if sys.argv[1] == "table":
        t = pd.concat([pd.read_csv(p) for p in sorted(Path(TMP).glob("check_cut_L*_*.csv"))])
        t.to_csv(OUT / "check_cut.csv", index=False)
        print(t.to_string(index=False))
    else:
        main(sys.argv[1], int(sys.argv[2]))
