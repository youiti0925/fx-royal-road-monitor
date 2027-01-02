"""実験。観測専用 / READY通知不可 / 売買未使用。
tp5:利確 1 を 5 分足の ±2σ にした出方(所有者 M512 の案。資料にない)。exits.py は変えない。
1 回分を出すだけ。合計・勝ち数は出さない。決め事は ASSUMPTIONS.csv の A18〜A22・A29〜A32。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                            # noqa: E402
import pandas as pd                                           # noqa: E402
from exits import EXTRA, GAP, EPS                             # noqa: E402
from signals import PIP                                       # noqa: E402


def m5_bands(d):
    """exits.load の 1 分足から 5 分足の終値(bid c・ask ac)と 20 本のバンド(bid)。end = 閉じる時刻。"""
    m = d.set_index("t")[["c", "ac"]].resample("5min").last().dropna()
    mid, sd = m.c.rolling(20).mean(), m.c.rolling(20).std(ddof=0)
    m["u1"], m["l1"], m["u2"], m["l2"] = mid + sd, mid - sd, mid + 2 * sd, mid - 2 * sd
    m["end"] = m.index + pd.Timedelta(minutes=5)
    return m.reset_index(drop=True)


def closed_index(m5, t):
    """時刻 t(配列)までに閉じた一番新しい 5 分足の番号。"""
    return np.searchsorted(m5.end.values, t, "right") - 1


def one_trade5(d, x, m5, k, side, escape):
    """k = 合図の足。escape = "m1"(1 分足の ±1σ で逃げる)か "m5"(5 分足の ±1σ で逃げる)。"""
    assert escape in ("m1", "m5")
    sg = 1 if side == "buy" else -1
    e = k + 1
    entry = float((d.ao if sg > 0 else d.o).iat[e])
    t, end = d.t.values, m5.end.values
    line5 = m5.u2.values if sg > 0 else -m5.l2.values                # 符号を反転した値
    n0 = int(closed_index(m5, t[e]))
    assert n0 >= 0 and np.isfinite(line5[n0])
    if sg * entry - line5[n0] >= -EPS:                               # A30 見送り
        return dict(reason="skipped_past_target", entry_i=e, entry=entry, exit_i=None, price=None, line=None,
                    pips_cost=None, pips_no_extra=None)
    if sg > 0:
        o, h, l, c = (d[n].values for n in ("o", "h", "l", "c"))
        stop, one, base = x["l2"], x["u1"], x["sma200"]
        c5, one5 = m5.c.values, m5.u1.values
    else:
        o, c = -d.ao.values, -d.ac.values
        h, l = -d.al.values, -d.ah.values
        stop, one, base = -x["u2"], -x["l1"], -x["sma200"]
        c5, one5 = -m5.ac.values, -m5.l1.values
    armed, back = False, None                                        # back = 逃げる時に使った線の値
    p = int(np.searchsorted(end, t[e], "right"))                     # 入った後に閉じる最初の 5 分足

    def done(reason, i, price, line):
        raw = (price - sg * entry) / PIP
        return dict(reason=reason, entry_i=e, entry=entry, exit_i=i, price=float(sg * price),
                    line=None if line is None else float(sg * line),
                    pips_cost=round(raw - EXTRA, 4), pips_no_extra=round(raw, 4))

    for i in range(e, len(d)):
        L, S = stop[i - 1], base[i - 1]
        U = line5[closed_index(m5, t[i])]                            # A29
        if i > e:
            if o[i] < l[i - 1] - EPS and o[i] < S - EPS:
                return done("S13", i, o[i], S)
            if back is not None:
                return done("S11" if escape == "m1" else "S11_m5", i, o[i], back)
        if o[i] <= L + EPS:
            return done("S12_gap", i, o[i], L)
        if i > e and o[i] >= U - EPS:
            return done("TP5_gap", i, o[i], U)
        if l[i] <= L + EPS:                                          # 同じ足なら損切りが先
            return done("S12", i, L, L)
        if h[i] >= U - EPS:
            return done("TP5", i, U, U)
        if i + 1 == len(d):
            return done("data_end", i, c[i], None)
        if t[i + 1] - t[i] >= GAP:
            return done("weekend_gap", i, c[i], None)
        if escape == "m1":
            if not armed:
                armed = bool(c[i] > one[i] + EPS)
            elif c[i] < one[i] - EPS:
                back = one[i]
        else:
            while p < len(end) and end[p] <= t[i + 1] and back is None:
                if not armed:
                    armed = bool(c5[p] > one5[p] + EPS)
                elif c5[p] < one5[p] - EPS:
                    back = one5[p]
                p += 1
    raise AssertionError("足がない")
