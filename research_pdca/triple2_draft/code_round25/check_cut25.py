"""round25 の打ち切り試験: 判断の足より後の1分足を消したデータから作り直し、場面の行と絵が同じかを見る。
python check_cut25.py <番号>"""
import os, sys, shutil, gzip, time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
REPO = Path("/home/user/fx-royal-road-monitor")
CODE = REPO / "research_pdca/triple2_draft/code_round25"
OUT = REPO / "research_pdca/triple2_draft/round25"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/chk25")
import numpy as np, pandas as pd
number = int(sys.argv[1])
base = pd.read_csv(OUT / "scenes_BASE25.csv", encoding="utf-8-sig")
r = base[base.number == number].iloc[0]
until = pd.Timestamp(r.time)
tmp = SCR / f"cut_{number}"
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "data").mkdir(parents=True)
kept_last = None
for y in (2022, 2023, 2024, 2025):
    name = f"USDJPY_m1_{y}.csv.gz"
    with gzip.open(REPO / "data/ohlc/fxcm_m1" / name, "rt") as fh:
        head = fh.readline()
        lines = [] if pd.Timestamp(f"{y}-01-01") >= until else fh.readlines()
    if lines:
        ts = pd.to_datetime(pd.Series([x[:23] for x in lines]), format="%m/%d/%Y %H:%M:%S.%f")
        keep = ((ts < until) & (ts < pd.Timestamp("2025-07-01"))).values
        lines = [x for x, kp in zip(lines, keep) if kp]
        if keep.any():
            m = ts[keep].max()
            kept_last = m if kept_last is None else max(kept_last, m)
    with gzip.open(tmp / "data" / name, "wt", compresslevel=1) as fh:
        fh.write(head); fh.writelines(lines)
assert kept_last < until
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
sys.path.insert(0, str(CODE))
import entry25 as G
import common, finder
common.DATA = finder.DATA = tmp / "data"
assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache" / "all.pkl").exists()
P, bars, T, c = G.build()
assert all(d.t.max() < until for d in bars.values()), "後の足が残っている"
assert bars["M1"].t.max() == kept_last
import report25 as R
new = G.scenes(c, **R.BASE)
new.insert(0, "number", range(1, len(new) + 1))
old = base[base.number <= number].reset_index(drop=True)
got = new[pd.to_datetime(new.time) <= until].reset_index(drop=True)
diff = []
if len(got) != len(old):
    diff.append(f"rows {len(got)} != {len(old)}")
else:
    for k in old.columns:
        a, b = got[k], old[k]
        if b.dtype.kind in "fi":
            ok = np.allclose(pd.to_numeric(a, errors="coerce").astype(float), b.astype(float), equal_nan=True)
        else:
            ok = (a.fillna("").astype(str) == b.fillna("").astype(str)).all()
        if not ok:
            diff.append(k)
import plain25 as PL
for d in PL.R22.D.BARS.values():
    for col in ("o", "h", "l", "c", "atr"):
        d[col] = d[col].astype(float)
pdir = tmp / "pic"; pdir.mkdir()
files = PL.files_of(pdir, number)
row = next(new[new.number == number].itertuples())
PL.one(number, row, files)
same_pic = all(f.read_bytes() == (OUT / "pictures" / f.name).read_bytes() for f in files)
o = dict(number=number, decision_utc=r.time, last_minute_kept=str(kept_last), rows_up_to_here=len(old), columns=len(old.columns),
         rows_same=not diff, differs=";".join(diff), pictures_same=same_pic, sec=round(time.time() - T0))
pd.DataFrame([o]).to_csv(SCR / f"cut_{number}.csv", index=False)
print(o, flush=True)
shutil.rmtree(tmp, ignore_errors=True)
