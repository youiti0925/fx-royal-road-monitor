"""triple2 共通: 仮の値の読み込み、足のまとめ、ATR、山と谷、ダウ。

どの関数も、足 i の値は足 i までのデータだけで決まる(後は読まない)。
成績(勝ち負け・その後の値動き)は計算しない。
"""
import csv
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
REPO = STUDY.parents[1]
DATA = REPO / "data/ohlc/fxcm_m1"
CACHE = Path(os.environ.get("TRIPLE2_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/triple2_cache"))
TFS = ("M5", "H1", "H4", "D", "W")


class Params:
    """数字は ASSUMPTIONS.csv の value から読む。コードに直接書かない。"""

    def __init__(self):
        with open(STUDY / "ASSUMPTIONS.csv", encoding="utf-8-sig") as f:
            self.rows = {r["item"].split()[0]: r for r in csv.DictReader(f)}
        g = self._get
        self.start, self.end = re.findall(r"\d{4}-\d\d-\d\d", self.rows["D05"]["value"])
        self.pip = g("D09", r"([\d.]+)円")
        self.atr_n = int(g("T01", r"(\d+)"))
        self.k_htf = int(g("S01", r"左右(\d+)本"))
        self.k_m5 = int(g("S02", r"左右(\d+)本"))
        self.wave_n = int(g("W02", r"山(\d+)つ"))
        self.wall_atr = g("H06", r"ATR(\d+(?:\.\d+)?)倍")
        self.round_step = g("H08", r"(\d+)円ごと")
        self.interv = g("F06", r"([\d.]+)円")
        self.crisis_atr = g("F09", r"([\d.]+)倍")
        self.crisis_min = int(g("F11", r"(\d+)分"))
        self.fib_lo, self.fib_hi = (x / 100 for x in map(float, re.findall(r"([\d.]+)%", self.rows["B06"]["value"])))
        self.fib_end = g("B09", r"([\d.]+)%") / 100
        self.dbl_atr = g("P04", r"ATRの([\d.]+)倍")
        self.tri_atr = g("P07", r"ATRの([\d.]+)倍")
        self.hs_atr = g("P12", r"ATRの([\d.]+)倍")
        self.brk_atr = g("N02", r"ATRの([\d.]+)倍")
        self.conf_atr = g("N06", r"ATRの([\d.]+)倍")
        self.bu_k = int(g("N09", r"左右(\d+)本"))
        self.bu_n = int(g("N09", r"本\)が(\d+)つ"))
        self.dep_lo, self.dep_hi = map(float, re.search(r"([\d.]+)倍から([\d.]+)倍", self.rows["E04"]["value"]).groups())
        self.retest_max = int(g("E05", r"(\d+)回目まで"))
        self.retest_wait = int(g("E09", r"(\d+)本"))
        self.pin = g("C01", r"実体の([\d.]+)倍")
        self.bigbar = g("C04", r"ATRの([\d.]+)倍")
        self.flip_n = int(g("L03", r"山が(\d+)つ"))
        self.flip_same = g("L04", r"ATRの([\d.]+)倍")
        self.flip_brk = g("L06", r"ATRの([\d.]+)倍")
        self.flip_back = int(g("L08", r"(\d+)本"))
        self.flip_breaks = int(g("L09", r"(\d+)回"))
        self.stop_atr = g("R01", r"ATRの([\d.]+)倍")
        self.rr_min = g("R08", r"([\d.]+)")
        self.n_sample = int(g("M01", r"等間隔に(\d+)枚"))
        self.n_q2 = int(g("M02", r"小さい方から(\d+)場面"))
        self.n_noflip = int(g("M02", r"別の組で(\d+)枚"))
        self.n_skip = int(g("M04", r"(\d+)枚足す"))
        self.bars_h4 = int(g("M03", r"4時間足(\d+)本"))
        self.bars_m5 = int(g("M03", r"5分足(\d+)本"))
        assert self.wave_n == 2 and self.flip_n == 2 and self.bu_n == 2, "コードは2つの場合だけ"

    def _get(self, item, pat):
        m = re.search(pat, self.rows[item]["value"])
        if not m:
            raise ValueError(f"{item}: 値が読めない: {self.rows[item]['value']}")
        return float(m.group(1))


# ---------------------------------------------------------------- 足
def _agg(m1, key):
    g = m1.groupby(key, sort=True)
    return pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})


def _to_utc(local_shifted):
    t = pd.DatetimeIndex(local_shifted) - pd.Timedelta(hours=7)
    return t.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)


