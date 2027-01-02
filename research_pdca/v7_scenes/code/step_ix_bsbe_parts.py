"""実験。観測専用 / 売買未使用。step_ix_bsbe が使う「E の損切りと利確」の部品。主を作った道具(step_ei.line_stops・step_ef.targets・step_dw6_k10 の週足の直し=step_rc2_forms.targets)をそのまま呼ぶ。
主の道具の控え(c.pkl)は 2021 年より前の足も開くので使わない。2022〜2024 の 3 つのファイルだけから作り直す(2021 年以前の足の読み口は空にする)。
そのため、2021 年以前の日足・週足の壁は入らない。表にある時刻(主の入る時・e0)は表の値をそのまま使い、作り直した値と違う数を step_ix_bsbe_test.py で数える。
python3 -B step_ix_bsbe_parts.py build   -> スクラッチの parts.pkl"""
import importlib.util
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent; FOLDER = HERE.parent; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ix2/bsbe")
FROM, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
_read_csv = pd.read_csv


def _guard(p, *a, **k):
    s = str(p)
    if any(w in s for w in ("fxcm_m1_old", "fxcm_m1_holdout", "fxcm_m1_gapfill", "confirm_", "_2025", "_2026", "/yf_")):
        raise SystemExit("開かない足: " + s)
    return _read_csv(p, *a, **k)


pd.read_csv = _guard


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


RC = _load("ixbp_rc2", "step_rc2_forms.py")
EI, F, J, A, NS = RC.EI, RC.F, RC.J, RC.A, RC.NS
read = J.read
warm = read.v6c.warm


def _empty_m1(_year=None):
    return pd.DataFrame(dict(t=pd.Series([], dtype="datetime64[ns]"), **{s + k: pd.Series([], dtype=float) for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")}))


warm.read_old = _empty_m1
warm.OLD_YEARS = range(0)
warm.old_h1 = lambda: pd.DataFrame(dict(t=pd.Series([], dtype="datetime64[ns]"), end=pd.Series([], dtype="datetime64[ns]"), **{k: pd.Series([], dtype=float) for k in "ohlc"}))


def m1_all():
    L = []
    for y in (2022, 2023, 2024):
        x = _read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", encoding="utf-8-sig")
        x["t"] = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        L.append(x[(x.t >= FROM) & (x.t < END)])
    return pd.concat(L).sort_values("t").drop_duplicates("t").reset_index(drop=True)


def build():
    m1 = m1_all()
    c = read.v5.C(m1, m1.t.iloc[-1] + pd.Timedelta("1min")); d = read.prep(c)
    print({k: str(d.end[k][0])[:16] for k in d.end}, {k: len(d.end[k]) for k in d.end})
    assert all(d.end[k][0] >= np.datetime64("2022-01-01") for k in d.end), "昔の足が混じった"
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "parts.pkl").write_bytes(pickle.dumps((EI.arrays(m1), d.arr, d.end, d.X, d.off)))
    print("日足", len(d.end["D"]), "週足", len(d.end["W"]), "5分足", len(d.end["M5"]), d.end["D"][0])


_P = {}


def parts():
    """-> (m = 1分の配列, d = 足の入れ物, S = {id: (x, G, B3, B2)})"""
    if not _P:
        m, arr, end, X, off = pickle.loads((WORK / "parts.pkl").read_bytes())
        d = read.D(arr, end, X["atr"]); d.off = off
        _P.update(m=m, d=d, S=F.scenes())
    return _P["m"], _P["d"], _P["S"]


def scene(i, d=None):
    m, d0, S = parts(); x, G, B3, _B2 = S[i]
    return J.scene(d if d is not None else d0, x, G, B3[i])


def targets(T, sg, E, d=None):
    """-> 利確の値段 か None(step_rc2_forms.targets の「今」)。"""
    t = RC.targets(d if d is not None else parts()[1], NS(T), sg, E)["今"]
    return None if t is None else t[0]


def line_stop(i, T, m=None, d=None, s=None):
    """線の場面の損切り(s6。入る時 T まで)-> 値段 か None。"""
    m0, d0, _S = parts()
    z = EI.line_stops(m if m is not None else m0, d if d is not None else d0, s or scene(i, d), NS(T))["s6"]
    return None if z is None else z["新"]


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]: build()
    else: print(__doc__)
