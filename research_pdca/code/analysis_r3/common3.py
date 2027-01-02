"""Round-3 helpers. TRAIN ONLY (1-minute frame cut at 2024-01-01 by analysis_r1.common.train_market).
Current rules after the round-2 decisions: SWEEP = baseline + R1-S1 + R2-S2; ORB = baseline + R1-O2 + R2-O1."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis_r2"))
from common2 import *  # noqa
from common2 import managed, apply  # noqa
OUT3 = OUT / "analysis_r3"
CUR = {"SWEEP": dict(min_risk_pips=12.0, pdir_filter="with_or_noon"), "ORB": dict(last_signal_hour=10, skip_monday=True)}
FEAT = {"SWEEP": "SWEEP_R2-S2", "ORB": "ORB_R2-O1"}

def current3(mkt, ctx, method):
    sig = (sweep_signals if method == "SWEEP" else orb_signals)(ctx, **CUR[method])
    tr, _ = simulate(mkt, sig); f = load_feat(FEAT[method])
    tr = tr[tr.entry_time < TRAIN_END].reset_index(drop=True)
    assert len(tr) == len(f) and np.allclose(tr.R.values, f.post_R.values)
    keep = [c for c in f.columns if c not in tr.columns and not c.startswith("post_")] + ["post_mae_R", "post_mfe_R", "post_min_in_trade", "post_min_to_mfe", "post_min_to_mae"]
    tr = pd.concat([tr, f[keep]], axis=1)
    tr["deadline"] = pd.to_datetime(np.where(method == "SWEEP", tr.entry_time + 24 * H, tr.entry_time.dt.normalize() + 16 * H))
    return tr

def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d * 100, (c + h) / d * 100)

def qpos(R, t):
    q = pd.Series(np.asarray(R)).groupby(pd.DatetimeIndex(t).to_period("Q")).mean(); return f"{(q > 0).sum()}/{len(q)}"
