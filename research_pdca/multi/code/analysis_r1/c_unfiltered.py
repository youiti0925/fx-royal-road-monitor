"""`python c_unfiltered.py PAIR`: ORB first break of the day WITHOUT the previous-day direction filter, TRAIN signals only.
Purpose: is the direction filter a cause of wins at all, and does it matter only after a strong previous day?
Existing code is imported; the filter is removed by wrapping ctx.prev (no edit to methods.py)."""
import sys, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mlib import *
import build
pair = sys.argv[1]
xlib.use_pair(pair)
mkt = sim.Market(); ctx = methods.Context(mkt); fb = features.FeatureBuilder(ctx); ex = build.Extra(fb)
a, b = SPANS["TRAIN"]
H = pd.Timedelta(hours=1)
h1 = ctx.h1; win = h1[(h1.index.hour >= 7) & (h1.index.hour <= 11) & (h1.index >= a) & (h1.index < b)]
sig = []
for date, bars in win.groupby(win.index.normalize()):
    if date not in ctx.asia.index or date not in ctx.prev.index or ctx.asia.at[date, "bars"] < 5: continue
    hi, lo = ctx.asia.at[date, "hi"], ctx.asia.at[date, "lo"]
    brk = bars[(bars.bc > hi + 1e-9) | (bars.bc < lo - 1e-9)]
    if not len(brk): continue
    t, bar = brk.index[0], brk.iloc[0]
    side = 1 if bar.bc > hi else -1
    pdir = ctx.prev.at[date, "pdir"]
    if not (pdir == 1 or pdir == -1): continue
    sig.append({"signal_close": t + H, "side": side, "stop": (hi + lo) / 2, "target_r": 1.0, "deadline": date + 16 * H,
                "meta": {"method": "ORB", "signal_bar": t, "day": date, "level": hi if side > 0 else lo}})
sig = [s for s in sig if a <= s["signal_close"] < b]
tr, skips = sim.simulate(mkt, sig)
rows = []
for t, base in zip(tr.itertuples(index=False), fb.table(tr).to_dict("records")):
    known = {k: v for k, v in base.items() if not k.startswith("post_")}
    post = {k: v for k, v in base.items() if k.startswith("post_")}
    rows.append({"pair": pair, "signal_close": t.signal_close} | known | ex.add(t, known) | {"risk_pips": t.risk_pips} | post)
d = pd.DataFrame(rows)
d.to_csv(OUT / "analysis_r1" / f"orb_unfiltered_{pair}.csv", index=False)
print(pair, len(d), d.post_R.mean(), d.groupby("prev_day_dir_align").post_R.agg(["size", "mean"]).to_dict(), skips)
