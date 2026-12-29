"""python -B dist.py : frequency and the distribution of every fact column. Facts only; no outcome exists."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import conditions_gate                                   # noqa: E402
import numpy as np, pandas as pd

SKIP = {"time_utc", "time_jst", "pullback_extreme_time_jst", "unknown_reasons"}
PRICES = {"price", "pullback_extreme", "whole_leg_start", "whole_leg_end", "flip_lo", "flip_hi", "stop", "target1", "target2"}


def main():
    conditions_gate.require(HERE)
    D, N, F = [], [], []
    days = pd.bdate_range("2022-02-11", "2024-01-31"); weeks = (pd.Timestamp("2024-02-01") - pd.Timestamp("2022-02-11")) / pd.Timedelta("7D")
    for size in ("BIG", "SMALL"):
        x = pd.read_csv(HERE / f"tables/scenes_{size}.csv", dtype=str, keep_default_na=False)
        t = pd.to_datetime(x.time_utc)
        wk = t.dt.to_period("W").value_counts().reindex(pd.period_range("2022-02-18", "2024-01-31", freq="W"), fill_value=0)
        dy = (pd.to_datetime(x.time_jst) - pd.Timedelta("7h")).dt.normalize().value_counts().reindex(days, fill_value=0)
        F.append(dict(size=size, scenes=len(x), buy=int((x.side == "buy").sum()), sell=int((x.side == "sell").sum()),
                      per_week=round(len(x) / weeks, 1), per_week_median=float(wk.median()), per_week_min=int(wk.min()), per_week_max=int(wk.max()),
                      per_weekday=round(len(x) / len(days), 2), per_weekday_median=float(dy.median()), weekdays_with_0=int((dy == 0).sum()), weekdays=len(days),
                      y1=int((t < "2023-02-01").sum()), y2=int((t >= "2023-02-01").sum()),
                      different_leg_ends=len(x[x.whole_leg_end != ""].drop_duplicates(["side", "whole_leg_start", "whole_leg_end"])),
                      owner_target="about 1 a week" if size == "BIG" else "several a day"))
        for col in x.columns:
            if col in SKIP or col in PRICES: continue
            v = x[col]; known = v[v != ""]; z = pd.to_numeric(known, errors="coerce")
            if len(known) and z.notna().all() and known.nunique() > 12:
                q = np.percentile(z, [0, 25, 50, 75, 100])
                N.append(dict(size=size, column=col, known=len(z), unknown=len(v) - len(z), min=q[0], q25=q[1], median=q[2], q75=q[3], max=q[4]))
            else:
                for val, n in v.replace("", "(unknown)").value_counts().items():
                    D.append(dict(size=size, column=col, value=val, scenes=int(n), pct=round(100 * n / len(x), 1)))
    for name, rows in (("frequency", F), ("distribution", D), ("numbers", N)):
        pd.DataFrame(rows).to_csv(HERE / f"tables/{name}.csv", index=False)
    print(pd.DataFrame(F).T.to_string())
    d = pd.DataFrame(D)
    for (size, col), g in d.groupby(["size", "column"], sort=False):
        print(size, col, " ".join(f"{r.value}={r.scenes}({r.pct:.0f}%)" for r in g.itertuples()) if len(g) <= 8 else f"{len(g)} values")
    print(pd.DataFrame(N).to_string(index=False))


main()
