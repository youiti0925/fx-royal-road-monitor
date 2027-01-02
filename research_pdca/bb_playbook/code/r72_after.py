"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 72 回:r68_all の 152 回に、入った後の最初の動きを 1 回ずつ記録する。合計・勝率は出さない。止める条件ではない。
  python -B research_pdca/bb_playbook/code/r72_after.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r69_cols as K                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI = K.TAB, K.MI
TS = (15, 30, 60, 120)
NOTE = (
    "# experiment only / not traded / AI-assumed. Information only (not a filter). All rows of r68_all.csv; result columns "
    "are not read. BUY uses Bid, SELL Ask. 1m bars opening in [entry_utc, entry_utc+t) minutes; all values are in "
    "multiples of stop_pips.\n"
    "# mfe_t: best move in favour (>=0, from 1m high; sell: low). mae_t: worst move against (>=0, written positive). "
    "close_t: close of the last 1m bar in the window minus entry, in the trade's direction. mfe/mae/close are raw price "
    "moves over the whole window: they are NOT cut at the stop or at the target. bars_120: number of 1m bars found in "
    "the 120m window.\n"
    "# stopped_before_t: a 1m bar in the window reaches the stop. min_to_stop: minutes from entry_utc to the open of the "
    "first such bar, looked for within 120m only (empty = not reached in 120m).\n"
    "# first_5m_swing_ok: 5m swing low (sell: high) = low < the 2 bars before and <= the 2 bars after. prev = the last "
    "one known at entry (2nd bar after closed <= entry_utc). yes if a swing low whose bar starts >= entry_utc and is "
    "known <= entry_utc+60m is higher than prev (sell: lower). first_5m_swing_utc = time it became known (end of the "
    "2nd bar after). Not cut at the stop.\n"
    "# new_extreme_30: a 1m close in [entry_utc, entry_utc+30m) is above the highest high (sell: below the lowest low) "
    "of 1m bars opening in [entry_utc-60m, entry_utc).\n")


def known_swings(f, sg):
    """5 分足の谷(売りは山)。-> (足の開始時刻, 分かる時刻, sg を掛けた値)。"""
    v = f.l.values if sg > 0 else -f.h.values
    return [(f.index[k], f.index[k + 2] + 5 * MI, v[k]) for k in range(2, len(v) - 2)
            if v[k] < v[k - 2:k].min() and v[k] <= v[k + 1:k + 3].min()]


def one(c, q):
    sg = 1 if q.side.lower() == "buy" else -1
    px = c.px[sg]
    w = px.iloc[c.at(q.t):c.at(q.t + 120 * MI)]
    assert len(w) and w.index[0] >= q.t
    mins = (w.index - q.t) / MI
    good = sg * ((w.h if sg > 0 else w.l).values - q.entry_price) * 100
    bad = -sg * ((w.l if sg > 0 else w.h).values - q.entry_price) * 100
    close = sg * (w.c.values - q.entry_price) * 100
    hit = (w.l.values <= q.stop_price) if sg > 0 else (w.h.values >= q.stop_price)
    first = float(mins[hit][0]) if hit.any() else None
    r = {k: getattr(q, k) for k in K.KEYS}
    for t in TS:
        m = mins < t
        assert m.any()
        r[f"mfe_{t}"] = round(max(good[m].max(), 0) / q.stop_pips, 2)
        r[f"mae_{t}"] = round(max(bad[m].max(), 0) / q.stop_pips, 2)
        r[f"close_{t}"] = round(close[m][-1] / q.stop_pips, 2)
    for t in TS:
        r[f"stopped_before_{t}"] = "yes" if first is not None and first < t else "no"
    r["min_to_stop"] = "" if first is None else int(first)

    f = c.m5[sg]
    f = f.iloc[int(f.index.searchsorted(q.t - pd.Timedelta(days=4))):int(f.index.searchsorted(q.t + 60 * MI))]
    sw = known_swings(f, sg)
    prev = [v for _, k, v in sw if k <= q.t]
    assert prev
    ok = [k for s, k, v in sw if s >= q.t and k <= q.t + 60 * MI and v > prev[-1] + 1e-9]
    r["first_5m_swing_ok"] = "yes" if ok else "no"
    r["first_5m_swing_utc"] = ok[0] if ok else ""

    b = px.iloc[c.at(q.t - 60 * MI):c.at(q.t)]
    assert len(b) and b.index[-1] < q.t
    level = sg * (b.h.max() if sg > 0 else b.l.min())
    r["new_extreme_30"] = "yes" if (sg * w.c.values[mins < 30] > level + 1e-9).any() else "no"
    r["bars_120"] = len(w)
    return r


def main():
    c = K.R.Ctx()
    out = pd.DataFrame([one(c, q) for q in K.table().itertuples(index=False)])
    assert len(out) == 152 and not out.duplicated(K.KEYS).any()
    with open(TAB / "r72_after.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE)
        out.to_csv(fh, index=False)
    print("rows", len(out), "fewer_than_110_bars", int((out.bars_120 < 110).sum()), "min_bars", int(out.bars_120.min()))


if __name__ == "__main__":
    main()
