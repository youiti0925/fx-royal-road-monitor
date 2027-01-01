"""手順FA2 の足し分: K09_main_届いた物(三角の行と空の行)・K09_main_届いた値段・K09_main_理由・K14_main_理由(全行)。○×は変えない。勝ち負けは読まない。
名前の材料は step_dl2_detail(三角も線の場面も同じ K09 の計算)。4時間足の戻りの帯の値段は、K31_main ○ の行は step_fa_cols の帯、ほかは dl2 の帯。python -B step_fa2_why_names.py"""
import gzip
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
TAB = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
p = TAB / "step_fa2_cols.csv.gz"; T = rd(p.name); M = rd("step_dw6_main.csv.gz").set_index("id")
D = rd("step_dl2_detail.csv.gz").set_index("id"); F = rd("step_fa_cols.csv.gz").set_index("id")
BAND, DBAND = "4時間足の戻りの帯", "日足の戻りの帯"
if "K09_main_届いた物_前" not in T: T["K09_main_届いた物_前"] = T["K09_main_届いた物"]
if "K14_main_理由_前" not in T: T["K14_main_理由_前"] = T["K14_main_理由"]


def items(i, a):
    """dl2 と K31_main から [(名前, 値段)]。"""
    d = D.loc[i]; got = []
    for n, c in (("4時間足の線", "K09_4時間の線"), ("日足の線", "K09_日足の線")): got += [(n, v) for v in d[c].split()]
    band = d["K09_戻りの帯"]
    if T.K31_main[a] == "○": band = f"{float(F.at[i, 'K31_帯下']):.3f}〜{float(F.at[i, 'K31_帯上']):.3f}"
    if band: got.append((BAND, band))
    if d["K09_日足の戻りの帯"]: got.append((DBAND, d["K09_日足の戻りの帯"]))
    return got


names, prices, why09, why14 = [], [], [], []
for a, r in enumerate(T.to_dict("records")):
    i, a09 = r["id"], r["K09_main"]; old = r["K09_main_届いた物_前"]
    if a09 == "○":
        if M.at[i, "形"] == "e2" and old:          # 線の場面の今の文はそのまま
            have = dict(items(i, a))
            got = [(x.split(" ")[0], x.split(" ")[1] if " " in x else have.get(x, "")) for x in old.split("、")]
            text = old
        else:
            got = items(i, a); text = "、".join(n if "帯" in n else f"{n} {v}" for n, v in got)
        names.append(text); prices.append("、".join(v or "値段なし" for _n, v in got))
        why09.append("届いた物: " + "、".join(f"{n}({v or '値段なし'})" for n, v in got) if got else "")
    else:
        names.append(""); prices.append("")
        why09.append("4時間足・日足の線にも戻りの帯にも届いていない" if a09 == "×" else "")
    buy = M.at[i, "向き"] == "買い"; foot = {"M5": "5分足", "M15": "15分足"}[r["K14_足"]]
    low, verb = ("押し安値", "割") if buy else ("戻り高値", "越え")
    head = f"{low} {r['K14_main_値段']}({r['K14_main_山谷の足']} UTC の足)を、{foot}の終値で"
    if r["K14_main"] == "○": s = head + ("割っていない" if buy else "越えていない")
    elif r["K14_main"] == "×":
        t = pd.Timestamp(r["K14_main_割った足"]); s = head + f"{t.month}月{t.day}日{t.hour}時{t.minute:02d}分(UTC)に{'割った' if buy else '越えた'}"
    else: s = ""
    why14.append(s + (f"。{r['K14_main_理由_前']}" if r["K14_main_理由_前"] else ""))
T["K09_main_届いた物"], T["K09_main_届いた値段"], T["K09_main_理由"], T["K14_main_理由"] = names, prices, why09, why14
head = gzip.decompress(p.read_bytes()).decode().split("\n", 1)[0] + "\n"
p.write_bytes(gzip.compress((head + T.to_csv(index=False)).encode(), mtime=0))
for k in ("K09", "K14"):
    ox = T[k + "_main"].isin(["○", "×"]); print(k, "○×", int(ox.sum()), "理由が空", int((ox & (T[k + "_main_理由"] == "")).sum()))
n = T["K09_main_届いた物"] != ""
print("○で名前が空", int(((T.K09_main == "○") & ~n).sum()), "×で名前あり", int(((T.K09_main == "×") & n).sum()), "値段なしを含む", T.id[T["K09_main_届いた値段"].str.contains("値段なし")].tolist())
print("名前が変わった行", M.loc[T.id[T["K09_main_届いた物"] != T["K09_main_届いた物_前"]], "形"].value_counts().to_dict())
