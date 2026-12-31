"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride26_exits.csv の 139 回に「入る前の状況」の列と、元の降り方(base)の結果の列を付ける。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride57_state.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

TAB = Path(__file__).resolve().parents[1] / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d57w")
KEY = ["row", "N", "side", "attempt", "in_utc"]
PIP = .01
M, H = pd.Timedelta("1min"), pd.Timedelta("1h")
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}

NOTE = """# experiment only / not traded / AI-assumed (観測専用). Rows and keys = dride26_exits.csv (139): row,N,side,attempt,in_utc. No totals. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask (chart side).
# in_utc is the OPEN time of the 1m bar at which the trade is entered. All before-entry columns use only bars that ended at or before in_utc. "signed" = + is in the trade direction.
# h1_sma20_slope_pips / h4_sma20_slope_pips: 60m SMA20 now minus 5 bars ago / 4h SMA20 now minus 3 bars ago, signed, clock-aligned UTC completed bars (definition copied from dride46_state.py; also used by dride52_state224.py).
# d1_sma20_slope_pips: daily SMA20 now minus 3 bars ago, signed. NEW definition here: a day ends at 17:00 New York (Sunday evening belongs to Monday); only completed days.
# pre_run180_pips: from the furthest far-side price (BUY highest high, SELL lowest low) of the 1m bars of the 180 minutes before in_utc to the last chart-side close before in_utc, signed so + = price came against the trade into the entry (definition of pre_entry_run180_pips in dride54_after.py; there the reference is the chart-side entry price, which is that last close).
# utc_hour: of in_utc. attempt: 1-3. R_pips: copied (|in_price - stop_price|).
# base_pips_dride26: trade-direction (out_price_base - in_price), exactly as counted in dride26_reveal.py. Attempt 1: in_price is the REAL side open (BUY Ask, SELL Bid; dride10_late.py), so the spread is included. Attempts 2-3: in_price is the chart-side 5m close (dride26_exits.py), so the spread is NOT included.
# base_real_pips: the same, but for attempts 2-3 the spread (AskClose - BidClose of the 1m bar whose close is in_price) is added to the entry. entry_spread_added_pips: that amount (0 for attempt 1).
# reason_base: stop / target / life_end (time_utc + 10 days). base_min: end of the exit 1m bar minus in_utc. mf_over_R: mf_pips (dride26: best favourable move before the base exit) / R_pips."""


def trades():
    d = pd.read_csv(TAB / "dride26_exits.csv", comment="#", parse_dates=["in_utc", "out_utc_base"])
    assert len(d) == 139 and not d.duplicated(KEY).any()
    return d


def row(q, m1, x):
    sg = 1 if q.side.upper() == "BUY" else -1
    one = x[sg]
    at = q.in_utc
    a = one.index.searchsorted(at)
    past = one.iloc[max(a - 60 * 24 * 120, 0):a]
    assert past.index[-1] + M <= at
    last = past.Close.iat[-1]

    def signed(v):
        return round(float(sg * v / PIP), 1) + 0.0

    def slope(dur, back):
        f = past.iloc[-60 * 24 * 30:].resample(dur).agg(AGG).dropna()
        f = f[f.index + pd.Timedelta(dur) <= at]
        s = f.Close.rolling(20).mean()
        return signed(s.iat[-1] - s.iat[-1 - back])

    # 日足: ニューヨーク 17 時で区切る
    ny = past.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + 7 * H
    day = past.Close.groupby(ny.normalize()).last()
    now = (at.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + 7 * H).normalize()
    day = day[(day.index < now) & (day.index.dayofweek < 5)]
    s = day.rolling(20).mean()
    assert len(day) >= 23 and not np.isnan(s.iat[-4]), (q.row, q.in_utc, len(day))

    p3 = past[past.index >= at - 3 * H]
    ext = p3.High.max() if sg > 0 else p3.Low.min()

    add = 0.0
    if q.attempt == 1:
        real_open = m1.at[at, "AskOpen" if sg > 0 else "BidOpen"]
        assert abs(real_open - q.in_price) < 6e-4, (q.row, at, real_open, q.in_price)
    else:
        assert abs(last - q.in_price) < 6e-4, (q.row, at, last, q.in_price)
        add = round(float((m1.AskClose.at[past.index[-1]] - m1.BidClose.at[past.index[-1]]) / PIP), 2)
    pips = round(float(sg * (q.out_price_base - q.in_price) / PIP), 2) + 0.0
    r = {k: getattr(q, k) for k in KEY}
    r.update(h1_sma20_slope_pips=slope("60min", 5), h4_sma20_slope_pips=slope("4h", 3),
             d1_sma20_slope_pips=signed(s.iat[-1] - s.iat[-4]), pre_run180_pips=signed(ext - last),
             utc_hour=at.hour, R_pips=q.R_pips, base_pips_dride26=pips, base_real_pips=round(pips - add, 2) + 0.0,
             entry_spread_added_pips=add, reason_base=q.reason_base,
             base_min=int((q.out_utc_base + M - at) / M), mf_over_R=round(float(q.mf_pips / q.R_pips), 2))
    return r


def sides(m1):
    return {sg: m1[[s + k for k in AGG]].set_axis(list(AGG), axis=1) for sg, s in ((1, "Bid"), (-1, "Ask"))}


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = trades().iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    x = sides(m1)
    print(f"state: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = []
    for i, q in enumerate(d.itertuples(index=False)):
        rows.append(row(q, m1, x))
        if (i + 1) % 35 == 0 or i + 1 == len(d):
            print(f"state: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride57_state.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("rows", len(rows), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
