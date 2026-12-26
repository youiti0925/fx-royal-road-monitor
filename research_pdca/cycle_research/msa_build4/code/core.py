"""周期・MSA の A 案、3 回目の「場面さがし」。観測専用。

msa_build2/code/core.py を写して、A の入り方を替えた(B は作らない)。全部、決めた足が閉じた時までの足だけを使う。
入った後の値段は 1 つも調べない。
データ: data/ohlc/fxcm_m1/ USDJPY 2022-01-01 から 2025-07-01 の手前まで(読み込み時に日付で切る)。
"""
from bisect import bisect_left
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
BUILD = Path(__file__).resolve().parents[1]
START, END = "2022-01-01", "2025-07-01"
TICK = 0.001
N5 = 16          # 波の山(左右の本数)。AIの仮定(2回目のまま)
LOW_K = 3        # 押しの底(左右の本数)。AIの仮定(今回の指示)
PEAK_K = 2       # 押しの途中の小さい山(左右の本数)。AIの仮定(今回の指示)
STOP_ATR = 0.5   # AIの仮定(今回の指示)
MIN_STOP = 10.0  # pips。AIの仮定(今回の指示)
RATIO = 2.0      # 資料 K56
GAP = pd.Timedelta("2h")   # AIの仮定(今回の指示)
DOW_K = 5        # 1時間足・4時間足のダウの山谷。AIの仮定(PART 1 と同じ)
SWING_K = 3      # 「直近の1時間の谷」の左右の本数。AIの仮定(2回目のまま)
PROG_DAYS, PROG_K = 3, 1.0   # PART 1 で選んだ (b3)。AIの仮定
ATRN = 14
BIG = 3.0
# ---- 4回目で足した値 ----
EXT_N = 288      # 波の先が直近この本数の5分足で一番高い(売りは低い)。点検役の案。AIの仮定
PUSH_MIN = N5    # 押しの長さ(本)。3回目は「波の山の左右の本数」と同じ16
FIRST_ONLY = True  # 小さい山を最初に越えた足だけ


# ---------- 読み込みと足 ----------
def load_raw():
    out = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        d = d[(d.index >= START) & (d.index < END)]
        out.append(pd.DataFrame({k: (d["Bid" + k] + d["Ask" + k]) / 2 for k in ("Open", "High", "Low", "Close")}))
    m = pd.concat(out).sort_index()
    return m[~m.index.duplicated()]


def shift(raw):
    """UTC とみなし、ニューヨーク 17 時を 1 日の区切りにした時計へ。"""
    t = raw.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    return raw.set_axis(t).sort_index(kind="stable")


