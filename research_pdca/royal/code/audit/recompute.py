"""Judge's independent recomputation of G1, G2, G3, G5(bonus), G8 round, G9 for one pair, by TRUNCATION:
every ground is recomputed from bars that end before the decision time (so this is also a prefix test on
every signal, not a sample).  Own bar building; only the m1 loader, the unmodified recogniser class and
compute_waves are imported.  python recompute.py PAIR -> audit_PAIR.csv"""
import os, sys, time
sys.dont_write_bytecode = True
os.environ["PDCA_OPEN_CONFIRM"] = "1"
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT/"research_pdca"/"code"/"xpair"), str(ROOT/"research_pdca"/"recog"/"code"), str(ROOT/"src")]
import numpy as np, pandas as pd
import xlib
from xlib import data
import rec
from fx_monitor.market.bars import BarArray
from fx_monitor.structure.waves import WaveParams, compute_waves
rec.N_PLACEBO = 0
HERE = Path(__file__).resolve().parent
pair = sys.argv[1]
pip = 0.01 if pair.endswith("JPY") else 0.0001
xlib.use_pair(pair)
m1 = data.load_m1()
H = pd.Timedelta(hours=1)

def bars(key):
    g = m1.groupby(key)
    return pd.DataFrame({"o": g.bo.first(), "h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "n": g.size()})

h1 = bars(m1.index.floor("h"))
pc = h1.c.shift()
h1["atr"] = np.maximum.reduce([(h1.h - h1.l).values, (h1.h - pc).abs().values, (h1.l - pc).abs().values])
h1["atr"] = h1.atr.where(pc.notna(), h1.h - h1.l).rolling(14).mean()
ny = h1.index.tz_localize("UTC").tz_convert(ZoneInfo("America/New_York")).tz_localize(None)
h1["day"] = (ny + pd.Timedelta(hours=7)).normalize()
h1["seg"] = (h1.index.to_series().diff() > pd.Timedelta(hours=100)).cumsum().values
h4 = bars(m1.index.floor("4h"))
nym = m1.index.tz_localize("UTC").tz_convert(ZoneInfo("America/New_York")).tz_localize(None)
tday = (nym + pd.Timedelta(hours=7)).normalize()
d1all = bars(tday)
d1 = d1all[(d1all.index.weekday < 5) & (d1all.n >= 720)]
wk = h1.day - pd.to_timedelta(h1.day.dt.weekday, unit="D")
week = pd.DataFrame({"h": h1.h.groupby(wk).max(), "l": h1.l.groupby(wk).min()})
WP = WaveParams(use_gap_rule=False)

def dow(df, tf, step):
    """Dow state from the last two confirmed level-0 highs and lows of a zigzag run on df ONLY."""
    if len(df) < 5:
        return None
    sec = lambda x: np.asarray(x, dtype="datetime64[s]").astype(np.int64)
    b = BarArray(tf, sec(df.index.values), sec((df.index + step).values), df.o.values.astype(float), df.h.values.astype(float),
                 df.l.values.astype(float), df.c.values.astype(float), np.ones(len(df), np.int32))
    ws = compute_waves(b, pip, WP)
    pv = sorted((p for p in ws.pivots if p.conf[0] is not None and p.conf[0] <= len(df) - 1), key=lambda p: p.i)
    hs = [p.price for p in pv if p.kind == "H"][-2:]
    ls = [p.price for p in pv if p.kind == "L"][-2:]
    if len(hs) < 2 or len(ls) < 2:
        return None
    return 1 if hs[1] > hs[0] and ls[1] > ls[0] else -1 if hs[1] < hs[0] and ls[1] < ls[0] else 0

T = pd.read_csv(ROOT/"research_pdca/royal/out/trades_royal.csv.gz", parse_dates=["signal_close"])
T = T[(T.pair == pair) & (T.rule == "original")].reset_index(drop=True)
if len(sys.argv) > 2:
    T = T.sample(int(sys.argv[2]), random_state=7).sort_values("signal_close").reset_index(drop=True)
word = lambda st, side: "unknown" if st is None else "with" if st == side else "against" if st == -side else "mixed"
rows = []
t0 = time.time()
for k, r in T.iterrows():
    Tc, side = r.signal_close, int(r.side)
    tb = Tc - H
    i = h1.index.get_loc(tb)
    date = tb.normalize()
    # own check of the signal itself
    asia = h1[(h1.index >= date) & (h1.index < date + 7 * H)]
    hi, lo = asia.h.max(), asia.l.min()
    win = h1[(h1.index >= date + 7 * H) & (h1.index <= date + 11 * H)]
    brk = win[(win.c > hi + 1e-9) | (win.c < lo - 1e-9)]
    sig_ok = len(brk) > 0 and brk.index[0] == tb and (1 if brk.c.iat[0] > hi else -1) == side
    c, a = h1.c.iat[i], h1.atr.iat[i]
    edge, mid = (hi if side > 0 else lo), (hi + lo) / 2
    risk = side * (c - mid)
    g = {"signal_close": Tc, "sig_ok": sig_ok}
    # G1 (truncated bars)
    h4t = h4[h4.index + 4 * H <= Tc]
    d1t = d1[d1.index < h1.day.iat[i]]
    g["G1_h4"], g["G1_d1"] = word(dow(h4t, "H4", 4 * H), side), word(dow(d1t, "D1", pd.Timedelta(days=1)), side)
    g["G1_both"] = g["G1_h4"] if g["G1_h4"] == g["G1_d1"] and g["G1_h4"] in ("with", "against") else "mixed"
    # G2
    cc = h4t.c.values
    sg = lambda x: "unknown" if not np.isfinite(x) else "with" if side * x > 0 else "against"
    s20 = lambda e: cc[e - 20:e].mean() if e >= 20 else np.nan
    n = len(cc)
    g["G2_sma20"] = sg(cc[-1] - s20(n))
    g["G2_sma75"] = sg(cc[-1] - (cc[-75:].mean() if n >= 75 else np.nan))
    g["G2_slope"] = sg(s20(n) - s20(n - 3))
    parts = {g["G2_sma20"], g["G2_sma75"], g["G2_slope"]}
    g["G2"] = "with" if parts == {"with"} else "against" if parts == {"against"} else "mixed"
    # G3 / G5: unmodified recogniser on bars up to and including the signal bar only
    x = h1.iloc[:i + 1]
    R = rec.Recogniser(x.o.values, x.h.values, x.l.values, x.c.values, x.atr.values, pd.DatetimeIndex(x.day), x.seg.values, 0)
    R.run()
    lv = [(v.c - v.hw, v.c + v.hw, v.c) for v in R.levels[0] if v.src == "respected" and v.born < i
          and ((not v.dead and v.brk is None) or v.brk == i)]
    prev = []
    dprev = d1[d1.index < h1.day.iat[i]]
    if len(dprev) and (h1.day.iat[i] - dprev.index[-1]).days <= 4:
        prev += [dprev.h.iat[-1], dprev.l.iat[-1]]
    monday = h1.day.iat[i] - pd.Timedelta(days=h1.day.iat[i].weekday())
    pw = monday - pd.Timedelta(days=7)
    if pw in week.index:
        prev += [week.at[pw, "h"], week.at[pw, "l"]]
    allw = lv + [(p, p, p) for p in prev]
    g["G3_broke"] = "yes" if any(abs(ctr - edge) <= .5 * a and (c > u if side > 0 else c < d) for d, u, ctr in allw) else "no"
    ahead = [max(0.0, (d - c) if side > 0 else (c - u)) for d, u, _ in lv if (u >= c if side > 0 else d <= c)]
    g["G3_room"] = "blocked" if ahead and min(ahead) < risk else "room"
    g["n_resp"] = len(lv)
    necks = [(o["bar"], o["side"]) for o in R.out if o["group"] == 0 and o["trigger"] == "PATTERN_NECK" and i - 48 < o["bar"] <= i]
    g["G5"] = "none" if not necks else ("with" if max(necks)[1] == side else "against")
    step = 50 * pip
    nxt = (np.ceil(c / step - 1e-7) if side > 0 else np.floor(c / step + 1e-7)) * step
    g["G8_round"] = "blocked" if abs(nxt - c) <= 10 * pip + 1e-9 else "clear"
    rows.append(g)
    if k % 50 == 0:
        print(pair, k, len(T), round(time.time() - t0), flush=True)
A = pd.DataFrame(rows)
A.to_csv(HERE / f"audit_{pair}.csv", index=False)
cols = ["G1_h4", "G1_d1", "G1_both", "G2_sma20", "G2_sma75", "G2_slope", "G2", "G3_broke", "G3_room", "G5", "G8_round"]
print(pair, "signals", len(A), "signal reproduced", int(A.sig_ok.sum()))
for cname in cols:
    ok = (A[cname].values == T[cname].values)
    print(f"{pair} {cname}: {ok.sum()}/{len(ok)}", "" if ok.all() else list(zip(A.signal_close[~ok].astype(str), A[cname][~ok], T[cname][~ok]))[:8])
