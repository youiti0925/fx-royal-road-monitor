"""打ち切り試験: 判断の時より後の1分足を消したデータから作り直し、その時までの行と絵が同じかを見る。
python cut32.py <m|r> <番号>"""
import gzip
import os
import shutil
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "round32"
prefix, number = sys.argv[1], int(sys.argv[2])
name = {"m": "scenes_MAIN", "r": "scenes_REQUIRED"}[prefix]
base = pd.read_csv(OUT / f"{name}.csv", encoding="utf-8-sig")
until = pd.Timestamp(base[base.number == number].iloc[0].time)
tmp = Path("/tmp/claude-0/s/297670254253/scratchpad/r32/cut") / f"{prefix}{number}"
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
        lines = [x for x, k in zip(lines, keep) if k]
        if keep.any():
            kept = ts[keep].max() if kept is None else max(kept, ts[keep].max())
    with gzip.open(tmp / "data" / fn, "wt", compresslevel=1) as fh:
        fh.write(head)
        fh.writelines(lines)
assert kept < until
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
import s32 as Z
import common, finder
common.DATA = finder.DATA = tmp / "data"
assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache/all.pkl").exists()
import rules32 as R
import draw32 as D
P, bars = Z.load()
assert all(d.t.max() < until for d in bars.values()) and bars["M1"].t.max() == kept
K = Z.Book(P, bars)
rows = K.rows(Z.BASE32, 3)
if prefix == "r":
    rows = R.apply(R.Ctx(K), rows, list(R.REQUIRED))
new = Z.choose(rows)
new.to_csv(tmp / "new.csv", index=False, encoding="utf-8-sig")
got = D.table_from(tmp / "new.csv")
full = D.table(name)
old = full[pd.to_datetime(full.time) <= until].reset_index(drop=True)
got = got[pd.to_datetime(got.time) <= until].reset_index(drop=True)
diff = []
if len(got) != len(old):
    diff.append(f"rows {len(got)} != {len(old)}")
else:
    for k in got.columns:
        a, b = got[k], old[k]
        ok = np.allclose(a.astype(float), b.astype(float), equal_nan=True) if b.dtype.kind in "fib" and a.dtype.kind in "fib" \
            else (a.fillna("").astype(str) == b.fillna("").astype(str)).all()
        if not ok:
            diff.append(k)
pic = tmp / f"{prefix}{number:03d}.webp"
D.draw_one(bars, next(got[got.number == number].itertuples(index=False)), pic)
o = dict(set=prefix, number=number, decision_utc=str(until), last_minute_kept=str(kept), rows_up_to_here=len(old),
         columns_compared=len(got.columns), rows_same=not diff, differs=";".join(diff),
         picture_same=pic.read_bytes() == (OUT / "pictures" / pic.name).read_bytes())
pd.DataFrame([o]).to_csv(tmp.parent / f"cut_{prefix}{number}.csv", index=False)
print(o, flush=True)
shutil.rmtree(tmp, ignore_errors=True)
