"""14回目の点検(作った人とは別)。勝ち負けは計算しない。判断の足より後の値は使わない。

元の1分足の csv を「判断の時より前」で切った写しを一時フォルダに作り、DATA をそこへ向けて、
足を作る所から全部やり直す。できた行が、作った人の表(round14/scenes_<段>_<版>.csv)の同じ時までの行と同じかを見る。
作った人の確かめ(run.py cut)は read_csv を差し替え、全部入りの版だけ。こちらはファイルそのものを切り、別の版・別の場面を選ぶ。

使い方: python check_cut.py L0 0     (段, 0〜3)
        python check_cut.py table    -> round14/check_cut.csv
"""
import gzip
import io
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "round14"
TMP = "/tmp/claude-0/s/297670254253/scratchpad"
# (表の版, 時刻順の位置, 選ぶ種類)
PICKS = {0: ("H1", 0.15, "double"), 1: ("noH1", 0.40, "hs"), 2: ("H1", 0.65, "B"), 3: ("H4", 0.85, "any")}


def pick(name, k):
    v, frac, want = PICKS[k]
    if name == "L3" and k == 3:
        v = "all"
    s = pd.read_csv(OUT / (f"scenes_{name}.csv" if v == "all" else f"scenes_{name}_{v}.csv"), encoding="utf-8-sig")
    done = set(pd.read_csv(OUT / "cut.csv").time)             # 作った人が確かめた時刻は選ばない
    start = int(frac * len(s))
    m = (s.kind == "B") if want == "B" else ((s.form == want) & (s.kind == "A")) if want != "any" else (s.kind != "")
    c = s[(s.index >= start) & m & ~s.time.isin(done)]
    return v, s, (c.iloc[0] if len(c) else s.iloc[start])


def main(name, k):
    v, s, r = pick(name, k)
    until = pd.Timestamp(r.time)
    with tempfile.TemporaryDirectory(dir=TMP) as tmp:
        tmp = Path(tmp)
        (tmp / "data").mkdir()
        import common
        kept = 0
        lim = until.strftime("%Y%m%d%H:%M:%S")
        for src in sorted(common.DATA.glob("USDJPY_m1_*.csv.gz")):
            year = int(src.name.split("_")[2][:4])
            if not 2022 <= year <= 2025:
                continue
            with gzip.open(src, "rt") as f, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
                g.write(f.readline())
                for line in f:
                    t = line[:19]                     # 月/日/年 時:分:秒
                    if t[6:10] + t[0:2] + t[3:5] + t[11:19] < lim:
                        g.write(line)
                        kept += 1
        common.DATA = tmp / "data"
        common.CACHE = tmp / "cache"
        import run as R
        F = R.F
        F.DATA, F.CACHE = common.DATA, common.CACHE
        P = F.params()
        bars = F.all_bars(P)
        tf = F.LADDERS[name][1]
        assert bars["M1"].t.max() < until, "切れていない"
        assert bars[tf].end.iloc[-1] == until
        key, h3, _ = R.VARIANTS[v]
        R.switch(key)
        ev = F.run(P, F.context(P, bars, name), tf, 5)[0]
        d = R.chosen(ev, h3)
    want = s[s.i <= r.i].reset_index(drop=True)
    new = pd.read_csv(io.StringIO(d.assign(ladder=name)[want.columns].to_csv(index=False)))
    try:
        pd.testing.assert_frame_equal(new, want, check_dtype=False)
        same = True
    except AssertionError as e:
        same = False
        print(str(e)[:400])
    line = dict(ladder=name, pick=k, version=v, decision_utc=r.time, side=r.side, kind=r.kind, form=r.form, m1_rows_kept=kept,
                last_m1_utc=str(bars["M1"].t.max()), entries_until_then=len(want), rebuilt_entries=len(d), same=bool(same))
    print(line, flush=True)
    pd.DataFrame([line]).to_csv(Path(TMP) / f"r14_check_cut_{name}_{k}.csv", index=False)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent / "code_round7"))
    sys.path.insert(0, str(HERE))
    if sys.argv[1] == "table":
        t = pd.concat([pd.read_csv(p) for p in sorted(Path(TMP).glob("r14_check_cut_L*_*.csv"))])
        t.to_csv(OUT / "check_cut.csv", index=False)
        print(t.to_string(index=False))
    else:
        main(sys.argv[1], int(sys.argv[2]))