def to_utc(t):
    ny = (t - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward")
    return ny.tz_convert("UTC")


def bars(s, rule):
    x = s.resample(rule).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    return x[x.index.dayofweek < 5]


def atr(x):
    pc = x.Close.shift()
    tr = pd.concat([x.High - x.Low, (x.High - pc).abs(), (x.Low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(ATRN).mean()


# ---------- 山と谷 ----------
def is_swing_high(h, k, n):
    if k - n < 0 or k + n >= len(h):
        return False
    return h[k] > h[k - n:k].max(initial=-np.inf) and h[k] >= h[k + 1:k + n + 1].max()


def atr_wilder(x, n=14):
    pc = x.Close.shift().fillna(x.Close)
    tr = pd.concat([x.High - x.Low, (x.High - pc).abs(), (x.Low - pc).abs()], axis=1).max(axis=1).to_numpy()
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(x)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


class Higher:
    """1時間足か4時間足。各足が閉じた時点で分かる直近 2 つの山と谷を持つ。"""

    def __init__(self, s, rule, k_side):
        x = bars(s, rule)
        self.x = x
        self.end = (x.index + pd.Timedelta(rule)).to_numpy()
        h, neg = x.High.to_numpy(), -x.Low.to_numpy()
        hs, ls, self.state = [], [], []
        self.dir = np.zeros(len(x), int)
        for i in range(len(x)):
            k = i - k_side
            if k >= 0:
                if is_swing_high(h[:i + 1], k, k_side):
                    hs.append(k)
                if is_swing_high(neg[:i + 1], k, k_side):
                    ls.append(k)
            self.state.append((tuple(hs[-2:]), tuple(ls[-2:])))
            if len(hs) >= 2 and len(ls) >= 2:
                up_h, up_l = h[hs[-1]] - h[hs[-2]], neg[ls[-2]] - neg[ls[-1]]
                if up_h > 0 and up_l > 0:
                    self.dir[i] = 1
                elif up_h < 0 and up_l < 0:
                    self.dir[i] = -1

    def at(self, ends):
        """決めた時までに閉じた最後の足の番号(無ければ -1)。"""
        return np.searchsorted(self.end, ends, side="right") - 1


def prepare(raw):
    s = shift(raw)
    s = s[~s.index.duplicated()]
    x = bars(s, "5min")
    x["atr"] = atr(x)
    d = bars(s, "1D")
    return dict(x=x, ends=(x.index + pd.Timedelta("5min")).to_numpy(), h1=Higher(s, "1h", DOW_K), h4=Higher(s, "4h", DOW_K),
                sw=Higher(s, "1h", SWING_K), d_end=(d.index + pd.Timedelta("1D")).to_numpy(), d_atr=atr_wilder(d))


def bigbar(x, i):
    """直前の 3 本に、値幅が(その足の前の)平均の値幅の 3 倍より大きい足があるか。"""
    for k in range(max(i - 3, 1), i):
        a = x.atr.iat[k - 1]
        if np.isfinite(a) and x.High.iat[k] - x.Low.iat[k] > BIG * a:
            return True
    return False


def common(r, x, ends, i, side, dip):
    """A と B で同じように記録する物。dip は戻りの端の値段。"""
    t = pd.Timestamp(ends[i])
    a = max(i - 35, 0)
    lowest = dip <= x.Low.iloc[a:i + 1].min() + 1e-9 if side == 1 else dip >= x.High.iloc[a:i + 1].max() - 1e-9
    r.update(time=t, utc=to_utc(t), i=i, side=side, lowest3h=bool(lowest), big=bigbar(x, i))
    return r


# ---------- A: 押しの底ができてから、押しの途中の小さい山を越えて閉じた足で入る ----------
def flags(v, k):
    """v の山(左の k 本より高く、右の k 本以上)。k 本後に分かる。"""
    s = pd.Series(v)
    left = s.shift(1).rolling(k).max()
    right = s[::-1].shift(1).rolling(k).max()[::-1]
    return ((s > left) & (s >= right)).to_numpy()


def find(d):
    """形が出た足を全部返す(流れ・損切り幅・2倍などの判定は列に持つ。外すのは select)。"""
    x, ends, h1, h4, sw = d["x"], d["ends"], d["h1"], d["h4"], d["sw"]
    H, L, C, A = (x[k].to_numpy() for k in ("High", "Low", "Close", "atr"))
    p1, p4, pw = h1.at(ends), h4.at(ends), sw.at(ends)
    pd_ = np.searchsorted(d["d_end"], ends, side="right") - 1
    c1 = h1.x.Close.to_numpy()
    rows = []
    for side, hi, lo, cl in ((1, H, L, C), (-1, -L, -H, -C)):
        top_flag, low_flag, peak_flag = flags(hi, N5), flags(-lo, LOW_K), flags(hi, PEAK_K)
        peaks = np.flatnonzero(peak_flag)
        top = c = None
        done = set()
        for i in range(len(hi)):
            k = i - N5
            if k >= 0 and top_flag[k]:          # 新しい波の山が確定した
                t2 = k + int(np.argmax(hi[k:i + 1]))
                if top is None or t2 != top:
                    top = t2
                    c = top + 1 + int(np.argmin(lo[top + 1:i + 1])) if top < i else None
            if top is None:
                continue
            if hi[i] > hi[top]:
                top, c = i, None
                continue
            if i == top:
                continue
            if c is None or lo[i] < lo[c]:
                c = i
            if c - top < PUSH_MIN or i < c + LOW_K or (top, c) in done:
                continue
            if not low_flag[c]:                 # 左の3本より低いことも要る
                continue
            q = bisect_left(peaks, c) - 1
            if q < 0 or peaks[q] <= top or peaks[q] + PEAK_K > i:
                continue
            m = int(peaks[q])
            level = hi[m]
            if not cl[i] > level or (FIRST_ONLY and (cl[c + LOW_K:i] > level).any()):
                continue
            done.add((top, c))
            if p1[i] < 0 or p4[i] < 0 or pw[i] < 0 or pd_[i] < 0 or not np.isfinite(A[i]) or not np.isfinite(d["d_atr"][pd_[i]]):
                continue
            j = p1[i] - PROG_DAYS * 24
            prog = bool(j >= 0 and side * (c1[p1[i]] - c1[j]) >= PROG_K * d["d_atr"][pd_[i]])
            hs, ls = sw.state[pw[i]]
            last = ls if side == 1 else hs
            if not last:
                continue
            swing = sw.x.Low.iat[last[-1]] if side == 1 else sw.x.High.iat[last[-1]]
            entry, stop, target = cl[i], lo[c] - STOP_ATR * A[i], hi[top]
            sd, td = (entry - stop) * 100, (target - entry) * 100
            r = dict(top_i=top, low_i=c, peak_i=m, entry=side * entry, stop=side * stop, target=side * target,
                     level=side * level, sd=sd, td=td, h1_dow=bool(h1.dir[p1[i]] == side), h4_ok=bool(h4.dir[p4[i]] != -side),
                     prog=prog, above_swing=bool(lo[c] >= side * swing),
                     ext=bool(hi[top] >= hi[max(i - EXT_N + 1, 0):i + 1].max()))
            rows.append(common(r, x, ends, i, side, side * lo[c]))
    return sorted(rows, key=lambda r: (r["time"], -r["side"]))


STEPS = [("ext", "波の先が直近288本で一番でない"), ("h4_ok", "4時間足が逆"), ("prog", "3日で日足ATR1本分進んでいない(b3)"),
         ("above_swing", "押しの底が直近の1時間の谷を割った"), ("stop10", "損切りが10pips未満"), ("rr2", "利確が損切りの2倍未満"),
         ("per_top", "同じ波の山で2回目"), ("gap", "同じ向き2時間以内")]


def select(rows, off=()):
    """off: 使わない決まり。戻り値 (場面, 決まりごとに外した数。上から順)。"""
    out, seen, last = [], set(), {}
    drop = {k: 0 for k, _ in STEPS}
    for r in rows:
        e, s = r["entry"], r["side"]
        ok = dict(r, stop10=r["sd"] >= MIN_STOP, rr2=r["td"] > 0 and r["td"] / r["sd"] >= RATIO)
        bad = next((k for k, _ in STEPS[:-2] if k not in off and not ok[k]), None)
        if bad:
            drop[bad] += 1
            continue
        if "per_top" not in off and (s, r["top_i"]) in seen:
            drop["per_top"] += 1
            continue
        if "gap" not in off and s in last and r["time"] - last[s] < GAP:
            drop["gap"] += 1
            continue
        seen.add((s, r["top_i"]))
        last[s] = r["time"]
        out.append(dict(r))
    return out, drop
