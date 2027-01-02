"""実験。観測専用 / 売買未使用。決め 98 で K40 が替わったので、K40 を読む表の鎖を step_gb7_cols で作り直す(K41 = fr7 → 列を写す fr8 → wk2)。
元の部品は書き替えない(読み込む時に表の名前だけ読み替える)。前の表は上書きしない: 出す表 = step_fr7g7_cols・step_fr8g7_cols・step_wk2g7_cols。勝ち負けは読まない。
python3 -B code/step_k40chain_g7.py fr7 | fr8 | wk2part 秒 | wk2 | check"""
import gzip, os, shutil, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
import pandas as pd

GB = "step_gb7_cols"
os.environ["WK2_GB"] = str(TAB / f"{GB}.csv.gz")


def module(name, file, pairs):
    p = H / "code" / file; src = p.read_text(encoding="utf-8")
    for a, b in pairs:
        assert src.count(a) >= 1, ("読み替える字が無い", a); src = src.replace(a, b)
    m = types.ModuleType(name); m.__file__ = str(p); sys.modules[name] = m; exec(compile(src, str(p), "exec"), m.__dict__); return m


def fr7():
    F = module("k40c_fr7", "step_fr7_cols.py", [('TAB = H / "tables/step_fr7_cols.csv.gz"', 'TAB = H / "tables/step_fr7g7_cols.csv.gz"')])
    shutil.copy(TAB / "step_fr7_cols.csv.gz", F.TAB)       # k41 は今の表の戻り・K24・K43 の列を読み、K41 の列だけ出し直して同じ道に書く
    F.k41(f"{GB}.csv.gz"); F.c41(f"{GB}.csv.gz")


def fr8():
    F = module("k40c_fr8", "step_fr8_cols.py", [('TAB = H / "tables/step_fr8_cols.csv.gz"', 'TAB = H / "tables/step_fr8g7_cols.csv.gz"'), ('rd("step_fr7_cols.csv.gz")', 'rd("step_fr7g7_cols.csv.gz")'),
                                                ('("step_fr7_cols", list(old.columns))', '("step_fr7g7_cols", list(old.columns))'), ('("step_gb5_cols", [', f'("{GB}", [')])
    F.table()


def wk2(cmd, *a):
    W = module("k40c_wk2", "step_wk2.py", [])
    assert W.GBNAME == GB
    if cmd == "part": W.part(*a)
    else:
        W.table(); shutil.copy(W.OUT, TAB / "step_wk2g7_cols.csv.gz"); print("写した", W.OUT.name, "→ step_wk2g7_cols.csv.gz")


def rd(n): return pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")


def check():
    """替わらないはずの列が同じ事・K41 が替わるのは K40 が替わった行だけの事を数える。K41 の替わる行を step_k40chain_g7_k41.csv に出す。"""
    a40, b40 = rd("step_gb5_cols"), rd(GB); k40 = ["K40_新", "K40_足の時刻", "K40_足の分足"]
    moved = set(b40.index[(a40[k40].reindex(b40.index) != b40[k40]).any(axis=1)]); print("K40(答え・足の時刻・分足)が替わる行", len(moved))
    bad = 0
    for old, new in (("step_fr7_cols", "step_fr7g7_cols"), ("step_fr8_cols", "step_fr8g7_cols"), ("step_wk2_cols", "step_wk2g7_cols")):
        a, b = rd(old), rd(new); assert list(a.index) == list(b.index) and list(a.columns) == list(b.columns), ("行か列が違う", new, set(a.columns) ^ set(b.columns))
        d = a != b; cols = [c for c in a.columns if d[c].any()]
        k41 = [c for c in cols if c.startswith("K41")]; other = [c for c in cols if c not in k41 and c != "変わった決め"]
        out = [i for i in a.index[d[k41].any(axis=1)] if i not in moved] if k41 else []
        print(new, "替わる列", {c: int(d[c].sum()) for c in cols}, "| K41 でない列の違い", sum(int(d[c].sum()) for c in other), "| K40 が同じ行の K41 の違い", len(out), out[:6])
        bad += len(other) + len(out)
    a, b = rd("step_wk2_cols"), rd("step_wk2g7_cols")
    last = set(__import__("re").findall(r"\b(?:BL|R|X)\d{4}(?:_cf)?\b", (H / "FINAL20B.md").read_text()))
    ch = [i for i in a.index if a.at[i, "K41"] != b.at[i, "K41"]]
    rows = [dict(id=i, 組=b40.at[i, "組"], K41_前=a.at[i, "K41"], K41_新=b.at[i, "K41"], **{f"K40_前_{c[4:]}": a40.at[i, c] for c in k40}, **{f"K40_新_{c[4:]}": b40.at[i, c] for c in k40}) for i in ch if i not in last]
    pd.DataFrame(rows).to_csv(TAB / "step_k40chain_g7_k41.csv", index=False)
    print("K41 の答えが替わる行", len(ch), "(一覧は取ってある場面を除いて", len(rows), "行)", pd.Series([f"{r['組']} {r['K41_前']}→{r['K41_新']}" for r in rows]).value_counts().to_dict())
    print("判定", "通り" if not bad else f"違いあり {bad}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "fr7": fr7()
    elif c == "fr8": fr8()
    elif c == "wk2part": wk2("part", sys.argv[2])
    elif c == "wk2": wk2("table")
    else: check()
