"""Entry lists only (no outcomes). usage: python build.py LADDER... OUT.pkl"""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "research_pdca/confirm_2023/code"), str(ROOT / "research_pdca/deck_wave/code")]
import common as C, data as D, scan as S, tables as Tb
M = C.load()
m1 = M.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
mk = D.Market(m1=m1)
out = []
for lad in sys.argv[1:-1]:
    d = S.find(mk, *lad.split(">"), methods=("reversal", "line_htf"))
    d = Tb.gate(d[d.method.isin(("reversal", "line_htf"))], **Tb.BASE).copy()
    d["time"], d["ladder"] = pd.to_datetime(d.time), lad
    d = d[(d.time >= pd.Timestamp("2022-02-11")) & (d.time < pd.Timestamp("2024-02-01"))]
    anti = d.side.map(dict(long="下", short="上"))
    d = d[(d.dir_D != anti) & (d.dir_D != "不明") & (d.dir_H4 == d.side.map(dict(long="上", short="下")))]
    d = d.sort_values("time", kind="stable").drop_duplicates(["side", "opp"])
    print(lad, len(d), flush=True)
    out.append(d)
    pd.concat(out, ignore_index=True).to_pickle(sys.argv[-1])
