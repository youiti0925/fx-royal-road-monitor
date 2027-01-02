"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride57 の 139 回に「入るタイミング」の列を付ける。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride58_timing.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride57_state as st  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d58w")
PIP, M, FIVE = st.PIP, st.M, pd.Timedelta("5min")

NOTE = """# experiment only / not traded / AI-assumed (観測専用). Rows and keys = dride57_state.csv (139). No totals. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask (chart side). in_utc = OPEN time of the entry 1m bar.
# Columns up to spike60_max_R use only bars that ended at or before in_utc. The last four (mfe/mae) are AFTER entry. "Trade direction positive". R = R_pips.
# Entry level for the before-entry columns = e = last chart-side 1m close before in_utc (attempts 2-3: equals in_price; attempt 1: in_price is the real side, e differs from it by about the spread).
# "N minutes" before = the last N existing 1m bars (trading minutes; weekends and gaps are skipped).
# pos60 / pos240 / pos1440: place of e inside high-low of the last 60 / 240 / 1440 bars; 0 = the end against the trade (BUY low, SELL high), 1 = the end in the trade direction (stretched).
# ext5_R: (e - adverse extreme) / R, adverse extreme = lowest low (BUY) / highest high (SELL) of the last 12 completed 5m bars (clock-aligned).
# bars_since_5m_low: MINUTES (not bars) from the end of the 5m bar holding that extreme (latest if tied) to in_utc (SELL: the high). Clock minutes.
# last5_body_R: (close - open) of the last completed 5m bar / R. last15_move_R: (e - 1m close 15 bars earlier) / R.
# h1_range24_R: high-low of the last 24 completed 60m bars / R. pos_h1_24: place of e inside it, 0 = adverse end, 1 = trade-direction end (can leave 0..1 if the current unfinished hour already broke out).
# spike60: 1 if any of the last 60 1m bars has high-low >= R_pips (either direction), else 0. spike60_max_pips / spike60_max_R: the largest 1m high-low among them (always filled).
# mfe60_R / mae60_R / mfe240_R / mae240_R: furthest move in favour / against (both >= 0) from in_price within the first 60 / 240 1m bars starting with the entry bar, / R. Price path only: stop, target and exit are ignored."""


def row(q, x):
    sg = 1 if q.side.upper() == "BUY" else -1
    one = x[sg]
    at, R = q.in_utc, float(q.R_pips)
    a = one.index.searchsorted(at)
    past = one.iloc[a - 3000:a]
    assert len(past) == 3000 and past.index[-1] + M <= at
    e = past.Close.iat[-1]

    def place(f):
        hi, lo = f.High.max(), f.Low.min()
        return round(float(((e - lo) if sg > 0 else (hi - e)) / (hi - lo)), 3) + 0.0

    def in_r(v, nd=3):
        return round(float(v / PIP / R), nd) + 0.0

    def bars(dur, n):
        f = past.resample(dur).agg(st.AGG).dropna()
        f = f[f.index + pd.Timedelta(dur) <= at]
        assert len(f) >= n
        return f.iloc[-n:]

    f5, h1 = bars("5min", 12), bars("60min", 24)
    adv = f5.Low if sg > 0 else f5.High
    ext = adv.min() if sg > 0 else adv.max()
    when = adv.index[np.flatnonzero(np.abs(adv.to_numpy() - ext) <= 1e-8)[-1]]
    spike = float((past.High.iloc[-60:] - past.Low.iloc[-60:]).max() / PIP)
    r = {k: getattr(q, k) for k in st.KEY}
    r.update(pos60=place(past.iloc[-60:]), pos240=place(past.iloc[-240:]), pos1440=place(past.iloc[-1440:]),
             ext5_R=in_r(sg * (e - ext)), bars_since_5m_low=int((at - (when + FIVE)) / M),
             last5_body_R=in_r(sg * (f5.Close.iat[-1] - f5.Open.iat[-1])),
             last15_move_R=in_r(sg * (e - past.Close.iat[-16])),
             h1_range24_R=in_r(h1.High.max() - h1.Low.min()), pos_h1_24=place(h1),
             spike60=int(spike >= R - 1e-6), spike60_max_pips=round(spike, 1), spike60_max_R=round(spike / R, 3))
    for n in (60, 240):
        post = one.iloc[a:a + n]
        assert len(post) == n and post.index[0] == at
        fav = sg * ((post.High if sg > 0 else post.Low) - q.in_price)
        bad = -sg * ((post.Low if sg > 0 else post.High) - q.in_price)
        r[f"mfe{n}_R"] = in_r(max(fav.max(), 0))
        r[f"mae{n}_R"] = in_r(max(bad.max(), 0))
    return r


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = st.trades().iloc[:n]
    s = pd.read_csv(st.TAB / "dride57_state.csv", comment="#", usecols=st.KEY, parse_dates=["in_utc"])
    assert len(s) == 139 and len(s.merge(st.trades()[st.KEY], on=st.KEY)) == 139
    m1 = st.load()
    assert m1.index.max() < st.END
    x = st.sides(m1)
    print(f"timing: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    out = pd.DataFrame([row(q, x) for q in d.itertuples(index=False)])
    assert len(out) == len(d) and not out.isna().any().any() and np.isfinite(out.select_dtypes("number")).all().all()
    path = (WORK if n else st.TAB) / "dride58_timing.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        out.to_csv(fh, index=False)
    print(f"timing: {len(out)} {time.time() - t0:.1f}s", file=log, flush=True)
    print("rows", len(out), "columns", len(out.columns), "no blanks", f"{time.time() - t0:.1f}s", path)
    if not n:
        print("check: pos range", out[["pos60", "pos240", "pos1440"]].min().min(), out[["pos60", "pos240", "pos1440"]].max().max(),
              "ext5_R<0:", int((out.ext5_R < 0).sum()), "pos_h1_24 outside 0..1:", int(((out.pos_h1_24 < 0) | (out.pos_h1_24 > 1)).sum()),
              "spike60=1:", int(out.spike60.sum()))


if __name__ == "__main__":
    main()
