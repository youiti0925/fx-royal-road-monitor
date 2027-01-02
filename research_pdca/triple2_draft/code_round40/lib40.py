"""round40 の土台。big_wave/code を読むだけで使う(書き換えない)。
データは data/ohlc/fxcm_m1 の 2022-01-01 から 2025-07-01 の前まで。読んですぐ期間で切る。
主はドル円。ほかの通貨は回数だけ「所有者に確認中(ほかの通貨を見てよいか)」。成績と、判断より後の値動きは計算しない。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[2]
OUT = ROOT / "round40"
SCR = Path(os.environ.get("R40_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r40"))
sys.path.insert(0, str(REPO / "research_pdca/big_wave/code"))

import numpy as np
import pandas as pd

import common
import finder as F
import lines as L
import record as Rc
import rules as Q

PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
ASK_LABEL = "所有者に確認中(ほかの通貨を見てよいか)"
SCALE = {"USDJPY": 1.0, "EURJPY": 1.0}                    # ほかは100倍して円の通貨と同じ桁にする(1.10 → 110.0)
EVENTS = {"USDJPY": Rc.USD_JPY, "EURJPY": ("ECB", "BOJ"), "EURUSD": ("FOMC", "CPI", "PCE", "NFP", "GDP", "ECB"),
          "GBPUSD": ("FOMC", "CPI", "PCE", "NFP", "GDP", "BOE"), "AUDUSD": ("FOMC", "CPI", "PCE", "NFP", "GDP")}
FIRST, LAST = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
BAND = (Rc.BAND_LO, Rc.BAND_HI)
WEEKS = pd.period_range("2022-01-03", "2025-06-30", freq="W-SUN")[:-1]      # 月曜〜日曜の週(最後の1日だけの週は入れない)


def raw(pair, year, start, end):
    use = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskClose"]
    df = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/{pair}_m1_{year}.csv.gz", usecols=use)[use]
    df.columns = ["t", "o", "h", "l", "c", "ask"]
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
    df = df[(df.t >= max(pd.Timestamp(start), FIRST)) & (df.t < min(pd.Timestamp(end), LAST))].sort_values("t").reset_index(drop=True)
    k = SCALE.get(pair, 100.0)
    if k != 1.0:
        df[["o", "h", "l", "c", "ask"]] *= k
    return df


def use_pair(pair):
    common.read_m1 = lambda year, P: raw(pair, year, P.start, P.end)[["t", "o", "h", "l", "c"]]
    common.cache_dir = lambda: SCR / f"cache_{pair}"
    Rc.USD_JPY = EVENTS[pair]
    Rc.BAND_LO, Rc.BAND_HI = BAND if pair == "USDJPY" else (np.inf, np.inf)   # 158〜162円はドル円だけ(ほかは資料に数字が無い)


def spread_at(pair, times, end=LAST):
    """判断の直前の1分足の 売値−買値(銭。ほかの通貨は pips)。"""
    df = pd.concat([raw(pair, y, FIRST, end) for y in range(2022, pd.Timestamp(end).year + 1)])
    t = df.t.values
    i = np.searchsorted(t, pd.to_datetime(pd.Series(list(times))).values) - 1
    return ((df.ask.values[i] - df.c.values[i]) * 100).round(2)


def base(pair, end=None):
    """足・向き・台帳。候補の行は gen40 が作る。"""
    use_pair(pair)
    P = F.Params(end)
    bars = F.load_bars(P)
    assert bars["M1"].t.min() >= FIRST and bars["M1"].t.max() < min(LAST, pd.Timestamp(P.end))
    ctx = F.context(P, bars)
    return P, bars, ctx
