"""周期・MSA の 2 案、2 回目の「場面さがし」。観測専用。

msa_build/code の finder.py(A)と ma_scenes.py(B)を写して、直し(A1〜A4、B1〜B3)を
1 つずつ入り切りできるようにした。全部、決めた足が閉じた時までの足だけを使う。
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
N5 = 16          # A の 5分足の波の大きさ(左右の本数)
HN = 3           # 1時間・4時間の山谷の左右の本数
ATRN = 14
A_STOP_ATR = 0.5
RATIO = 2.0
GAP = pd.Timedelta("2h")
B_STOP_ATR = 1.0
BIG = 3.0
B = dict(ma=15, ma_hi=15, away=1.0, wait=3, min_target=15, max_stop=20, ratio=2.0)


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


class Higher:
    """1時間足か4時間足。各足が閉じた時点で分かる直近 2 つの山と谷を持つ。"""

    def __init__(self, s, rule):
        x = bars(s, rule)
        self.x = x
        self.end = (x.index + pd.Timedelta(rule)).to_numpy()
        h, neg = x.High.to_numpy(), -x.Low.to_numpy()
        hs, ls, self.state = [], [], []
        self.dir = np.zeros(len(x), int)
        for i in range(len(x)):
            k = i - HN
            if k >= 0:
                if is_swing_high(h[:i + 1], k, HN):
                    hs.append(k)
                if is_swing_high(neg[:i + 1], k, HN):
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
    """A 用(重なる時刻は 1 つ)と B 用(round 1 と同じく残す)の表を作る。"""
    s = shift(raw)
    sa = s[~s.index.duplicated()]
    out = {}
    for key, src in (("A", sa), ("B", s)):
        x = bars(src, "5min")
        x["atr"] = atr(x)
        out[key] = dict(x=x, ends=(x.index + pd.Timedelta("5min")).to_numpy(),
                        h1=Higher(src, "1h"), h4=Higher(src, "4h"), src=src)
    return out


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


# ---------- A: 流れに沿った 5分足の戻り ----------
def triggers(high, low, close, n):
    """finder.py と同じ。"""
    out, h, c, dead = [], None, None, True
    for i in range(len(high)):
        k = i - n
        if k >= 0 and is_swing_high(high[:i + 1], k, n):
            h = k
            after = low[h + 1:i + 1]
            c = h + 1 + int(np.argmin(after))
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


def swing_lows(low, n):
    """low の谷の番号の一覧(谷は n 本後に分かる)。"""
    s = pd.Series(-low)
    left = s.shift(1).rolling(n).max()
    right = s[::-1].shift(1).rolling(n).max()[::-1]
    return np.flatnonzero(((s > left) & (s >= right)).to_numpy()).tolist()


def find_a(d):
    """1時間足の向きに沿う合図を全部返す。直しの判定は列に持たせる。"""
    x, ends, h1, h4 = d["x"], d["ends"], d["h1"], d["h4"]
    H, L, C, A = (x[k].to_numpy() for k in ("High", "Low", "Close", "atr"))
    p1, p4 = h1.at(ends), h4.at(ends)
    d1 = np.where(p1 >= 0, h1.dir[np.maximum(p1, 0)], 0)
    d4 = np.where(p4 >= 0, h4.dir[np.maximum(p4, 0)], 0)
    H1H, H1L = h1.x.High.to_numpy(), h1.x.Low.to_numpy()
    t5 = x.index.to_numpy()
    rows = []
    for side, hi, lo, cl in ((1, H, L, C), (-1, -L, -H, -C)):
        lows = swing_lows(lo, N5)
        prev_c = None
        for i, c, h in triggers(hi, lo, cl, N5):
            before, prev_c = prev_c, c
            if d1[i] != side:
                continue
            hs, ls = h1.state[p1[i]]
            start = ls[-1] if side == 1 else hs[-1]          # 今の 1時間足の波の出発点
            alive_h1 = (H1L[ls[-1]] > H1L[ls[-2]]) if side == 1 else (H1H[hs[-1]] < H1H[hs[-2]])
            q = bisect_left(lows, h)
            prev_low = lows[q - 1] if q else None            # この波が始まった 5分足の谷
            higher_low = prev_low is not None and lo[c] > lo[prev_low]
            entry = cl[i]
            stop1, target1 = lo[c] - TICK, hi[h]
            s0 = int(np.searchsorted(t5, h1.x.index[start].to_datetime64()))
            far = max(hi[s0:i + 1].max(), hi[h])             # 今の波の一番先
            stop3 = lo[c] - A_STOP_ATR * A[i]
            r = dict(low_i=c, swing_i=h, prev_low_i=prev_low, entry=side * entry,
                     stop1=side * stop1, target1=side * target1, stop3=side * stop3, target3=side * far,
                     alive_h1=bool(alive_h1), higher_low=bool(higher_low), h4_ok=bool(d4[i] != -side),
                     below_prev_dip=bool(before is not None and lo[c] < lo[before]),
                     below_h1=bool(side * (side * lo[c] - (H1L if side == 1 else H1H)[start]) < 0))
            rows.append(common(r, x, ends, i, side, side * lo[c]))
    return sorted(rows, key=lambda r: (r["time"], -r["side"]))


def select_a(rows, on):
    """on: 使う直しの集合。戻り値 (場面, 外した数の内訳)。"""
    out, seen, last = [], set(), {}
    drop = dict(passed=0, ratio=0, ratio_15_20=0, a1=0, a2=0, a4=0)
    for r in rows:
        r = dict(r)
        e, s = r["entry"], r["side"]
        r["stop"], r["target"] = (r["stop3"], r["target3"]) if "A3" in on else (r["stop1"], r["target1"])
        sd, td = s * (e - r["stop"]) * 100, s * (r["target"] - e) * 100
        r.update(sd=sd, td=td)
        if "A1" in on and not (r["alive_h1"] and r["higher_low"]):
            drop["a1"] += 1
            continue
        if "A2" in on and not r["h4_ok"]:
            drop["a2"] += 1
            continue
        if not td > 1e-9:
            drop["passed"] += 1
            continue
        if "A3" in on and td / sd < RATIO:
            drop["ratio"] += 1
            drop["ratio_15_20"] += int(td / sd >= 1.5)
            continue
        if "A4" in on:
            if (s, r["low_i"]) in seen or (s in last and r["time"] - last[s] < GAP):
                drop["a4"] += 1
                continue
            seen.add((s, r["low_i"]))
            last[s] = r["time"]
        out.append(r)
    return out, drop


# ---------- B: 15本平均への戻り ----------
def slope_returns(x, ma):
    """平均の傾きが変わってから何回目の戻りか。{足の番号: (向き, 回目)}。"""
    h, l, c, a = (x[k].to_numpy() for k in ("High", "Low", "Close", "atr"))
    out, run, armed, n = {}, 0, False, 0
    for i in range(1, len(x)):
        sg = np.sign(ma[i] - ma[i - 1])
        if np.isfinite(sg) and sg != 0 and sg != run:
            run, armed, n = int(sg), False, 0
        if run == 0 or not np.isfinite(a[i]) or not np.isfinite(ma[i]):
            continue
        adv = l[i] if run == 1 else h[i]
        if armed and run * (adv - ma[i]) <= 0:
            n += 1
            out[i] = (run, n)
            armed = False
            continue
        if run * (c[i] - ma[i]) >= B["away"] * a[i]:
            armed = True
    return out


def find_b(d):
    """round 1 の 3 条件つき(損切り=平均線)の場面を全部返す。直しの判定は列に持たせる。"""
    x, ends, h4 = d["x"], d["ends"], d["h4"]
    x["ma"] = x.Close.rolling(B["ma"]).mean()
    slope = {}
    for rule in ("1h", "4h"):
        hb = bars(d["src"], rule)
        sg = np.sign(hb.Close.rolling(B["ma_hi"]).mean().diff()).fillna(0)
        j = np.searchsorted((hb.index + pd.Timedelta(rule)).to_numpy(), ends, side="right") - 1
        slope[rule] = np.where(j >= 0, sg.to_numpy()[np.clip(j, 0, None)], 0).astype(int)
    dirs = np.where(slope["1h"] == slope["4h"], slope["1h"], 0)
    H, L, C, MA, A = (x[k].to_numpy() for k in ("High", "Low", "Close", "ma", "atr"))
    p4 = h4.at(ends)
    d4 = np.where(p4 >= 0, h4.dir[np.maximum(p4, 0)], 0)
    ret = slope_returns(x, MA)
    rows, side, armed, ext, pend = [], 0, False, None, None
    for i in range(1, len(x)):
        if dirs[i] != side:
            side, armed, pend, ext = int(dirs[i]), False, None, None
        if side == 0 or not np.isfinite(A[i]) or not np.isfinite(MA[i]):
            continue
        s = side
        fav, adv = (H, L) if s == 1 else (L, H)
        if pend is not None:
            j = pend["touch_i"]
            if s * (C[i] - fav[j]) > 0 and s * (C[i] - MA[i]) > 0:
                e, stop, tg = C[i], MA[i], pend["swing"]
                if tg is not None:
                    sd, td = s * (e - stop) * 100, s * (tg - e) * 100
                    if td > 0 and 0 < sd <= B["max_stop"] and td >= B["min_target"] and td >= B["ratio"] * sd:
                        run = ret.get(j)
                        nth = run[1] if run and run[0] == s else 0      # 0 = 傾きが逆などで数えられない
                        dip = L[j:i + 1].min() if s == 1 else H[j:i + 1].max()
                        r = dict(touch_i=j, entry=e, stop=stop, target=tg, sd=sd, td=td, nth=nth,
                                 wide=bool(sd / 100 >= B_STOP_ATR * A[i]), h4_ok=bool(d4[i] != -s))
                        rows.append(common(r, x, ends, i, s, dip))
                pend = None
            elif i - j >= B["wait"]:
                pend = None
        touched = s * (adv[i] - MA[i]) <= 0
        if armed and touched:
            pend = dict(touch_i=i, swing=ext)
            armed, ext = False, None
            continue
        if touched:
            ext = None
        else:
            ext = fav[i] if ext is None else (max(ext, fav[i]) if s == 1 else min(ext, fav[i]))
        if s * (C[i] - MA[i]) >= B["away"] * A[i]:
            armed = True
    return rows


def select_b(rows, on):
    out, drop = [], dict(b1_second=0, b1_third=0, b1_none=0, b2=0, b3=0)
    for r in rows:
        if "B1" in on and r["nth"] != 1:
            drop["b1_none" if r["nth"] == 0 else "b1_second" if r["nth"] == 2 else "b1_third"] += 1
            continue
        if "B2" in on and not r["wide"]:
            drop["b2"] += 1
            continue
        if "B3" in on and not r["h4_ok"]:
            drop["b3"] += 1
            continue
        out.append(dict(r))
    return out, drop
