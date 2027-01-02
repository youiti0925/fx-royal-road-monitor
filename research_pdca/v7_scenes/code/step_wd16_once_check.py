"""実験。観測専用。K09 の一度越えた線の文を、gb5 の列から別の書き方で計算し直して照らす。勝ち負けは読まない。
python3 -B code/step_wd16_once_check.py 前の言葉の表 [--break]。幅は K09 が実際に使った値(scratch の gb4/row.pkl の tol)。--break は 1 行の N を変えて見つかるかを見る。"""
import sys, re, pickle
sys.dont_write_bytecode = True
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timedelta
import pandas as pd

H = Path(__file__).resolve().parent.parent
rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
g = rd(H / "tables/step_gb5_cols.csv.gz").set_index("id"); sys.path.insert(0, str(H / "code")); import step_ck_swap as SW; w = rd(H / f"tables/{SW.WORDS}.csv.gz").set_index(["id", "項目"]); old = rd(sys.argv[1]).set_index(["id", "項目"])
main = rd(H / "tables/step_dw7_main.csv.gz").set_index("id")
p = pickle.loads(Path("/tmp/claude-0/s/297670254253/scratchpad/gb4/row.pkl").read_bytes()); p = p[1] if isinstance(p, tuple) else p
ids = [i for i in g.index if "決め83" in g.at[i, "K09_理由"]]
jst = lambda t: (lambda d: f"{d.month}/{d.day} {d:%H:%M}")(datetime.strptime(t, "%Y-%m-%dT%H:%M") + timedelta(hours=9))
bad = []; over = []
for i in ids:
    s = w.at[(i, "K09"), "理由_言葉"]
    if "--break" in sys.argv and i == ids[0]: s = s.replace("pips手前", "9pips手前", 1) if "pips手前" in s else s.replace("触れた", "9.9pips手前")
    lines = g.at[i, "K09_一度だけの線"].split() + g.at[i, "K09_一度だけの線_日足"].split()
    objs = list(zip(*(g.at[i, f"K09_届いた物_{k}"].split("、") for k in ("新", "値段", "時刻"))))
    sg = 1 if main.at[i, "向き"] == "買い" else -1; M = Decimal(str(100 * p[i]["tol"])).quantize(Decimal("0.1"))
    c = [(max(sg * (Decimal(px) - Decimal(v)) * 100, Decimal(0)), v, px, t) for v in lines for name, px, t in objs if name.split()[-1] == v]
    far, v, px, t = min(c, key=lambda z: z[0])
    N = far.quantize(Decimal("0.1"))
    if far > M: over.append(i)
    want = [v, jst(t), px, (f"{N}pips手前" if far > 0 else "線に触れた")]
    got_m = re.search(r"幅([\d.]+)", s)
    if any(x not in s for x in want) or not got_m or Decimal(got_m[1]) != M or not s.endswith("→○"): bad.append((i, want, str(M), s))
j = old.reindex(w.index); ch = w.index[(w.理由_言葉 != j.理由_言葉) | (w.答え != j.答え)]
print("K09 の一度越えの行", len(ids), "違い", len(bad), "N>M", len(over), "替わった行", len(ch), "K09 以外", sum(k != "K09" for _i, k in ch), "88 行の外", sum(i not in ids for i, _k in ch), "長さ最大", int(w.loc[[(i, "K09") for i in ids]].理由_言葉.str.len().max()))
for x in bad[:3]: print(x)
