"""round24 の打ち切り試験: 判断の足より後の1分足を消したデータから作り直し、行が同じかを見る。
PAIR=EURJPY python check_cut24.py <scenes の番号>"""
import gzip
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pair as PR

import pandas as pd

number = int(sys.argv[1])
base = pd.read_csv(PR.OUT / f"scenes_{PR.PAIR}.csv", encoding="utf-8-sig")
r = base[base.number == number].iloc[0]
until = pd.Timestamp(r.time)
tmp = Path(PR.SCRATCH) / f"cut/{PR.PAIR}_{number}"
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "data").mkdir(parents=True)
kept_last = None
for y in (2022, 2023, 2024, 2025):
    name = f"{PR.PAIR}_m1_{y}.csv.gz"
    with gzip.open(PR.DATA / name, "rt") as fh:           # もう 2025-07-01 より前だけの写し
        head = fh.readline()
        lines = [] if pd.Timestamp(f"{y}-01-01") >= until else fh.readlines()
    if lines:
        ts = pd.to_datetime(pd.Series([x[:23] for x in lines]), format="%m/%d/%Y %H:%M:%S.%f")
        keep = (ts < until).values
        lines = [x for x, k in zip(lines, keep) if k]
        if keep.any():
            kept_last = ts[keep].max() if kept_last is None else max(kept_last, ts[keep].max())
    with gzip.open(tmp / "data" / name, "wt", compresslevel=1) as fh:
        fh.write(head)
        fh.writelines(lines)
assert kept_last < until
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
import entry22          # common / finder を読み込む
import entry24 as G
import common, finder
common.DATA = finder.DATA = tmp / "data"
assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache" / "all.pkl").exists()
bars = G.F.all_bars(G.F.params())
assert all(d.t.max() < until for d in bars.values()), "後の足が残っている"
assert bars["M1"].t.max() == kept_last
for d in bars.values():
    for col in ("o", "h", "l", "c", "atr"):
        d[col] = d[col].astype(float)
parts = {}
for n in ("S1", "S6"):
    c = G.Ladder(G.F.params(), bars, n).cands()
    for f in ("C3", "C2"):
        parts[n, f] = G.passing(c[c.form == f], **G.CONFIG)
new = G.union(list(parts.values()))
row = new[(new.time == r.time) & (new.side == r.side)]
cols = [k for k in base.columns if k in new.columns]


def same(a, b):
    if pd.isna(b) or (isinstance(b, str) and b == ""):
        return pd.isna(a) or a == ""
    if isinstance(b, str):
        return str(a) == b
    return abs(float(a) - float(b)) < 1e-9


diff = [k for k in cols if len(row) != 1 or not same(row.iloc[0][k], r[k])]
keys = lambda d: set(zip(d.time, d.side, d.ladder, d.form, d.entry.round(PR.DEC), d.stop.round(PR.DEC)))
earlier = base[pd.to_datetime(base.time) <= until]
out = dict(pair=PR.PAIR, number=number, ladder=r.ladder, form=r.form, decision_utc=r.time, last_minute_kept=str(kept_last),
           columns=len(cols), same=bool(len(row) == 1 and not diff), differs=";".join(diff), earlier_rows=len(earlier),
           earlier_rows_same=keys(earlier) == keys(new))
pd.DataFrame([out]).to_csv(Path(PR.SCRATCH) / f"cutres_{PR.PAIR}_{number}.csv", index=False)
print(out, flush=True)
shutil.rmtree(tmp, ignore_errors=True)
