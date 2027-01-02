"""実験 / 観測専用。週足・日足の向きを 2015 年からの足で出す(下準備)。結果(勝ち負け)は数えない。
古いデータ data/ohlc/fxcm_m1_old/ (USDJPY 2015–2021) は、この向きを出すためだけに開く(持ち主の決定 M446)。
場面を取る・形を選ぶ・成績を数えるのに使ってはいけない。このモジュールは週足・日足の足と向きだけを返す(1分足・1時間足は返さない)。
使い方:  import warm;  warm.direction_at(判断の時刻UTC) -> {"W": {...}, "D": {...}}
足と向きの決まりは upper_fix と同じ(Bid の値・日の区切り 07:00 JST・upper.dir_owner は変えていない)。ディスクには何も書かない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/upper_fix/code"))
import upper                                              # noqa: E402  (read only)
from upper import gen, np, pd                             # noqa: E402
import own                                                # noqa: E402  (read only: bars, and dev loader < 2024-02-01)

OLD_YEARS = range(2015, 2022)
JST = pd.Timedelta("9h")
_CACHE = {}


def read_old(year):
    m = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1_old/USDJPY_m1_{year}.csv.gz", encoding="utf-8-sig")
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    return m.sort_values("t").reset_index(drop=True)


def read_current():
    """current development data, 2022-01-02 .. 2024-01-31 (own.load stops before 2024-02)."""
    return own.load()


def h1_bars(m):
    """same H1 bars as sheet20 gen.frames (Bid, UTC hour; t = JST start, end = UTC close)."""
    b = own.bars(m, "H1")
    return pd.DataFrame(dict(t=pd.DatetimeIndex(b["start"]) + JST, end=pd.DatetimeIndex(b["end"]), **{k: b[k] for k in "ohlc"}))


def daily_weekly(H1):
    D, W = gen.daily_weekly(H1)
    D["end"] = D.t + pd.Timedelta("22h"); W["end"] = W.t + pd.Timedelta("4D22h")
    return D, W


def old_h1():
    if "old" not in _CACHE:
        _CACHE["old"] = pd.concat([h1_bars(read_old(y)) for y in OLD_YEARS], ignore_index=True)
    return _CACHE["old"]


def current_m1():
    if "cur" not in _CACHE: _CACHE["cur"] = read_current()
    return _CACHE["cur"]


def build(T=None):
    """joined closed D / W bars. T (UTC) given: every minute / bar after T is removed BEFORE building."""
    m = current_m1(); old = old_h1()
    if T is not None:
        m = m[m.t < T]; old = old[old.end <= T]
    H1 = old if not len(m) else pd.concat([old, h1_bars(m)], ignore_index=True)
    if T is not None: H1 = H1[H1.end <= T]
    assert H1.t.is_monotonic_increasing and H1.t.is_unique
    D, W = daily_weekly(H1.reset_index(drop=True))
    if T is not None: D, W = D[D.end <= T], W[W.end <= T]
    return D.reset_index(drop=True), W.reset_index(drop=True)


def frames(T):
    """closed (W, D) bars at decision time T (UTC), from 2015."""
    if "full" not in _CACHE: _CACHE["full"] = build()
    D, W = _CACHE["full"]
    T = pd.Timestamp(T)
    return W[W.end <= T].reset_index(drop=True), D[D.end <= T].reset_index(drop=True)


def describe(x):
    """upper.dir_owner (unchanged) on bars already cut at the decision time."""
    r = upper.dir_owner(x)
    r["word"] = upper.WORD[r["state"]]
    r["base_date"] = None if r["base"] is None else str(x.t.iloc[r["base_bar"]].date())
    r["flip_date"] = None if r["state"] == 0 else str(x.t.iloc[r["flip_bar"]].date())
    r["bars"] = len(x)
    return r


def direction_at(T):
    """decision time (UTC, naive) -> {"W": dict(state +1/-1/0, word, base, base_date, flip_date, ...), "D": ...}."""
    W, D = frames(T)
    return dict(W=describe(W), D=describe(D))
