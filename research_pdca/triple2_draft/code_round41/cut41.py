"""打ち切り試験: 判断の時より後の1分足を消したデータから作り直し、その時までの行・印・向き・場面が同じかを見る。
一番開いた版(AIの仮定と候補の帯を外し、向きは4時間足のM166の式)の場面を、6組から1件ずつ。  python cut41.py <k 0..5>"""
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
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/r41")
PAIRS = ["S1", "S4", "S2", "P15", "S3", "P05"]
POS = {"S1": .75, "S4": .25, "S2": .75, "P15": .5, "S3": .25, "P05": .2}

k = int(sys.argv[1])
name = PAIRS[k]
scenes = pd.read_pickle(SCR / "opened_push.pkl")[name]          # 全部のデータで作った場面
pick = scenes.iloc[int(len(scenes) * POS[name])]
until = pd.Timestamp(pick.time)
tmp = SCR / "cut" / str(k)
shutil.rmtree(tmp, ignore_errors=True)
data_dir = tmp / "data/ohlc/fxcm_m1"
data_dir.mkdir(parents=True)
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
    with gzip.open(data_dir / fn, "wt", compresslevel=1) as fh:
        fh.write(head)
        fh.writelines(lines)
assert kept < until

os.environ["TRIPLE2_CACHE"] = str(tmp / "cache")
os.environ["R41_SCR"] = str(tmp)
import lib41 as G
L = G.L
import common
import finder
common.DATA = finder.DATA = data_dir
L.REPO = tmp                                               # 売値と買値の差も切ったデータから読む
assert str(common.CACHE) == str(finder.CACHE) == str(tmp / "cache") and not (tmp / "cache/all.pkl").exists()
(tmp / "rows").mkdir()
o, _ = G.generate(G.book(name, "base"), name, "base")
pd.to_pickle(dict(rows=o, waves=[]), tmp / "rows" / f"gen_{name}_base.pkl")

full = pd.read_pickle(SCR / "rows" / f"gen_{name}_base.pkl")["rows"]
diff, compared = [], 0
for s in ("brk", "nxt", "ret_noleave"):
    a = [r for r in o[s] if pd.Timestamp(r["time"]) <= until]
    b = [r for r in full[s] if pd.Timestamp(r["time"]) <= until]
    compared += len(b)
    if len(a) != len(b):
        diff.append(f"{s}: {len(a)} != {len(b)}")
    else:
        diff += [f"{s} row {i}" for i, (x, y) in enumerate(zip(a, b)) if repr(x) != repr(y)][:3]
import tab41 as T
assert T.BARS["M1"].t.max() == kept
C = L.Ctx(__import__("types").SimpleNamespace(P=T.P, bars=T.BARS, lad={name: L.Whole(T.P, T.BARS, name)}))
F = {}
for s in ("nxt", "ret_noleave"):
    for r in o[s]:
        F.setdefault(G.fkey(r), r)
F = {key: G.features(C, r) for key, r in sorted(F.items(), key=lambda kv: kv[1]["time"])}
d = {s: T.frame(name, o[s], F) for s in ("nxt", "ret_noleave")}
got = T.run_base(d, T.AI_OFF + T.CAND_OFF, h4="dir_h4_push", ret="ret_noleave")
got = got[pd.to_datetime(got.time) <= until].reset_index(drop=True)
old = scenes[pd.to_datetime(scenes.time) <= until].reset_index(drop=True)
cols = [c for c in old.columns if c in got.columns]
txt = lambda x: x.astype(object).where(x.notna(), "").astype(str)      # 空の欄どうしは同じとみなす
differs = [f"rows {len(got)} != {len(old)}"] if len(got) != len(old) else [c for c in cols if not (txt(got[c]) == txt(old[c])).all()]
differs += [c for c in old.columns if c not in got.columns]
same = not differs
spread_same = None
x = got[(got.time == pick.time) & (got.side == pick.side)]
if len(x):
    spread_cut = float(np.asarray(L.spread(x.time), float)[0])
    L._ASK, L.REPO = None, REPO
    spread_same = spread_cut == float(np.asarray(L.spread(x.time), float)[0])
print(dict(k=k, pair=G.PAIRS[name], decision_utc=str(until), side=pick.side, form=pick.form, etype=pick.etype, last_minute_kept=str(kept),
           raw_rows_compared=compared, raw_rows_same=not diff, diff=diff[:5], scenes_up_to_here=len(old), columns=len(cols),
           scenes_same=bool(same), differs=differs[:12], spread_same=spread_same), flush=True)
shutil.rmtree(tmp, ignore_errors=True)
