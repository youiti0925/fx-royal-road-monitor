"""Round 2 (multi-pair) TRAIN-only loader.  TEST and LATE rows are dropped at load; holdout never referenced.
cur(): current ORB rules after round 1 = original + skip Monday + signal bar <= 10:00 + break bar pctl60 >= 80 (undefined -> take)."""
import sys, warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[2] / "out"
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
pd.set_option("display.width", 250, "display.max_rows", 400)
def _prep(t):
    for c in ("signal_close", "entry_time", "signal_bar", "day", "post_exit_time"):
        if c in t: t[c] = pd.to_datetime(t[c])
    t["R"] = t.post_R; t["win"] = (t.R > 0).astype(int); t["ym"] = t.entry_time.dt.to_period("M")
    t["date"] = t.signal_bar.dt.normalize(); t["hy"] = t.entry_time.dt.year.astype(str) + "H" + ((t.entry_time.dt.month > 6) + 1).astype(str)
    return t
def load(method):
    fs = []
    for p in PAIRS:
        d = pd.read_csv(OUT / f"trades_{method}_{p}.csv", low_memory=False)
        fs.append(d[d.period == "TRAIN"])
    return _prep(pd.concat(fs, ignore_index=True))
def unfiltered():
    """ORB first break of the day without the previous-day filter (TRAIN signals only, built in round 1)."""
    u = pd.concat([pd.read_csv(OUT / "analysis_r1" / f"orb_unfiltered_{p}.csv", low_memory=False) for p in PAIRS], ignore_index=True)
    u = _prep(u); u["al"] = u.prev_day_dir_align
    return u[(u.signal_close >= "2022-01-01") & (u.signal_close < "2024-01-01")]
def frozen(t):
    return (t.signal_bar.dt.weekday != 0) & (t.signal_bar.dt.hour <= 10)
def cur(t):
    return frozen(t) & ((t.sig_range_pctl60 >= 80) | t.sig_range_pctl60.isna())
def days():
    parts = []
    for p in PAIRS:
        d = pd.read_pickle(OUT / f"build_{p}.pkl")["days"]
        d = d[(d.index >= "2021-01-01") & (d.index < "2024-01-01")].copy(); d["pair"] = p; d["date"] = d.index
        parts.append(d)
    return pd.concat(parts, ignore_index=True)
def be(s):
    w = s[s > 0].mean(); l = -s[s <= 0].mean()
    return l / (w + l) if (s > 0).any() and (s <= 0).any() else np.nan
def table(t, f, nb=4, cuts=None, show=True):
    x = t[f]
    if cuts is None:
        cuts = np.unique(np.round(x.quantile(np.linspace(0, 1, nb + 1)).values, 3)); cuts[0] -= 1e-9; cuts[-1] += 1e-9
    b = pd.cut(x, cuts)
    g = t.groupby(b, observed=True)
    out = pd.DataFrame({"n": g.R.size(), "win": g.win.mean() * 100, "BE": g.R.apply(be) * 100, "R": g.R.mean()})
    pp = t.pivot_table(index=b, columns="pair", values="R", aggfunc="mean", observed=True).reindex(columns=PAIRS)
    out = out.join(pp.rename(columns=lambda c: c[:6]))
    if show: print(f"--- {f}"); print(out.round(3).to_string())
    return out
def ev(name, s, keep, nb=4000, seed=7):
    """keep rule on set s: per pair, pooled, month-bootstrap CI of (after - before), half-years of kept and removed."""
    k = keep.fillna(True).astype(bool).values
    imp = sum(s[(s.pair == p).values & k].R.mean() > s[s.pair == p].R.mean() for p in PAIRS)
    rng = np.random.default_rng(seed); ms = s.ym.unique(); gb = {}
    for m in ms:
        i = (s.ym == m).values; gb[m] = (s.R.values[i], k[i])
    ds = []
    for _ in range(nb):
        pick = rng.choice(ms, len(ms)); r = np.concatenate([gb[m][0] for m in pick]); kk = np.concatenate([gb[m][1] for m in pick])
        ds.append(r[kk].mean() - r.mean())
    lo, hi = np.percentile(ds, [2.5, 97.5]); rem = s[~k]; kp = s[k]
    print(f"{name}: n {len(s)}->{k.sum()} R {s.R.mean():+.3f}->{kp.R.mean():+.3f} win {kp.win.mean()*100:.1f}/BE {be(kp.R)*100:.1f} diffCI [{lo:+.3f},{hi:+.3f}] removed {len(rem)} @ {rem.R.mean():+.3f}; pairs {imp}/5: "
          + " ".join(f"{p[:6]} {s[s.pair==p].R.mean():+.3f}->{kp[kp.pair==p].R.mean():+.3f}({(rem.pair==p).sum()} out@{rem[rem.pair==p].R.mean():+.2f})" for p in PAIRS))
    print("    half-years kept:", kp.groupby("hy").R.agg(["size", "mean"]).round(2).values.tolist(), "removed:", rem.groupby("hy").R.agg(["size", "mean"]).round(2).values.tolist())
    return imp, lo, hi
