"""実験。観測専用 / 売買未使用。FZ10: 文だけからの作り直しの共通部品(足は FZ の控え bars.pkl)。勝ち負けは読まない。"""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]
S = Path("/tmp/claude-0/s/297670254253/scratchpad"); W = S / "fz10"
LAST20 = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split()
rd = lambda f: pd.read_csv(H / f"tables/{f}.csv.gz", comment="#", dtype=str, keep_default_na=False)
LIM = np.datetime64("2024-02-01", "ns")


def used(i): return i.replace("_cf", "") not in LAST20


def bars():
    b = pickle.loads((S / "fz/bars.pkl").read_bytes())
    B = {}
    for tf, a in b["arr"].items():
        o, h, l, c = (np.asarray(v, float) for v in a); B[tf] = dict(o=o, h=h, l=l, c=c, end=np.asarray(b["end"][tf], "datetime64[ns]"))
        assert B[tf]["end"][-1] <= LIM
    return B


def n_at(b, T): return int(np.searchsorted(b["end"], T, "right"))


def swings(x, L, R):
    """共通の山谷: 左は厳しく、右は同じ可(高値=山は sg=+1、安値=谷は -1)。-> (山の番号, 谷の番号)"""
    out = []
    for v in (x["h"], -x["l"]):
        s = pd.Series(v)
        left = s.rolling(L).max().shift(1).values; right = s[::-1].rolling(R).max()[::-1].shift(-1).values
        out.append(np.flatnonzero((v > left) & (v >= right)))
    return out


def atr(b, start=None):
    """α=1/14 の指数平均。start より前に閉じる足は無し(nan)。"""
    h, l, c = b["h"], b["l"], b["c"]; i0 = 0 if start is None else int(np.searchsorted(b["end"], np.datetime64(start, "ns"), "right"))
    pc = np.r_[np.nan, c[:-1]]
    tr = np.maximum(h, pc) - np.minimum(l, pc); tr[i0] = h[i0] - l[i0]
    out = np.full(len(c), np.nan); out[i0:] = pd.Series(tr[i0:]).ewm(alpha=1 / 14, adjust=False).mean().values
    return out
