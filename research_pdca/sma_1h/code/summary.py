"""python -B summary.py : facts for README from tables/rows*.csv"""
from pathlib import Path
import pandas as pd
T = Path(__file__).resolve().parents[1] / "tables"
D = pd.concat([pd.read_csv(T / "rows.csv"), pd.read_csv(T / "rows_ai_fx.csv")], ignore_index=True).fillna("")
print("cells", len(D), "win", D.win_pct.min(), D.win_pct.max(), "win>=78:", (D.win_pct >= 78).sum(), "win>breakeven", (D.win_pct > D.breakeven_pct).sum(), "pips>0", (D.pips > 0).sum(), "by year", D[D.pips > 0].groupby("year").size().to_dict())
for c in ("rand_p", "randw_p"):
    d = D[D[c] != ""]
    for t in (.05, .01):
        print(c, t, int((d[c].astype(float) < t).sum()), "of", len(d), d[d[c].astype(float) < t].groupby("year").size().to_dict())
K = ["change", "entry", "stop", "early_exit", "flat_filter"]
P = D.pivot_table(index=K, columns="year", values="pips", aggfunc="first")
print("positive in both years:\n", P[(P[1] > 0) & (P[2] > 0)])
M = D[D.group == "main"].copy()
M["sum"] = M.pips
for col in ("flat_filter", "early_exit"):
    others = [k for k in K if k != col] + ["year"]
    q = M.pivot_table(index=others, columns=col, values="pips", aggfunc="first")
    a, b = ("on", "off") if col == "flat_filter" else ("close", "no")
    print(col, a, "beats", b, "in", int((q[a] > q[b]).sum()), "of", len(q))
def line(r):
    name = r.change or f"{r.entry} / {r.stop} / early={r.early_exit} / filter={r.flat_filter}"
    return f"- {name} / Y{r.year}: {r.entries}回 {r.wins}勝{r.losses}敗 勝率{r.win_pct}%(損益分かれ目{r.breakeven_pct}%) {r.pips:+}pips {r.yen:+,}円 最悪{r.worst_pips}pips 最大の下げ{r.maxdd_pips}pips 週{r.per_week}回 | でたらめ 平均{r.rand_mean:+}pips 上位5%{r.rand_p95:+} p={r.rand_p}" + ("" if r.randw_mean == "" else f" | 同じ幅 平均{int(r.randw_mean):+} p={r.randw_p}")
head = "# 全部の行(実験。確かめではない)\n\n1万通貨(1pip=100円)。Y1=2022-02-11..2023-01-31、Y2=2023-02-01..2024-01-31。\n"
(T / "all_rows.md").write_text(head + "\n".join(line(r) for r in D.itertuples()) + "\n")
m = D[(D.group == "main") & (D.stop == "S1") & (D.entry == "basic")]
print("\n".join(line(r) for r in m.itertuples()))
print("\n".join(line(r) for r in D[(D.entry == "cluster") & (D.stop == "S1") & (D.flat_filter == "on") & (D.group == "main")].itertuples()))
print("\n".join(line(r) for r in D[(D.group == "main") & (D.stop != "S1") & (D.flat_filter == "on") & (D.early_exit == "no")].itertuples()))
