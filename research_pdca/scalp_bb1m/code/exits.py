"""実験。観測専用 / READY通知不可 / 売買未使用。
S10〜S13 の出方を 1 回分だけ出す部品。合計・勝ち数・平均は出さない。決め事は ASSUMPTIONS.csv の A08・A09・A10・A18〜A23。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np                                            # noqa: E402
import pandas as pd                                           # noqa: E402
from signals import DATA, WARM, END, PIP, indicators          # noqa: E402

EXTRA = 0.5                                                   # A09 追加の費用(pips)
GAP = np.timedelta64(60, "m")                                 # A22
EPS = 1e-9
NAMES = dict(Bid="", Ask="a")


def load():
    """bid = o h l c、ask = ao ah al ac。signals.load と同じ行。"""
    parts = []
    for y in (2022, 2023):
        d = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz")
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= WARM) & (d.t < END)])
    d = pd.concat(parts).sort_values("t").reset_index(drop=True)
    return d.rename(columns={f"{s}{n}": p + n[0].lower() for s, p in NAMES.items() for n in ("Open", "High", "Low", "Close")})


def one_trade(d, x, k, side):
    """k = 合図の足。入るのは k+1 の始値。x = 指標(sma200, u1, l1, u2, l2)。前から順に 1 本ずつ見る。"""
    sg = 1 if side == "buy" else -1
    e = k + 1
    entry = float((d.ao if sg > 0 else d.o).iat[e])                  # A07
    if sg * (entry - (x["u2"] if sg > 0 else x["l2"])[k]) >= -EPS:     # A23
        return dict(reason="skipped_past_target", entry_i=e, entry=entry, exit_i=None, price=None, line=None,
                    armed_i=None, back_i=None, pips_cost=None, pips_no_extra=None)
    # 売りは符号を反転して、買いと同じ決まりで見る。買いは bid、売りは ask(A18)
    if sg > 0:
        o, h, l, c = (d[n].values for n in ("o", "h", "l", "c"))
        stop, tgt, one, base = x["l2"], x["u2"], x["u1"], x["sma200"]
    else:
        o, c = -d.ao.values, -d.ac.values
        h, l = -d.al.values, -d.ah.values
        stop, tgt, one, base = -x["u2"], -x["l2"], -x["l1"], -x["sma200"]
    t = d.t.values
    armed = back = None

    def done(reason, i, price, line):
        raw = (price - sg * entry) / PIP
        return dict(reason=reason, entry_i=e, entry=entry, exit_i=i, price=float(sg * price),
                    line=None if line is None else float(sg * line), armed_i=armed, back_i=back,
                    pips_cost=round(raw - EXTRA, 4), pips_no_extra=round(raw, 4))

    for i in range(e, len(d)):
        L, U, S = stop[i - 1], tgt[i - 1], base[i - 1]                # A08 1本前に確定した値
        if i > e:                                                     # 始値で起きること
            if o[i] < l[i - 1] - EPS and o[i] < S - EPS:              # S13 (A21)
                return done("S13", i, o[i], S)
            if back is not None:                                      # S11 (A20)
                return done("S11", i, o[i], one[back])
        if o[i] <= L + EPS:                                           # A19
            return done("S12_gap", i, o[i], L)
        if i > e and o[i] >= U - EPS:
            return done("S10_gap", i, o[i], U)
        if l[i] <= L + EPS:                                           # S12(同じ足なら損切りが先 A08)
            return done("S12", i, L, L)
        if h[i] >= U - EPS:                                           # S10
            return done("S10", i, U, U)
        if i + 1 == len(d):
            return done("data_end", i, c[i], None)
        if t[i + 1] - t[i] >= GAP:                                    # A10・A22
            return done("weekend_gap", i, c[i], None)
        if armed is None:
            if c[i] > one[i] + EPS:
                armed = i
        elif c[i] < one[i] - EPS:
            back = i
    raise AssertionError("足がない")
