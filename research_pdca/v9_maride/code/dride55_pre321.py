"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
321 回(dride51 の 224 回 + dride53 の 97 回)に「入る前の 1 分足の止まり方」の列を付ける。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride55_pre321.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride48_delayed import END, KEY, M, PIP, TAB, entries, load  # noqa: E402

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d55w")
FIVE = pd.Timedelta("5min")

NOTE = """# experiment only / not traded / AI-assumed (観測専用). 321 rows = the 224 keys of dride51_timeexit.csv + the 97 of dride53. FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask. No totals.
# keys: row,N,scene_side,side,rng_rule,entry_utc. group: used128 / pictured96 / never97. real_pips, reason: original exit, copied (224: real_orig_pips, orig_reason; 97: dride53_results).
# All pre_* columns use only 1m bars that ended at or before cut = entry_utc - 1 minute, i.e. the ENTRY BAR (ending at entry_utc) IS NOT USED. "last close" = close of the last bar before the entry bar.
# pre15_against_pips / pre30_against_pips: (close of the last bar ended at or before cut-15 / cut-30 minutes) minus last close, in the trade direction reversed: BUY = start - last; SELL = last - start. Positive = price had been moving against the trade.
# pre15_range_pips: highest high minus lowest low of the bars inside the 15 minutes before cut.
# pre_last_extreme_min: among the bars inside the 60 minutes before cut, minutes from the end of the bar with the most adverse price (BUY lowest low, SELL highest high; the latest if tied) to entry_utc (smallest possible = 1).
# pre_bounce_pips: how far the last close is back from that extreme, in the trade direction (>= 0).
# m5_against_bars: number of consecutive 5m bars (clock-aligned, ended at or before cut), counted back from the latest, coloured against the trade (BUY: close < open; SELL: close > open); a flat bar stops the count."""


def rows321():
    a = entries()
    a = a.assign(real_pips=a.real_orig_pips, reason=a.orig_reason)[KEY + ["group", "real_pips", "reason"]]
    b = pd.read_csv(TAB / "dride53_results.csv", comment="#", usecols=KEY + ["real_pips", "reason"], dtype=str).assign(group="never97")
    g = pd.read_csv(TAB / "dride51_timeexit.csv", comment="#", usecols=KEY, dtype=str).drop_duplicates()
    d = pd.concat([a, b[a.columns]], ignore_index=True)
    assert len(g) == len(a) == 224 and len(a.merge(g, on=KEY)) == 224 and len(b) == 97 and len(d) == 321 and not d.duplicated(KEY).any()
    return d


def row(q, x):
    sg = 1 if q.side == "BUY" else -1
    at = pd.Timestamp(q.entry_utc)
    cut = at - M
    past = x.iloc[x.index.searchsorted(cut - pd.Timedelta("24h")):x.index.searchsorted(cut)]
    assert past.index[-1] + M <= cut
    last = past.Close.iat[-1]

    def pips(v):
        return round(float(v / PIP), 1) + 0.0

    def inside(n):
        return past[past.index >= cut - n * M]

    def against(n):
        return pips(sg * (past.Close[past.index + M <= cut - n * M].iat[-1] - last))

    w15, w60 = inside(15), inside(60)
    adv = w60.Low if sg > 0 else w60.High
    ext = adv.min() if sg > 0 else adv.max()
    when = adv.index[np.flatnonzero(np.abs(adv.to_numpy() - ext) <= 1e-8)[-1]]
    f = past.resample("5min").agg(dict(Open="first", Close="last")).dropna()
    f = f[f.index + FIVE <= cut]
    bad = (sg * (f.Close - f.Open)).to_numpy()[::-1] < -1e-8
    r = {k: getattr(q, k) for k in KEY}
    r.update(group=q.group, pre15_against_pips=against(15), pre30_against_pips=against(30),
             pre15_range_pips=pips(w15.High.max() - w15.Low.min()),
             pre_last_extreme_min=int((at - (when + M)) / M), pre_bounce_pips=pips(sg * (last - ext)),
             m5_against_bars=int(len(bad) if bad.all() else np.argmin(bad)),
             real_pips=q.real_pips, reason=q.reason)
    return r


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = rows321().iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = {side: m1[[s + k for k in ("Open", "High", "Low", "Close")]].set_axis(["Open", "High", "Low", "Close"], axis=1)
            for side, s in (("BUY", "Bid"), ("SELL", "Ask"))}
    print(f"pre321: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = [row(q, data[q.side]) for q in d.itertuples(index=False)]
    path = (WORK if n else TAB) / "dride55_pre321.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print(f"pre321: {len(rows)} {time.time() - t0:.1f}s", file=log, flush=True)
    print("rows", len(rows), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
