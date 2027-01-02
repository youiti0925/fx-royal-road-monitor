"""The TRUE/FALSE facts, their good side (○) and groups. Fixed in ../PREREG.md before any outcome. 実験.
No outcome is read here. Terciles come from the fact's own distribution over all scenes of one size."""
import numpy as np, pandas as pd

G_DIR, G_PLACE, G_SHAPE, G_EXIT, G_HELP, G_RISK = "向き", "場所", "形と合図", "損切りと利確", "助け", "危ない時"
TERCILE = ["price", "atr_dir_pips", "counter_move_atr", "pullback_extreme", "whole_leg_start", "whole_leg_end", "flip_lo", "flip_hi",
           "round_ahead_pips", "pullback_to_round_or_half_pips", "K10_wall_level_pips", "K10_wall_any_pips", "stop", "risk_pips", "target1",
           "target2", "K43_retest_gap_atr", "K06_range24h_over_daily_atr", "yield_gap", "yield_gap_change20", "hour_jst"]
LEVELS = {"price", "pullback_extreme", "whole_leg_start", "whole_leg_end", "flip_lo", "flip_hi", "stop", "target1", "target2"}
NOT_FACTS = {
    "time_utc": "timestamp (a third of time cannot have both years)", "time_jst": "timestamp", "pullback_extreme_time_jst": "timestamp",
    "unknown_reasons": "free text", "K03_japan_event_60min": "not collected: empty in every scene",
    "us_events": "same information as K03_us_event_60min", "K29_axis_A_zone": "same values as K31_in_50_618",
    "K29_axis_B_shape": "same values as K28_neck_broken_03atr", "K29_axis_C_flip": "same values as K36_flip_at_pullback",
    "K23_band_touches": "materials threshold 3 = column K23_band_3plus", "rr1": "materials threshold 2 = column K56_rr1_ge_2",
    "rr2": "materials threshold 2 = column K56_rr2_ge_2", "h1_rsi": "materials threshold 70/30 = column h1_rsi_zone",
    "h4_rsi": "materials threshold 70/30 = column h4_rsi_zone",
}
for _w in ("level", "any"):
    for _t in ("h1", "h4", "d"):
        NOT_FACTS[f"K10_wall_{_w}_atr_{_t}"] = f"materials threshold 3 = column K10_wall_{_w}_within3_{_t}"


