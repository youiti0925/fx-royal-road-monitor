"""点検役: 判断の時より後のデータを全部消した上で絵を描き直し、置いてある絵と1バイトも違わないかを見る。
python mypic.py <段>"""
import sys, time
from pathlib import Path
sys.dont_write_bytecode = True
REPO = Path("/home/user/fx-royal-road-monitor")
sys.path.insert(0, str(REPO / "research_pdca/triple2_draft/code_round19"))
import numpy as np, pandas as pd
import plain19 as PL
D = PL.D
FULL = dict(D.BARS)
ladder = sys.argv[1]
out = Path("/tmp/claude-0/s/297670254253/scratchpad/chk19") / "redraw"
out.mkdir(exist_ok=True)
rows = []
t0 = time.time()
for lad, number, idx, total, r in PL.plan():
    if lad != ladder:
        continue
    when = pd.Timestamp(r.time)
    cut = {}
    for tf, d in FULL.items():
        n = int(np.searchsorted(d.end.values, np.datetime64(when), side="right"))
        cut[tf] = d.iloc[:n].reset_index(drop=True)
        assert n == 0 or cut[tf].end.max() <= when
    assert cut["M1"].t.max() < when
    D.BARS.clear(); D.BARS.update(cut)          # plain19.BARS と plain17.BARS は同じ dict
    assert PL.BARS is D.BARS
    D.M1 = cut["M1"]; D.M1T = cut["M1"].t.values
    PL.ZZ.clear()
    files = PL.files_of(out, lad, idx)
    try:
        PL.draw(lad, number, idx, r, files)
        err = ""
    except Exception as e:
        err = repr(e)[:80]
    for f in files:
        same = (not err) and f.read_bytes() == (PL.PNG / f.name).read_bytes()
        rows.append(dict(picture=f.name, decision_utc=r.time, last_minute_kept=str(cut["M1"].t.max()), same_bytes=same, error=err))
o = pd.DataFrame(rows)
o.to_csv(Path("/tmp/claude-0/s/297670254253/scratchpad/chk19") / f"mypic_{ladder}.csv", index=False)
print(ladder, len(o), "same", int(o.same_bytes.sum()), "sec", round(time.time() - t0))
print(o[~o.same_bytes].to_string())
