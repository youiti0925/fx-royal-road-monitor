"""Same gotobi rule, unchanged, on GBPJPY and AUDJPY 2022-26 (never used for this rule). One run."""
import re
from pathlib import Path
src = (Path(__file__).parent / "audit.py").read_text().split('u = load(')[0]
exec(src)
F = R / "research_pdca/fix/out/crosses.txt"
assert not F.exists(), "already run once"
out = []
for p in ("GBPJPY", "AUDJPY"):
    s = run(load(p, ["fxcm_m1_holdout"]), .01)
    k = np.array([goto(x.date()) for x in s.index])
    out += [f"{p} gotobi {st(s[k])}", f"{p} other  {st(s[~k])}", f"{p} years {s[k].groupby(s[k].index.year).sum().round().to_dict()}"]
F.write_text("\n".join(out)); print("\n".join(out))
