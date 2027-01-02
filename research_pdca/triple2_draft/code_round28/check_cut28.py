"""打ち切り試験: 判断の時より後の1分足を消したデータから作り直し、行(線の値を含む)と絵が同じかを見る。
python check_cut28.py <pictures.csv の番号>"""
import gzip
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "round28"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/r28/cut")
import numpy as np
import pandas as pd

number = int(sys.argv[1])
meta = pd.read_csv(OUT / "pictures.csv", encoding="utf-8-sig")
m = meta[meta.number == number].iloc[0]
until = pd.Timestamp(m.decision_utc)
tmp = SCR / f"cut_{number}"
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "data").mkdir(parents=True)
for y in (2022, 2023, 2024, 2025):
    name = f"USDJPY_m1_{y}.csv.gz"
    with gzip.open(REPO / "data/ohlc/fxcm_m1" / name, "rt") as f, gzip.open(tmp / "data" / name, "wt", compresslevel=1) as g:
        g.write(f.readline())
        if pd.Timestamp(f"{y}-01-01") >= until:
            continue
        lim = until.strftime("%Y%m%d%H:%M:%S")
        for line in f:
            t = line[:19]                                   # 月/日/年 時:分:秒
            d = t[6:10] + t[0:2] + t[3:5] + t[11:19]
            if d < lim and d < "2025070100:00:00":
                g.write(line)
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
if m.version == "big":
    import big28 as V
    import finder, common
else:
    import small28 as V
    import finder, common
common.DATA = finder.DATA = tmp / "data"
common.CACHE = finder.CACHE = tmp / "cache"
loaded = V.load()
bars = loaded[1]
assert all(d.t.max() < until for d in bars.values()), "後の足が残っている"
if m.version == "big":
    new = V.build(loaded[0], bars)[0]
else:
    new = pd.concat([V.build(*loaded, n)[0] for n in V.G.ORDER])
full = pd.read_csv(OUT / f"{m.version}_events.csv", encoding="utf-8-sig")
tf = {"L0": "M15", "S1": "M5", "S6": "M15"}
# 比べる行: 判断の時までに閉じた足の行すべて(段ごと)
base_bars = pd.read_pickle("/tmp/claude-0/s/297670254253/scratchpad/r28/cache_big/all.pkl")


def upto(d):
    end = d.ladder.fillna("L0") if "ladder" in d else pd.Series("L0", index=d.index)
    if m.version == "big":
        end = pd.Series("L0", index=d.index)
    keep = [pd.Timestamp(base_bars[tf[a]].end.iloc[int(i)]) <= until for a, i in zip(end, d.i)]
    return d[keep].reset_index(drop=True)


new.to_csv(tmp / "new.csv", index=False, encoding="utf-8-sig")
a, b = upto(pd.read_csv(tmp / "new.csv", encoding="utf-8-sig")), upto(full)
diff = []
if len(a) != len(b):
    diff.append(f"rows {len(a)} != {len(b)}")
else:
    for k in b.columns:
        x, y = a[k], b[k]
        ok = np.allclose(x.astype(float), y.astype(float), equal_nan=True) if y.dtype.kind in "fi" else (x.fillna("").astype(str) == y.fillna("").astype(str)).all()
        if not ok:
            diff.append(k)
# 絵: 切ったデータだけで描き直して同じか
import draw28 as D
D.BARS = bars
s = pd.read_csv(OUT / f"{m.version}_shape_scenes.csv", encoding="utf-8-sig").rename(columns={"shape": "shape_"})
row = s[s.added & (s.time == m.decision_utc) & (s.ladder == m.ladder)].iloc[0]
rr = a[(a.status == "ok") & (a.i == row.i) & (a.side == row.side)]
if "ladder" in rr:
    rr = rr[rr.ladder == m.ladder]
assert len(rr) == 1
use = row.copy()
for k in rr.columns:                                        # 線と値は作り直した行の物を使う
    use["shape_" if k == "shape" else k] = rr.iloc[0][k]
use["order"] = row["order"]
r = next(pd.DataFrame([use]).astype(s.dtypes.to_dict(), errors="ignore").itertuples())
(tmp / "pic").mkdir()
files = D.pictures(m.version, number, r, tmp / "pic", [])
same_pic = all(f.read_bytes() == (OUT / "pictures" / f.name).read_bytes() for f in files)
lines = ["s", "b", "c1", "c2", "up0", "up1", "lo0", "lo1"]
o = dict(number=number, version=m.version, decision_utc=m.decision_utc, last_minute_kept=str(bars["M1"].t.max()), rows_up_to_here=len(b),
         rows_same=not diff, differs=";".join(diff), lines_same=bool(np.allclose(rr[lines].astype(float).values[0], row[lines].astype(float).values)),
         pictures_same=same_pic)
pd.DataFrame([o]).to_csv(SCR / f"cut_{number}.csv", index=False)
print(o, flush=True)
shutil.rmtree(tmp, ignore_errors=True)
