"""python -B ref.py : measures on the 12 reference boxes -> tables/reference12.csv and tables/separation.csv"""
from measure import *
TB = Path(__file__).resolve().parents[1] / "tables"
B = bars()
rows = []
for no, tf, a, z in refs(B):
    m = measure(B[tf], a, z)
    rows.append(dict(box=f"新{no}", frame=tf, designer=REF_V[no], bars=m["n"], cross=m["cross"],
                     cross_per_20=round(20 * m["cross"] / m["n"], 2), upper_share=round(m["upper"], 2),
                     time_imbalance=round(abs(m["upper"] - .5), 2), drift=round(abs(m["drift"]), 2), drift_signed=round(m["drift"], 2),
                     top_bars=m["top_bars"], bot_bars=m["bot_bars"], edge_min=min(m["top_bars"], m["bot_bars"]),
                     longest_leg=round(m["leg"], 2), height_atr=round(m["atr"], 1)))
g = pd.DataFrame(rows); g.to_csv(TB / "reference12.csv", index=False); print(g.to_string(index=False))
sep = []
for k, hi_good in (("cross", True), ("cross_per_20", True), ("time_imbalance", False), ("drift", False),
                   ("edge_min", True), ("longest_leg", False), ("height_atr", True), ("height_atr", False)):
    R, N = g[g.designer == "range"][k], g[g.designer == "not"][k]
    worst = R.min() if hi_good else R.max()
    rej = [x for x, v in zip(g[g.designer == "not"].box, N) if (v < worst if hi_good else v > worst)]
    sep.append(dict(measure=k, range_is="high" if hi_good else "low", range5_min=R.min(), range5_max=R.max(),
                    not4_min=N.min(), not4_max=N.max(), separates_all_4=len(rej) == 4, not_boxes_rejected=" ".join(rej)))
s = pd.DataFrame(sep); s.to_csv(TB / "separation.csv", index=False); print(s.to_string(index=False))