def build_year(year, P):
    """1年分の1分足(bid)を5分・1時間・4時間・日足にまとめる(D06-D08)。期間の外は読まない。"""
    cache = CACHE / f"bars_{year}.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    df = pd.read_csv(DATA / f"USDJPY_m1_{year}.csv.gz", usecols=[0, 1, 2, 3, 4])
    df.columns = ["t", "o", "h", "l", "c"]
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
    df = df[(df.t >= P.start) & (df.t < P.end)].sort_values("t")
    local = df.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    out = {}
    out["M5"] = _agg(df, df.t.dt.floor("5min"))
    out["H1"] = _agg(df, df.t.dt.floor("1h"))
    out["H4"] = _agg(df, local.dt.floor("4h"))     # D07: NY17時から4時間ごと
    out["D"] = _agg(df, local.dt.floor("1D"))      # D07: NY17時区切り
    CACHE.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(out, cache)
    return out


def load_bars(P):  # CORE K70
    """全期間の足。t=足の始まり(表示用UTC)、end=足が確定する時刻(UTC)。"""
    years = range(int(P.start[:4]), int(P.end[:4]) + 1)
    parts = [build_year(y, P) for y in years]
    bars = {}
    for tf in ("M5", "H1", "H4", "D"):
        d = pd.concat([p[tf] for p in parts])
        d = d.groupby(level=0).agg({"o": "first", "h": "max", "l": "min", "c": "last"})
        bars[tf] = d
    d = bars["D"]
    wk = d.index - pd.to_timedelta(d.index.weekday, unit="D")
    bars["W"] = d.groupby(wk).agg({"o": "first", "h": "max", "l": "min", "c": "last"})
    dur = {"M5": "5min", "H1": "1h", "H4": "4h", "D": "1D", "W": "5D"}
    for tf, d in bars.items():
        start = d.index
        if tf in ("M5", "H1"):
            t, end = start, start + pd.Timedelta(dur[tf])
        else:
            t, end = _to_utc(start), _to_utc(start + pd.Timedelta(dur[tf]))
        d = d.reset_index(drop=True)
        d.insert(0, "t", t.values)
        d["end"] = end.values
        d["atr"] = atr(d, P.atr_n)
        bars[tf] = d
    return bars


def atr(d, n):
    """ワイルダーのATR(T01, T02)。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = np.full(len(d), np.nan)
    if len(d) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(d)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


# ---------------------------------------------------------------- 山と谷、ダウ
def pivot_flags(h, l, k):  # CORE K16
    """戻り値 (hi, lo): 位置 c が山(谷)なら True。使えるのは c+k の足が確定してから(S06)。
    同じ高さは先の足(S03)。ヒゲの先(S04)。"""
    n = len(h)
    hi = np.ones(n, bool)
    lo = np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return hi, lo


def push_pivot(seq, kind, idx, price):
    """S05: 山と谷を交互にする。同じ種類が続いたら端のものを残す。変わったら True。"""
    if seq and seq[-1][0] == kind:
        better = price > seq[-1][2] if kind == "H" else price < seq[-1][2]
        if not better:
            return False
        seq[-1] = (kind, idx, price)
    else:
        seq.append((kind, idx, price))
    return True


# CORE K13 K14: ダウ理論。山と谷の並びと、押し安値の終値割れ。
def dow_states(d, k):
    """足ごとの向き(up/down/range/unknown)と、その時点の山谷の並び。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, states, snaps = [], [], []
    override = None
    snap = ()
    for i in range(len(d)):
        j = i - k
        changed = False
        if j >= 0:
            if hi[j]:
                changed |= push_pivot(seq, "H", j, h[j])
            if lo[j]:
                changed |= push_pivot(seq, "L", j, l[j])
        if changed:
            snap = tuple(seq[-200:])
        highs = [p[2] for p in seq[-6:] if p[0] == "H"][-2:]
        lows = [p[2] for p in seq[-6:] if p[0] == "L"][-2:]
        if len(highs) < 2 or len(lows) < 2:
            base = "unknown"
        elif highs[1] > highs[0] and lows[1] > lows[0]:          # W01
            base = "up"
        elif highs[1] < highs[0] and lows[1] < lows[0]:
            base = "down"
        else:
            base = "range"
        if override == base:
            override = None
        cur = override or base
        # W03-W07: 直近の切り上げた谷(切り下げた山)を終値で越えたら反対の向き
        if cur == "up" and i > 0:
            level = _last_stepped(seq, "L", +1)
            if level is not None and c[i] < level <= c[i - 1]:
                override = "down"
        elif cur == "down" and i > 0:
            level = _last_stepped(seq, "H", -1)
            if level is not None and c[i] > level >= c[i - 1]:
                override = "up"
        if override == base:
            override = None
        states.append(override or base)
        snaps.append(snap)
    return np.array(states), snaps


def _last_stepped(seq, kind, sign):
    prices = [p[2] for p in seq[-24:] if p[0] == kind]
    for n in range(len(prices) - 1, 0, -1):
        if sign * (prices[n] - prices[n - 1]) > 0:
            return prices[n]
    return None


def mirror(d):
    """売りは、値段の符号を反対にして買いと同じ決まりを当てる。"""
    m = d.copy()
    m["o"], m["h"], m["l"], m["c"] = -d.o, -d.l, -d.h, -d.c
    return m
