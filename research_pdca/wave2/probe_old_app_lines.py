"""Probe (read-only use of the old app): how do the old app's wave-derived levels behave on real H1 data?

Runs test_rr's own code path (encode_wave_skeleton -> build_pattern_shape_review -> build_wave_derived_lines
-> derive_pattern_levels -> build_entry_plan, plus detect_lower_tf_trigger) on EURUSD bid H1 / M15, 2023.
Usage: PYTHONDONTWRITEBYTECODE=1 python3 probe_old_app_lines.py [PAIR] [YEAR] [STEP]
"""
import sys, collections
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/youiti0925/test_rr")
from src.fx.waveform_encoder import encode_wave_skeleton
from src.fx.pattern_shape_review import build_pattern_shape_review
from src.fx.wave_derived_lines import build_wave_derived_lines
from src.fx.pattern_level_derivation import derive_pattern_levels
from src.fx.entry_plan import build_entry_plan
from src.fx.masterclass_candlestick import build_candlestick_anatomy_review
from src.fx.lower_timeframe_trigger import detect_lower_tf_trigger
from src.fx.chart_reconstruction import SCALES

pair = sys.argv[1] if len(sys.argv) > 1 else "EURUSD"
year = sys.argv[2] if len(sys.argv) > 2 else "2023"
step = int(sys.argv[3]) if len(sys.argv) > 3 else 6
m1 = pd.read_csv(f"/home/user/fx-royal-road-monitor/data/ohlc/fxcm_m1/{pair}_m1_{year}.csv.gz")
m1.index = pd.to_datetime(m1.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f").dt.tz_localize("UTC")
m1 = m1.rename(columns={"BidOpen": "open", "BidHigh": "high", "BidLow": "low", "BidClose": "close"})[["open", "high", "low", "close"]]
def rs(rule):
    d = m1.resample(rule, label="right", closed="right").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    d["volume"] = 0
    return d
h1, m15 = rs("1h"), rs("15min")
tr = pd.concat([h1.high - h1.low, (h1.high - h1.close.shift()).abs(), (h1.low - h1.close.shift()).abs()], axis=1).max(axis=1)
atr = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()

C = collections.Counter()
nl_diff, b_diff, height, body_through, rrs = [], [], [], [], []
ltf = collections.Counter()
for k in range(1000, len(h1), step):
    win = h1.iloc[k - 999:k + 1]
    a = float(atr.iloc[k])
    C["decisions"] += 1
    sk = {}
    for sc, n in SCALES.items():
        try:
            sk[sc] = encode_wave_skeleton(win.iloc[-n:], scale=sc, atr_value=a)
        except Exception:
            C["skeleton_error"] += 1
    rev = build_pattern_shape_review(sk).to_dict()
    bp = rev.get("best_pattern") or {}
    # lower-TF trigger for this H1 bar
    t = detect_lower_tf_trigger(df_lower_tf=m15.loc[:win.index[-1]].tail(200), lower_tf_interval="15m",
                                base_bar_close_ts=win.index[-1])
    ltf["n"] += 1; ltf["breakout"] += t.breakout; ltf["retest"] += t.retest
    ltf["bull"] += t.bullish_trigger; ltf["bear"] += t.bearish_trigger; ltf["both"] += (t.bullish_trigger and t.bearish_trigger)
    if not bp:
        C["no_pattern"] += 1
        continue
    kind, status, scale = bp["kind"], bp.get("status"), bp.get("scale")
    C["pattern"] += 1; C[f"kind:{kind}"] += 1; C[f"status:{status}"] += 1; C[f"scale:{scale}"] += 1
    skd = sk[scale].to_dict()
    mp = bp.get("matched_parts") or {}
    vals = [v for v in mp.values() if v is not None]
    if len(set(vals)) < len(vals):
        C["matched_parts_degenerate"] += 1
    wl = build_wave_derived_lines(best_pattern=bp, skeleton=skd, atr_value=a)
    sub = win.iloc[-SCALES[scale]:]
    pl = derive_pattern_levels(wave_shape_review=rev, wave_derived_lines=wl, skeleton=skd, last_close=float(win.close.iloc[-1]))
    if kind not in ("double_bottom", "double_top", "head_and_shoulders", "inverse_head_and_shoulders"):
        C["non_reversal_kind"] += 1
        continue
    C["reversal"] += 1
    byidx = {int(p["index"]): p for p in skd["pivots"]}
    wnl = next((l for l in wl if l["id"] == "WNL1"), None)
    nlkey = {"double_bottom": "neckline_peak", "double_top": "neckline_trough"}.get(kind)
    if nlkey and mp.get(nlkey) is not None:
        want = "H" if kind == "double_bottom" else "L"
        if byidx[int(mp[nlkey])]["kind"] != want:
            C["WNL1_on_wrong_kind_pivot"] += 1
        C["WNL1_checked"] += 1
    parts = pl.get("parts") or {}
    if not pl.get("available"):
        C["levels_unavailable"] += 1; continue
    C["levels_available"] += 1
    if pl.get("fallback_used"): C["skeleton_fallback_used"] += 1
    if wnl and parts.get("NL"):
        nl_diff.append(abs(wnl["price"] - parts["NL"]["price"]) / a)
    # is the part set the LAST occurrence in the skeleton (what a trader looks at) or the first?
    first_key = {"double_bottom": "B1", "double_top": "P1"}.get(kind, "LS")
    if parts.get(first_key):
        pos = [int(p["index"]) for p in skd["pivots"]].index(parts[first_key]["index"])
        C[f"first_part_is_pivot_pos0of{'>=6' if len(skd['pivots'])>=6 else '<6'}"] += (pos == 0)
        C["n_pivots>=6"] += len(skd["pivots"]) >= 6
    if kind in ("double_bottom", "double_top"):
        k1, k2 = ("B1", "B2") if kind == "double_bottom" else ("P1", "P2")
        if parts.get(k1) and parts.get(k2) and parts.get("NL"):
            C["double_full"] += 1
            d = abs(parts[k1]["price"] - parts[k2]["price"]) / a
            hgt = abs(parts["NL"]["price"] - parts[k1]["price"]) / a
            b_diff.append(d); height.append(hgt)
            s = 1 if kind == "double_bottom" else -1
            seg = sub.iloc[parts["NL"]["index"] + 1:]
            # closes beyond the neckline between the neckline pivot and now
            nb = int((s * (seg.close - parts["NL"]["price"]) > 0).sum())
            body_through.append(nb)
            if status == "forming" and nb > 0: C["forming_but_closes_already_beyond_NL"] += 1
            if status == "forming": C["double_forming"] += 1
            # 2nd extreme beyond the first by > 1 ATR in the invalidating direction
            if s * (parts[k1]["price"] - parts[k2]["price"]) > a: C["second_extreme_breaks_first_by>1ATR"] += 1
    if pl.get("rr_at_extended_target") is not None: rrs.append(pl["rr_at_extended_target"])
    cr = build_candlestick_anatomy_review(visible_df=sub, atr_value=a)
    ep = build_entry_plan(pattern_levels=pl, candle_review=cr, df_window=sub, last_close=float(sub.close.iloc[-1]), atr_value=a)
    C[f"entry:{ep['entry_status']}"] += 1
    if ep["entry_status"] == "READY":
        dist = abs(ep["entry_price"] - ep["trigger_line_price"]) / a
        C["READY_entry_>1ATR_from_trigger"] += dist > 1.0
        C["READY_entry_>2ATR_from_trigger"] += dist > 2.0

print(pair, year, "H1 bars", len(h1), "step", step)
for k_, v in sorted(C.items()): print(f"  {k_:45s} {v}")
def q(x, name):
    if x: x = np.array(x); print(f"  {name}: n={len(x)} median={np.median(x):.2f} p25={np.percentile(x,25):.2f} p75={np.percentile(x,75):.2f} p90={np.percentile(x,90):.2f}")
q(nl_diff, "|WNL1 - parts.NL| in ATR"); q(b_diff, "|1st - 2nd extreme| in ATR"); q(height, "pattern height in ATR")
q(body_through, "closes beyond NL after NL pivot (bars)"); q(rrs, "rr_at_extended_target")
print("  lower-TF:", dict(ltf))
