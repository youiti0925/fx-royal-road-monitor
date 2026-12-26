"""55回目: 1つの切り替えの組と通貨について、数える入りの行を pickle に書く。成績は計算しない。判断の足より後は読まない。
    SW_OVERRIDE / SW_PAIR を付けて   python collect.py small 出力.pkl
    BW_OVERRIDE / BW_PAIR を付けて   python collect.py big 出力.pkl
bottom = 押しの一番深い足の中で、一番端を付けた1分足の時刻(「別々の押し」を数える印)。"""
import pickle
import sys
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
LADDERS = ["P05", "S3", "S4", "P15", "S2", "S1", "S6"]


def bottom_time(m1, start, end, up):
    a, b = np.searchsorted(m1.t.values, [start, end])
    v = m1.l.values[a:b] if up else m1.h.values[a:b]
    return str(pd.Timestamp(m1.t.values[a + int(np.argmin(v) if up else np.argmax(v))]))


def small_one(name):
    import candidates as C, data, rules, run
    bars = data.load_bars()
    ctx, pairs = rules.Ctx(bars), {}
    got, funnel = run.evaluate(bars, ctx, name, pairs)
    P = pairs[name]
    e = bars[P.entry]
    for rows in got.values():
        for r in rows:
            L = r["low_i"]
            r["bar_tf"] = P.entry
            r["bottom"] = bottom_time(bars["M1"], e.t.values[L], e.end.values[L], r["s"] > 0)
    return name, got, funnel


def small():
    sys.path.insert(0, str(RESEARCH / "small_wave/code"))
    import choose, data
    data.load_bars()
    with get_context("fork").Pool(4) as p:
        got = p.map(small_one, LADDERS, chunksize=1)
    per = {k: {n: d[k] for n, d, _ in got} for k in ("near", "far")}
    return dict(pool={k: choose.pool({n: pd.DataFrame(v) for n, v in per[k].items()}) for k in per}, funnel={n: f for n, _, f in got})


def big():
    sys.path.insert(0, str(RESEARCH / "big_wave/code"))
    import finder as F, rules as Q
    P, bars, _, rows = F.load()
    J = Q.Judge(P, bars, rows)
    out = {}
    e, m1 = J.book.bars["E"], J.book.bars["M1"]
    for name, sell, target in (("ver1", False, "wave"), ("ver2", True, "wave"), ("ver1_near", False, "h4last"), ("ver2_near", True, "h4last")):
        d = J.choose(sell, target=target)
        d = d.assign(bottom=[bottom_time(m1, e.t.values[r.low_i], e.end.values[r.low_i], r.side == "long") for r in d.itertuples()])
        out[name] = d
    return out


if __name__ == "__main__":
    kind, path = sys.argv[1], sys.argv[2]
    Path(path).write_bytes(pickle.dumps(small() if kind == "small" else big()))
