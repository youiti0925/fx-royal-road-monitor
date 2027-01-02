"""実験。観測専用。つなぎ直し(決め 92〜97)の前と後で、替わった行を項目ごと・組ごとに出す。理由の文は数えるだけ。勝ち負けは読まない。
python3 -B step_ck_diff4.py 前の表.csv.gz 後の表.csv.gz [出す行の一覧.csv]
取ってある 20 場面(FINAL20B.md)の id は、画面にも一覧にも出さない(数には入れる)。"""
import re
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).set_index("id")
a, b = rd(sys.argv[1]), rd(sys.argv[2])
held = set(re.findall(r"\b(?:BL|R|X)\d{4}(?:_cf)?\b", (H / "FINAL20B.md").read_text(encoding="utf-8")))
assert set(a.index) == set(b.index), ("行が違う", len(a), len(b))
b = b.loc[a.index]
g = rd(H / "tables/step_dw7_main.csv.gz").reindex(a.index)["組_合わせ"]
print("行", len(a), "前だけの列", sorted(set(a.columns) - set(b.columns)), "後だけの列", sorted(set(b.columns) - set(a.columns)))
rows, text = [], 0
for c in [c for c in a.columns if c in b.columns]:
    d = a[c] != b[c]
    if not d.any(): continue
    if c.endswith(("理由", "内訳")): text += 1; print(c, "(文)", int(d.sum()), "行"); continue
    out = []
    for name in ("主", "重ね", "比べる", "落ちた(数えない)"):
        q = d & (g == name)
        if not q.any(): continue
        vc = (a[c][q] + "→" + b[c][q]).value_counts()
        out.append(f"{name} {int(q.sum())}(" + "、".join(f"{k} {v}" for k, v in vc.head(6).items()) + (" ほか" if len(vc) > 6 else "") + ")")
        rows += [dict(id=i, 組=name, 項目=c, 前=a.at[i, c], 後=b.at[i, c]) for i in a.index[q] if i not in held]
    print(c, "全部", int(d.sum()), "|", " / ".join(out))
if len(sys.argv) > 3:
    pd.DataFrame(rows, columns=["id", "組", "項目", "前", "後"]).to_csv(sys.argv[3], index=False); print("一覧", sys.argv[3], len(rows), "行(取ってある場面は除く)")
