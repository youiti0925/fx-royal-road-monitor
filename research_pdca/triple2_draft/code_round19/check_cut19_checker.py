"""点検役の打ち切り試験(自作)。使い方: python mycut.py <段> <版> <場面の順番(0..)>"""
import os, sys, shutil, time
from pathlib import Path
sys.dont_write_bytecode = True
ladder, variant, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
REPO = Path("/home/user/fx-royal-road-monitor")
HERE = Path("/tmp/claude-0/s/297670254253/scratchpad/chk19")
tmp = HERE / f"cut_{ladder}_{variant}_{k}"
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "data").mkdir(parents=True)
os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
import pandas as pd, numpy as np
t0 = time.time()
ref = pd.read_csv(REPO / f"research_pdca/triple2_draft/round19/scenes_{ladder}.csv", encoding="utf-8-sig")
ref = ref[ref.variant == variant].reset_index(drop=True)
first = ref.sort_values(["i", "side", "kind"]).drop_duplicates(["side", "start_p"]).reset_index(drop=True)
r = first.iloc[k]
until = pd.Timestamp(r.time)
for y in range(2022, 2026):
    src = REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz"
    df = pd.read_csv(src)
    t = pd.to_datetime(df.iloc[:, 0], format="%m/%d/%Y %H:%M:%S.%f")
    df = df[(t < until).values]
    df.to_csv(tmp / "data" / src.name, index=False, compression={"method": "gzip", "compresslevel": 1})
sys.path.insert(0, str(REPO / "research_pdca/triple2_draft/code_round19"))
import legwave as W, run19 as R, common
F = W.F
common.DATA = F.DATA = tmp / "data"
assert str(common.CACHE) == str(F.CACHE) == str(tmp / "cache")
P = F.params()
bars = F.all_bars(P)
last_m1 = bars["M1"].t.max()
assert last_m1 < until, "切れていない"
for tf, d in bars.items():
    assert d.t.max() < until, tf
flags, opt = next((f, o) for kk, _, f, o in R.VARIANTS if kk == variant)
new = W.chosen(W.Ladder(P, bars, ladder).events(flags), **opt)
rr = new[(new.time == r.time) & (new.side == r.side) & (new.kind == r.kind)]
cols = [c for c in ref.columns if c not in ("ladder", "variant")]
def eq(a, b):
    if isinstance(a, str) or isinstance(b, str): return str(a) == str(b)
    if pd.isna(a) and pd.isna(b): return True
    return abs(float(a) - float(b)) < 1e-9
diff = [c for c in cols if len(rr) != 1 or not eq(rr.iloc[0][c], r[c])]
# 切った後は、判断の足が最後の行のはず(それより後の場面は無い)
later = int((pd.to_datetime(new.time) > until).sum())
out = dict(ladder=ladder, variant=variant, k=k, time_utc=r.time, side=r.side, kind=r.kind, last_minute_after_cut=str(last_m1),
           rows_found=len(rr), columns_compared=len(cols), same=bool(len(rr) == 1 and not diff), differs=";".join(diff),
           rows_before_in_ref=int((pd.to_datetime(ref.time) <= until).sum()), rows_in_cut=len(new), rows_after_decision=later,
           seconds=round(time.time() - t0, 1))
pd.DataFrame([out]).to_csv(HERE / f"mycut_{ladder}_{variant}_{k}.csv", index=False)
print(out)
shutil.rmtree(tmp, ignore_errors=True)
