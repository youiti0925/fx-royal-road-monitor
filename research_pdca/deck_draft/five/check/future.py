"""先読み試験6件: 判断の時刻より後の1分足をでたらめな値に置きかえて、作った人のコードの答えが変わらないか。種 4242。成績は見ない。"""
import sys, random
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import five as F, lists, truncate as Tr
m = F.load_m1(); full = F.Book(m); R = random.Random(4242); g = np.random.default_rng(4242); rows = []; jobs = []
for tf in ("M15","M5"):
    x = pd.read_csv(F.HERE/f"tables/four_or_more_{tf}.csv", encoding="utf-8-sig")
    for r in x.iloc[R.sample(range(len(x)), 2 if tf == "M5" else 1)].itertuples(): jobs.append(("scan", tf, r))
for e in R.sample([e for e in lists.entries(Path(sys.argv[1])) if not e["list"].startswith("(")], 3): jobs.append(("list", e["tf"], e))
for kind, tf, r in jobs:
    T = pd.Timestamp(full.side(tf, int(r.side)).end[int(r.i)]) if kind == "scan" else r["time"]
    y = m.copy(); k = (y.t >= T).values; n = k.sum(); base = g.uniform(80, 200, (n, 4))
    y.loc[k, "o"], y.loc[k, "c"] = base[:, 0], base[:, 1]; y.loc[k, "h"] = base.max(1); y.loc[k, "l"] = base.min(1); bk = F.Book(y)
    a, b = [(Tr.scan_answer(z, tf, int(r.side), int(r.i)) if kind == "scan" else lists.evaluate(z, r)) for z in (full, bk)]
    rows.append(dict(kind=kind, tf=tf, time=T, same=str(a) == str(b), replaced=n)); print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(Path(__file__).parent/"future_random.csv", index=False)
