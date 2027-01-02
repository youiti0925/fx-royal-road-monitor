"""実験。観測専用 / 売買未使用。手順FR4: 理由の文の直した言葉の列(元の表は書き換えない)。勝ち負けは読まない。
python3 -B code/step_fr4_words.py -> tables/step_fr4_words.csv"""
import csv, re, sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
T = Path(__file__).resolve().parents[1] / "tables"
rd = lambda n: pd.read_csv(T / n, comment="#", dtype=str, keep_default_na=False)
PRE = re.compile(r"step_\w+ の列 \w+\(([^)]*)\)。前の答え=[○×]: ")
rows = []
for name, cols in (("step_fa_cols.csv.gz", ("K01_why", "K17_18_why")), ("step_ck_fa_why.csv.gz", ("理由",))):
    t = rd(name)
    for c in cols:
        for r in t[t[c].map(lambda v: bool(PRE.search(v)))].to_dict("records"):
            item = r.get("item") or c.split("_")[0]
            new = PRE.sub(r"(\1)。", r[c])
            ax = {k: "" for k in ("金利", "中銀", "通貨の強さ", "リスク")}
            if item == "K01":
                for k, head in (("金利", "金利:"), ("中銀", "中銀の姿勢:"), ("通貨の強さ", "通貨の強さ:"), ("リスク", "リスクの向き:")):   # 文の中に " / " があるので切り分けない
                    m = re.search(head + r".*?→ 入る向き[にと]?(味方|逆|どちらでもない|分からない)", new)
                    if m: ax[k] = m.group(1)
            rows.append(dict(id=r["id"], 項目=item, 元の表=name, 元の列=c, 直した言葉=new, **ax))
fa = rd("step_fa_cols.csv.gz")
for r in fa[(fa.K06_下げATR == fa.K06_上げATR) & fa.K06_印.isin(["急落", "急騰"])].to_dict("records"):
    kind = "陰線なので急落" if r["K06_印"] == "急落" else "陽線なので急騰"
    rows.append(dict(id=r["id"], 項目="K06", 元の表="表の列ではない(code/step_fj3_pics.py の k06 が作る文)", 元の列="",
                     直した言葉=f"下げも上げも {r['K06_下げATR']} 本分 = 同じ 1 本の足。その足が{kind}の印 → {r['K06_new']}", 金利="", 中銀="", 通貨の強さ="", リスク=""))
x = pd.DataFrame(rows)
(T / "step_fr4_words.csv").write_text("# 実験。観測専用。手順FR4。元の表は書き換えていない。\n" + x.to_csv(index=False), encoding="utf-8")
m = rd("step_dw7_main.csv.gz"); main = set(m[m["組_合わせ"] == "主"].id)
print(x.groupby(["項目", "元の表", "元の列"]).id.agg(lambda s: (len(s), len(set(s) & main))))
k = x[x.項目 == "K01"]; print("K01 4軸が全部読めた行", int(((k.金利 != "") & (k.中銀 != "") & (k.通貨の強さ != "") & (k.リスク != "")).sum()), len(k))
