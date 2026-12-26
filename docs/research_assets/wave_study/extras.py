import sys, json, pickle
import numpy as np
from algos import *
t, o, h, l, c = load(); n = len(c); atr = wilder_atr(h, l, c)
import datetime as dt
T = [dt.datetime.fromisoformat(x) for x in t]
X = {}
# 1. repo tie duplicates / ATR filter
full = repo_pivots(h, l, float(np.median(atr)))
dup = 0
for a in range(len(full)):
    i, kd, p, sc = full[a]
    if any(b != a and full[b][1] == kd and full[b][2] == p and abs(full[b][0] - i) <= 10 for b in range(max(0, a - 12), min(len(full), a + 13))): dup += 1
X["repo_pivots_with_equal_price_twin_within_10bars"] = dup / len(full)
nof = repo_pivots(h, l, 0.0)
X["repo_atr_filter_removed_share"] = 1 - len(full) / len(nof)
X["repo_filter_threshold_pips(0.5*ATRmed)"] = 0.5 * float(np.median(atr)) / PIP
cons_same = np.mean([full[a][1] == full[a + 1][1] for a in range(len(full) - 1)])
X["repo_consecutive_same_kind_share"] = float(cons_same)

# 2. naive always-in confirm-to-confirm (GROSS, no spread) - NOT a strategy test
def c2c(ev):
    pnl = []
    for a, b in zip(ev[:-1], ev[1:]):
        d = -a[2]   # after a confirmed high we are short
        pnl.append(d * (c[b[0]] - c[a[0]]) / PIP)
    pnl = np.array(pnl)
    return dict(trades=len(pnl), mean_pip=float(pnl.mean()), median_pip=float(np.median(pnl)), win_rate=float((pnl > 0).mean()), sum_pip=float(pnl.sum()))
def remaining(ev):
    r = np.array([-a[2] * (b[3] - c[a[0]]) / PIP for a, b in zip(ev[:-1], ev[1:])])
    return dict(median_pip=float(np.median(r)), mean_pip=float(r.mean()), share_gt_2pip=float((r > 2).mean()), share_le_0=float((r <= 0).mean()))
X["c2c"] = {}; X["remaining_to_next_extreme_after_confirm"] = {}
for k in (1.0, 1.5, 2.0, 3.0, 4.0, 6.0):
    ev, _ = zigzag_atr(h, l, c, atr, k)
    X["c2c"][f"zz_atr_k{k}"] = c2c(ev); X["remaining_to_next_extreme_after_confirm"][f"zz_atr_k{k}"] = remaining(ev)

# 3. Dow state on hierarchical confirmed pivots, per bar
def dow_series(ev, tol_atr=0.25):
    by = {}
    for e in ev: by.setdefault(e[0], []).append(e)
    Hs = []; Ls = []; out = []
    for i in range(n):
        for e in by.get(i, []): (Hs if e[2] > 0 else Ls).append(e[3])
        if len(Hs) < 2 or len(Ls) < 2: out.append("na"); continue
        tol = tol_atr * atr[i]
        hh = Hs[-1] > Hs[-2] + tol; lh = Hs[-1] < Hs[-2] - tol
        hl = Ls[-1] > Ls[-2] + tol; ll = Ls[-1] < Ls[-2] - tol
        out.append("up" if hh and hl else "down" if lh and ll else "mixed")
    return out
X["dow"] = {}
for ks in ((1.0, 2.0, 4.0), (1.5, 3.0, 6.0)):
    lv = hierarchical(h, l, c, atr, ks)
    for j, ev in enumerate(lv):
        s = [x for x in dow_series(ev) if x != "na"]
        X["dow"][f"hier{ks}_L{j}"] = dict(up=s.count("up") / len(s), down=s.count("down") / len(s), mixed=s.count("mixed") / len(s),
                                           flip_rate_per_bar=float(np.mean([s[i] != s[i - 1] for i in range(1, len(s))])))
# 4. retracement ratios (leg_i / leg_{i-1}) on k=2 and k=3 zigzag
X["retr"] = {}
for k in (1.5, 2.0, 3.0):
    ev, _ = zigzag_atr(h, l, c, atr, k)
    pr = np.array([e[3] for e in ev]); legs = np.abs(np.diff(pr)); r = legs[1:] / legs[:-1]
    rr = r[r < 1.0]   # true retracements (did not exceed prior leg)
    near = lambda x, w=0.03: float(np.mean(np.abs(rr - x) <= w))
    X["retr"][f"k{k}"] = dict(n_pairs=len(r), share_retrace_lt_100=float((r < 1).mean()), n_retr=len(rr),
                              quartiles=[float(q) for q in np.percentile(rr, [25, 50, 75])],
                              near_382=near(.382), near_500=near(.5), near_618=near(.618),
                              uniform_expect_per_band=0.06 / (rr.max() - rr.min()))
# 5. hour-of-day
ev, _ = zigzag_atr(h, l, c, atr, 2.0)
hr = np.array([x.hour for x in T]); rng = (h - l) / PIP
piv_hr = np.array([T[e[1]].hour for e in ev])
X["by_utc_hour"] = {int(H): dict(bars=int((hr == H).sum()), mean_range_pip=round(float(rng[hr == H].mean()), 2), swings_k2=int((piv_hr == H).sum())) for H in range(24)}
top = np.argsort(-rng)[:10]
X["top_range_bars"] = [(int(i), t[i], round(float(rng[i]), 1)) for i in top]
gap = [(i, t[i - 1], t[i], round(float(abs(o[i] - c[i - 1]) / PIP), 1)) for i in range(1, n) if (T[i] - T[i - 1]).total_seconds() > 300]
X["time_gaps"] = gap
json.dump(X, open("extras.json", "w"), indent=1)
print(json.dumps(X, indent=1))
