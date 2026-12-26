"""Round-2 helpers. TRAIN ONLY (1-minute frame cut at 2024-01-01 by analysis_r1.common.train_market)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis_r1"))
from common import *  # noqa  (train_market, summ, show, Context, sweep_signals, orb_signals, PIP, OUT, COST_PIPS)
from sim import simulate
import numpy as np, pandas as pd
from a2_features import load as load_feat
H = pd.Timedelta(hours=1)
OUT2 = OUT / "analysis_r2"

def current(mkt, ctx, method):
    """Trades of the CURRENT rules (after round-1 decisions) on TRAIN, with entry-time features joined."""
    if method == "SWEEP":
        tr, _ = simulate(mkt, sweep_signals(ctx, min_risk_pips=12.0)); f = load_feat("SWEEP_R1-S1")
    else:
        tr, _ = simulate(mkt, orb_signals(ctx, last_signal_hour=10)); f = load_feat("ORB_R1-O2")
    tr = tr[tr.entry_time < TRAIN_END].reset_index(drop=True)
    assert len(tr) == len(f) and np.allclose(tr.R.values, f.post_R.values)
    keep = [c for c in f.columns if c not in tr.columns and not c.startswith("post_")] + ["post_mae_R", "post_mfe_R", "post_min_in_trade", "post_min_to_mfe", "post_min_to_mae"]
    tr = pd.concat([tr, f[keep]], axis=1)
    tr["deadline"] = np.where(method == "SWEEP", tr.entry_time + 24 * H, tr.entry_time.dt.normalize() + 16 * H)
    tr["deadline"] = pd.to_datetime(tr["deadline"])
    return tr

def managed(mkt, t, target=None, stop=None, deadline=None, be_at=None, be_lock=0.0, time_stop=None, cost=COST_PIPS, risk_ref=None):
    """Re-run one trade with exit management.  Returns (pips net, reason, minutes).
    be_at=k: once the favourable extreme reaches +kR, from the NEXT minute the stop moves to entry + be_lock R.
    time_stop=(N, x): at the open of minute N after entry, if open profit < xR, exit at that open quote."""
    i, side, entry = int(t.i_entry), int(t.side), t.entry
    stop = t.stop if stop is None else stop; target = t.target if target is None else target
    deadline = t.deadline if deadline is None else deadline
    risk = side * (entry - t.stop)
    fav_hi = mkt.bh if side > 0 else mkt.al; op = mkt.bo if side > 0 else mkt.ao
    def fin(k, px, why): return side * (px - entry) / PIP - cost, why, float((mkt.ts[k] - mkt.ts[i]) / np.timedelta64(1, "m"))
    start = i
    if time_stop is not None:
        N, x = time_stop
        tN = mkt.ts[i] + np.timedelta64(int(N), "m")
        k, px, why = mkt.run(i, side, stop, target, min(pd.Timestamp(tN), deadline))
        if why in ("stop", "target", "week_end", "data_end") or pd.Timestamp(tN) >= deadline: return fin(k, px, why)
        if side * (px - entry) < x * risk: return fin(k, px, "timestop")
        start = k
    if be_at is None:
        k, px, why = mkt.run(start, side, stop, target, deadline); return fin(k, px, why)
    k, px, why = mkt.run(i, side, stop, target, deadline)
    trig = entry + side * be_at * risk
    seg = fav_hi[i:k + 1]; hit = (seg >= trig) if side > 0 else (seg <= trig)
    if not hit.any() or i + int(hit.argmax()) >= k: return fin(k, px, why)
    j = i + int(hit.argmax()) + 1
    k2, px2, why2 = mkt.run(j, side, entry + side * be_lock * risk, target, deadline)
    return fin(k2, px2, "be" if why2 == "stop" else why2)

def apply(mkt, tr, label, **kw):
    res = [managed(mkt, t, **(kw if not callable(kw.get("per")) else kw["per"](t))) for t in tr.itertuples(index=False)]
    pips = np.array([r[0] for r in res]); R = pips / tr.risk_pips.values
    s = summ(R, pips, tr.entry_time.dt.year.values, label)
    q = pd.Series(R).groupby(tr.entry_time.dt.to_period("Q").values).mean(); s["q_pos"] = f"{(q > 0).sum()}/{len(q)}"
    s["exits"] = pd.Series([r[1] for r in res]).value_counts().to_dict()
    return s, R
