"""zone visits rebuilt from data ending 2024-01-31 must equal the saved list inside the window (no look-ahead, same list).
usage: python check_visits.py <dir with m51/zonefirst.pkl> <scratch dir>"""
import sys
from pathlib import Path
import pandas as pd

sys.argv = sys.argv[:3]
src = (Path(__file__).parent / "run.py").read_text(encoding="utf-8")
__file__ = str(Path(__file__).parent / "run.py")
exec(compile(src.split("class Frame:")[0], "run_head", "exec"))
import zonefirst as Z
import filters as F

V = pd.read_pickle(W / "m51/zonefirst.pkl")[0]
V = V[(V.zone == "50-61.8") & (V.margin == 0) & (V.dead_on == "wave")]
for lad in Z.LADDERS:
    got = []
    for s in (1, -1):
        sh = S.Shapes(mk, *lad.split(">"), s, dict(S.P), F.News(mk.pair))
        ok = Z.direction_ok(sh)
        for wave in Z.WAVES:
            vs, _ = Z.visits(sh, Z.waves(sh, wave), ok, "50-61.8", 0.0, "wave")
            got += [(wave, "long" if s > 0 else "short", pd.Timestamp(v["from_time"])) for v in vs]
    new = {x for x in got if START <= x[2] < END}
    old = V[V.ladder == lad]
    old = {(r.wave, r.side, pd.Timestamp(r.from_time)) for r in old.itertuples() if START <= pd.Timestamp(r.from_time) < END}
    print(lad, "saved", len(old), "rebuilt", len(new), "same", len(old & new), flush=True)
