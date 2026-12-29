# PREREG broad_outcome (実験 / EXPERIMENT; not the royal-road verification; study_gate NOT passed)
観測専用 / READY通知不可 / 売買未使用. Written 2026-12-29 before any outcome was computed. Question (owner): which ○, how many ○,
which group of ○ raise the win rate? Scene lists: ../broad_scenes/tables/scenes_{BIG,SMALL}.csv (722 / 2,990), unchanged.
The same two years have been used dozens of times. Nothing here is proof.

## A. Fills
- Entry at the open of the first M5 bar after the trigger bar closes (= first minute at or after time_utc). Buy at ask (spread floor 0.4 pip),
  sell at bid. 0.5 pip cost subtracted from every trade (one unit; half + half in X3 = one cost).
- Buys exit on bid, sells on ask (same floor). Minute data, first touch. Stop and target in the same minute = stop.
- Stop, target 1, target 2 exactly as stored in the scene row; never moved (except X3).
- Time limit: BIG 10 trading days, SMALL 3 trading days, exit at the close then.
- Data holes: the one missing week 2023-06-30 20:59 .. 2023-07-09 21:16 UTC. A scene whose [entry, time limit] overlaps it is skipped
  (decided from times only) and listed in tables/skipped_holes.csv. Year-end holiday closures are not holes.

## B. Exits (side by side). HEADLINE = X3.
- X1: all out at target 1. Scenes with no target 1, or target 1 not beyond the entry fill, are left out and counted.
- X2: all out at target 2 (same leaving-out rule for target 2).
- X3: half at target 1 then stop to entry, rest at target 2; no target 1: all at target 2.

## Choices the task text did not cover (AI assumptions, fixed now; also ASSUMPTIONS.csv)
- A minute that opens beyond a stop fills at that open (worse). A target fills at the target price.
- X3: "no target 1" includes target 1 not beyond entry. No usable target 2 but a usable target 1: all at target 1. Neither: left out.
- X3 where target 2 is NEARER than target 1: the target-2 half fills there, the stop is not moved, the other half waits for target 1.
- X3: the stop moved to entry works from the minute after target 1 is touched.
- A trading day = a weekday on the New York 17:00 boundary; the limit is the same clock time N trading days after entry; exit at the
  last minute close before it. A limit beyond 2024-01-31: exit at the last close of the window (counted).
- Every scene is a separate trade of 10,000 units, even when trades overlap in time.

## C. Baseline
Every scene. Per size and exit: trades, wins (net pips > 0), losses, win rate, break-even win rate = avg loss / (avg win + avg loss), net pips,
yen (1 pip = 100 yen), average win / loss, per year (year 1 = entry before 2023-02-01 UTC, year 2 = after), per week (window 102.7 weeks)
and per weekday beside the targets (BIG about 1 a week; SMALL several a day), without the best 5 trades, exit reasons.
Also K30: results per axis count 0..3.

## D. Per fact
TRUE vs FALSE (unknown = empty is in neither). X3 headline with each year; X1, X2 alongside. Trades, wins-losses, win rate, net and average pips.
Also on the first scene of each leg end (cluster = side + whole_leg_start + whole_leg_end; a scene without a leg end is its own cluster).
Cluster p: two-sided, statistic = win rate TRUE minus FALSE on all X3 trades; each of 2,000 shuffles (seed 20261229) puts the leg-end clusters in a
random order, lays their fact values end to end in that order over the trades (outcomes stay in place).
p = (1 + number |shuffled| >= |real|) / 2001.
FLAG only if: win-rate difference has the same (non-zero) sign in year 1 and year 2, AND cluster p < 0.05, AND at least 30 X3 trades on each side.
Chance alone: number of facts that are tested (not constant) x 0.05 is reported; also for those with 30+ each side.

## E. ○ count
Good side of each fact below (○ when TRUE / ○ when FALSE). Unknown counts as not ○. Nested or duplicate facts are not scored twice.
Of the six wall columns only wall_any_within3_h1 is scored (includes round yen; which ATR is undecided: AI assumption).
Bands: quintiles of the score over the X3 trades of that size (cuts = 20/40/60/80% quantiles, method "lower"; band = how many cuts the score
is above, equal cuts merged). Per year. Trend test on the first scene per leg end: Spearman of score vs win (and vs net pips), two-sided p by
2,000 shuffles of the score.

## F. Groups
向き, 場所, 形と合図, 損切りと利確, 助け, 危ない時 = the "group" written on each scored fact. For each group: number of ○ inside the group vs result,
per year. The round number is inside wall_any (it has no ○ of its own: the materials give no pip width).

## G. One combined rule
Candidates: "score >= S" (every S) and "group G full" (all its ○, every group). One per size (sizes are never mixed; my reading of "at most one").
Chosen on YEAR 1 ONLY: highest year-1 X3 win rate among candidates with at least 30 year-1 trades (tie: more trades). Then year 2 is shown as the check.
Both years were used many times before: this is a lead, not a confirmation. No other tuning.

