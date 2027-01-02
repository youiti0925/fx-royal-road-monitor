"""決まりを変えなければ、前の版(round46/pool_after.csv、328件)と同じ物が出るかを比べる(ファイルを読むだけ。前の回のコードは import しない)。
    SW_OVERRIDE='{"A92":"auto","A40":"FOMC,CPI,PCE,NFP,GDP,BOJ","A122":"off","A123":"off","A128":"off","A129":"close","A130":"off","A131":"off","A133":"off"}' python run.py --out <フォルダ> && python repro.py <フォルダ>
A92(ため)と A40(指標の表)を前の値に戻し、一覧の作り方も前の版(抜けと戻りを混ぜて1時間あけ)を真似ると、同じになるはず。"""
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
    per = pd.read_csv(Path(sys.argv[1]) / "entries_by_ladder.csv", encoding="utf-8-sig")
    print(compare("前の一覧と", a, old_pool(per[per.target == "far"].reset_index(drop=True))[KEY]).to_string())


if __name__ == "__main__":
    main()
