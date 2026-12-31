"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride60 の 2 倍以上 91 回に、入る時に分かる「伸びた先で入ったか」の数字を付ける。止める条件ではない。結果は読まない。
  python -B research_pdca/v9_maride/code/dride65_cols.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_scenes as sc  # noqa: E402

NOTE = """# experiment only / not traded / AI-assumed. Entry-time numbers only (no filter, no outcome columns, no totals).
# rows: dride60_scenes.csv status=ok and rr>=2 (91). BUY Bid bars, SELL Ask; only 5m/60m bars completed by in_utc. "Trade side +" = up for BUY, down for SELL. in_price includes the spread as in dride60 (so it is about one spread away from the bar closes).
# ATR = simple mean of the true range of the last 14 completed bars (5m or 60m). stretch_m5 / stretch_h1: (in_price - SMA20) / ATR, trade side +.
# run: walk back on 5m closes from the entry bar, keeping the best starting point (lowest close for BUY); stop when an earlier close is >= 0.5 x 5m ATR above that point (a pull-back that big). run_pips: entry bar close - that start close (trade side). run_bars: bars after the start bar. run_atr: run_pips / 5m ATR.
# box_dist_pips / box_dist_atr: in_price beyond the broken edge of the 6-bar box (BUY box_top, SELL box_bot), in pips and 5m ATRs.
# R_pips, rr: as dride60. signal_bar_range_atr: high-low of the signal 60m bar / 60m ATR (the ATR includes that bar).
# ext_from_extreme: pips from in_price to the highest high (BUY) / lowest low (SELL) of the last 12 completed 5m bars; 0 = entered at the extreme, negative = in_price beyond it (spread)."""


def atr(f, n):
    pc = f.Close.shift()
    tr = np.maximum(f.High, pc) - np.minimum(f.Low, pc)
    return float(tr.iloc[n - 14:n].mean())


def row(q, m5, h1):
    sg = 1 if q.side == "BUY" else -1
    n = m5.index.searchsorted(q.in_utc - sc.FIVE, side="right")
    k = h1.index.searchsorted(q.in_utc - sc.H, side="right")
    assert m5.index[n - 1] + sc.FIVE == q.in_utc
    a5, a1 = atr(m5, n), atr(h1, k)
    e = q.in_price
    y = sg * m5.Close.to_numpy()[:n]
    i = start = n - 1
    low = y[i]
    for j in range(n - 2, -1, -1):
        if y[j] < low:
            low, start = y[j], j
        elif y[j] - low >= .5 * a5 - sc.EPS:
            break
    run = y[i] - low
    s = h1.index.get_loc(q.signal_utc - sc.H)
    last = m5.iloc[n - 12:n]
    ext = last.High.max() if sg > 0 else last.Low.min()
    box = sg * (e - (q.box_top if sg > 0 else q.box_bot))

    def r(v, d=2):
        return round(float(v), d) + 0.0

    return dict(side=q.side, in_utc=q.in_utc,
                stretch_m5=r(sg * (e - m5.Close.iloc[n - 20:n].mean()) / a5),
                stretch_h1=r(sg * (e - h1.Close.iloc[k - 20:k].mean()) / a1),
                run_pips=r(run / sc.PIP, 1), run_bars=int(i - start), run_atr=r(run / a5),
                box_dist_pips=r(box / sc.PIP, 1), box_dist_atr=r(box / a5),
                R_pips=q.R_pips, rr=q.rr,
                signal_bar_range_atr=r((h1.High.iat[s] - h1.Low.iat[s]) / a1),
                ext_from_extreme=r(sg * (ext - e) / sc.PIP, 1))


def main():
    d = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["in_utc", "signal_utc"])
    d = d[(d.status == "ok") & (d.rr >= 2)].sort_values(["in_utc", "side"]).reset_index(drop=True)
    assert len(d) == 91
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    fr = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        fr[side] = [one.resample(rule).agg(sc.AGG).dropna() for rule in ("5min", "60min")]
    t = pd.DataFrame([row(q, *fr[q.side]) for q in d.itertuples(index=False)])
    with open(sc.TAB / "dride65_cols.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        t.to_csv(fh, index=False)
    print("rows", len(t))
    print(t.drop(columns=["side", "in_utc"]).agg(["median", "min", "max"]).T.to_string())


if __name__ == "__main__":
    main()
