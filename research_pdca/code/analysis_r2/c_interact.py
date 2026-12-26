"""Round 2 (d)(e): cost by hour and two-feature interactions on the current rule sets, TRAIN only."""
from common2 import *
mkt = train_market(); ctx = Context(mkt)
def tab(d, keys, minn=1):
    g = d.groupby(keys, observed=True)
    t = pd.DataFrame({"n": g.size(), "win%": g.R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.R.mean(), "sumR": g.R.sum(),
                      "R22": g.apply(lambda x: x.R[x.year == 2022].mean()), "R23": g.apply(lambda x: x.R[x.year == 2023].mean()),
                      "q_pos": g.apply(lambda x: f"{(x.groupby(x.entry_time.dt.to_period('Q')).R.mean() > 0).sum()}/{x.entry_time.dt.to_period('Q').nunique()}")})
    print(t[t.n >= minn].round(3).to_string())
sw = current(mkt, ctx, "SWEEP"); ob = current(mkt, ctx, "ORB")
for d in (sw, ob): d["year"] = d.entry_time.dt.year; d["sig_hour"] = d.signal_bar.dt.hour
print("=== (d) COST: spread at entry (pips) by entry hour, and cost/stop")
for nm, d in (("SWEEP", sw), ("ORB", ob)):
    print(nm); print(d.groupby("hour").agg(n=("R", "size"), spread_med=("spread_pips", "median"), spread_p90=("spread_pips", lambda x: x.quantile(.9)),
          cost_stop_med=("cost_stop", "median"), meanR=("R", "mean")).round(3).to_string())
    d["sp"] = pd.cut(d.spread_pips, [-1, 0.2, 0.3, 9], labels=["<=0.2", "0.3", ">0.3"])
    print("loss share by cost/stop tercile:"); tab(d, pd.qcut(d.cost_stop, 3))
    print("zero-cost mean R:", round(((d.gross_pips) / d.risk_pips).mean(), 3), " cost 0.8:", round(((d.gross_pips - .8) / d.risk_pips).mean(), 3))
print("\n=== SWEEP interactions")
sw["late"] = np.where(sw.sig_hour >= 12, "sig 12-15", "sig 07-11")
sw["pd"] = np.where(sw.prev_day_dir_align > 0, "with prev day", "against prev day")
sw["cb"] = pd.cut(sw.close_back_inside_pips, [0, 5, 10, 99], labels=["cb<=5", "cb 5-10", "cb>10"])
sw["cba"] = pd.cut(sw.closeback_atr, [0, 0.33, 0.8, 99], labels=["cb<=.33atr", "mid", "cb>.8atr"])
sw["d1s"] = pd.cut(sw.d1_slope_side, [-999, -27, 20, 999], labels=["against D1 slope", "flat", "with D1 slope"])
sw["pr"] = pd.cut(sw.pierce_pips, [0, 7, 99], labels=["pierce<7", "pierce>=7"])
sw["prn"] = pd.cut(sw.pierce_prange, [0, 0.07, 0.16, 9], labels=["p/range<.07", "mid", "p/range>=.16"])
for k in ("pd", "late", "cb", "cba", "d1s", "pr", "prn", "sp"): print(f"\n-- {k}"); tab(sw, k)
for a, b in (("pd", "late"), ("pd", "cb"), ("pd", "d1s"), ("pd", "pr"), ("pd", "side_name"), ("late", "cb"), ("late", "sp"), ("late", "side_name"), ("cb", "pr"), ("sp", "cb")):
    print(f"\n-- {a} x {b}"); tab(sw, [a, b])
print("\nprev-day-direction split by quarter (mean R, n):")
print(sw.groupby([sw.entry_time.dt.to_period("Q"), "pd"]).R.agg(["size", "mean"]).round(2).unstack().to_string())
print("\npierce (pips) vs pierce/prev-range inside each prev-range half (is the pip threshold a volatility artefact?)")
sw["vol"] = np.where(sw.prev_range_pips >= sw.prev_range_pips.median(), "wide prev day", "narrow prev day")
tab(sw, ["vol", "pr"]); tab(sw, ["vol", "prn"])
print("\n=== ORB interactions")
ob["mon"] = np.where(ob.weekday == 0, "Mon", "Tue-Fri")
ob["stopb"] = pd.cut(ob.risk_pips, [0, 12, 16, 22, 30, 999])
ob["asiab"] = pd.cut(ob.asia_width_pips, [0, 20, 25, 32, 45, 999])
ob["atrb"] = pd.cut(ob.atr14_pips, [0, 8.5, 10, 13, 99])
ob["prb"] = pd.cut(ob.prev_range_pips, [0, 55, 65, 80, 100, 999])
ob["h4"] = ob.h4_trade_align.map({-1: "against H4", 0: "flat", 1: "with H4"})
ob["d1flat"] = np.where(ob.d1_sma20_slope.abs() <= 19, "D1 flat", "D1 sloped")
for k in ("mon", "stopb", "asiab", "atrb", "prb", "h4", "d1flat", "sig_hour"): print(f"\n-- {k}"); tab(ob, k)
ob["quiet"] = np.where(ob.risk_pips <= 16, "stop<=16", "stop>16")
for a, b in (("mon", "quiet"), ("mon", "h4"), ("quiet", "h4"), ("quiet", "d1flat"), ("mon", "side_name"), ("quiet", "sig_hour"), ("mon", "sig_hour")):
    print(f"\n-- {a} x {b}"); tab(ob, [a, b])
print("\nMonday split by quarter:"); print(ob.groupby([ob.entry_time.dt.to_period("Q"), "mon"]).R.agg(["size", "mean"]).round(2).unstack().to_string())
print("\nMonday: why?  exits and path"); print(ob.groupby("mon").agg(n=("R", "size"), stop_share=("exit_reason", lambda x: (x == "stop").mean()), mfe=("post_mfe_R", "median"), mae=("post_mae_R", "median"),
      risk=("risk_pips", "median"), asia=("asia_width_pips", "median"), gap=("week_gap_pips", lambda x: x.abs().median())).round(3).to_string())
