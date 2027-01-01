"""実験。観測専用 / READY通知不可 / 売買未使用。手順HN: 1分足(5組)を読み、2024-02-01 以後はすぐ捨てて、scratchpad に npz で置く。勝ち負けは読まない。
python3 -B step_hn_load.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/hn")
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
END = pd.Timestamp("2024-02-01")
COLS = ["BidOpen", "BidHigh", "BidLow", "BidClose", "AskClose"]


def load(pair):
    parts = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/{pair}_m1_{y}.csv.gz", usecols=["DateTime"] + COLS, chunksize=20000):
            t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
            keep = (t < END).values
            x = ch.loc[keep, COLS].copy(); x["t"] = t[keep].values; parts.append(x)
            if not keep.all(): break      # 時刻順。期限より後は読み進めない
    x = pd.concat(parts).sort_values("t").drop_duplicates("t")
    assert x.t.max() < END
    m = (x.t.values.astype("datetime64[m]")).astype(np.int64)
    np.savez(WORK / f"{pair}.npz", t=m, o=x.BidOpen.values, h=x.BidHigh.values, l=x.BidLow.values, c=x.BidClose.values, a=x.AskClose.values)
    d = pd.Series(x.t.dt.date).value_counts().sort_index()
    big = d[d >= 600]
    print(pair, len(x), x.t.min(), x.t.max(), "600本以上の日", len(big), "2022-02-11より前の日", int(sum(k < pd.Timestamp("2022-02-11").date() for k in big.index)))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    for p in sys.argv[1:] or PAIRS: load(p)
