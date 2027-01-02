"""K43 の戻りの深さを、3通りの測り方で出す(戻りの入り10回)。成績は計算しない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "big_wave/code"))
import numpy as np
import pandas as pd
import rules as Q

j = Q.load()
rows = []
for n, r in enumerate(j.choose(False).itertuples(), 1):
    if r.kind != "B":
        continue
    s = 1 if r.side == "long" else -1
    m = j.book.side[s]["M15"]
    i, b = int(r.i), int(r.brk_i)
    back = b + 1 + int(np.argmin(m.l.values[b + 1:i + 1]))
    top = m.h.values[b:back + 1].max()
    neck, low = s * r.neck, m.l.values[back]
    row = dict(entry_no=n, time=r.time)
    for tf in ("M15", "H1", "H4"):
        a = float(j.book.view(s, tf, np.datetime64(pd.Timestamp(r.time))).atr.values[-1])
        row[f"抜けた後の端から戻りの端まで_{tf}"] = round((top - low) / a, 2)
        row[f"抜けた足の終値から戻りの端まで_{tf}"] = round((m.c.values[b] - low) / a, 2)
        row[f"ネックの内側へ入った深さ_{tf}"] = round((neck - low) / a, 2)
    rows.append(row)
d = pd.DataFrame(rows)
print(d.to_string(index=False))
for c in d.columns[2:]:
    print(c, "0.3〜1.0 に入る", int(d[c].between(0.3, 1.0).sum()), "/", len(d))
d.to_csv(Path(__file__).resolve().parent / "k43_depth.csv", index=False, encoding="utf-8-sig")
