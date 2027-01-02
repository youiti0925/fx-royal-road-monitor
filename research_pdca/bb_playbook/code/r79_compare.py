"""実験。観測専用 / READY通知不可 / 売買未使用。r79_build の check の表と、今の tables の表を行と値で突き合わせる。
  python -B r79_compare.py check"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd                                                          # noqa: E402

REAL = Path(__file__).resolve().parent.parent / "tables"
TMP = Path("/tmp/claude-0/s/297670254253/scratchpad/r79w") / sys.argv[1]
KEY = ["row", "N", "attempt", "side", "entry_utc"]
for name, keys in (("r21_entries", ["side", "signal_utc"]), ("r22_stops", ["side", "entry_utc"]),
                   ("r53_stops", ["row", "N"]), ("r68_all", KEY), ("r73_reentry", KEY + ["leg"]), ("r74_state", KEY)):
    old = pd.read_csv(REAL / f"{name}.csv", comment="#")
    new = pd.read_csv(TMP / f"{name}.csv", comment="#")
    if "T" in old:
        old, new = old[old["T"] == 30], new[new["T"] == 30]
    assert list(old.columns) == list(new.columns), name
    m = old.merge(new, on=keys, how="outer", suffixes=("_old", "_new"), indicator=True, validate="one_to_one")
    b = m[m._merge == "both"]
    cells, rows, cols = 0, pd.Series(False, index=b.index), {}
    for c in [c for c in old.columns if c not in keys]:
        x, y = b[c + "_old"], b[c + "_new"]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            bad = ~(((x - y).abs() < 1e-6) | (x.isna() & y.isna()))
        else:
            bad = ~((x.astype(str) == y.astype(str)) | (x.isna() & y.isna()))
        cells += int(bad.sum())
        rows |= bad
        if bad.any():
            cols[c] = int(bad.sum())
    print(f"{name}: old {len(old)} new {len(new)} only_old {int((m._merge == 'left_only').sum())} only_new "
          f"{int((m._merge == 'right_only').sum())} rows_with_diff {int(rows.sum())} cells {cells}")
    if cols:
        top = sorted(cols.items(), key=lambda z: -z[1])[:8]
        print("    differing columns:", top, "| first/last entry of differing rows:",
              [str(f(b[rows][c])) for c in b.columns if c in ("entry_utc", "entry_utc_old", "signal_utc", "signal_utc_old")
               for f in (min, max)][:2])