## H. Cut-off check
30 random scenes per size (seed 20261229): X1, X2, X3 recomputed by a second plain loop from minute rows read separately from the csv.gz files; compared.

## I. One chart: docs/research/broad_outcome/score_bands.png (win rate and net pips by ○ band, BIG and SMALL).

## D/E fact list (definitions and terciles from the facts' own distribution; no outcome was read)

### BIG: 131 facts

- side_is_buy <- side | 
- weekly_same_direction <- K07_weekly_dir | ○ when TRUE | group 向き | K07/K08
- daily_same_direction <- K07_daily_dir | ○ when TRUE | group 向き | K07/K08
- h4_same_direction <- K07_h4_dir | ○ when TRUE | CONSTANT (one value only: not tested, not scored) | group 向き | K07/K08
- h1_same_direction <- K07_h1_dir | ○ when TRUE | group 向き | K07/K08
- depth_whole_over_618 <- K31_depth_whole_pct | K31
- whole_reached_50 <- K31_reached_50 | K31; nested in in_50_618, not scored
- whole_in_50_618 <- K31_in_50_618 | ○ when TRUE | group 場所 | K31/K29 A
- beyond_786 <- K53_beyond_786 | ○ when FALSE | group 場所 | K53
- depth_last_50_or_more <- depth_last_pct | K31; not scored (nested with last_in_50_618)
- depth_last_over_786 <- depth_last_pct | K53; not scored
- last_in_50_618 <- last_in_50_618 | ○ when TRUE | group 場所 | K31/K32
- flip_at_pullback <- K36_flip_at_pullback | ○ when TRUE | group 場所 | K36
- flip_behind <- flip_position | K36; near copy of flip_at_pullback, not scored
- flip_ahead_or_at_price <- flip_position | 
- band_3plus <- K23_band_3plus | ○ when TRUE | group 場所 | K23
- trendline_exists <- K17_line_exists | ○ when TRUE | group 場所 | K50 'a supporting line can be drawn'
- trendline_touched <- K17_line_touched | ○ when TRUE | group 場所 | K22
- trendline_broken <- K17_line_broken | no stated side
- double_at_pullback <- K34_double_at_pullback | ○ when TRUE | group 形と合図 | K34/K38
- neck_broken <- K28_neck_broken_03atr | ○ when TRUE | group 形と合図 | K28/K33
- next_bar_continued <- K28_next_bar_continued | ○ when TRUE | group 形と合図 | K28
- returned_to_neck <- K43_returned_to_neck | ○ when TRUE | group 形と合図 | K43 retest
- trigger_body_1atr <- K42_trigger_body_ge_1atr | ○ when TRUE | group 形と合図 | K42
- trigger_body_2atr <- trigger_body_atr | K42 power move; nested, not scored
- break_body_1atr <- break_body_atr_m5 | ○ when TRUE | group 形と合図 | K42
- next_body_1atr <- next_body_atr_m5 | K42
- rr1_ge_2 <- K56_rr1_ge_2 | ○ when TRUE | group 損切りと利確 | K56
- rr2_ge_2 <- K56_rr2_ge_2 | ○ when TRUE | group 損切りと利確 | K56
- wall_level_within3_h1 <- K10_wall_level_within3_h1 | K10; not scored (same idea)
- wall_level_within3_h4 <- K10_wall_level_within3_h4 | K10; not scored (same idea)
- wall_level_within3_d <- K10_wall_level_within3_d | K10; not scored (same idea)
- wall_any_within3_h1 <- K10_wall_any_within3_h1 | ○ when FALSE | group 損切りと利確 | K10; the one wall fact that is scored (includes round yen)
- wall_any_within3_h4 <- K10_wall_any_within3_h4 | K10; not scored (same idea)
- wall_any_within3_d <- K10_wall_any_within3_d | CONSTANT (one value only: not tested, not scored) | K10; not scored (same idea)
- wall_level_is_h4_or_h1_band <- K10_wall_level_kind | 
- wall_any_is_round_yen <- K10_wall_any_kind | 
- target1_from_near_band <- target1_from | 
- target1_from_far_band <- target1_from | 
- target1_from_swing_only <- target1_from | 
- h1_sma20_with <- h1_sma20 | ○ when TRUE | group 助け | K44/K47/K50
- h1_sma75_with <- h1_sma75 | ○ when TRUE | group 助け | K44/K47/K50
- h1_macd_sign_with <- h1_macd_sign | ○ when TRUE | group 助け | K44/K47/K50
- h1_macd_slope_with <- h1_macd_slope | ○ when TRUE | group 助け | K44/K47/K50
- h1_macd_hist_slope_with <- h1_macd_hist_slope | ○ when TRUE | group 助け | K44/K47/K50
- h1_rsi_stretched_with_side <- h1_rsi_zone | K45: no side stated for a trend
- h1_rsi_stretched_against_side <- h1_rsi_zone | K45: no side stated for a trend
- h4_sma20_with <- h4_sma20 | ○ when TRUE | group 助け | K44/K47/K50
- h4_sma75_with <- h4_sma75 | ○ when TRUE | group 助け | K44/K47/K50
- h4_macd_sign_with <- h4_macd_sign | ○ when TRUE | group 助け | K44/K47/K50
- h4_macd_slope_with <- h4_macd_slope | ○ when TRUE | group 助け | K44/K47/K50
- h4_macd_hist_slope_with <- h4_macd_hist_slope | ○ when TRUE | group 助け | K44/K47/K50
- h4_rsi_stretched_with_side <- h4_rsi_zone | K45: no side stated for a trend
- h4_rsi_stretched_against_side <- h4_rsi_zone | K45: no side stated for a trend
- range24h_ge_2_daily_atr <- range24h_ge_2_daily_atr | ○ when FALSE | group 危ない時 | K06 (the 2 is AI's assumption)
- move24h_with_side <- move24h_vs_side | no stated side
- us_event_60min <- K03_us_event_60min | ○ when FALSE | group 危ない時 | K03
- in_158_162 <- K05_in_158_162 | CONSTANT (one value only: not tested, not scored) | K05; constant
- yield_gap_with <- K01_yield_gap_dir | ○ when TRUE | group 危ない時 | K01
- weekday_Mon <- weekday_jst | 
- weekday_Tue <- weekday_jst | 
- weekday_Wed <- weekday_jst | 
- weekday_Thu <- weekday_jst | 
- weekday_Fri <- weekday_jst | 
- weekday_Sat <- weekday_jst | 
- axis_count_2plus <- K30_axis_count | K30; sum of A, B, C, not scored again
- axis_count_3 <- K30_axis_count | K30; not scored again
- first_scene_of_leg_end <- scene_no_same_leg_end | 
- price__lowthird <- price | price level (mostly a time proxy), not a condition; cuts 134.2 / 142.1
- price__midthird <- price | price level (mostly a time proxy), not a condition; cuts 134.2 / 142.1
- price__highthird <- price | price level (mostly a time proxy), not a condition; cuts 134.2 / 142.1
- atr_dir_pips__lowthird <- atr_dir_pips | cuts 45.9 / 57.7
- atr_dir_pips__midthird <- atr_dir_pips | cuts 45.9 / 57.7
- atr_dir_pips__highthird <- atr_dir_pips | cuts 45.9 / 57.7
- counter_move_atr__lowthird <- counter_move_atr | cuts 1.26 / 1.73
- counter_move_atr__midthird <- counter_move_atr | cuts 1.26 / 1.73
- counter_move_atr__highthird <- counter_move_atr | cuts 1.26 / 1.73
- pullback_extreme__lowthird <- pullback_extreme | price level (mostly a time proxy), not a condition; cuts 134.1 / 142.2
- pullback_extreme__midthird <- pullback_extreme | price level (mostly a time proxy), not a condition; cuts 134.1 / 142.2
- pullback_extreme__highthird <- pullback_extreme | price level (mostly a time proxy), not a condition; cuts 134.1 / 142.2
- whole_leg_start__lowthird <- whole_leg_start | price level (mostly a time proxy), not a condition; cuts 133 / 142.3
- whole_leg_start__midthird <- whole_leg_start | price level (mostly a time proxy), not a condition; cuts 133 / 142.3
- whole_leg_start__highthird <- whole_leg_start | price level (mostly a time proxy), not a condition; cuts 133 / 142.3
- whole_leg_end__lowthird <- whole_leg_end | price level (mostly a time proxy), not a condition; cuts 133.6 / 140.9
- whole_leg_end__midthird <- whole_leg_end | price level (mostly a time proxy), not a condition; cuts 133.6 / 140.9
- whole_leg_end__highthird <- whole_leg_end | price level (mostly a time proxy), not a condition; cuts 133.6 / 140.9
- flip_lo__lowthird <- flip_lo | price level (mostly a time proxy), not a condition; cuts 134.5 / 142.3
- flip_lo__midthird <- flip_lo | price level (mostly a time proxy), not a condition; cuts 134.5 / 142.3
- flip_lo__highthird <- flip_lo | price level (mostly a time proxy), not a condition; cuts 134.5 / 142.3
- flip_hi__lowthird <- flip_hi | price level (mostly a time proxy), not a condition; cuts 134.6 / 142.4
- flip_hi__midthird <- flip_hi | price level (mostly a time proxy), not a condition; cuts 134.6 / 142.4
- flip_hi__highthird <- flip_hi | price level (mostly a time proxy), not a condition; cuts 134.6 / 142.4
- round_ahead_pips__lowthird <- round_ahead_pips | cuts 34.2 / 66.83
- round_ahead_pips__midthird <- round_ahead_pips | cuts 34.2 / 66.83
- round_ahead_pips__highthird <- round_ahead_pips | cuts 34.2 / 66.83
- pullback_to_round_or_half_pips__lowthird <- pullback_to_round_or_half_pips | cuts 8.533 / 16.97
- pullback_to_round_or_half_pips__midthird <- pullback_to_round_or_half_pips | cuts 8.533 / 16.97
- pullback_to_round_or_half_pips__highthird <- pullback_to_round_or_half_pips | cuts 8.533 / 16.97
- K10_wall_level_pips__lowthird <- K10_wall_level_pips | cuts 25.87 / 75.27
- K10_wall_level_pips__midthird <- K10_wall_level_pips | cuts 25.87 / 75.27
- K10_wall_level_pips__highthird <- K10_wall_level_pips | cuts 25.87 / 75.27
- K10_wall_any_pips__lowthird <- K10_wall_any_pips | cuts 17.3 / 45.07
- K10_wall_any_pips__midthird <- K10_wall_any_pips | cuts 17.3 / 45.07
- K10_wall_any_pips__highthird <- K10_wall_any_pips | cuts 17.3 / 45.07
- stop__lowthird <- stop | price level (mostly a time proxy), not a condition; cuts 134.1 / 142.2
- stop__midthird <- stop | price level (mostly a time proxy), not a condition; cuts 134.1 / 142.2
- stop__highthird <- stop | price level (mostly a time proxy), not a condition; cuts 134.1 / 142.2
- risk_pips__lowthird <- risk_pips | cuts 33.03 / 49.93
- risk_pips__midthird <- risk_pips | cuts 33.03 / 49.93
- risk_pips__highthird <- risk_pips | cuts 33.03 / 49.93
- target1__lowthird <- target1 | price level (mostly a time proxy), not a condition; cuts 134.9 / 142.1
- target1__midthird <- target1 | price level (mostly a time proxy), not a condition; cuts 134.9 / 142.1
- target1__highthird <- target1 | price level (mostly a time proxy), not a condition; cuts 134.9 / 142.1
- target2__lowthird <- target2 | price level (mostly a time proxy), not a condition; cuts 133.6 / 140.9
- target2__midthird <- target2 | price level (mostly a time proxy), not a condition; cuts 133.6 / 140.9
- target2__highthird <- target2 | price level (mostly a time proxy), not a condition; cuts 133.6 / 140.9
- K43_retest_gap_atr__lowthird <- K43_retest_gap_atr | cuts -0.5233 / 0.21
- K43_retest_gap_atr__midthird <- K43_retest_gap_atr | cuts -0.5233 / 0.21
- K43_retest_gap_atr__highthird <- K43_retest_gap_atr | cuts -0.5233 / 0.21
- K06_range24h_over_daily_atr__lowthird <- K06_range24h_over_daily_atr | cuts 0.7 / 1.05
- K06_range24h_over_daily_atr__midthird <- K06_range24h_over_daily_atr | cuts 0.7 / 1.05
- K06_range24h_over_daily_atr__highthird <- K06_range24h_over_daily_atr | cuts 0.7 / 1.05
- yield_gap__lowthird <- yield_gap | cuts 3.05 / 3.44
- yield_gap__midthird <- yield_gap | cuts 3.05 / 3.44
- yield_gap__highthird <- yield_gap | cuts 3.05 / 3.44
- yield_gap_change20__lowthird <- yield_gap_change20 | cuts -0.06667 / 0.23
- yield_gap_change20__midthird <- yield_gap_change20 | cuts -0.06667 / 0.23
- yield_gap_change20__highthird <- yield_gap_change20 | cuts -0.06667 / 0.23
- hour_jst__lowthird <- hour_jst | cuts 7 / 15
- hour_jst__midthird <- hour_jst | cuts 7 / 15
- hour_jst__highthird <- hour_jst | cuts 7 / 15

BIG score = number of ○ among these 32: weekly_same_direction, daily_same_direction, h1_same_direction, whole_in_50_618, beyond_786, last_in_50_618, flip_at_pullback, band_3plus, trendline_exists, trendline_touched, double_at_pullback, neck_broken, next_bar_continued, returned_to_neck, trigger_body_1atr, break_body_1atr, rr1_ge_2, rr2_ge_2, wall_any_within3_h1, h1_sma20_with, h1_sma75_with, h1_macd_sign_with, h1_macd_slope_with, h1_macd_hist_slope_with, h4_sma20_with, h4_sma75_with, h4_macd_sign_with, h4_macd_slope_with, h4_macd_hist_slope_with, range24h_ge_2_daily_atr, us_event_60min, yield_gap_with

BIG facts with no stated good side (left out of the score): side_is_buy, depth_whole_over_618, whole_reached_50, depth_last_50_or_more, depth_last_over_786, flip_behind, flip_ahead_or_at_price, trendline_broken, trigger_body_2atr, next_body_1atr, wall_level_within3_h1, wall_level_within3_h4, wall_level_within3_d, wall_any_within3_h4, wall_any_within3_d, wall_level_is_h4_or_h1_band, wall_any_is_round_yen, target1_from_near_band, target1_from_far_band, target1_from_swing_only, h1_rsi_stretched_with_side, h1_rsi_stretched_against_side, h4_rsi_stretched_with_side, h4_rsi_stretched_against_side, move24h_with_side, in_158_162, weekday_Mon, weekday_Tue, weekday_Wed, weekday_Thu, weekday_Fri, weekday_Sat, axis_count_2plus, axis_count_3, first_scene_of_leg_end, price__lowthird, price__midthird, price__highthird, atr_dir_pips__lowthird, atr_dir_pips__midthird, atr_dir_pips__highthird, counter_move_atr__lowthird, counter_move_atr__midthird, counter_move_atr__highthird, pullback_extreme__lowthird, pullback_extreme__midthird, pullback_extreme__highthird, whole_leg_start__lowthird, whole_leg_start__midthird, whole_leg_start__highthird, whole_leg_end__lowthird, whole_leg_end__midthird, whole_leg_end__highthird, flip_lo__lowthird, flip_lo__midthird, flip_lo__highthird, flip_hi__lowthird, flip_hi__midthird, flip_hi__highthird, round_ahead_pips__lowthird, round_ahead_pips__midthird, round_ahead_pips__highthird, pullback_to_round_or_half_pips__lowthird, pullback_to_round_or_half_pips__midthird, pullback_to_round_or_half_pips__highthird, K10_wall_level_pips__lowthird, K10_wall_level_pips__midthird, K10_wall_level_pips__highthird, K10_wall_any_pips__lowthird, K10_wall_any_pips__midthird, K10_wall_any_pips__highthird, stop__lowthird, stop__midthird, stop__highthird, risk_pips__lowthird, risk_pips__midthird, risk_pips__highthird, target1__lowthird, target1__midthird, target1__highthird, target2__lowthird, target2__midthird, target2__highthird, K43_retest_gap_atr__lowthird, K43_retest_gap_atr__midthird, K43_retest_gap_atr__highthird, K06_range24h_over_daily_atr__lowthird, K06_range24h_over_daily_atr__midthird, K06_range24h_over_daily_atr__highthird, yield_gap__lowthird, yield_gap__midthird, yield_gap__highthird, yield_gap_change20__lowthird, yield_gap_change20__midthird, yield_gap_change20__highthird, hour_jst__lowthird, hour_jst__midthird, hour_jst__highthird

### SMALL: 131 facts

- side_is_buy <- side | 
- weekly_same_direction <- K07_weekly_dir | ○ when TRUE | group 向き | K07/K08
- daily_same_direction <- K07_daily_dir | ○ when TRUE | group 向き | K07/K08
- h4_same_direction <- K07_h4_dir | ○ when TRUE | group 向き | K07/K08
- h1_same_direction <- K07_h1_dir | ○ when TRUE | CONSTANT (one value only: not tested, not scored) | group 向き | K07/K08
- depth_whole_over_618 <- K31_depth_whole_pct | K31
- whole_reached_50 <- K31_reached_50 | K31; nested in in_50_618, not scored
- whole_in_50_618 <- K31_in_50_618 | ○ when TRUE | group 場所 | K31/K29 A
- beyond_786 <- K53_beyond_786 | ○ when FALSE | group 場所 | K53
- depth_last_50_or_more <- depth_last_pct | K31; not scored (nested with last_in_50_618)
- depth_last_over_786 <- depth_last_pct | K53; not scored
- last_in_50_618 <- last_in_50_618 | ○ when TRUE | group 場所 | K31/K32
- flip_at_pullback <- K36_flip_at_pullback | ○ when TRUE | group 場所 | K36
- flip_behind <- flip_position | K36; near copy of flip_at_pullback, not scored
- flip_ahead_or_at_price <- flip_position | 
- band_3plus <- K23_band_3plus | ○ when TRUE | group 場所 | K23
- trendline_exists <- K17_line_exists | ○ when TRUE | group 場所 | K50 'a supporting line can be drawn'
- trendline_touched <- K17_line_touched | ○ when TRUE | group 場所 | K22
- trendline_broken <- K17_line_broken | no stated side
- double_at_pullback <- K34_double_at_pullback | ○ when TRUE | group 形と合図 | K34/K38
- neck_broken <- K28_neck_broken_03atr | ○ when TRUE | group 形と合図 | K28/K33
- next_bar_continued <- K28_next_bar_continued | ○ when TRUE | group 形と合図 | K28
- returned_to_neck <- K43_returned_to_neck | ○ when TRUE | group 形と合図 | K43 retest
- trigger_body_1atr <- K42_trigger_body_ge_1atr | ○ when TRUE | group 形と合図 | K42
- trigger_body_2atr <- trigger_body_atr | K42 power move; nested, not scored
- break_body_1atr <- break_body_atr_m5 | ○ when TRUE | group 形と合図 | K42
- next_body_1atr <- next_body_atr_m5 | K42
- rr1_ge_2 <- K56_rr1_ge_2 | ○ when TRUE | group 損切りと利確 | K56
- rr2_ge_2 <- K56_rr2_ge_2 | ○ when TRUE | group 損切りと利確 | K56
- wall_level_within3_h1 <- K10_wall_level_within3_h1 | K10; not scored (same idea)
- wall_level_within3_h4 <- K10_wall_level_within3_h4 | K10; not scored (same idea)
- wall_level_within3_d <- K10_wall_level_within3_d | K10; not scored (same idea)
- wall_any_within3_h1 <- K10_wall_any_within3_h1 | ○ when FALSE | group 損切りと利確 | K10; the one wall fact that is scored (includes round yen)
- wall_any_within3_h4 <- K10_wall_any_within3_h4 | K10; not scored (same idea)
- wall_any_within3_d <- K10_wall_any_within3_d | CONSTANT (one value only: not tested, not scored) | K10; not scored (same idea)
- wall_level_is_h4_or_h1_band <- K10_wall_level_kind | 
- wall_any_is_round_yen <- K10_wall_any_kind | 
- target1_from_near_band <- target1_from | 
- target1_from_far_band <- target1_from | 
- target1_from_swing_only <- target1_from | 
- h1_sma20_with <- h1_sma20 | ○ when TRUE | group 助け | K44/K47/K50
- h1_sma75_with <- h1_sma75 | ○ when TRUE | group 助け | K44/K47/K50
- h1_macd_sign_with <- h1_macd_sign | ○ when TRUE | group 助け | K44/K47/K50
- h1_macd_slope_with <- h1_macd_slope | ○ when TRUE | group 助け | K44/K47/K50
- h1_macd_hist_slope_with <- h1_macd_hist_slope | ○ when TRUE | group 助け | K44/K47/K50
- h1_rsi_stretched_with_side <- h1_rsi_zone | K45: no side stated for a trend
- h1_rsi_stretched_against_side <- h1_rsi_zone | K45: no side stated for a trend
- h4_sma20_with <- h4_sma20 | ○ when TRUE | group 助け | K44/K47/K50
- h4_sma75_with <- h4_sma75 | ○ when TRUE | group 助け | K44/K47/K50
- h4_macd_sign_with <- h4_macd_sign | ○ when TRUE | group 助け | K44/K47/K50
- h4_macd_slope_with <- h4_macd_slope | ○ when TRUE | group 助け | K44/K47/K50
- h4_macd_hist_slope_with <- h4_macd_hist_slope | ○ when TRUE | group 助け | K44/K47/K50
- h4_rsi_stretched_with_side <- h4_rsi_zone | K45: no side stated for a trend
- h4_rsi_stretched_against_side <- h4_rsi_zone | K45: no side stated for a trend
- range24h_ge_2_daily_atr <- range24h_ge_2_daily_atr | ○ when FALSE | group 危ない時 | K06 (the 2 is AI's assumption)
- move24h_with_side <- move24h_vs_side | no stated side
- us_event_60min <- K03_us_event_60min | ○ when FALSE | group 危ない時 | K03
- in_158_162 <- K05_in_158_162 | CONSTANT (one value only: not tested, not scored) | K05; constant
- yield_gap_with <- K01_yield_gap_dir | ○ when TRUE | group 危ない時 | K01
- weekday_Mon <- weekday_jst | 
- weekday_Tue <- weekday_jst | 
- weekday_Wed <- weekday_jst | 
- weekday_Thu <- weekday_jst | 
- weekday_Fri <- weekday_jst | 
- weekday_Sat <- weekday_jst | 
- axis_count_2plus <- K30_axis_count | K30; sum of A, B, C, not scored again
- axis_count_3 <- K30_axis_count | K30; not scored again
- first_scene_of_leg_end <- scene_no_same_leg_end | 
- price__lowthird <- price | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- price__midthird <- price | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- price__highthird <- price | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- atr_dir_pips__lowthird <- atr_dir_pips | cuts 20 / 26.6
- atr_dir_pips__midthird <- atr_dir_pips | cuts 20 / 26.6
- atr_dir_pips__highthird <- atr_dir_pips | cuts 20 / 26.6
- counter_move_atr__lowthird <- counter_move_atr | cuts 1.29 / 1.82
- counter_move_atr__midthird <- counter_move_atr | cuts 1.29 / 1.82
- counter_move_atr__highthird <- counter_move_atr | cuts 1.29 / 1.82
- pullback_extreme__lowthird <- pullback_extreme | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- pullback_extreme__midthird <- pullback_extreme | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- pullback_extreme__highthird <- pullback_extreme | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- whole_leg_start__lowthird <- whole_leg_start | price level (mostly a time proxy), not a condition; cuts 133.8 / 141.5
- whole_leg_start__midthird <- whole_leg_start | price level (mostly a time proxy), not a condition; cuts 133.8 / 141.5
- whole_leg_start__highthird <- whole_leg_start | price level (mostly a time proxy), not a condition; cuts 133.8 / 141.5
- whole_leg_end__lowthird <- whole_leg_end | price level (mostly a time proxy), not a condition; cuts 134.3 / 141.5
- whole_leg_end__midthird <- whole_leg_end | price level (mostly a time proxy), not a condition; cuts 134.3 / 141.5
- whole_leg_end__highthird <- whole_leg_end | price level (mostly a time proxy), not a condition; cuts 134.3 / 141.5
- flip_lo__lowthird <- flip_lo | price level (mostly a time proxy), not a condition; cuts 134.4 / 143.1
- flip_lo__midthird <- flip_lo | price level (mostly a time proxy), not a condition; cuts 134.4 / 143.1
- flip_lo__highthird <- flip_lo | price level (mostly a time proxy), not a condition; cuts 134.4 / 143.1
- flip_hi__lowthird <- flip_hi | price level (mostly a time proxy), not a condition; cuts 134.5 / 143.1
- flip_hi__midthird <- flip_hi | price level (mostly a time proxy), not a condition; cuts 134.5 / 143.1
- flip_hi__highthird <- flip_hi | price level (mostly a time proxy), not a condition; cuts 134.5 / 143.1
- round_ahead_pips__lowthird <- round_ahead_pips | cuts 33.2 / 66.47
- round_ahead_pips__midthird <- round_ahead_pips | cuts 33.2 / 66.47
- round_ahead_pips__highthird <- round_ahead_pips | cuts 33.2 / 66.47
- pullback_to_round_or_half_pips__lowthird <- pullback_to_round_or_half_pips | cuts 8.8 / 16.9
- pullback_to_round_or_half_pips__midthird <- pullback_to_round_or_half_pips | cuts 8.8 / 16.9
- pullback_to_round_or_half_pips__highthird <- pullback_to_round_or_half_pips | cuts 8.8 / 16.9
- K10_wall_level_pips__lowthird <- K10_wall_level_pips | cuts 30.6 / 86.93
- K10_wall_level_pips__midthird <- K10_wall_level_pips | cuts 30.6 / 86.93
- K10_wall_level_pips__highthird <- K10_wall_level_pips | cuts 30.6 / 86.93
- K10_wall_any_pips__lowthird <- K10_wall_any_pips | cuts 18.53 / 44.9
- K10_wall_any_pips__midthird <- K10_wall_any_pips | cuts 18.53 / 44.9
- K10_wall_any_pips__highthird <- K10_wall_any_pips | cuts 18.53 / 44.9
- stop__lowthird <- stop | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- stop__midthird <- stop | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- stop__highthird <- stop | price level (mostly a time proxy), not a condition; cuts 134.3 / 142.9
- risk_pips__lowthird <- risk_pips | cuts 15.7 / 23.4
- risk_pips__midthird <- risk_pips | cuts 15.7 / 23.4
- risk_pips__highthird <- risk_pips | cuts 15.7 / 23.4
- target1__lowthird <- target1 | price level (mostly a time proxy), not a condition; cuts 134.6 / 143.3
- target1__midthird <- target1 | price level (mostly a time proxy), not a condition; cuts 134.6 / 143.3
- target1__highthird <- target1 | price level (mostly a time proxy), not a condition; cuts 134.6 / 143.3
- target2__lowthird <- target2 | price level (mostly a time proxy), not a condition; cuts 134.3 / 141.5
- target2__midthird <- target2 | price level (mostly a time proxy), not a condition; cuts 134.3 / 141.5
- target2__highthird <- target2 | price level (mostly a time proxy), not a condition; cuts 134.3 / 141.5
- K43_retest_gap_atr__lowthird <- K43_retest_gap_atr | cuts -0.2033 / 0.3333
- K43_retest_gap_atr__midthird <- K43_retest_gap_atr | cuts -0.2033 / 0.3333
- K43_retest_gap_atr__highthird <- K43_retest_gap_atr | cuts -0.2033 / 0.3333
- K06_range24h_over_daily_atr__lowthird <- K06_range24h_over_daily_atr | cuts 0.67 / 0.99
- K06_range24h_over_daily_atr__midthird <- K06_range24h_over_daily_atr | cuts 0.67 / 0.99
- K06_range24h_over_daily_atr__highthird <- K06_range24h_over_daily_atr | cuts 0.67 / 0.99
- yield_gap__lowthird <- yield_gap | cuts 3.05 / 3.46
- yield_gap__midthird <- yield_gap | cuts 3.05 / 3.46
- yield_gap__highthird <- yield_gap | cuts 3.05 / 3.46
- yield_gap_change20__lowthird <- yield_gap_change20 | cuts -0.06 / 0.24
- yield_gap_change20__midthird <- yield_gap_change20 | cuts -0.06 / 0.24
- yield_gap_change20__highthird <- yield_gap_change20 | cuts -0.06 / 0.24
- hour_jst__lowthird <- hour_jst | cuts 10 / 17
- hour_jst__midthird <- hour_jst | cuts 10 / 17
- hour_jst__highthird <- hour_jst | cuts 10 / 17

SMALL score = number of ○ among these 32: weekly_same_direction, daily_same_direction, h4_same_direction, whole_in_50_618, beyond_786, last_in_50_618, flip_at_pullback, band_3plus, trendline_exists, trendline_touched, double_at_pullback, neck_broken, next_bar_continued, returned_to_neck, trigger_body_1atr, break_body_1atr, rr1_ge_2, rr2_ge_2, wall_any_within3_h1, h1_sma20_with, h1_sma75_with, h1_macd_sign_with, h1_macd_slope_with, h1_macd_hist_slope_with, h4_sma20_with, h4_sma75_with, h4_macd_sign_with, h4_macd_slope_with, h4_macd_hist_slope_with, range24h_ge_2_daily_atr, us_event_60min, yield_gap_with

SMALL facts with no stated good side (left out of the score): side_is_buy, depth_whole_over_618, whole_reached_50, depth_last_50_or_more, depth_last_over_786, flip_behind, flip_ahead_or_at_price, trendline_broken, trigger_body_2atr, next_body_1atr, wall_level_within3_h1, wall_level_within3_h4, wall_level_within3_d, wall_any_within3_h4, wall_any_within3_d, wall_level_is_h4_or_h1_band, wall_any_is_round_yen, target1_from_near_band, target1_from_far_band, target1_from_swing_only, h1_rsi_stretched_with_side, h1_rsi_stretched_against_side, h4_rsi_stretched_with_side, h4_rsi_stretched_against_side, move24h_with_side, in_158_162, weekday_Mon, weekday_Tue, weekday_Wed, weekday_Thu, weekday_Fri, weekday_Sat, axis_count_2plus, axis_count_3, first_scene_of_leg_end, price__lowthird, price__midthird, price__highthird, atr_dir_pips__lowthird, atr_dir_pips__midthird, atr_dir_pips__highthird, counter_move_atr__lowthird, counter_move_atr__midthird, counter_move_atr__highthird, pullback_extreme__lowthird, pullback_extreme__midthird, pullback_extreme__highthird, whole_leg_start__lowthird, whole_leg_start__midthird, whole_leg_start__highthird, whole_leg_end__lowthird, whole_leg_end__midthird, whole_leg_end__highthird, flip_lo__lowthird, flip_lo__midthird, flip_lo__highthird, flip_hi__lowthird, flip_hi__midthird, flip_hi__highthird, round_ahead_pips__lowthird, round_ahead_pips__midthird, round_ahead_pips__highthird, pullback_to_round_or_half_pips__lowthird, pullback_to_round_or_half_pips__midthird, pullback_to_round_or_half_pips__highthird, K10_wall_level_pips__lowthird, K10_wall_level_pips__midthird, K10_wall_level_pips__highthird, K10_wall_any_pips__lowthird, K10_wall_any_pips__midthird, K10_wall_any_pips__highthird, stop__lowthird, stop__midthird, stop__highthird, risk_pips__lowthird, risk_pips__midthird, risk_pips__highthird, target1__lowthird, target1__midthird, target1__highthird, target2__lowthird, target2__midthird, target2__highthird, K43_retest_gap_atr__lowthird, K43_retest_gap_atr__midthird, K43_retest_gap_atr__highthird, K06_range24h_over_daily_atr__lowthird, K06_range24h_over_daily_atr__midthird, K06_range24h_over_daily_atr__highthird, yield_gap__lowthird, yield_gap__midthird, yield_gap__highthird, yield_gap_change20__lowthird, yield_gap_change20__midthird, yield_gap_change20__highthird, hour_jst__lowthird, hour_jst__midthird, hour_jst__highthird

### Columns that are not made into facts
- time_utc: timestamp (a third of time cannot have both years)
- time_jst: timestamp
- pullback_extreme_time_jst: timestamp
- unknown_reasons: free text
- K03_japan_event_60min: not collected: empty in every scene
- us_events: same information as K03_us_event_60min
- K29_axis_A_zone: same values as K31_in_50_618
- K29_axis_B_shape: same values as K28_neck_broken_03atr
- K29_axis_C_flip: same values as K36_flip_at_pullback
- K23_band_touches: materials threshold 3 = column K23_band_3plus
- rr1: materials threshold 2 = column K56_rr1_ge_2
- rr2: materials threshold 2 = column K56_rr2_ge_2
- h1_rsi: materials threshold 70/30 = column h1_rsi_zone
- h4_rsi: materials threshold 70/30 = column h4_rsi_zone
- K10_wall_level_atr_h1: materials threshold 3 = column K10_wall_level_within3_h1
- K10_wall_level_atr_h4: materials threshold 3 = column K10_wall_level_within3_h4
- K10_wall_level_atr_d: materials threshold 3 = column K10_wall_level_within3_d
- K10_wall_any_atr_h1: materials threshold 3 = column K10_wall_any_within3_h1
- K10_wall_any_atr_h4: materials threshold 3 = column K10_wall_any_within3_h4
- K10_wall_any_atr_d: materials threshold 3 = column K10_wall_any_within3_d