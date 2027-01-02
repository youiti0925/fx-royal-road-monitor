"""fresh checker: truncate raw 1-minute csv before the decision time, rebuild everything, compare with the published scenes csv. No outcome."""
import gzip, os, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
REPO = Path("/home/user/fx-royal-road-monitor")
CODE = REPO / "research_pdca/triple2_draft/code_round16"
OUT = REPO / "research_pdca/triple2_draft/round16"
PICKS = [("L0", .05), ("L0", .35), ("L0", .7), ("L1", .1), ("L1", .4), ("L1", .7), ("L3", .15), ("L3", .55)]
k = int(sys.argv[1]); name, frac = PICKS[k]
pub = pd.read_csv(OUT / f"scenes_{name}.csv", encoding="utf-8-sig")
f = pub.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "end_i"]).reset_index(drop=True)
r = f.iloc[int(frac * len(f))]
until = pd.Timestamp(r.time); lim = until.strftime("%Y%m%d%H:%M:%S")
tmp = Path(tempfile.mkdtemp(dir="/tmp/claude-0/s/297670254253/scratchpad/chk16"))
(tmp / "data").mkdir()
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
SRC = REPO / "data/ohlc/fxcm_m1"
kept = 0; lastline = ""
for year in range(2022, 2026):
    src = SRC / f"USDJPY_m1_{year}.csv.gz"
    with gzip.open(src, "rt") as fi, gzip.open(tmp / "data" / src.name, "wt", compresslevel=1) as g:
        g.write(fi.readline())
        for line in fi:
            t = line[:19]
            if t[6:10] + t[0:2] + t[3:5] + t[11:19] < lim:
                g.write(line); kept += 1; lastline = t
sys.path.insert(0, str(CODE))
import finder as F, common, run16 as R
assert Path(common.DATA).resolve() == SRC.resolve(), common.DATA
common.DATA = F.DATA = tmp / "data"
assert str(F.CACHE) == str(tmp / "cache") == str(common.CACHE), (F.CACHE, common.CACHE)
P = F.params(); bars = F.all_bars(P); tf = F.LADDERS[name][1]
assert bars["M1"].t.max() < until
R.switch(R.BASE_N, 1)
new = R.chosen(F.run(P, F.context(P, bars, name), tf, 5)[0])
want = pub[pub.i <= r.i].reset_index(drop=True)
cols = ["time", "side", "kind", "i", "end_i", "low_i", "neck_i", "test1_i", "entry", "stop", "g1", "retrace", "neck", "low", "wave_start", "wave_end", "form", "rr1", "edge_only"]
same = len(new) == len(want)
if same:
    for c in cols:
        a, b = new[c].values, want[c].values
        ok = np.allclose(a.astype(float), b.astype(float), atol=1e-6) if new[c].dtype.kind in "fiub" else (a.astype(str) == b.astype(str)).all()
        if not ok: same = False; print("DIFF", c)
print(dict(k=k, ladder=name, decision=str(until), side=r.side, kept=kept, last_raw=lastline, last_m1=str(bars["M1"].t.max()), want=len(want), rebuilt=len(new), same=bool(same)), flush=True)
import shutil; shutil.rmtree(tmp)
