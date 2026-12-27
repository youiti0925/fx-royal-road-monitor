"""RULE.md section J exits. CLAUDE.md: study_gate.require() must pass first."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import study_gate
study_gate.require(Path(__file__).resolve().parents[1])

import pandas as pd
from rebuild import PERIODS, OUT, load

for name, ps, pe, read_end in PERIODS:
    d = load(read_end)
    tr = pd.read_csv(OUT / f"trades_{name}.csv", parse_dates=["entry_time_d0", "entry_time_d1"])
    t = d.t.values
    ao, ah, al = (d[k].clip(lower=d[b] + 0.004).values for k, b in (("ao", "bo"), ("ah", "bh"), ("al", "bl")))
    for delay, cost in ((0, 0.0), (1, 0.5)):
        res = []
        for r in tr.itertuples():
            side = 1 if r.side == "buy" else -1
            i0 = t.searchsorted(getattr(r, f"entry_time_d{delay}").to_datetime64())
            entry, pips = getattr(r, f"entry_d{delay}"), None
            for i in range(i0, len(t)):
                if side == 1:
                    op, sl, tp = d.bo.values[i], d.bl.values[i] <= r.stop + 1e-9, d.bh.values[i] >= r.target - 1e-9
                else:
                    op, sl, tp = ao[i], ah[i] >= r.stop - 1e-9, al[i] <= r.target + 1e-9
                if sl:
                    px = op if side*(op - r.stop) <= 0 else r.stop
                elif tp:
                    px = op if i == i0 and side*(op - r.target) >= 0 else r.target
                else:
                    continue
                pips = side*(px - entry)/0.01 - cost
                break
            res.append(pips)
        tr[f"pips_d{delay}"] = res
    tr.to_csv(OUT / f"trades_{name}.csv", index=False)
