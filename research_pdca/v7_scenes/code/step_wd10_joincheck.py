"""実験。観測専用。言葉の表の答えが、つなぎ(plan3 + step_ck_swap の出どころ)の答えと 1 行でも違えば終了コード 1。勝ち負けは読まない。
python3 -B step_wd10_joincheck.py [照らすつないだ表(step_ck_items3.csv.gz)]  … 2 つ目を渡すと、その表との違いも項目ごとに出す(止める条件にはしない)
python3 -B step_wd10_joincheck.py --break  … 言葉の表の答えを 1 行わざと替えて、止まる事を見る(表は書き替えない)"""
import sys, types, collections
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code"))
import pandas as pd
import step_ck_join3 as J
import step_ck_swap as SW

rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
orig = J.module                       # 理由の直し(step_ck_plainwhy)は言葉の表を読むので通さない(○× は変えない段)
J.module = lambda tab, name: types.SimpleNamespace(plain=lambda g, t: ({}, [])) if name == "step_ck_plainwhy" else orig(tab, name)
P, _ids, got, _m, _b = J.build(H / "tables")
waiting = [x for x in P if x["項目"] == "K23" and x["種類"] == "答え" and x["元の表"] != SW.K23T]
if waiting: print("注意: つなぎはまだ K23 に", SW.K23T, "を使っていない(下の K23 の違いはそのため)")
w = rd(H / "tables/step_wd_words_v7.csv.gz")
args = [a for a in sys.argv[1:] if a != "--break"]
if "--break" in sys.argv: w.loc[0, "答え"] = "×" if w.loc[0, "答え"] != "×" else "○"
bad = collections.Counter(k for i, k, a in zip(w["id"], w["項目"], w["答え"]) if got.get(k, {}).get(i) != a)
print("照らした行", len(w), "つなぎと違う", sum(bad.values()), dict(bad))
if args:
    p = Path(args[0]); t = rd(p).set_index("id"); n = collections.Counter(); lack = set()
    for i, k, a in zip(w["id"], w["項目"], w["答え"]):
        if k not in t.columns or i not in t.index: lack.add(k); continue
        if t.at[i, k] != a: n[k, t.at[i, k], a] += 1
    per = collections.Counter()
    for (k, _x, _y), v in n.items(): per[k] += v
    print("渡された表", p.name, "更新", pd.Timestamp(p.stat().st_mtime, unit="s"), "違う行", sum(per.values()), dict(per), "列や行が無い", sorted(lack))
    for (k, x, y), v in sorted(n.items()): print("  ", k, "渡された表", x, "言葉の表", y, v)
sys.exit(1 if bad else 0)
