"""足の配列、読み込み、上位足の作成。上位足は completed_upto を通して読む。"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal

import numpy as np

from fx_monitor.market import clock

TF_SECONDS: dict[str, int] = {
    "M5": 300,
    "M15": 900,
    "H1": 3600,
    "H4": 14400,
    "D1": 86400,
    "W1": 604800,
}
# 上位足 1 本に必要な元の足の最小本数
MIN_SRC: dict[tuple[str, str], int] = {
    ("M5", "M15"): 2,
    ("M5", "H1"): 6,
    ("H1", "H4"): 2,
    ("H1", "D1"): 12,
    ("H1", "W1"): 60,
}


@dataclass(frozen=True)
class BarArray:
    tf: str
    t: np.ndarray  # int64 始値時刻 (上位足はバケツの開始時刻)
    t_close: np.ndarray  # int64 終値時刻 (上位足はバケツの終了時刻)
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    n_src: np.ndarray  # int32 元になった足の本数

    def __len__(self) -> int:
        return int(self.t.shape[0])

    def slice(self, start: int, stop: int) -> "BarArray":
        """[start:stop] のコピー。"""
        return BarArray(
            self.tf,
            *(
                a[start:stop].copy()
                for a in (self.t, self.t_close, self.o, self.h, self.l, self.c, self.n_src)
            ),
        )


def _make(tf: str, t, t_close, o, h, l, c, n_src) -> BarArray:
    return BarArray(
        tf,
        np.asarray(t, dtype=np.int64),
        np.asarray(t_close, dtype=np.int64),
        np.asarray(o, dtype=np.float64),
        np.asarray(h, dtype=np.float64),
        np.asarray(l, dtype=np.float64),
        np.asarray(c, dtype=np.float64),
        np.asarray(n_src, dtype=np.int32),
    )


def _from_rows(tf: str, rows: list[tuple[str, str, str, str, str]]) -> BarArray:
    t = np.array([int(datetime.fromisoformat(r[0]).timestamp()) for r in rows], dtype=np.int64)
    o, h, l, c = ([float(r[k]) for r in rows] for k in (1, 2, 3, 4))
    bars = _make(tf, t, t + TF_SECONDS[tf], o, h, l, c, np.ones(len(rows), dtype=np.int32))
    check_bars(bars)
    return bars


def load_ohlc_csv(path: Path, tf: Literal["M5", "H1"]) -> BarArray:
    with open(path, newline="", encoding="utf-8") as f:
        rows = [
            (r["t_utc"], r["open"], r["high"], r["low"], r["close"]) for r in csv.DictReader(f)
        ]
    return _from_rows(tf, rows)


def load_legacy_m5_json(path: Path) -> BarArray:
    """experiment_7day.json 用 (キー t,o,h,l,c)。"""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return _from_rows("M5", [(x["t"], x["o"], x["h"], x["l"], x["c"]) for x in data])


def check_bars(bars: BarArray) -> None:
    if len(bars) == 0:
        raise ValueError("足が 0 本です")
    if np.any(np.diff(bars.t) <= 0):
        raise ValueError("時刻が厳密に増加していません (重複か逆順)")
    if bars.tf in ("M5", "M15", "H1") and np.any(bars.t % TF_SECONDS[bars.tf] != 0):
        raise ValueError(f"時刻が {bars.tf} の区切りに合っていません")
    for a in (bars.o, bars.h, bars.l, bars.c):
        if np.isnan(a).any():
            raise ValueError("価格に NaN があります")
    if np.any(bars.l > np.minimum(bars.o, bars.c)) or np.any(
        np.maximum(bars.o, bars.c) > bars.h
    ):
        raise ValueError("OHLC の大小関係が矛盾しています")


@lru_cache(maxsize=None)
def _calendar_bounds(t_utc: int, tf: str) -> tuple[int, int]:
    fn = {"H4": clock.h4_bucket, "D1": clock.d1_bucket, "W1": clock.w1_bucket}[tf]
    return fn(t_utc)


def bucket_bounds(t_utc: int, tf: str) -> tuple[int, int]:
    if tf in ("M15", "H1"):
        sec = TF_SECONDS[tf]
        start = int(t_utc) - int(t_utc) % sec
        return start, start + sec
    return _calendar_bounds(int(t_utc), tf)


def resample(bars: BarArray, tf_to: str) -> BarArray:
    key = (bars.tf, tf_to)
    if key not in MIN_SRC:
        raise ValueError(f"この組の上位足は作れません: {key}")
    n = len(bars)
    if n == 0:
        return _make(tf_to, [], [], [], [], [], [], [])
    bounds = [bucket_bounds(x, tf_to) for x in bars.t.tolist()]
    starts = np.array([b[0] for b in bounds], dtype=np.int64)
    ends = np.array([b[1] for b in bounds], dtype=np.int64)
    first = np.flatnonzero(np.r_[True, ends[1:] != ends[:-1]])
    last = np.r_[first[1:], n] - 1
    n_src = np.add.reduceat(bars.n_src, first)
    keep = n_src >= MIN_SRC[key]
    return _make(
        tf_to,
        starts[first][keep],
        ends[first][keep],
        bars.o[first][keep],
        np.maximum.reduceat(bars.h, first)[keep],
        np.minimum.reduceat(bars.l, first)[keep],
        bars.c[last][keep],
        n_src[keep],
    )


def completed_upto(bars: BarArray, asof_t: int) -> int:
    """t_close <= asof_t の足の本数。上位足を読む唯一の方法。"""
    return int(np.searchsorted(bars.t_close, asof_t, side="right"))


def quality_summary(bars: BarArray, pip: float) -> dict[str, float]:
    prices = np.unique(np.concatenate([bars.o, bars.h, bars.l, bars.c]))
    wickless = (bars.h == np.maximum(bars.o, bars.c)) & (bars.l == np.minimum(bars.o, bars.c))
    return {
        "n": len(bars),
        "share_h_eq_l": float(np.mean(bars.h == bars.l)),
        "share_wickless": float(np.mean(wickless)),
        "median_range_pips": float(np.median(bars.h - bars.l) / pip),
        "tick_pips_median": float(np.median(np.diff(prices)) / pip),
        "n_gaps_gt_30min": int(np.sum(bars.t[1:] - bars.t_close[:-1] > 1800)),
    }
