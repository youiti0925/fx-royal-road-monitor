"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
流れ = 日足の20本平均。乗る = 60分足が20本平均を上に(売りは下に)抜け直して閉じた足。降りる = また割って閉じた足(時刻だけ)。
勝ち負け・結果は書かない。決まりは全部 AI の仮定。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
import picture_gate  # noqa: E402

HEADER = (
    "# AI-assumed rules, no outcomes. Sell = mirror of buy. Prices: Bid bars; buy entry = Ask close, sell entry = Bid close; "
    "buy stops/targets use Bid low/high, sell stops use Ask high, sell targets Bid low. Days = UTC calendar days of Bid 1m bars "
    "(Saturday skipped, Sunday belongs to Monday). All times = 60m bar CLOSE time (bar start + 60m); *_utc / *_jst. "
    "Daily flow (days closed before entry time only): last close > SMA20 and SMA20 > its value 5 closed days earlier. "
    "Get-on: first 60m Bid close above SMA20(60m) after >=1 close below it (equal closes neither end nor start a run), "
    "flow up at that bar; if flow is not up at that cross, no entry until a new close-below run. "
    "pl = lowest Bid low (sell: highest Ask high) of the close-below run + crossing bar; pull_bars = bars in the run "
    "excluding the crossing bar; pull_depth_pips = max over run+crossing bars of SMA20 - low; entry_above_pl_pips = entry - pl; "
    "slope20_5bars_pips = SMA20 now - 5 bars earlier (signed in trade direction); above75 = entry beyond SMA75 (o/x); "
    "daily_sma20_dist_pips = entry - last closed daily SMA20 (signed); nth = get-on number since daily flow turned on. "
    "p1 = pl - 2 pips; p2 = lowest low of last 24 closed 60m bars - 2 pips; p3 = lowest low of last 2 closed days + today so far "
    "- 2 pips. g1 = highest high of last 20 closed days; g2 = highest high of last 120 closed 60m bars (both incl. entry bar "
    "where 60m; blank if < 5 pips beyond entry). rr_/ok2x_ by scripts/picture_gate.py (blank target: rr blank, ok2x 0). "
    "ride_off_time = close time of first later 60m bar closing back beyond SMA20 (time only; blank if none before 2024-02-01).\n")
STOPS, TARGETS = ("p1", "p2", "p3"), ("g1", "g2")


def day_of(t):
    """UTC の日付。日曜は月曜に入れる(t は DatetimeIndex)。"""
    d = t.floor("D")
    return d + pd.to_timedelta(np.where(d.dayofweek == 6, 1, 0), unit="D")


def frames(m1):
    agg = {"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last",
           "AskHigh": "max", "AskClose": "last"}
    b = m1.resample("60min").agg(agg).dropna()
    b["s20"] = b.BidClose.rolling(20).mean()
    b["s75"] = b.BidClose.rolling(75).mean()
    m = m1[m1.index.dayofweek != 5]
    d = m.groupby(day_of(m.index)).agg(agg)
    d["s20"] = d.BidClose.rolling(20).mean()
    return b, d


