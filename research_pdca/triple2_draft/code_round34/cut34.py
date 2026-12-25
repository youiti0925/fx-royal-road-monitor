"""打ち切り試験: 判断の時より後の1分足を消したデータから作り直し、その時までの行と絵が同じかを見る。
python cut34.py list  → 10件を選ぶ / python cut34.py <k>"""
import gzip, os, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "round34"
BASE = Path("/tmp/claude-0/s/297670254253/scratchpad/r34")


def scenes(n):
    return pd.read_csv(OUT / f"{n}.csv", encoding="utf-8-sig")


def cases():
    """(名前, 表, 何番, 段)。新しい入りの種類を1つずつ。"""
    a = scenes("scenes_main_4hsame_wave")
    m1 = scenes("scenes_m1_4hsame_wave")
    m3 = scenes("scenes_m30m5_4hsame_wave")
    out = []

    def add(label, name, d, lads, cond, k=1):
        hit = d[cond]
        for r in hit.iloc[[int((j + 0.5) * len(hit) / k) for j in range(min(k, len(hit)))]].itertuples():
            out.append((label, name, int(r.number), lads))

    main, S4, S2 = ("S1", "S6"), ("S4",), ("S2",)
    add("戻り(安値が上がる形)", "scenes_main_4hsame_wave", a, main, (a.etype == "戻り") & (a.form == "C3"), 2)
    add("戻り(小さい山)", "scenes_main_4hsame_wave", a, main, (a.etype == "戻り") & (a.form == "C2"))
    add("戻り(斜めの線)", "scenes_main_4hsame_wave", a, main, (a.etype == "戻り") & (a.form == "SH"))
    add("抜け(次の足を待つ)", "scenes_main_4hsame_wave", a, main, (a.etype == "抜け"))
    add("1分足の抜け", "scenes_m1_4hsame_wave", m1, S4, m1.etype == "抜け")
    add("1分足の戻り", "scenes_m1_4hsame_wave", m1, S4, m1.etype == "戻り", 2)
    add("30分+5分の抜け", "scenes_m30m5_4hsame_wave", m3, S2, m3.etype == "抜け")
    add("30分+5分の戻り", "scenes_m30m5_4hsame_wave", m3, S2, m3.etype == "戻り")
    return out


if sys.argv[1] == "list":
    for k, c in enumerate(cases()):
        print(k, c)
    sys.exit()

k = int(sys.argv[1])
label, name, number, lads = cases()[k]
full = scenes(name)
until = pd.Timestamp(full[full.number == number].iloc[0].time)
tmp = BASE / "cut" / str(k)
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "data").mkdir(parents=True)
kept = None
for y in (2022, 2023, 2024, 2025):
    fn = f"USDJPY_m1_{y}.csv.gz"
    with gzip.open(REPO / "data/ohlc/fxcm_m1" / fn, "rt") as fh:
        head = fh.readline()
        lines = [] if pd.Timestamp(f"{y}-01-01") >= until else fh.readlines()
    if lines:
        ts = pd.to_datetime(pd.Series([x[:23] for x in lines]), format="%m/%d/%Y %H:%M:%S.%f")
        keep = ((ts < until) & (ts < pd.Timestamp("2025-07-01"))).values
        lines = [x for x, f in zip(lines, keep) if f]
        if keep.any():
            kept = ts[keep].max() if kept is None else max(kept, ts[keep].max())
    with gzip.open(tmp / "data" / fn, "wt", compresslevel=1) as fh:
        fh.write(head)
        fh.writelines(lines)
assert kept < until
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
import s34 as Q
import common, finder
common.DATA = finder.DATA = tmp / "data"
assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache/all.pkl").exists()
import draw34 as D
P, bars = Q.Z.load()
assert all(d.t.max() < until for d in bars.values()) and bars["M1"].t.max() == kept
K = Q.Book(lads, P, bars)
C = Q.Ctx(K)
data = {n: Q.make(K, C, n, variants=False) for n in lads}
new = Q.table_out(Q.select(data, lads, "wave", dict(h4same=True, lines="all"), True, True))
new.to_csv(tmp / "new.csv", index=False, encoding="utf-8-sig")
got = pd.read_csv(tmp / "new.csv", encoding="utf-8-sig")
old = full[pd.to_datetime(full.time) <= until].reset_index(drop=True)
got = got[pd.to_datetime(got.time) <= until].reset_index(drop=True)
diff = []
if len(got) != len(old):
    diff.append(f"rows {len(got)} != {len(old)}")
else:
    for c in old.columns:
        if c not in got:
            if old[c].notna().any():
                diff.append("no column " + c)
            continue
        a, b = got[c], old[c]
        ok = np.allclose(a.astype(float), b.astype(float), equal_nan=True) if b.dtype.kind in "fib" and a.dtype.kind in "fib" \
            else (a.fillna("").astype(str) == b.fillna("").astype(str)).all()
        if not ok:
            diff.append(c)


def pic(table, b, path):
    d = table[table.number == number]
    if "shape" in d:
        d = d.rename(columns={"shape": "shape_kind"})
    d = D.waited(d)
    D.draw_one(b, next(d.itertuples(index=False)), path)
    return path.read_bytes()


p1 = pic(got, bars, tmp / "cut.webp")
p2 = pic(old, pd.read_pickle(BASE / "cache/all.pkl"), tmp / "full.webp")
o = dict(k=k, kind=label, table=name, number=number, decision_utc=str(until), last_minute_kept=str(kept),
         rows_up_to_here=len(old), columns=len(old.columns), rows_same=not diff, differs=";".join(diff), picture_same=p1 == p2)
pd.DataFrame([o]).to_csv(tmp.parent / f"cut_{k}.csv", index=False)
print(o, flush=True)
shutil.rmtree(tmp, ignore_errors=True)
