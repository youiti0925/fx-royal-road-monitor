"""点検役の切り直し。勝ち負けは計算しない。python mycut.py <ladder> <row index in scenes csv>"""
import sys, os, tempfile, shutil
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
CODE = Path("/home/user/fx-royal-road-monitor/research_pdca/triple2_draft/code_round17")
sys.path.insert(0, str(CODE))
import finder as F, common, run17 as R
name, idx = sys.argv[1], int(sys.argv[2])
full = R.load(name, **R.BASE[name])
r = full.iloc[idx]
until = pd.Timestamp(r.time)
tmp = Path(tempfile.mkdtemp(dir="/tmp/claude-0/s/297670254253/scratchpad/chk17"))
(tmp/"data").mkdir()
src_dir = common.DATA
kept = 0; last = None
for y in range(2022, 2026):
    df = pd.read_csv(src_dir/f"USDJPY_m1_{y}.csv.gz")
    t = pd.to_datetime(df.iloc[:, 0], format="%m/%d/%Y %H:%M:%S.%f")
    df = df[t < until]
    kept += len(df)
    if len(df): last = t[t < until].max()
    df.to_csv(tmp/"data"/f"USDJPY_m1_{y}.csv.gz", index=False, compression={"method": "gzip", "compresslevel": 1})
assert last < until
common.DATA = F.DATA = tmp/"data"; common.CACHE = F.CACHE = tmp/"cache"
P = F.params(); bars = F.all_bars(P)
assert bars["M1"].t.max() < until
for k, v in bars.items(): assert v.t.max() < until, k
sw = {k: R.BASE[name].get(k, 0) for k in ("x1", "x2b", "x3")}
filt = {k: R.BASE[name].get(k, 0) for k in ("x2a", "x2c", "x4")}
R.switch(**sw)
ev = F.run(P, F.context(P, bars, name), F.LADDERS[name][1], 5)[0]
new = R.chosen(ev, **filt)
want = full[full.i <= r.i].reset_index(drop=True)
same = want.equals(new)
rr = new[(new.time == r.time) & (new.side == r.side) & (new.kind == r.kind)]
cols = ["old_visits", "x3_ok", "x2a_ok", "wave_swings", "wave_bars", "second_break", "entry", "stop", "g1", "low", "neck", "wave_start", "wave_end"]
same_x = len(rr) == 1 and all(rr.iloc[0][c] == r[c] for c in cols)
d_cut = R.distances(bars, P, name, next(rr.itertuples())) if len(rr) else {}
shutil.rmtree(tmp)
print(dict(ladder=name, row=idx, decision_utc=r.time, side=r.side, kind=r.kind, m1_rows_kept=kept, last_m1_utc=str(last), rows_until_then=len(want), rebuilt=len(new), same_rows=bool(same), same_x2c_x3_values=bool(same_x), old_visits=int(r.old_visits), x3_ok=bool(r.x3_ok), dist=d_cut), flush=True)
