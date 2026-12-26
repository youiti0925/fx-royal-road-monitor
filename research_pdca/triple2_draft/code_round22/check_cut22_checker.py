"""点検役の打ち切り試験(自分のスクリプト)。判断の足の終わりより後の1分足を消したデータから作り直し、行が同じかを見る。
python mycut.py <段> <版> <番号0..>   勝ち負けは計算しない。"""
import os, sys, shutil, gzip, time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
REPO = Path("/home/user/fx-royal-road-monitor")
CODE = REPO / "research_pdca/triple2_draft/code_round22"
OUT = REPO / "research_pdca/triple2_draft/round22"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/chk22")
import numpy as np, pandas as pd
ladder, variant, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
ref = pd.read_csv(OUT / f"scenes_{ladder}.csv", encoding="utf-8-sig")
ref = ref[ref.variant == variant].reset_index(drop=True)
r = ref.iloc[k]
until = pd.Timestamp(r.time)
LIMIT = pd.Timestamp("2025-07-01")
tmp = SCR / f"cut_{ladder}_{variant}_{k}"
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
import entry22 as E
import common, finder
common.DATA = finder.DATA = tmp / "data"
assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache" / "all.pkl").exists()
bars = E.F.all_bars(E.F.params())
assert all(d.t.max() < until for d in bars.values()), "後の足が残っている"
assert bars["M1"].t.max() == kept_last
for d in bars.values():          # 空の年があると型が object になるので数に直すだけ(値は同じ)
    for col in ("o", "h", "l", "c", "atr"):
        d[col] = d[col].astype(float)
new = E.Ladder(E.F.params(), bars, ladder).build("z38")[variant]
row = new[(new.time == r.time) & (new.side == r.side)]
cols = [c for c in ref.columns if c not in ("ladder", "variant")]
def same(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return str(a) == str(b) or (pd.isna(a) and pd.isna(b)) or (a == "" and pd.isna(b)) or (b == "" and pd.isna(a))
    return (pd.isna(a) and pd.isna(b)) or abs(float(a) - float(b)) < 1e-9
diff = [c for c in cols if len(row) != 1 or not same(row.iloc[0][c], r[c])]
# それまでの行も全部同じか(おまけ)
before = ref[pd.to_datetime(ref.time) <= until]
keyset = lambda d: set(zip(d.time, d.side, d.entry.round(3), d.stop.round(3)))
out = dict(ladder=ladder, variant=variant, scene=k, decision_utc=r.time, last_minute_kept=str(kept_last), columns=len(cols),
           same=bool(len(row) == 1 and not diff), differs=";".join(diff), rows_before_in_full=len(before), rows_in_cut=len(new),
           earlier_rows_same=keyset(before) == keyset(new), sec=round(time.time() - T0))
pd.DataFrame([out]).to_csv(SCR / f"mycut_{ladder}_{variant}_{k}.csv", index=False)
print(out)
shutil.rmtree(tmp, ignore_errors=True)
