"""Targeted dose-response tables on TRAIN, current ORB rules (412) and the pre-M-O1 set (698):
Asian range vs daily range, previous-day strength, late entry, stop vs ATR/ADR, trend alignment, cost."""
from common2 import *
t0 = load("ORB")
for t in (t0,):
    t["cost_R"] = (t.spread_pips + 0.3) / t.risk_pips
    t["beyond_over_sig"] = t.break_close_beyond_pips / t.sig_range_pips
    t["beyond_over_stop"] = t.break_close_beyond_pips / t.risk_pips
    t["beyond_over_adr"] = t.break_close_beyond_pips / t.adr20_pips
    t["sig_over_adr"] = t.sig_range_pips / t.adr20_pips
    t["entry_ext_adr"] = (t.break_close_beyond_pips + t.asia_width_pips) / t.adr20_pips   # how much of an average day is already used at entry
SETS = {"CUR(412)": t0[cur(t0)], "FROZEN(698)": t0[frozen(t0)]}
SPEC = [("asia_over_adr", [0, .3, .4, .5, .65, 9]), ("asia_width_pctl60", [-1, 20, 40, 60, 80, 101]), ("asia_width_prevr", [0, .3, .45, .6, .8, 9]),
        ("prev_body_frac", [-.01, .25, .5, .75, 1.01]), ("prev_range_over_adr", [0, .75, 1.0, 1.3, 9]), ("consec_days_align", [-9, 1, 2, 3, 99]),
        ("prev_range_pctl60", [-1, 33, 67, 101]),
        ("break_close_beyond_asiar", [-1, .1, .25, .5, 9]), ("beyond_over_sig", [-1, .15, .3, .5, 9]), ("beyond_over_adr", [-1, .04, .08, .14, 9]),
        ("entry_ext_adr", [0, .45, .6, .8, 9]), ("sig_range_asiar", [0, .5, .7, 1.0, 9]), ("sig_body_frac", [-.01, .4, .6, .8, 1.01]),
        ("stop_over_adr", [0, .15, .22, .3, 9]), ("stop_atr", [0, 1.2, 1.8, 2.5, 99]), ("cost_R", [0, .02, .03, .045, 1]),
        ("h4_trade_align", [-2, -.5, .5, 2]), ("h4_vs_sma75_align", [-2, 0, 2]), ("d1_trade_align", [-2, -.5, .5, 2]), ("d1_vs_sma75_align", [-2, 0, 2]),
        ("pos_in_20d_trade", [-.01, .25, .5, .75, 1.01]), ("rv_ratio_5_60", [0, .8, 1.0, 1.25, 9]), ("cosig_confirm_n", [-1, 0, 1, 9]), ("cosig_oppose_n", [-1, 0, 9]),
        ("event", None)]
for nm, s in SETS.items():
    print("\n################", nm, "n", len(s), "R %+.3f" % s.R.mean())
    for f, c in SPEC:
        if f == "event":
            print("--- event"); print(s.groupby(s.event.fillna("none").astype(str).str[:12]).R.agg(["size", "mean"]).round(3).T.to_string()); continue
        table(s, f, cuts=c)
