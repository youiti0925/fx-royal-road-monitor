"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride44_exits.csv の 128 回(読むのはキーと entry_price の列だけ)に、5 分足の「階段」を測る列を付けた表を作る。
使うのは entry_utc までに終わった足だけ。出口・結果の列は読み込まない。合計・勝ち数・勝率は出さない。
「unused」の組はまだ入れていない(どの行を指すかが未確定)。
  python -B research_pdca/v9_maride/code/dride47_cols.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

TAB = Path(__file__).resolve().parents[1] / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d47w")
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
PIP, EPS = .01, 1e-8
M, FIVE, H3, H6 = (pd.Timedelta(v) for v in ("1min", "5min", "180min", "6h"))
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}

NOTE = """# experiment only / not traded / AI-assumed; information only, not a filter (観測専用). group=used128: rows = dride44_exits.csv (128). The unused group is not in this file yet. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask. No totals.
# keys: row,N,scene_side,side,rng_rule,entry_utc (UTC). "signed" = + is in the trade direction, so a 5m staircase against the trade is negative. All columns use only bars closed at or before entry_utc; 5m bars are clock-aligned UTC; only existing bars are counted (gaps skipped).
# m5_sma20_slope12_pips (signed): SMA20 of 5m closes at the last closed bar minus its value 12 bars earlier. m5_close_vs_sma20_pips (signed): last closed 5m close minus that SMA20.
# m5_frac_against_36: share (0..1) of the last 36 closed 5m bars whose close is against the trade vs the previous close (unchanged close is not against). HIGH = against.
# m5_run_against_pips_180: move from the last 5m close known 180 minutes before entry_utc to the last closed 5m close; NOT signed like the others: positive = moved against the trade. m5_eff_180 (0..1): |that net move| / sum of |5m close-to-close moves| over the same window; 1 = straight line (either direction).
# swings: 5m bar high (low) strictly above (below) the highs (lows) of the 3 bars on each side; confirmed when the 3rd later bar has closed; searched in the 30 days (of 1m rows: 43200) before entry.
# n_swings_with_trend_against: counted back from the latest confirmed swings, number of consecutive steps in which BOTH the swing high and the swing low continue against the trade (SELL: higher high and higher low than the one before; BUY: lower and lower). = the smaller of the two unbroken runs; 0 = none. HIGH = longer staircase against.
# min_since_last_break: minutes from the end of the last closed 5m bar (within the last 6h) whose close was beyond, in the trade direction, the swing that was the latest confirmed one AT THAT BAR (SELL: close below swing low; BUY: close above swing high); blank if none.
# min_since_break_latest_swing: same, but one fixed level = the latest confirmed swing at entry, looking only at bars after that swing bar, last 6h; blank if none.
# min_since_extreme_180: minutes from the end of the 1m bar with the most adverse price of the last 180 minutes (SELL: highest high; BUY: lowest low; latest one if tied) to entry_utc.
# pullback_from_extreme_pips (signed, >= 0): entry_price minus that extreme, in the trade direction."""


def row(q, data):
    sg = 1 if q.side == "BUY" else -1
    one, five = data[q.side]
    at, e = pd.Timestamp(q.entry_utc), float(q.entry_price)
    a = one.index.searchsorted(at)
    past = one.iloc[max(a - 60 * 24 * 30, 0):a]
    assert past.index[-1] + M <= at and abs(past.Close.iat[-1] - e) < 2e-5, (q.row, q.N, q.entry_utc)
    f = past.resample("5min").agg(AGG).dropna()
    f = f[f.index + FIVE <= at]
    c, hi, lo, end = f.Close.to_numpy(), f.High.to_numpy(), f.Low.to_numpy(), f.index + FIVE
    n = len(f)

    def pips(v):
        return round(float(v / PIP), 1) + 0.0

    sma = f.Close.rolling(20).mean()
    d36 = sg * np.diff(c[-37:])
    assert len(d36) == 36
    k = end.searchsorted(at - H3, side="right") - 1
    path = np.abs(np.diff(c[k:])).sum()

    def swings(v):
        """v の山の位置(前後 3 本より厳密に高い)。3 本あとの足が終わっている物だけ。"""
        return [i for i in range(3, n - 3) if v[i] > max(v[i - 3:i].max(), v[i + 1:i + 4].max()) + EPS]

    highs, lows = swings(hi), swings(-lo)

    def run(idx, v):
        m = 0
        while m + 1 < len(idx) and -sg * (v[idx[-1 - m]] - v[idx[-2 - m]]) > EPS:
            m += 1
        return m

    # 取引の向きに抜ける相手: SELL は谷、BUY は山
    idx, level = (highs, hi) if sg > 0 else (lows, lo)

    def since(found):
        return "" if found is None else int((at - end[found]) / M)

    first = end.searchsorted(at - H6)
    asof = fixed = None
    for t in range(n - 1, first - 1, -1):
        p = np.searchsorted(idx, t - 3, side="right") - 1  # 足 t の終わりまでに決まっていた物(i+3<=t)
        if asof is None and p >= 0 and idx[p] < t and sg * (c[t] - level[idx[p]]) > EPS:
            asof = t
        if fixed is None and t > idx[-1] and sg * (c[t] - level[idx[-1]]) > EPS:
            fixed = t

    w = past[past.index >= at - H3]
    adv = w.Low if sg > 0 else w.High
    ext = adv.min() if sg > 0 else adv.max()
    when = adv.index[np.flatnonzero(np.abs(adv.to_numpy() - ext) <= EPS)[-1]]

    r = {key: getattr(q, key) for key in KEY}
    r.update(group=q.group,
             m5_sma20_slope12_pips=pips(sg * (sma.iat[-1] - sma.iat[-13])),
             m5_close_vs_sma20_pips=pips(sg * (c[-1] - sma.iat[-1])),
             m5_frac_against_36=round(float((d36 < -EPS).mean()), 3),
             m5_run_against_pips_180=pips(-sg * (c[-1] - c[k])),
             m5_eff_180=round(float(abs(c[-1] - c[k]) / path), 3) if path > 0 else "",
             n_swings_with_trend_against=min(run(highs, hi), run(lows, lo)),
             min_since_last_break=since(asof), min_since_break_latest_swing=since(fixed),
             min_since_extreme_180=int((at - (when + M)) / M),
             pullback_from_extreme_pips=pips(sg * (e - ext)))
    return r


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = pd.read_csv(TAB / "dride44_exits.csv", comment="#", usecols=KEY + ["entry_price"], dtype=str)
    assert len(d) == 128
    d = d.assign(group="used128").iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = {}
    for side, s in (("BUY", "Bid"), ("SELL", "Ask")):
        data[side] = (m1[[s + k for k in AGG]].set_axis(list(AGG), axis=1), None)
    print(f"cols: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = []
    for i, q in enumerate(d.itertuples(index=False)):
        rows.append(row(q, data))
        if (i + 1) % 16 == 0 or i + 1 == len(d):
            print(f"cols: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride47_cols.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("rows", len(rows), "columns", len(rows[0]), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
