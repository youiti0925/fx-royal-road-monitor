"""python -B report.py : short money-first lines from tables/results_*.csv (實験)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)
import pandas as pd                                       # noqa: E402

money = lambda v: f"{'+' if v >= 0 else '-'}¥{abs(int(v)):,}"
for size in ("BIG", "SMALL"):
    r = pd.read_csv(HERE / f"tables/results_{size}.csv", comment="#", dtype={"year": str})
    for sig in ("S0", "S0m", "S1", "S2", "S3", "S4", "S1p", "S2p"):
        q = r[(r.signal == sig)].set_index(["exit", "year"])
        a = q.loc[("+1R", "all")]
        freq = f"{a.per_week:.2f}/week" if size == "BIG" else f"{a.per_weekday:.2f}/weekday"
        print(f"{sig} {size}: {a.trades} trades, {freq}")
        for ex in ("+1R", "+2R", "X3"):
            part = []
            for y in ("1", "2"):
                x = q.loc[(ex, y)]
                part.append(f"y{y} {money(x.yen)} ({x.net_pips:+.0f}p) {x.wins}-{x.losses} {x.win_rate:.0f}/{x.breakeven:.0f}% p {x.p_same_pips:.2f}/{x.p_any_pips:.2f}")
            x = q.loc[(ex, "all")]
            print(f"  {ex}: " + " | ".join(part) + f" | both {money(x.yen)}, no-best5 {x.net_without_best5:+.0f}p, random avg {x.rand_same_avg_pips:+.1f}/{x.rand_any_avg_pips:+.1f}p vs {x.avg_pips:+.1f}p")
