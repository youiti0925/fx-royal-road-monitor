"""後ろの足を使っていないかの試験。8件について、(1) 判断の時で1分足を切る、(2) 判断の時より後を作り物の値にする、
の2通りで作り直し、その時までの一覧が全部同じかを見る。 python truncate.py 作業フォルダ"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import scan as S
import tables as T

SEED = 20261228
WANT = (("H4>M15", "reversal", "break"), ("H4>M15", "reversal", "return"), ("H1>M5", "reversal", "break"),
        ("H4>M15", "cont", "break"), ("H1>M5", "cont", None), ("H4>M15", "cont_pull", None), ("H4>M15", "line_htf", "touch1"),
        ("M15>M5", "line_htf", None), ("H1>M15", "line_ltf", None))


def scramble(full, cut, rng):
    """cut より後の1分足を、乱数の値に置きかえる(時刻は同じ)。"""
    m = full.copy()
    k = (m.t >= cut).values
    last = m.c.values[~k][-1]
    n = int(k.sum())
    c = last + np.cumsum(rng.normal(0, 0.03, n))
    o = np.r_[last, c[:-1]]
    for name, x in (("o", o), ("c", c), ("h", np.maximum(o, c) + rng.random(n) * 0.02),
                    ("l", np.minimum(o, c) - rng.random(n) * 0.02), ("ac", c + rng.random(n) * 0.02)):
        m.loc[k, name] = x
    return m


def same(a, b, cut):
    a = a[pd.to_datetime(a.time) <= cut].reset_index(drop=True)
    b = b[pd.to_datetime(b.time) <= cut].reset_index(drop=True)
    if len(a) != len(b):
        return False, len(a)
    b = b.reindex(columns=a.columns)
    try:
        pd.testing.assert_frame_equal(a, b, check_dtype=False, check_exact=False, atol=1e-6, rtol=0)
    except AssertionError:
        return False, len(a)
    return True, len(a)


def main(folder):
    cache, rng = T.Cache(folder), np.random.default_rng(SEED)
    full = D.read_m1("USDJPY")
    out = []
    for lad, method, etype in WANT:
        htf, ltf = lad.split(">")
        allrows = cache.get("USDJPY", (lad,))
        d = T.pick(cache, "USDJPY", (lad,), method)
        if etype:
            d = d[d.etype == etype]
        if not len(d):
            d = allrows[(allrows.method == method) & (allrows.pull_over == 0)]
        search = "cont" if method == "cont_pull" else method  # 旗・三角は cont の探し方で出る
        r = d.sort_values("time").iloc[int(rng.integers(len(d)))]
        cut = pd.Timestamp(r.time)
        ref = allrows[allrows.method == method]
        for kind, mk in (("切る", D.Market(cut=cut)), ("後ろを作り物に", D.Market(m1=scramble(full, cut, rng)))):
            got = S.find(mk, htf, ltf, methods=(search,))
            got = got[got.method == method] if len(got) else got
            ok, n = same(ref, got, cut)
            present = bool(len(got)) and bool(((got.time == r.time) & (got.side == r.side) & (got.etype == r.etype)).any())
            out.append(dict(ladder=lad, method=method, etype=r.etype, side=r.side, time=r.time, test=kind,
                            rows_until_then=n, all_rows_same=ok, chosen_row_present=present))
            print(out[-1], flush=True)
    pd.DataFrame(out).to_csv(D.STUDY / "tables/truncation.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main(sys.argv[1])
