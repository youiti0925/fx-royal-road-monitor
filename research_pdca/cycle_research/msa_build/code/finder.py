"""周期型(案1: 安値から安値、上の足の向きに沿う時だけ)の「場面さがし」。観測専用。

入る形が出た足の終値の時点で分かることだけを使う。その後の足は読まない。
入った後どうなったかは一切調べない。
データ: data/ohlc/fxcm_m1/ USDJPY 2022-01-01 から 2025-07-01 の手前まで(買値と売値の中値)。
距離は dist100 = 円の差 x 100。
再実行: python3 finder.py  (数え上げ、絵、ページ、切り落とし確認)
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
BUILD = Path(__file__).resolve().parents[1]
TICK = 0.001          # データの最小きざみ(円)
H1_N = 3              # AIの仮定: 1時間足の山谷は左右 3 本
START, END = "2022-01-01", "2025-07-01"
# 名前, 足の分, 山の大きさ N(左右の本数)。K(下げの最低本数)= N も AIの仮定
VARIANTS = [("m5_n16", 5, 16, "5分足 大きさ16(基本)"),
            ("m5_n4", 5, 4, "5分足 大きさ4"),
            ("m5_n8", 5, 8, "5分足 大きさ8"),
            ("m15_n16", 15, 16, "15分足 大きさ16")]
BASE = "m5_n16"


def load_minutes():
    frames = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        frames.append(pd.DataFrame({k: (d["Bid" + k] + d["Ask" + k]) / 2
                                    for k in ("Open", "High", "Low", "Close")}))
    m = pd.concat(frames).sort_index()
    m = m[~m.index.duplicated()]
    m = m[(m.index >= START) & (m.index < END)]
    # 時刻は UTC とみなし、ニューヨーク 17 時を 1 日の区切りにした時計へ移す
    t = m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    m = m.set_axis(t).sort_index()
    return m[~m.index.duplicated()]


def make_bars(m, minutes):
    x = m.resample(f"{minutes}min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    return x[x.index.dayofweek < 5]


def is_swing_high(h, k, n):
    """k が左右 n 本で一番高い(同じ値は先の足を取る)。k+n 本目が閉じて初めて分かる。"""
    if k - n < 0 or k + n >= len(h):
        return False
    return h[k] > h[k - n:k].max(initial=-np.inf) and h[k] >= h[k + 1:k + n + 1].max()


def h1_direction(h1):
    """各1時間足が閉じた時点の向き。+1 上 / -1 下 / 0 どちらでもない(AIの仮定)。"""
    h, neg_l = h1.High.to_numpy(), -h1.Low.to_numpy()
    highs, lows, out = [], [], np.zeros(len(h1), int)
    for i in range(len(h1)):
        k = i - H1_N
        if k >= 0:
            # 切り出しは i までなので、先の足は見ていない
            if is_swing_high(h[:i + 1], k, H1_N):
                highs.append(h[k])
            if is_swing_high(neg_l[:i + 1], k, H1_N):
                lows.append(-neg_l[k])
        if len(highs) >= 2 and len(lows) >= 2:
            if highs[-1] > highs[-2] and lows[-1] > lows[-2]:
                out[i] = 1
            elif highs[-1] < highs[-2] and lows[-1] < lows[-2]:
                out[i] = -1
    return out


def triggers(high, low, close, n):
    """買いの形(売りは上下を裏返して渡す)。1 本ずつ進み、その時点までの足だけを使う。
    直近の確定した山 h の後の一番安い足 c。h から c まで n 本以上あり、
    c より後の足の終値が初めて c の高値を上に抜けた足 i が合図。山 1 つにつき 1 回。"""
    out, h, c, dead = [], None, None, True
    for i in range(len(high)):
        k = i - n
        if k >= 0 and is_swing_high(high[:i + 1], k, n):
            h = k
            after = low[h + 1:i + 1]
            c = h + 1 + int(np.argmin(after))
            # 山が分かる前にもう抜けていた足は、後から入らない
            dead = bool((close[c + 1:i] > high[c]).any())
            used = False
        elif h is None or used:
            continue
        elif low[i] < low[c]:
            c, dead = i, False
        if h is None or used or dead or i <= c:
            continue
        if close[i] > high[c]:
            if c - h >= n:
                out.append((i, c, h))
                used = True
            else:
                dead = True
    return out


def find(m, minutes, n):
    """戻り値: (足, 場面の表, 目標がもう下にあって外した数, 向きが合わず外した数)。"""
    x = make_bars(m, minutes)
    h1 = make_bars(m, 60)
    d = h1_direction(h1)
    h1_end = (h1.index + pd.Timedelta(hours=1)).to_numpy()
    ends = x.index + pd.Timedelta(minutes=minutes)
    # その足が閉じた時までに閉じている最後の1時間足
    pos = np.searchsorted(h1_end, ends.to_numpy(), side="right") - 1
    dirs = np.where(pos >= 0, d[np.maximum(pos, 0)], 0)
    H, L, C = x.High.to_numpy(), x.Low.to_numpy(), x.Close.to_numpy()
    rows, passed, against = [], 0, 0
    for side, hi, lo, cl in ((1, H, L, C), (-1, -L, -H, -C)):
        prev = []      # これまでの周期の底(売りは天井)。向きに関係なく全部
        for i, c, h in triggers(hi, lo, cl, n):
            before = prev[-3:]
            length = c - prev[-1] if prev else None
            prev.append(c)
            if dirs[i] != side:
                against += 1
                continue
            entry = cl[i]
            stop = lo[c] - TICK
            target = hi[h]
            if not target > entry:
                passed += 1
                continue
            rows.append(dict(
                time=ends[i], side="買い" if side == 1 else "売り", i=i, low_i=c, swing_i=h,
                prev_i=list(before), cycle_bars=length,
                entry=round(float(side * entry), 4), stop=round(float(side * stop), 4),
                target=round(float(side * target), 4),
                stop_dist100=round(float(entry - stop) * 100, 2),
                target_dist100=round(float(target - entry) * 100, 2)))
    s = pd.DataFrame(rows).sort_values(["time", "side"]).reset_index(drop=True)
    return x, s, passed, against