def build(m1):
    b, d = frames(m1)
    s20, s75, c = b.s20.to_numpy(), b.s75.to_numpy(), b.BidClose.to_numpy()
    low = {1: b.BidLow.to_numpy(), -1: b.AskHigh.to_numpy()}     # 損切り側
    high = {1: b.BidHigh.to_numpy(), -1: b.BidLow.to_numpy()}    # 利確側
    dlow = {1: d.BidLow.to_numpy(), -1: d.AskHigh.to_numpy()}
    dhigh = {1: d.BidHigh.to_numpy(), -1: d.BidLow.to_numpy()}
    dc, ds = d.BidClose.to_numpy(), d.s20.to_numpy()
    ct = b.index + pd.Timedelta("60min")                          # 足が閉じる時刻
    nd = d.index.searchsorted(day_of(ct))                         # 閉じた日の数
    bday = day_of(b.index)
    worst = {1: np.min, -1: np.max}
    best = {1: np.max, -1: np.min}
    rows = []
    for sg in (1, -1):
        run, nth = None, 0
        for i in range(len(b)):
            k = nd[i] - 1
            flow = k >= 24 and sg * (dc[k] - ds[k]) > 0 and sg * (ds[k] - ds[k - 5]) > 0
            if not flow:
                nth = 0
            if not np.isfinite(s20[i]):
                continue
            side = sg * (c[i] - s20[i])
            if side < 0:
                if run is None:
                    run = i
                continue
            if side == 0 or run is None:
                continue
            start, run = run, None
            if not flow or i < 79:
                continue
            nth += 1
            entry = round(float(b.AskClose.iloc[i] if sg > 0 else c[i]), 3)
            seg = low[sg][start:i + 1]
            j = start + int(np.argmin(sg * seg))
            pl = low[sg][j]
            today = low[sg][max(0, i - 47):i + 1][bday[max(0, i - 47):i + 1] == day_of(ct[i:i + 1])[0]]
            base = {"p1": pl, "p2": worst[sg](low[sg][i - 23:i + 1]),
                    "p3": worst[sg](np.r_[dlow[sg][nd[i] - 2:nd[i]], today])}
            later = np.nonzero(sg * (c[i + 1:] - s20[i + 1:]) < 0)[0]
            off = ct[i + 1 + later[0]] if len(later) else pd.NaT
            jst = pd.Timedelta("9h")
            r = dict(side="BUY" if sg > 0 else "SELL", time_utc=ct[i], time_jst=ct[i] + jst, entry=entry,
                     pl=round(float(pl), 3), pl_time_utc=ct[j], pull_bars=i - start,
                     pull_depth_pips=round(float(100 * np.max(sg * (s20[start:i + 1] - seg))), 1),
                     entry_above_pl_pips=round(100 * sg * (entry - pl), 1),
                     slope20_5bars_pips=round(100 * sg * (s20[i] - s20[i - 5]), 2),
                     sma75=round(float(s75[i]), 3), above75="○" if sg * (entry - s75[i]) > 0 else "×",
                     daily_sma20_dist_pips=round(100 * sg * (entry - ds[k]), 1), nth=nth)
            stop = {}
            for p in STOPS:
                stop[p] = round(float(base[p] - sg * 0.02), 3)
                r[p], r[p + "_pips"] = stop[p], round(100 * sg * (entry - stop[p]), 1)
            tv = {"g1": best[sg](dhigh[sg][max(0, nd[i] - 20):nd[i]]),
                  "g2": best[sg](high[sg][max(0, i - 119):i + 1])}
            for g in TARGETS:
                far = round(100 * sg * (tv[g] - entry), 1) >= 5
                r[g] = round(float(tv[g]), 3) if far else np.nan
                r[g + "_pips"] = round(100 * sg * (tv[g] - entry), 1) if far else np.nan
            for p in STOPS:
                for g in TARGETS:
                    rr, ok = np.nan, 0
                    if pd.notna(r[g]):
                        ok, _, _, rr = picture_gate.check(sg, entry, stop[p], r[g])
                        rr = round(rr, 2)
                    r[f"rr_{p}_{g}"], r[f"ok2x_{p}_{g}"] = rr, int(ok)
            r["ride_off_time"] = off
            rows.append(r)
    return pd.DataFrame(rows).sort_values(["time_utc", "side"], kind="stable").reset_index(drop=True)


def main():
    m1 = R.load_m1()
    df = build(m1)
    with open(R.OUT / "dride_entries.csv", "w") as f:
        f.write(HEADER)
        df.to_csv(f, index=False)
    first = df.time_utc.min()
    weeks = (R.END - first).days / 7
    print("n", len(df), "BUY", int((df.side == "BUY").sum()), "SELL", int((df.side == "SELL").sum()),
          "first", first, "per week", round(len(df) / weeks, 2), "no ride_off", int(df.ride_off_time.isna().sum()))
    for p in STOPS:
        print(p, "median", df[p + "_pips"].median(), "min", df[p + "_pips"].min(), "max", df[p + "_pips"].max(),
              "ok2x g1", int(df[f"ok2x_{p}_g1"].sum()), "g2", int(df[f"ok2x_{p}_g2"].sum()))
    print("g1 blank", int(df.g1.isna().sum()), "g2 blank", int(df.g2.isna().sum()),
          "above75", int((df.above75 == "○").sum()), "nth med", df.nth.median(), "pull_bars med", df.pull_bars.median())


if __name__ == "__main__":
    main()
