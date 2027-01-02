"""round23 の打ち切り試験: 判断の足より後の1分足を消したデータから作り直し、行が同じかを見る。python check_cut23.py <番号>"""
import os, sys, shutil, gzip, time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
REPO = Path("/home/user/fx-royal-road-monitor")
CODE = REPO / "research_pdca/triple2_draft/code_round23"
OUT = REPO / "research_pdca/triple2_draft/round23"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/chk23")
import numpy as np, pandas as pd
number = int(sys.argv[1])
base = pd.read_csv(OUT / "scenes_BASE23.csv", encoding="utf-8-sig")
r = base[base.number == number].iloc[0]
ladder, form = r.ladder, r.form
until = pd.Timestamp(r.time)
LIMIT = pd.Timestamp("2025-07-01")
tmp = SCR / f"cut_{number}"
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "data").mkdir(parents=True)
kept_last = None
for y in (2022, 2023, 2024, 2025):
    name = f"USDJPY_m1_{y}.csv.gz"
    with gzip.open(REPO / "data/ohlc/fxcm_m1" / name, "rt") as fh:
        head = fh.readline()
        if pd.Timestamp(f"{y}-01-01") >= until:
            lines = []
        else:
            lines = fh.readlines()
    if lines:
        ts = pd.to_datetime(pd.Series([x[:23] for x in lines]), format="%m/%d/%Y %H:%M:%S.%f")
        keep = ((ts < until) & (ts < LIMIT)).values
        lines = [x for x, kp in zip(lines, keep) if kp]
        if keep.any():
            m = ts[keep].max()
            kept_last = m if kept_last is None else max(kept_last, m)
    with gzip.open(tmp / "data" / name, "wt", compresslevel=1) as fh:
        fh.write(head); fh.writelines(lines)
assert kept_last < until
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
sys.path.insert(0, str(CODE))
import entry23 as G
import common, finder
common.DATA = finder.DATA = tmp / "data"
assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache" / "all.pkl").exists()
bars = G.F.all_bars(G.F.params())
assert all(d.t.max() < until for d in bars.values()), "後の足が残っている"
assert bars["M1"].t.max() == kept_last
for d in bars.values():
    for col in ("o", "h", "l", "c", "atr"):
        d[col] = d[col].astype(float)
c = G.Ladder(G.F.params(), bars, ladder).cands()
new = G.passing(c[c.form == form], **G.ALL)
row = new[(new.time == r.time) & (new.side == r.side)]
cols = [k for k in base.columns if k not in ("number",) and k in new.columns]
def same(a, b):
    if pd.isna(b) or (isinstance(b, str) and b == ""):
        return pd.isna(a) or a == ""
    if isinstance(b, str):
        return str(a) == b
    return abs(float(a) - float(b)) < 1e-9
diff = [k for k in cols if len(row) != 1 or not same(row.iloc[0][k], r[k])]
full = pd.read_csv(OUT / f"scenes_{ladder}.csv", encoding="utf-8-sig")
full = full[(full.form == form) & (pd.to_datetime(full.time) <= until)]
keys = lambda d: set(zip(d.time, d.side, d.entry.round(3), d.stop.round(3)))
out = dict(number=number, ladder=ladder, form=form, decision_utc=r.time, last_minute_kept=str(kept_last), columns=len(cols),
           same=bool(len(row) == 1 and not diff), differs=";".join(diff), earlier_rows_same=keys(full) == keys(new),
           sec=round(time.time() - T0))
pd.DataFrame([out]).to_csv(SCR / f"cut_{number}.csv", index=False)
print(out, flush=True)
shutil.rmtree(tmp, ignore_errors=True)
