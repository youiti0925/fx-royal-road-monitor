"""Which kind of watched line made G3 'yes': previous-day/week high-low (own code, no recogniser) or only a respected band."""
import os, sys
sys.dont_write_bytecode = True
os.environ["PDCA_OPEN_CONFIRM"] = "1"
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT/"research_pdca"/"code"/"xpair")]
import numpy as np, pandas as pd
import xlib
from xlib import data
H = pd.Timedelta(hours=1)
T = pd.read_csv(ROOT/"research_pdca/royal/out/trades_royal.csv.gz", parse_dates=["signal_close"])
T = T[T.rule == "original"]
rows = []
for pair in ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]:
    xlib.use_pair(pair); m1 = data.load_m1()
    g = m1.groupby(m1.index.floor("h"))
    h1 = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last()})
    pc = h1.c.shift()
    h1["atr"] = pd.concat([h1.h - h1.l, (h1.h - pc).abs(), (h1.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    ny = h1.index.tz_localize("UTC").tz_convert(ZoneInfo("America/New_York")).tz_localize(None)
    h1["day"] = (ny + pd.Timedelta(hours=7)).normalize()
    nym = m1.index.tz_localize("UTC").tz_convert(ZoneInfo("America/New_York")).tz_localize(None)
    gd = m1.groupby((nym + pd.Timedelta(hours=7)).normalize())
    d1 = pd.DataFrame({"h": gd.bh.max(), "l": gd.bl.min(), "n": gd.size()})
    d1 = d1[(d1.index.weekday < 5) & (d1.n >= 720)]
    wk = h1.day - pd.to_timedelta(h1.day.dt.weekday, unit="D")
    week = pd.DataFrame({"h": h1.h.groupby(wk).max(), "l": h1.l.groupby(wk).min()})
    for r in T[T.pair == pair].itertuples():
        tb = r.signal_close - H; date = tb.normalize(); side = r.side
        asia = h1[(h1.index >= date) & (h1.index < date + 7 * H)]
        edge = asia.h.max() if side > 0 else asia.l.min()
        c, a, day = h1.c.at[tb], h1.atr.at[tb], h1.day.at[tb]
        dp = d1[d1.index < day]
        pd_ = [dp.h.iat[-1], dp.l.iat[-1]] if len(dp) and (day - dp.index[-1]).days <= 4 else []
        pw = day - pd.Timedelta(days=day.weekday()) - pd.Timedelta(days=7)
        pw_ = [week.at[pw, "h"], week.at[pw, "l"]] if pw in week.index else []
        f = lambda xs: any(abs(x - edge) <= .5 * a and side * (c - x) > 0 for x in xs)
        rows.append({"pair": pair, "signal_close": r.signal_close, "pd": f(pd_), "pw": f(pw_)})
S = pd.DataFrame(rows).merge(T, on=["pair", "signal_close"])
S["src"] = np.where(S.G3_broke == "no", "no", np.where(S.pd, "prev day", np.where(S.pw, "prev week only", "respected band only")))
print("named-line yes but operator no:", ((S.pd | S.pw) & (S.G3_broke == "no")).sum())
S["win"] = S.pips > 0
print(S.groupby(["period", "src"]).agg(n=("R", "size"), win=("win", "mean"), R=("R", "mean")).round(3).to_string())
print(S.groupby("src").agg(n=("R", "size"), win=("win", "mean"), R=("R", "mean")).round(3).to_string())
S[["pair", "signal_close", "src"]].to_csv("g3src.csv", index=False)