def facts_for(d, size):
    """d: scenes table read as strings. -> list of dict(name, col, v (float array 1/0/nan), good (1/0/None), group, note)."""
    out = []
    num = lambda c: pd.to_numeric(d[c], errors="coerce").values

    def add(name, col, v, good=None, group="", note=""):
        out.append(dict(name=name, col=col, v=np.asarray(v, float), good=good, group=group, note=note))

    def cat(name, col, true, false=None, **k):
        s = d[col].values
        v = np.full(len(d), np.nan)
        if false is None:
            v[s != ""] = 0
        else:
            v[np.isin(s, false)] = 0
        v[np.isin(s, true)] = 1
        add(name, col, v, **k)

    def cut(name, col, fn, **k):
        x = num(col)
        v = np.where(np.isfinite(x), fn(np.nan_to_num(x)).astype(float), np.nan)
        add(name, col, v, **k)

    cat("side_is_buy", "side", ["buy"])
    for c, label in (("K07_weekly_dir", "weekly"), ("K07_daily_dir", "daily"), ("K07_h4_dir", "h4"), ("K07_h1_dir", "h1")):
        cat(f"{label}_same_direction", c, ["same"], ["opposite"], good=1, group=G_DIR, note="K07/K08")
    cut("depth_whole_over_618", "K31_depth_whole_pct", lambda x: x > 61.8, note="K31")
    cat("whole_reached_50", "K31_reached_50", ["yes"], ["no"], note="K31; nested in in_50_618, not scored")
    cat("whole_in_50_618", "K31_in_50_618", ["yes"], ["no"], good=1, group=G_PLACE, note="K31/K29 A")
    cat("beyond_786", "K53_beyond_786", ["yes"], ["no"], good=0, group=G_PLACE, note="K53")
    cut("depth_last_50_or_more", "depth_last_pct", lambda x: x >= 50, note="K31; not scored (nested with last_in_50_618)")
    cut("depth_last_over_786", "depth_last_pct", lambda x: x > 78.6, note="K53; not scored")
    cat("last_in_50_618", "last_in_50_618", ["yes"], ["no"], good=1, group=G_PLACE, note="K31/K32")
    cat("flip_at_pullback", "K36_flip_at_pullback", ["yes"], ["no"], good=1, group=G_PLACE, note="K36")
    cat("flip_behind", "flip_position", ["behind"], note="K36; near copy of flip_at_pullback, not scored")
    cat("flip_ahead_or_at_price", "flip_position", ["ahead", "at price"])
    cat("band_3plus", "K23_band_3plus", ["yes"], ["no"], good=1, group=G_PLACE, note="K23")
    cat("trendline_exists", "K17_line_exists", ["yes"], ["no"], good=1, group=G_PLACE, note="K50 'a supporting line can be drawn'")
    cat("trendline_touched", "K17_line_touched", ["yes"], ["no", "no line"], good=1, group=G_PLACE, note="K22")
    cat("trendline_broken", "K17_line_broken", ["yes"], ["no", "no line"], note="no stated side")
    cat("double_at_pullback", "K34_double_at_pullback", ["yes"], ["no"], good=1, group=G_SHAPE, note="K34/K38")
    cat("neck_broken", "K28_neck_broken_03atr", ["yes"], ["no", "no shape"], good=1, group=G_SHAPE, note="K28/K33")
    cat("next_bar_continued", "K28_next_bar_continued", ["yes"], ["no", "not broken", "no shape"], good=1, group=G_SHAPE, note="K28")
    cat("returned_to_neck", "K43_returned_to_neck", ["yes"], ["no", "not broken", "no shape"], good=1, group=G_SHAPE, note="K43 retest")
    cat("trigger_body_1atr", "K42_trigger_body_ge_1atr", ["yes"], ["no"], good=1, group=G_SHAPE, note="K42")
    cut("trigger_body_2atr", "trigger_body_atr", lambda x: x >= 2, note="K42 power move; nested, not scored")
    for c, label, good, group in (("break_body_atr_m5", "break_body_1atr", 1, G_SHAPE), ("next_body_atr_m5", "next_body_1atr", None, "")):
        s = d[c].values
        v = np.full(len(d), np.nan)
        v[np.isin(s, ["no shape", "not broken"])] = 0
        x = num(c)
        v[np.isfinite(x)] = (x[np.isfinite(x)] >= 1).astype(float)
        add(label, c, v, good=good, group=group, note="K42")
    cat("rr1_ge_2", "K56_rr1_ge_2", ["yes"], ["no"], good=1, group=G_EXIT, note="K56")
    cat("rr2_ge_2", "K56_rr2_ge_2", ["yes"], ["no"], good=1, group=G_EXIT, note="K56")
    for w in ("level", "any"):
        for t in ("h1", "h4", "d"):
            main = w == "any" and t == "h1"
            cat(f"wall_{w}_within3_{t}", f"K10_wall_{w}_within3_{t}", ["yes"], ["no"], good=0 if main else None, group=G_EXIT if main else "",
                note="K10; the one wall fact that is scored (includes round yen)" if main else "K10; not scored (same idea)")
    cat("wall_level_is_h4_or_h1_band", "K10_wall_level_kind", ["H4 near band + D swing", "H4 far band + D swing", "H1 near band + H4 swing", "H1 far band + H4 swing"])
    cat("wall_any_is_round_yen", "K10_wall_any_kind", ["round yen"])
    for lab, keys in (("target1_from_near_band", ["near band"]), ("target1_from_far_band", ["far band"])):
        s = d.target1_from.values
        add(lab, "target1_from", np.where(s == "", np.nan, [float(any(k in q for k in keys)) for q in s]))
    s = d.target1_from.values
    add("target1_from_swing_only", "target1_from", np.where(s == "", np.nan, [float("band" not in q) for q in s]))
    for t in ("h1", "h4"):
        for c in ("sma20", "sma75", "macd_sign", "macd_slope", "macd_hist_slope"):
            cat(f"{t}_{c}_with", f"{t}_{c}", ["with"], ["against", "flat"], good=1, group=G_HELP, note="K44/K47/K50")
        z = d[f"{t}_rsi_zone"].values
        buy = d.side.values == "buy"
        for lab, over, under in ((f"{t}_rsi_stretched_with_side", "over70", "under30"), (f"{t}_rsi_stretched_against_side", "under30", "over70")):
            v = np.where(z == "", np.nan, ((buy & (z == over)) | (~buy & (z == under))).astype(float))
            add(lab, f"{t}_rsi_zone", v, note="K45: no side stated for a trend")
    cat("range24h_ge_2_daily_atr", "range24h_ge_2_daily_atr", ["yes"], ["no"], good=0, group=G_RISK, note="K06 (the 2 is AI's assumption)")
    cat("move24h_with_side", "move24h_vs_side", ["with"], ["against", "flat"], note="no stated side")
    cat("us_event_60min", "K03_us_event_60min", ["yes"], ["no"], good=0, group=G_RISK, note="K03")
    cat("in_158_162", "K05_in_158_162", ["yes"], ["no"], note="K05; constant")
    cat("yield_gap_with", "K01_yield_gap_dir", ["with"], ["against", "flat"], good=1, group=G_RISK, note="K01")
    for w in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat"):
        cat(f"weekday_{w}", "weekday_jst", [w])
    cut("axis_count_2plus", "K30_axis_count", lambda x: x >= 2, note="K30; sum of A, B, C, not scored again")
    cut("axis_count_3", "K30_axis_count", lambda x: x == 3, note="K30; not scored again")
    cut("first_scene_of_leg_end", "scene_no_same_leg_end", lambda x: x == 1)
    for c in TERCILE:
        x = num(c)
        q1, q2 = np.quantile(x[np.isfinite(x)], [1 / 3, 2 / 3])
        note = ("price level (mostly a time proxy), not a condition; " if c in LEVELS else "") + f"cuts {q1:.4g} / {q2:.4g}"
        for lab, fn in (("low", lambda z: z <= q1), ("mid", lambda z: (z > q1) & (z <= q2)), ("high", lambda z: z > q2)):
            cut(f"{c}__{lab}third", c, fn, note=note)
    # a fact with one value only cannot be scored
    for f in out:
        u = f["v"][np.isfinite(f["v"])]
        f["constant"] = len(np.unique(u)) < 2
    return out
