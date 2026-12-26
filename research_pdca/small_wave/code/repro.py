"""round46/pool_after.csv(328件)が、1分足から作った物と同じかを比べる(ファイルを読むだけ。前の回のコードは import しない)。
    python run.py && python repro.py
2つ比べる: (1) 前の回の並べ方(同じ時刻の順が決まっていない quicksort)を真似る → 全部の列が同じになるはず。
(2) この調査の並べ方(A83 の順で決まる)→ 変わる行を出す。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd

import values as V

OLD = HERE.parents[1] / "triple2_draft/round46/pool_after.csv"
KEY = ["ladder", "side", "etype", "form", "time", "entry", "stop"]


def old_pool(d):
    """前の回の一覧の作り方(写し)。sort_values の既定(quicksort)は、同じ時刻の行の順を決めない。"""
    hours = pd.Timedelta(hours=V.num("A82"))
    keep = []
    for _, g in d.groupby("side"):
        g = g.sort_values("time")
        last = None
        for i, t in zip(g.index, pd.to_datetime(g.time)):
            if last is None or t - last > hours:
                keep.append(i)
                last = t
    return d.loc[keep].sort_values("time")


def compare(label, a, b):
    m = a.merge(b, how="outer", on=KEY, indicator=True)
    same_time = set(zip(a.side, a.time)) == set(zip(b.side, b.time))
    print(f"{label}: 前 {len(a)} 今 {len(b)} 全部の列が同じ {int((m._merge == 'both').sum())} / (向き,時刻)の集まりが同じ {same_time}")
    return m[m._merge != "both"]


def main():
    a = pd.read_csv(OLD, encoding="utf-8-sig")[KEY]
    per = pd.read_csv(HERE.parent / "data/entries_by_ladder.csv", encoding="utf-8-sig")
    new = pd.read_csv(HERE.parent / "data/pool.csv", encoding="utf-8-sig")
    compare("(1) 前の並べ方", a, old_pool(per)[KEY])
    diff = compare("(2) 決まった順", a, new[KEY])
    changed = diff[diff._merge == "right_only"]
    print("組が入れ替わった回数", len(changed), "組ごとの一覧の数(前→今)",
          {n: (int((a.ladder == n).sum()), int((new.ladder == n).sum())) for n in V.words("A83")})
    x = a.merge(new[KEY], on=["side", "time"], suffixes=("_old", "_new"))
    x = x[x.ladder_old != x.ladder_new]
    t = per.set_index(["ladder", "side", "time"]).wave_end
    goal = lambda lad: [float(t.loc[(n, s, w)]) for n, s, w in zip(x[lad], x.side, x.time)]
    print("入れ替わった中で、入る値段が違う", int((x.entry_old != x.entry_new).sum()), "損切りが違う", int((x.stop_old != x.stop_new).sum()),
          "利確が違う", sum(abs(a - b) > 1e-9 for a, b in zip(goal("ladder_old"), goal("ladder_new"))))


if __name__ == "__main__":
    main()
