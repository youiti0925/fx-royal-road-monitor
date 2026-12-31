"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride41 の rng_rule=60・rr>=2 の別々の入りのうち rng_rule=40・rr>=2 の組にない物に、dride42 の降り方の列と
dride43 の値段の差の列を足す。入り方は変えない。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride44_exits.py"""
import contextlib
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride42_exits as ex  # noqa: E402
import dride43_spread as sp  # noqa: E402

TAB = ex.TAB
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dride44_w")  # dride42/43 の main の書き先(途中の物)
SAME = ["side", "entry_utc", "stop_price"]
NOTE = ("# experiment only / not traded / AI-assumed (観測専用). Rows = distinct (side+entry_utc+stop_price, earliest "
        "entry_utc,row,N) rng_rule=60 rr>=2 entries of dride41_entries.csv whose side+entry_utc+stop_price is not among the "
        "rng_rule=40 rr>=2 entries; entries unchanged. Exit columns as dride42_exits.py, spread columns as dride43_spread.py "
        "(FXCM 1m <2024-02-01). No totals.")


def entries():
    t = pd.read_csv(TAB / "dride41_entries.csv", comment="#", parse_dates=["entry_utc", "out_utc"])
    t = t[t.rr >= 2].sort_values(["entry_utc", "row", "N"])
    a, b = (t[t.rng_rule == r].drop_duplicates(SAME) for r in (40, 60))
    used = set(map(tuple, a[SAME].to_numpy().tolist()))
    return b[[tuple(v) not in used for v in b[SAME].to_numpy().tolist()]]


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    n = len(entries())
    ex.entries, ex.TAB, sp.TAB = entries, WORK, WORK
    with contextlib.redirect_stdout(io.StringIO()):
        ex.main()
        sp.main()
    d = pd.read_csv(WORK / "dride43_spread.csv", comment="#", dtype=str)
    assert len(d) == n
    with open(TAB / "dride44_exits.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        d.to_csv(fh, index=False)
    print("rows", len(d), "columns", len(d.columns))
    for k in ("stop_pips", "rr", "entry_spread_pips", "spread_to_stop"):
        v = d[k].astype(float)
        print(k, "min", v.min(), "median", round(v.median(), 3), "max", v.max())
    sg = d.side.map(dict(BUY=1, SELL=-1))
    f = {k: d[k].astype(float) for k in ("entry_price", "stop_price", "target_price", "real_entry_price")}
    tp = sg * (f["target_price"] - f["entry_price"]) * 100
    print("target_pips min/median/max", round(tp.min(), 1), round(tp.median(), 2), round(tp.max(), 1))
    rr = sg * (f["target_price"] - f["real_entry_price"]) / (sg * (f["real_entry_price"] - f["stop_price"]))
    print("real rr<2:", int((rr < 2 - 1e-6).sum()), "hours21-22:", int(d.hour_utc.astype(int).isin([21, 22]).sum()))


if __name__ == "__main__":
    main()
