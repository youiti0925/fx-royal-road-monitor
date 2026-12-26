"""38回目: 5分足にした時の、言葉に無い読みの回数。成績は計算しない。結果は readings.csv。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "big_wave/code"))
import numpy as np
import pandas as pd

import counts as C
import finder as F
import record as Rc
import rules as Q
import shapes as S


def main():
    j = Q.load()
    rows = [("新しい基本(本数は15分足の時のまま)", j, {})]
    real = Rc.wall_ahead

    def wall15(book, T, sign, entry, atr):
        m15 = book.bars["M15"]
        return real(book, T, sign, entry, float(m15.atr.values[np.searchsorted(m15.end.values, T, side="right") - 1]))

    out = [dict(何=a, 版=v, **C.stats(j.book.P, b.choose(s, **k))) for a, b, k in rows for v, s in C.VER]
    Rc.wall_ahead = wall15
    j.cache.clear()
    out += [dict(何="すぐ先の壁だけ15分足の ATR で測る", 版=v, **C.stats(j.book.P, j.choose(s))) for v, s in C.VER]
    Rc.wall_ahead = real
    F.PIVOT, F.GAP, F.MINLEN, F.MAXLEN, F.WAIT = (3 * x for x in (F.PIVOT, F.GAP, F.MINLEN, F.MAXLEN, F.WAIT))
    S.K, S.GAP = 3 * S.K, 3 * S.GAP
    S.pivots.__defaults__ = (S.K,)
    Rc.CRISIS_BARS, Rc.CONV_BARS = 3 * Rc.CRISIS_BARS, 3 * Rc.CONV_BARS
    k = Q.load()
    out += [dict(何="形の本数を3倍(15分足の時と同じ時間)", 版=v, **C.stats(k.book.P, k.choose(s))) for v, s in C.VER]
    d = pd.DataFrame(out)
    d.to_csv(HERE / "readings.csv", index=False, encoding="utf-8-sig")
    print(d[["何", "版", "場面", "回数"]].to_string(index=False))


if __name__ == "__main__":
    main()
