"""round11 点検: 1分足を判断の足の終わりで切り、足を作る所から全部やり直して、同じ行になるかを見る。
code_round10 の finder.py / run.py を、そのまま呼ぶ(中は変えない)。違うのは「元の1分足を切る」ことだけ。
round10 の run.py cut は、作った後の足を切っていた。こちらは元の csv を読む所で切る。
勝ち負け・判断の足より後の値動きは計算しない。
使い方: python cut_m1.py full            -> 全期間の足と行を作る(自分用のキャッシュ)
        python cut_m1.py cut L3 0 1 2    -> L3 の 10 個のうち 0,1,2 番目を確かめる
"""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/r11")
os.environ["TRIPLE2_CACHE"] = str(SCRATCH / "full_cache")       # round10 のキャッシュは使わない
sys.path.insert(0, str(HERE.parent / "code_round10"))

import pandas as pd

import finder as F  # finder が code_round7 を道に足す
import common
import importlib.util
_spec = importlib.util.spec_from_file_location("run10", HERE.parent / "code_round10/run.py")   # code_round7 にも run.py がある
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

assert "code_round10" in F.__file__ and "code_round7" in common.__file__      # 同じフォルダの別の finder.py を読まない
OUT = HERE.parent / "round11"
N = 10


def full():
    P = F.params()
    bars = F.all_bars(P)                      # 元の csv から作り直す
    for name in ("L0", "L1", "L3"):
        t0 = time.time()
        ev = F.run(P, F.context(P, bars, name), F.LADDERS[name][1], 5)[0]
        pd.to_pickle(ev, SCRATCH / f"ev_{name}.pkl")
        base = R.chosen(ev, "Z3")[1]
        pub = pd.read_csv(HERE.parent / f"round10/scenes_{name}.csv", encoding="utf-8-sig")
        cols = ["side", "kind", "i", "time", "entry", "stop", "g1", "neck", "low", "rr1"]
        same = base[cols].reset_index(drop=True).equals(pub[cols].astype(base[cols].dtypes.to_dict()))
        print(name, "rows", len(ev), "entries", len(base), "scenes", len(R.pullbacks(base)),
              "same as round10 csv", same, "sec", round(time.time() - t0, 1), flush=True)


def cut(name, ks):
    P = F.params()
    bars = F.all_bars(P)
    tf = F.LADDERS[name][1]
    ev = pd.read_pickle(SCRATCH / f"ev_{name}.pkl")
    ctx = F.context(P, bars, name)
    base = R.spikes(ctx, tf, R.chosen(ev, "Z3")[1])
    n = len(base)
    picks = [int((k + .5) * n / (N - 1)) for k in range(N - 1)] + [n - 1]
    rows = []
    for k in ks:
        r = base.iloc[picks[k]]
        t0 = time.time()
        tmp = Path(tempfile.mkdtemp(dir=SCRATCH))
        common.CACHE = F.CACHE = tmp                       # 何も残っていない場所
        P2 = F.params()
        P2.end = r.time                                    # csv を読む所で「この時刻より前」だけにする
        b2 = F.all_bars(P2)
        shutil.rmtree(tmp)
        last_m1 = b2["M1"].t.iloc[-1]
        assert last_m1 < pd.Timestamp(r.time) and b2[tf].end.iloc[-1] == pd.Timestamp(r.time)
        assert all(v.t.iloc[-1] < pd.Timestamp(r.time) for v in b2.values())
        ctx2 = F.context(P2, b2, name)
        ev2 = F.run(P2, ctx2, tf, 5)[0]
        want = ev[ev.i <= r.i].reset_index(drop=True)
        same_all = want.equals(ev2)
        x = R.spikes(ctx2, tf, R.chosen(ev2, "Z3")[1])
        y = base[base.i <= r.i].reset_index(drop=True)
        same_scenes = y.equals(x)
        row_same = bool(len(x)) and x.iloc[-1].equals(r)
        rows.append(dict(ladder=name, pick=k, time=r.time, side=r.side, kind=r.kind, last_m1=str(last_m1),
                         rows_full=len(want), rows_cut=len(ev2), all_rows_same=same_all,
                         scene_rows_same=same_scenes, this_row_same=row_same, sec=round(time.time() - t0, 1)))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(SCRATCH / f"cut_{name}_{'_'.join(map(str, ks))}.csv", index=False)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "full":
        full()
    else:
        cut(a[1], [int(x) for x in a[2:]])
