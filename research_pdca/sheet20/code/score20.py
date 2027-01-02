"""EXPERIMENT (実験). Join the readers' marks with the outcomes of the 20 scenes. No study_gate; not the royal-road verification."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate
conditions_gate.require(ROOT / "research_pdca/sheet20")
import pandas as pd
D = ROOT / "research_pdca/sheet20"
m = {k: pd.read_csv(D / f"marks/marks_{k}.csv") for k in "ABCD"}
first = pd.concat([m["A"], m["B"]]); second = pd.concat([m["C"], m["D"]])
j = first.merge(second, on=["scene", "id"], suffixes=("_1", "_2"))
it = j[j.id != "ALL"]
print(f"2人の印が同じ: {(it.mark_1 == it.mark_2).mean()*100:.0f}% ({(it.mark_1 == it.mark_2).sum()}/{len(it)})")
ox = it[it.mark_1.isin(["o", "x"]) & it.mark_2.isin(["o", "x"])]
print(f"  ○×だけで比べて逆の印: {(ox.mark_1 != ox.mark_2).sum()}/{len(ox)}")
ag = it.assign(same=it.mark_1 == it.mark_2).groupby("id").same.mean().sort_values()
print("  合わない項目(下から8):", ", ".join(f"{k} {v*100:.0f}%" for k, v in ag.head(8).items()))
al = j[j.id == "ALL"]; print("全体の答え:", al.mark_1.value_counts().to_dict(), al.mark_2.value_counts().to_dict())
o = pd.read_csv(D / "tables/outcomes_KEEP_FROM_READERS.csv"); print(o.columns.tolist())
n = it.assign(o1=it.mark_1 == "o", o2=it.mark_2 == "o", x1=it.mark_1 == "x", x2=it.mark_2 == "x").groupby("scene")[["o1", "o2", "x1", "x2"]].sum()
n["o"] = (n.o1 + n.o2) / 2; n["x"] = (n.x1 + n.x2) / 2
t = n[["o", "x"]].join(o.set_index(o.columns[0]))
pd.set_option("display.width", 250); print(t.to_string())
t.to_csv(D / "tables/score20.csv")
