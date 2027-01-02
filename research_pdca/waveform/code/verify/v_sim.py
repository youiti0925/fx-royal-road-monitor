"""Verifier: own 1-minute bid/ask simulator (plain loop, no use of sim.py) on the independent signals. EURUSD H1 lib A."""
import os, sys, pickle
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo
sys.dont_write_bytecode = True
ROOT = "/home/user/fx-royal-road-monitor"
sys.path.insert(0, ROOT + "/research_pdca/code/xpair"); sys.path.insert(0, ROOT + "/research_pdca/code")
os.environ["PDCA_OPEN_CONFIRM"] = "1"
import xlib
from xlib import data
PAIR = "EURUSD"; PIP = 0.0001; COST = 0.3
xlib.use_pair(PAIR)
m1 = data.load_m1()
mt = m1.index.values.astype("datetime64[ns]")
bo, bh, bl, bc, ao, ah, al, ac = (m1[c].values for c in ["bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"])
ny = m1.index.tz_localize("UTC").tz_convert(ZoneInfo("America/New_York")).tz_localize(None)
# trading week id: week starts Sunday 17:00 NY -> shift by +7h, then Monday-based week
sh = ny + pd.Timedelta(hours=7)
wk = (sh.normalize() - pd.to_timedelta(sh.weekday, unit="D")).values
# minutes since nominal week open (Sunday 17:00 NY = Monday 00:00 shifted) in NY wall-clock; week is 120 h long
since_open = ((sh.values - wk) / np.timedelta64(1, "m")).astype(float)
I = pickle.load(open(f"indep_{PAIR}_H1_A.pkl", "rb")); ts = I["ts"]; ATR = I["bars"].atr.values
H = np.timedelta64(60, "m")
csv = pd.read_csv(ROOT + "/research_pdca/waveform/out/trading_all_cells_M15_H1.csv")
for h in (24, 6):
  S = pickle.load(open(f"sig_{PAIR}_h{h}.pkl", "rb"))
  for th in (0.6, 0.65, 0.7):
    free = np.datetime64("1900-01-01", "ns"); Rs = []; tt = []
    for t, d, side in zip(S["t"], S["d"], S["side"]):
        if d == 0 or side < th - 1e-9 or not ATR[t] > 0: continue
        T = ts[t] + H
        if T < free: continue
        i = np.searchsorted(mt, T)
        if i >= len(mt) or mt[i] - T > np.timedelta64(60, "m"): continue
        if not (120 <= since_open[i] < 120 * 60 - 120): continue        # not within 2 h of the week's open/close (NY clock)
        D = ts[t + h] + H
        if mt[i] >= D: continue
        risk = 1.5 * ATR[t]
        if d > 0:
            entry = ao[i]; stop, tgt = entry - risk, entry + risk
        else:
            entry = bo[i]; stop, tgt = entry + risk, entry - risk
        k = i; px = None
        while True:
            if mt[k] >= D:                      # timeout: leave at this bar's open
                px = bo[k] if d > 0 else ao[k]; break
            if d > 0:
                if bl[k] <= stop: px = min(stop, bo[k]); break
                if bh[k] >= tgt: px = tgt; break
            else:
                if ah[k] >= stop: px = max(stop, ao[k]); break
                if al[k] <= tgt: px = tgt; break
            if k + 1 >= len(mt) or wk[k + 1] != wk[k]:     # last bar of the week / data
                px = bc[k] if d > 0 else ac[k]; break
            k += 1
        Rs.append((d * (px - entry) / PIP - COST) / (risk / PIP)); tt.append(ts[t]); free = mt[k]
    Rs = np.array(Rs); w = (Rs > 0).mean()
    be = -Rs[Rs <= 0].mean() / (Rs[Rs > 0].mean() - Rs[Rs <= 0].mean())
    o = csv[(csv.tf == "H1") & (csv.lib == "A") & (csv.h == h) & (csv.thr == th) & (csv.unit == PAIR) & (csv.span == "all")].iloc[0]
    print(f"h={h} thr={th}: MINE n={len(Rs)} win {100*w:.1f}% break-even {100*be:.1f}% meanR {Rs.mean():+.4f} total {Rs.sum():+.1f}R"
          f" | OPERATOR n={o.n} win {100*o.win:.1f}% break-even {100*o.breakeven:.1f}% meanR {o.meanR:+.4f} total {o.totalR:+.1f}R")
