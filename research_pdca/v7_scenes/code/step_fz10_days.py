"""実験。観測専用 / READY通知不可 / 売買未使用。手順FZ10: 日ごとの表(tables/days/)に無い日を、足のある日・無い日に分けて数える。
足があるのに表が無い日が 1 日でもあれば止まる(終了コード 1)。勝ち負けは読まない。時刻の列だけを読む。
python3 -B code/step_fz10_days.py [日ごとの表の置き場 ...](既定は tables/days。2 つ以上は合わせて数える)"""
import glob
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; DATA = HERE.parents[1] / "data/ohlc/fxcm_m1"
FROM, TO = "2022-02-11", "2024-01-31"          # 日本の日付


def bar_days():
    """1 分足がある日本の日付(足の始まりの時刻 + 9 時間)。-> {日: 本数}"""
    files = [DATA / f"USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [DATA.parent / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
    t = pd.concat([pd.read_csv(f, usecols=["DateTime"], encoding="utf-8-sig").DateTime for f in files])
    t = pd.to_datetime(t, format="%m/%d/%Y %H:%M:%S.%f") + pd.Timedelta(hours=9)
    d = t.dt.strftime("%Y-%m-%d")
    return d[(d >= FROM) & (d <= TO)].value_counts().to_dict()


def main(folders):
    have = {}
    for kind in ("lines", "cand"):
        have[kind] = {Path(p).name[:10] for f in folders for p in glob.glob(str(Path(f) / f"*_{kind}.csv"))}
    n = bar_days()
    every = [str(x)[:10] for x in pd.date_range(FROM, TO)]
    gone = [d for d in every if d not in have["lines"] or d not in have["cand"]]
    with_bars = [d for d in gone if n.get(d, 0) > 0]
    print(f"{FROM}〜{TO} {len(every)} 日 / 表が無い {len(gone)} 日 = 足が無い {len(gone) - len(with_bars)} 日 + 足があるのに無い {len(with_bars)} 日")
    print("足が無い:", " ".join(d for d in gone if not n.get(d, 0)) or "なし")
    if with_bars:
        print("止まる。足があるのに表が無い:", " ".join(f"{d}({n[d]}本)" for d in with_bars))
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:] or [HERE / "tables/days"])
