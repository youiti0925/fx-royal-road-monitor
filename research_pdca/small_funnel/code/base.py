"""共通。deck_wave のコードは読むだけ(書き換えない)。勝ち負けは計算しない。
作業用の置き場は環境変数 SF_CACHE(無ければ /tmp/small_funnel)。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "deck_wave/code"))
os.environ.setdefault("OMP_NUM_THREADS", "1")
import pandas as pd

import data as D
import filters as F
import scan as S
import tables as T

CACHE = Path(os.environ.get("SF_CACHE", "/tmp/small_funnel"))
CACHE.mkdir(parents=True, exist_ok=True)
LADDERS = (("H1", "M5"), ("M15", "M5"))
METHODS = ("reversal", "line_htf", "cont")      # cont の行のうち使うのは cont_pull(旗・三角)だけ
NOFLAG, FLAG = ("reversal", "line_htf"), ("reversal", "line_htf", "cont_pull")
GOAL = "1日数回(所有者 M200)"


def market():
    p = CACHE / "m1.pkl"
    if not p.exists():
        D.read_m1("USDJPY").to_pickle(p)
    return D.Market("USDJPY", m1=pd.read_pickle(p))


def gated(d, method, **sw):
    """tables.py の pick と同じ(入らない決まり→同じ注文は1回)。d は1つの足の組の行。"""
    d = d[d.method == method] if len(d) else d
    return T.once(T.gate(d, **dict(T.BASE, **sw)))


def total(frames, methods, **sw):
    """frames: 足の組ごとの行の表。2組を合わせて重なりを除く。"""
    out = []
    for m in methods:
        d = pd.concat(frames, ignore_index=True)
        out.append(gated(d, m, **sw))
    return T.once_bar(pd.concat(out, ignore_index=True))
